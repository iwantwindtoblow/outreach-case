"""The local outreach database: one SQLite file, data/outreach.db.

One row per prospect the pipeline built something for, then everything that happens to it: your review
decisions and comments (never overwritten), the email sent, every event on its demo page, and replies from any
channel. A prospect is known by its own id and a source reference ("directory:11412"), never by a source's
schema, so other sources can feed it later.
"""

import json
import secrets
import sqlite3
import time
from urllib.parse import urlparse

from .config import CFG, DATA

DB = DATA / "outreach.db"

SCHEMA = """
create table if not exists prospects (
  id            integer primary key,
  token         text unique not null,             -- the demo link's id: random, never the source id
  source_ref    text not null,                    -- e.g. directory:11412
  name text, site text, cluster integer,
  run_id        text not null,
  status        text not null,                    -- pipeline result: passed | failed | blocked | gated_out | error
  recipient     text, recipient_why text,         -- the one address we send to, and why that one
  emails_all    text,                             -- json: every address the source lists
  subject text, body text,                        -- the email as built; body keeps {demo_link} and {відправник}
  demo_json     text,                             -- the demo page's data
  demo_enabled  integer not null default 1,       -- 0: the link shows "not found"
  demo_expires  real,                             -- unix time; null: never
  cost_usd      real,
  review_state  text not null default 'pending',  -- pending | approved | rejected | sent
  created_at    real not null,
  unique (run_id, source_ref)
);
create table if not exists reviews (              -- every decision, comment and edit you make
  id integer primary key, prospect_id integer not null references prospects(id),
  decision text not null,                         -- approve | reject | comment | edit | recipient | published | demo on/off
  comment text, subject text, body text, at real not null
);
create table if not exists sends (
  id integer primary key, prospect_id integer not null references prospects(id),
  to_addr text, from_addr text, subject text, body text, message_id text unique, thread_id text,
  status text not null, error text, at real not null      -- sent | failed | test
);
create table if not exists events (               -- what visitors do on a demo page (recorded by the review server)
  id integer primary key, token text not null, prospect_id integer, session text,
  kind text not null, data text, ua text, at real not null
);
create index if not exists events_prospect on events(prospect_id);
create table if not exists contacts (             -- every address or domain that belongs to a prospect
  id integer primary key, prospect_id integer not null references prospects(id),
  channel text not null, value text not null, how text, at real not null,
  unique (channel, value)
);
create table if not exists replies (              -- responses from any channel; prospect_id null: not matched yet
  id integer primary key, prospect_id integer references prospects(id),
  channel text not null, from_value text, subject text, body text, ext_id text unique, thread_id text,
  matched_by text, received_at real, at real not null
);
create table if not exists settings (k text primary key, v text);
"""

GENERIC_INBOX = ("info", "office", "hello", "contact", "mail", "sales", "zakaz", "kontakt", "admin", "reception", "clinic")


def con():
    DATA.mkdir(exist_ok=True)
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("pragma journal_mode=wal")
    c.execute("pragma foreign_keys=on")
    c.executescript(SCHEMA)
    return c


def setting(k, v=None):
    with con() as c:
        if v is None:
            r = c.execute("select v from settings where k=?", (k,)).fetchone()
            return r["v"] if r else None
        c.execute("insert into settings(k,v) values(?,?) on conflict(k) do update set v=excluded.v", (k, v))
        return v


def new_token():
    return secrets.token_urlsafe(9)  # 12 characters, safe in URLs and Telegram start links


def link(token):
    return f"{CFG['site']['public'].rstrip('/')}/demo/{token}"


def domain_of(url):
    host = urlparse(url if "//" in (url or "") else "http://" + (url or "")).hostname or ""
    return host.removeprefix("www.").lower()


def pick_recipient(emails, site):
    """One address per business: on the site's own domain first, then a general inbox, then the first listed."""
    es = [e.strip().lower() for e in emails or [] if e and "@" in e and not e.lower().startswith(("noreply", "no-reply"))]
    if not es:
        return None, "no address in the source"
    own = [e for e in es if domain_of(site) and e.split("@")[1].removeprefix("www.") == domain_of(site)]
    pool, why = (own, "on the site's own domain") if own else (es, "the source's address")
    general = [e for e in pool if e.split("@")[0] in GENERIC_INBOX]
    if general:
        return general[0], why + ", general inbox"
    return pool[0], why + (", the only one" if len(pool) == 1 else ", the first listed")


def save(rec, p, demo_page):
    """Store one pipeline result. Re-running the same run keeps the token, so links already handed out stay valid."""
    email = (rec.get("final") or {}).get("email") or {}
    recipient, why = pick_recipient(p["emails"], p["site"])
    now = time.time()
    with con() as c:
        old = c.execute("select token from prospects where run_id=? and source_ref=?", (rec["run_id"], p["source_ref"])).fetchone()
        token = old["token"] if old else rec.get("token") or new_token()
        c.execute(
            """insert into prospects(token,source_ref,name,site,cluster,run_id,status,recipient,recipient_why,emails_all,
                       subject,body,demo_json,cost_usd,created_at) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                     on conflict(run_id,source_ref) do update set status=excluded.status, subject=excluded.subject,
                       body=excluded.body, demo_json=excluded.demo_json, cost_usd=excluded.cost_usd, recipient=excluded.recipient,
                       recipient_why=excluded.recipient_why, emails_all=excluded.emails_all""",
            (
                token,
                p["source_ref"],
                p["name"],
                p["site"],
                p["cluster"],
                rec["run_id"],
                rec["status"],
                recipient,
                why,
                json.dumps(p["emails"], ensure_ascii=False),
                email.get("subject"),
                email.get("body"),
                json.dumps(demo_page, ensure_ascii=False) if demo_page else None,
                rec.get("cost_usd"),
                now,
            ),
        )
        pid = c.execute("select id from prospects where token=?", (token,)).fetchone()["id"]
        for e in p["emails"]:
            add_contact(c, pid, "email", e, "source")
        if p["site"]:
            add_contact(c, pid, "domain", domain_of(p["site"]), "source")
    return token


def add_contact(c, pid, channel, value, how):
    c.execute(
        "insert or ignore into contacts(prospect_id,channel,value,how,at) values(?,?,?,?,?)",
        (pid, channel, value.strip().lower(), how, time.time()),
    )


def review(c, pid, decision, comment=None, subject=None, body=None):
    c.execute(
        "insert into reviews(prospect_id,decision,comment,subject,body,at) values(?,?,?,?,?,?)",
        (pid, decision, comment, subject, body, time.time()),
    )


def current_email(c, pid):
    """The email as it stands now: your latest edit if you made one, otherwise the pipeline's."""
    e = c.execute("select subject, body from reviews where prospect_id=? and decision='edit' order by id desc limit 1", (pid,)).fetchone()
    return (e["subject"], e["body"]) if e else tuple(c.execute("select subject, body from prospects where id=?", (pid,)).fetchone())


def done_sources():
    with con() as c:
        return {r["source_ref"] for r in c.execute("select source_ref from prospects")}
