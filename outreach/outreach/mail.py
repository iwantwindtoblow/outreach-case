"""Email through the Gmail API, as the address in config.yaml (email.from).

Sign-in: put the OAuth client file from Google Cloud at secrets/gmail_client.json, then run
`python -m outreach gmail auth` once. The sign-in is saved in secrets/gmail_token.json and renews itself.
Permissions: send mail and read mail, nothing else.

Hard rules for a real send, in code: the prospect is approved and not sent before; at most email.daily_cap sends
in any 24 hours; the sender's name is set (it replaces {відправник}); every email ends with an opt-out line.
A test send goes to another address and changes nothing about the prospect.
"""

import base64
import html
import re
import time
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from . import db
from .config import CFG, SECRETS

SENDER = CFG["email"]["from"]
SCOPES = ["https://www.googleapis.com/auth/gmail.send", "https://www.googleapis.com/auth/gmail.readonly"]
CLIENT, TOKEN = SECRETS / "gmail_client.json", SECRETS / "gmail_token.json"
OPT_OUT = "Якщо це вам не цікаво, просто напишіть «ні», і ми більше не турбуватимемо."


# Gmail API


def _creds():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    if not TOKEN.exists():
        raise RuntimeError("Gmail is not connected: run `python -m outreach gmail auth` once.")
    c = Credentials.from_authorized_user_file(str(TOKEN), SCOPES)
    if not c.valid:
        if not (c.expired and c.refresh_token):
            raise RuntimeError("The Gmail sign-in is no longer valid: run `python -m outreach gmail auth` again.")
        c.refresh(Request())
        TOKEN.write_text(c.to_json())
    return c


def gmail():
    from googleapiclient.discovery import build

    return build("gmail", "v1", credentials=_creds(), cache_discovery=False)


def auth():
    from google_auth_oauthlib.flow import InstalledAppFlow

    if not CLIENT.exists():
        raise SystemExit(f"Put the OAuth client file at {CLIENT} first.")
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT), SCOPES)
    c = flow.run_local_server(
        port=0,
        login_hint=SENDER,
        prompt="consent",
        access_type="offline",
        authorization_prompt_message=f"A browser window is opening: sign in as {SENDER}\n{{url}}",
        success_message="Done: you can close this tab.",
    )
    SECRETS.mkdir(exist_ok=True)
    TOKEN.write_text(c.to_json())
    TOKEN.chmod(0o600)
    return account()


def account():
    return gmail().users().getProfile(userId="me").execute()["emailAddress"]


def inbox(days=14):
    """Yield (gmail_id, thread_id, raw message) for inbox mail from the last `days` days, ours excluded."""
    g, page = gmail(), None
    while True:
        r = g.users().messages().list(userId="me", q=f"in:inbox newer_than:{days}d -from:me", pageToken=page, maxResults=100).execute()
        for m in r.get("messages", []):
            full = g.users().messages().get(userId="me", id=m["id"], format="raw").execute()
            yield m["id"], full["threadId"], base64.urlsafe_b64decode(full["raw"])
        page = r.get("nextPageToken")
        if not page:
            return


def _deliver(msg):
    """Returns (Message-ID header as sent, Gmail thread id): both are used to match replies."""
    g = gmail()
    r = g.users().messages().send(userId="me", body={"raw": base64.urlsafe_b64encode(msg.as_bytes()).decode()}).execute()
    h = g.users().messages().get(userId="me", id=r["id"], format="metadata", metadataHeaders=["Message-ID"]).execute()
    mid = next((x["value"] for x in h["payload"].get("headers", []) if x["name"].lower() == "message-id"), msg["Message-ID"])
    return mid, r["threadId"]


# The outreach email


def compose(subject, body, token, sender):
    """Fill in the link and signature; return the subject, a plain-text and an HTML version."""
    url = db.link(token)
    text = body.replace("{demo_link}", url).replace("{відправник}", sender).strip()
    plain = re.sub(r"\*\*(.+?)\*\*", r"\1", text) + "\n\n" + OPT_OUT

    def para(p):
        h = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(p))
        h = h.replace(html.escape(url), f'<a href="{html.escape(url)}">{html.escape(url)}</a>')
        return "<p>" + h.replace("\n", "<br>") + "</p>"

    rich = (
        '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.5;color:#111">'
        + "".join(para(p) for p in text.split("\n\n") if p.strip())
        + f'<p style="color:#777;font-size:13px">{html.escape(OPT_OUT)}</p></div>'
    )
    return subject.strip(), plain, rich


def sent_last_day(c):
    return c.execute("select count(*) from sends where status='sent' and at > ?", (time.time() - 86400,)).fetchone()[0]


def send(pid, test_to=None):
    """Send prospect pid's current email (your edit, if you made one). Returns (ok, message)."""
    sender = (db.setting("sender_name") or "").strip()
    if not sender:
        return False, "Set the sender's name first (it replaces {відправник} in the signature)."
    with db.con() as c:
        p = c.execute("select * from prospects where id=?", (pid,)).fetchone()
        if not p:
            return False, "No such prospect."
        if not test_to:
            if p["review_state"] != "approved":
                return False, f"Not approved (state: {p['review_state']})."
            if not p["recipient"]:
                return False, "No recipient address."
            if sent_last_day(c) >= CFG["email"]["daily_cap"]:
                return False, f"Daily cap reached: {CFG['email']['daily_cap']} sent in the last 24 hours."
        subject, body = db.current_email(c, pid)
    if not subject or not body or "{demo_link}" not in body:
        return False, "The email has no subject, no body or no {demo_link}."
    subject, plain, rich = compose(subject, body, p["token"], sender)
    to = test_to or p["recipient"]
    msg = EmailMessage()
    msg["From"] = formataddr((f"{sender}, AlexGPT", SENDER))
    msg["To"], msg["Subject"] = to, subject
    msg["Message-ID"] = make_msgid(domain=SENDER.split("@")[1])
    msg.set_content(plain)
    msg.add_alternative(rich, subtype="html")
    status, error, mid, thread = ("test" if test_to else "sent"), None, msg["Message-ID"], None
    try:
        mid, thread = _deliver(msg)
    except Exception as e:
        status, error = "failed", f"{type(e).__name__}: {str(e)[:300]}"
    with db.con() as c:
        c.execute(
            "insert into sends(prospect_id,to_addr,from_addr,subject,body,message_id,thread_id,status,error,at) "
            "values(?,?,?,?,?,?,?,?,?,?)",
            (pid, to, SENDER, subject, plain, mid, thread, status, error, time.time()),
        )
        if status == "sent":
            c.execute("update prospects set review_state='sent' where id=?", (pid,))
    return status != "failed", error or (f"Test sent to {to}." if test_to else f"Sent to {to}.")
