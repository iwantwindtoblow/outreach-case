"""Replies: read the outreach inbox and match each message to a prospect. Read-only: it never sends, moves or
marks anything.

A reply is matched by the first rule that works:
  1. thread   same Gmail thread as one of our sends, or its In-Reply-To / References name one
  2. address  the sender is an address we know for that prospect (source, booking form, an earlier link)
  3. domain   the sender's domain is the prospect's site domain (free-mail domains excluded)
Otherwise it stays unmatched until you link it by hand on the review page; the address is then remembered.
A bounce is recorded against the prospect whose address failed. Automated notices are skipped.
"""

import email
import re
import time
from email.header import decode_header, make_header
from email.utils import getaddresses, parsedate_to_datetime

from . import db, mail

FREE_MAIL = {
    "gmail.com",
    "ukr.net",
    "i.ua",
    "meta.ua",
    "outlook.com",
    "hotmail.com",
    "yahoo.com",
    "icloud.com",
    "bigmir.net",
    "email.ua",
    "yandex.ua",
    "yandex.ru",
    "mail.ru",
    "proton.me",
    "protonmail.com",
}
AUTOMATED = re.compile(r"^(no-?reply|noreply-[a-z]+|notify-noreply|workspace-noreply|notifications?|calendar-notification)@", re.I)
BOUNCE = re.compile(r"^(mailer-daemon|postmaster)@", re.I)


def text_of(m):
    parts = list(m.walk()) if m.is_multipart() else [m]
    for kind in ("text/plain", "text/html"):
        for part in parts:
            if part.get_content_type() == kind and "attachment" not in str(part.get("Content-Disposition", "")):
                text = (part.get_payload(decode=True) or b"").decode(part.get_content_charset() or "utf-8", "replace")
                return re.sub(r"<[^>]+>", " ", text) if kind == "text/html" else text
    return ""


def match(c, sender, refs, thread=None):
    """(prospect id, rule) or (None, None)."""
    if thread:
        r = c.execute("select prospect_id from sends where thread_id=? and status='sent'", (thread,)).fetchone()
        if r:
            return r["prospect_id"], "thread"
    for mid in re.findall(r"<[^>]+>", refs or ""):
        r = c.execute("select prospect_id from sends where message_id=?", (mid,)).fetchone()
        if r:
            return r["prospect_id"], "thread"
    r = c.execute("select prospect_id from contacts where channel='email' and value=? order by id desc", (sender,)).fetchone()
    if r:
        return r["prospect_id"], "address"
    domain = sender.split("@")[-1]
    if domain and domain not in FREE_MAIL:
        r = c.execute("select prospect_id from contacts where channel='domain' and value=? order by id desc", (domain,)).fetchone()
        if r:
            return r["prospect_id"], "domain"
    return None, None


def bounced(c, body):
    """A bounce names the address that failed: find which of our sends it was."""
    for r in c.execute("select prospect_id, to_addr from sends where status='sent'"):
        if r["to_addr"] and r["to_addr"].lower() in (body or "").lower():
            return r["prospect_id"]
    return None


def check(days=14):
    """Store new messages. Returns how many."""
    new = 0
    with db.con() as c:
        for gmail_id, thread, raw in mail.inbox(days):
            msg = email.message_from_bytes(raw)
            ext_id = msg.get("Message-ID") or f"gmail-{gmail_id}"
            if c.execute("select 1 from replies where ext_id=?", (ext_id,)).fetchone():
                continue
            sender = (getaddresses([msg.get("From", "")]) or [("", "")])[0][1].lower()
            if sender == mail.SENDER or (AUTOMATED.match(sender) and not BOUNCE.match(sender)):
                continue
            body = text_of(msg)
            if BOUNCE.match(sender):
                pid, how, channel = bounced(c, body), "bounce", "bounce"
            else:
                (pid, how), channel = match(c, sender, f"{msg.get('In-Reply-To', '')} {msg.get('References', '')}", thread), "email"
            try:
                at = parsedate_to_datetime(msg.get("Date")).timestamp()
            except (TypeError, ValueError):
                at = time.time()
            c.execute(
                "insert into replies(prospect_id,channel,from_value,subject,body,ext_id,thread_id,matched_by,received_at,at) "
                "values(?,?,?,?,?,?,?,?,?,?)",
                (
                    pid,
                    channel,
                    sender,
                    str(make_header(decode_header(msg.get("Subject", ""))))[:300],
                    body[:6000],
                    ext_id,
                    thread,
                    how,
                    at,
                    time.time(),
                ),
            )
            new += 1
    return new


def link(reply_id, pid):
    """Attach an unmatched reply to a prospect by hand, and remember the sender for next time."""
    with db.con() as c:
        r = c.execute("select channel, from_value from replies where id=?", (reply_id,)).fetchone()
        c.execute("update replies set prospect_id=?, matched_by='by hand' where id=?", (pid, reply_id))
        if r and r["from_value"]:
            db.add_contact(c, pid, r["channel"], r["from_value"], "linked by hand")
