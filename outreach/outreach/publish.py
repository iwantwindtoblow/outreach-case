"""The demo pages, served locally by the review server (review.py) at <site.public>/demo/<token>.

Everything lives in the local database: a demo's data is the prospect's demo_json, and what visitors do on the
page is written straight into the events table. A demo link works once the prospect is approved (approving
"publishes" it), while it is switched on and until it expires. The review page's ?preview shows any demo and is
never tracked.

The rules a visitor's events must pass are the ones a public server would need: a known token, a known kind,
a small body, at most MAX_EVENTS_PER_SESSION per visit, and no booking events from the browser (those are
recorded by the booking route itself).
"""

import json
import re
import time

from . import db

TOKEN = re.compile(r"^[A-Za-z0-9_-]{8,40}$")
KINDS = {"open", "beat", "section", "chat", "calc", "toggle", "click", "leave"}
MAX_BODY = 4096
MAX_EVENTS_PER_SESSION = 600


def _published(c, pid):
    return c.execute("select 1 from reviews where prospect_id=? and decision='published'", (pid,)).fetchone() is not None


def publish(pids):
    """Put these prospects' demos online at their links. The token, and so the link, never changes."""
    with db.con() as c:
        rows = c.execute(
            f"select id, token from prospects where id in ({','.join('?' * len(pids))}) and demo_json is not null", pids
        ).fetchall()
        for r in rows:
            db.review(c, r["id"], "published", db.link(r["token"]))
    return len(rows)


def switch(pid, on):
    """Take a demo offline (its link shows "not found"), or back online."""
    with db.con() as c:
        c.execute("update prospects set demo_enabled=? where id=?", (int(on), pid))


def page_data(token, preview=False):
    """The page's data for this token, or None if the link should show "not found"."""
    if not TOKEN.match(token or ""):
        return None
    with db.con() as c:
        p = c.execute("select id, demo_json, demo_enabled, demo_expires from prospects where token=?", (token,)).fetchone()
        if not p or not p["demo_json"]:
            return None
        if not preview:
            if not p["demo_enabled"] or (p["demo_expires"] and p["demo_expires"] < time.time()) or not _published(c, p["id"]):
                return None
    return {**json.loads(p["demo_json"]), "id": token}  # the data's own id is the business number: never sent out


def _live_prospect(c, token):
    """The prospect id behind a token whose demo is online, else None."""
    if not TOKEN.match(token or ""):
        return None
    p = c.execute("select id, demo_enabled, demo_expires from prospects where token=?", (token,)).fetchone()
    if not p or not p["demo_enabled"] or (p["demo_expires"] and p["demo_expires"] < time.time()):
        return None
    return p["id"] if _published(c, p["id"]) else None


def record(raw, ua=""):
    """One event sent by the demo page (a JSON body {t, s, k, d}). Returns True if it was stored."""
    if len(raw) > MAX_BODY:
        return False
    try:
        e = json.loads(raw)
    except ValueError:
        return False
    if not isinstance(e, dict):
        return False
    token, kind, session = str(e.get("t") or ""), str(e.get("k") or ""), str(e.get("s") or "")[:40]
    if kind not in KINDS:  # "booking" is never accepted from the browser
        return False
    with db.con() as c:
        pid = _live_prospect(c, token)
        if pid is None:
            return False
        n = c.execute("select count(*) from events where token=? and session=?", (token, session)).fetchone()[0]
        if n >= MAX_EVENTS_PER_SESSION:
            return False
        c.execute(
            "insert into events(token,prospect_id,session,kind,data,ua,at) values(?,?,?,?,?,?,?)",
            (token, pid, session, kind, json.dumps(e.get("d"), ensure_ascii=False)[:2000], (ua or "")[:300], time.time()),
        )
    return True


def record_booking(token, form):
    """A call booked from a demo page: only what the visitor typed into the form. There is no verification step
    locally, so a sent form counts as a confirmed booking. Returns True if it was stored."""
    keep = {"step": "confirmed"} | {k: str(form[k])[:200] for k in ("name", "email", "start") if form.get(k)}
    with db.con() as c:
        pid = _live_prospect(c, token)
        if pid is None:
            return False
        c.execute(
            "insert into events(token,prospect_id,session,kind,data,ua,at) values(?,?,?,?,?,?,?)",
            (token, pid, "server", "booking", json.dumps(keep, ensure_ascii=False), "", time.time()),
        )
        if keep.get("email") and "@" in keep["email"]:
            db.add_contact(c, pid, "email", keep["email"], "booking form")
    return True
