"""The review page, on this machine only (http://127.0.0.1:8040): every built email with its demo, where you
comment, edit, approve, reject and send; replies; and the analytics. Every decision is stored (table reviews).

  /                 the queue, filtered by review state
  /analytics        the funnel by cluster, and what each recipient did on their demo page
  /runs/<run>/...   the pipeline's walk reports
  /demo/<token>     a prospect's demo page: online once approved and while switched on; ?preview (the review
                    page's own link) shows any demo and is never tracked. What visitors do on it is recorded
                    straight into the events table (publish.py).
"""

import html
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import db, inbox, mail, publish
from .config import RUNS, path

E = html.escape
PORT = 8040
STATIC = path("outreach/static")
TYPES = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".webp": "image/webp",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".woff": "font/woff",
    ".txt": "text/plain",
    ".webmanifest": "application/manifest+json",
}


def ago(t):
    return time.strftime("%d %b %H:%M", time.localtime(t)) if t else ""


def layout(title, body):
    sender, test_to = db.setting("sender_name") or "", db.setting("test_to") or ""
    return f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>{E(title)}</title><link rel=stylesheet href="/static/review.css"><script src="/static/review.js"></script>
<header><b>Outreach</b><a href="/">Queue</a><a href="/analytics">Analytics</a>
<span>Signature name <input id=sn value="{E(sender)}" placeholder="e.g. Олександр"></span>
<span>Test emails to <input id=tt value="{E(test_to)}" placeholder="your address"></span>
<button onclick="post('/api/settings',{{sender_name:sn.value,test_to:tt.value}})">Save</button>
<button onclick="post('/api/inbox')">Check inbox</button></header><main>{body}</main><div class=msg></div>"""


# What recipients did on their demo page


def sessions(c, pid):
    """One prospect's demo-page sessions. Link scanners run no JavaScript, so they never send beats, sections or clicks."""
    out = {}
    for e in c.execute("select session, kind, data, at from events where prospect_id=? order by at", (pid,)):
        d = json.loads(e["data"] or "null") or {}
        s = out.setdefault(
            e["session"],
            {
                "start": e["at"],
                "secs": 0,
                "phone": None,
                "sections": set(),
                "step": 0,
                "calc": [],
                "clicks": [],
                "toggles": 0,
                "booking": [],
                "real": False,
            },
        )
        kind = e["kind"]
        if kind == "open":
            s["phone"] = d.get("phone")
        elif kind in ("beat", "leave"):
            s["secs"], s["step"] = max(s["secs"], d.get("secs") or 0), max(s["step"], d.get("step") or 0)
        elif kind == "section":
            s["sections"].add(d.get("id"))
        elif kind == "calc":
            s["calc"].append(d)
        elif kind == "click":
            s["clicks"].append(d)
        elif kind == "toggle":
            s["toggles"] += 1
        elif kind == "booking":
            s["booking"].append(d.get("step"))
        if kind in ("beat", "section", "click", "calc", "toggle", "booking"):
            s["real"] = True
    return out


def activity(c, pid):
    ss = [s for k, s in sessions(c, pid).items() if s["real"] or k == "server"]
    bookings = [b for s in ss for b in s["booking"]]
    return {
        "visits": sum(1 for s in ss if s["phone"] is not None or s["secs"]),
        "secs": sum(s["secs"] for s in ss),
        "sections": sorted({x for s in ss for x in s["sections"] if x}),
        "step": max((s["step"] for s in ss), default=0),
        "calc": [x for s in ss for x in s["calc"]],
        "cta": sum(1 for s in ss for k in s["clicks"] if re.search(r"Обрати час|дзвінк|Telegram|Записатися", k.get("text") or "", re.I)),
        "toggles": sum(s["toggles"] for s in ss),
        "booked": "confirmed" in bookings,
        "booking_started": "started" in bookings,
        "devices": sorted({"phone" if s["phone"] else "desktop" for s in ss if s["phone"] is not None}),
    }


def activity_text(a):
    if not a["visits"]:
        return "no visits yet"
    bits = [f"{a['visits']} visit(s), {a['secs'] // 60} min {a['secs'] % 60} s, {', '.join(a['devices'])}"]
    if a["sections"]:
        bits.append("saw: " + ", ".join(a["sections"]))
    if a["step"]:
        bits.append(f"chat to step {a['step']}")
    bits += [f"changed «{E(str(x.get('field')))}» {x.get('from')} → {x.get('to')}" for x in a["calc"]]
    if a["toggles"]:
        bits.append(f"opened {a['toggles']} fold-out(s)")
    if a["cta"]:
        bits.append(f"pressed contact buttons {a['cta']}×")
    if a["booked"] or a["booking_started"]:
        bits.append("<b>booked a call</b>" if a["booked"] else "started booking")
    return "; ".join(bits)


# Pages


def card(c, p):
    pid, state = p["id"], p["review_state"]
    subject, body = db.current_email(c, pid)
    link = db.link(p["token"])
    can_write = p["status"] in ("passed", "failed")
    emails = [e.lower() for e in json.loads(p["emails_all"] or "[]")]
    options = "".join(f"<option {'selected' if e == p['recipient'] else ''}>{E(e)}</option>" for e in emails)
    if p["recipient"] and p["recipient"] not in emails:
        options += f"<option selected>{E(p['recipient'])}</option>"
    source_id = p["source_ref"].split(":")[-1]
    out = [
        f"<div class=card id=p{pid}><div class=row><b class=grow>{E(p['name'] or '')}</b>"
        f'<span class="tag {E(p["status"])}">pipeline: {E(p["status"])}</span><span class="tag {E(state)}">{E(state)}</span></div>'
        f'<div class="row muted"><a href="{E(p["site"] or "")}" target=_blank>{E(p["site"] or "")}</a>'
        f"<span>cluster {p['cluster']}</span><span>${p['cost_usd'] or 0:.3f}</span><span>run {E(p['run_id'])}</span>"
        f'<a href="/runs/{E(p["run_id"])}/report.html#p{E(source_id)}" target=_blank>how the agent walked the site</a></div>'
    ]
    if state in ("approved", "sent"):
        out.append(
            f"<div class=live><span class=lbl>Live link{' (sent)' if state == 'sent' else ''}</span>"
            f'<a href="{E(link)}?preview" target=_blank>{E(link)}</a>'
            f"<button onclick=\"window.open('{E(link)}?preview')\">Open</button>"
            f"<button onclick=\"copy('{E(link)}','Link')\">Copy</button>"
            f"<small>{'live' if p['demo_enabled'] else 'switched off: the link shows not found'} · "
            f"opening it from here is not counted as a visit</small></div>"
        )
    if can_write:
        out.append(
            f'<div class=row style="margin-top:10px"><span>To</span><select class=rcpt>{options}</select>'
            f"<small>{E(p['recipient_why'] or '')}</small></div>"
            f'<p style="margin:10px 0 4px"><input class=subj style="width:100%" value="{E(subject or "")}"></p>'
            f"<textarea class=body rows=14>{E(body or '')}</textarea>"
            f'<div class="row muted"><span>Demo:</span><a href="/demo/{E(p["token"])}?preview" target=_blank>preview (not counted)</a>'
            f"<button onclick=\"act({pid},'demo',{{enabled:{0 if p['demo_enabled'] else 1}}})\">"
            f"{'switch demo off' if p['demo_enabled'] else 'switch demo on'}</button></div>"
        )
    else:
        out.append(
            "<p class=muted>Nothing to send: the site blocked our browser or was filtered out. Decide what to do with this business.</p>"
        )
    out.append(
        '<textarea class=cm rows=2 placeholder="Your comment: what is wrong, what to change (stored with your decision)"></textarea>'
        f'<div class=row style="margin-top:6px"><button onclick="act({pid},\'comment\')">Save comment</button>'
    )
    if can_write:
        out.append(f"<button onclick=\"act({pid},'edit')\">Save edits</button>")
        if state in ("pending", "rejected"):
            out.append(
                f"<button class=go onclick=\"act({pid},'approve')\">Approve</button>"
                f"<button class=no onclick=\"act({pid},'reject')\">Reject</button>"
            )
        if state == "approved":
            out.append(
                f"<button class=go onclick=\"act({pid},'send')\">Send</button>"
                f"<button onclick=\"act({pid},'test')\">Send a test to me</button>"
                f"<button onclick=\"copy(document.querySelector('#p{pid} .body').value.replace('{{demo_link}}','{E(link)}'),'Email text')\">Copy email text</button>"
                f"<button onclick=\"act({pid},'sent_by_hand')\">Mark as sent by hand</button>"
                f"<button class=no onclick=\"act({pid},'reject')\">Reject</button>"
            )
    else:
        out.append(f"<button class=no onclick=\"act({pid},'reject')\">Skip this business</button>")
    out.append("</div>")
    hist = c.execute("select * from reviews where prospect_id=? order by id", (pid,)).fetchall()
    sends = c.execute("select * from sends where prospect_id=? order by id", (pid,)).fetchall()
    replies = c.execute("select * from replies where prospect_id=? order by received_at", (pid,)).fetchall()
    if hist or sends:
        items = [f"<li><small>{ago(h['at'])}</small> <b>{E(h['decision'])}</b> {E(h['comment'] or '')}</li>" for h in hist]
        items += [
            f"<li><small>{ago(s['at'])}</small> <b>{E(s['status'])}</b> to {E(s['to_addr'] or '')} {E(s['error'] or '')}</li>"
            for s in sends
        ]
        out.append("<details open><summary>History</summary><ul class=hist>" + "".join(items) + "</ul></details>")
    if state == "sent" or replies:
        out.append(f"<p><b>On the demo page:</b> {activity_text(activity(c, pid))}</p>")
        out += [
            f"<details><summary>Reply via {E(r['channel'])} from {E(r['from_value'] or '')}, {ago(r['received_at'])} "
            f'(matched by {E(r["matched_by"] or "")})</summary><pre style="white-space:pre-wrap">{E(r["body"] or "")}</pre></details>'
            for r in replies
        ]
    return "".join(out) + "</div>"


def queue(state):
    with db.con() as c:
        counts = dict(c.execute("select review_state, count(*) from prospects group by 1").fetchall())
        where = "" if state == "all" else " where review_state=?"
        cards = "".join(
            card(c, p)
            for p in c.execute(f"select * from prospects{where} order by created_at desc", () if state == "all" else (state,)).fetchall()
        )
        unmatched = c.execute("select * from replies where prospect_id is null order by received_at desc").fetchall()
        sent = c.execute("select id, name from prospects where review_state='sent' order by name").fetchall()
    tabs = " ".join(
        f'<a href="/?state={s}">{"<b>" if s == state else ""}{s} ({sum(counts.values()) if s == "all" else counts.get(s, 0)})'
        f"{'</b>' if s == state else ''}</a>"
        for s in ("pending", "approved", "sent", "rejected", "all")
    )
    extra = ""
    if unmatched:
        options = "".join(f"<option value={n['id']}>{E(n['name'] or '')}</option>" for n in sent)
        extra = (
            "<div class=card><b>Replies we could not match</b>"
            + "".join(
                f"<details><summary>{E(r['from_value'] or '')}: {E(r['subject'] or '')} ({ago(r['received_at'])})</summary>"
                f'<pre style="white-space:pre-wrap">{E((r["body"] or "")[:3000])}</pre><select id=l{r["id"]}>{options}</select> '
                f"<button onclick=\"post('/api/link',{{reply:{r['id']},pid:+l{r['id']}.value}})\">Link to this prospect</button></details>"
                for r in unmatched
            )
            + "</div>"
        )
    return layout("Outreach queue", f"<div class=filters>{tabs}</div>{extra}{cards or '<p class=muted>Nothing here.</p>'}")


def analytics():
    cols = ["built", "approved", "sent", "visited", "engaged", "calc", "cta", "booked", "replied"]
    by_cluster, rows = {}, []
    with db.con() as c:
        for p in c.execute("select * from prospects").fetchall():
            a = activity(c, p["id"])
            replied = c.execute("select count(*) from replies where prospect_id=? and channel != 'bounce'", (p["id"],)).fetchone()[0]
            k = by_cluster.setdefault(p["cluster"], dict.fromkeys(cols, 0) | {"cost": 0.0})
            k["built"] += 1
            k["cost"] += p["cost_usd"] or 0
            k["approved"] += p["review_state"] in ("approved", "sent")
            if p["review_state"] == "sent":
                k["sent"] += 1
                k["visited"] += a["visits"] > 0
                k["engaged"] += a["secs"] >= 30 or bool(a["calc"]) or a["cta"] > 0
                k["calc"] += bool(a["calc"])
                k["cta"] += a["cta"] > 0
                k["booked"] += a["booked"]
                k["replied"] += replied > 0
                rows.append((p, a, replied))
    total = {x: sum(v[x] for v in by_cluster.values()) for x in cols + ["cost"]}

    def line(name, v, td):
        cells = "".join(f"<{td} class=num>{v[x]}</{td}>" for x in cols)
        return f"<tr><{td}>{name}</{td}>{cells}<{td} class=num>${v['cost']:.2f}</{td}></tr>"

    table = "".join(line(k, v, "td") for k, v in sorted(by_cluster.items(), key=lambda kv: (kv[0] is None, kv[0] or 0))) + line(
        "all", total, "th"
    )
    per = "".join(
        f"<tr><td>{E(p['name'] or '')}</td><td>{ago(p['created_at'])}</td><td>{activity_text(a)}</td><td class=num>{r}</td></tr>"
        for p, a, r in sorted(rows, key=lambda x: -x[1]["secs"])
    )
    head = "".join(f"<th class=num>{x}</th>" for x in cols)
    note = (
        "<p class=muted>visited: opened the demo and ran its script (link scanners don't). engaged: 30 s or more in view, "
        "or changed a number, or pressed a contact button. replied: bounces not counted. cost: model calls for every "
        "business built, including ones not sent.</p>"
    )
    return layout(
        "Outreach analytics",
        f"<h2>By cluster</h2><table><tr><th>cluster</th>{head}<th class=num>cost</th></tr>{table}</table>{note}"
        f"<h2>Sent emails: what happened</h2><table><tr><th>business</th><th>built</th><th>on the demo page</th>"
        f"<th>replies</th></tr>{per}</table>",
    )


# Actions


def act(j):
    pid, a = int(j["pid"]), j.get("action")
    comment = (j.get("comment") or "").strip()
    with db.con() as c:
        p = c.execute("select * from prospects where id=?", (pid,)).fetchone()
        if not p:
            return False, "No such prospect."
        subject, body = db.current_email(c, pid)
        if j.get("recipient") and j["recipient"] != p["recipient"]:
            c.execute("update prospects set recipient=?, recipient_why='chosen by you' where id=?", (j["recipient"], pid))
            db.review(c, pid, "recipient", j["recipient"])
        edited = j.get("subject") is not None and (j["subject"] != subject or j.get("body") != body)
        if edited and a in ("edit", "approve", "test", "send"):
            if "{demo_link}" not in (j.get("body") or ""):
                return False, "Keep {demo_link} in the text: it becomes the demo address."
            db.review(c, pid, "edit", subject=j["subject"], body=j["body"])
        if comment and a != "comment":
            db.review(c, pid, "comment", comment)
        if a == "comment":
            if not comment:
                return False, "Write a comment first."
            db.review(c, pid, "comment", comment)
            return True, "Comment saved"
        if a == "edit":
            return True, "Edits saved" if edited else "No changes"
        if a in ("approve", "reject"):
            if p["review_state"] == "sent":
                return False, "Already sent."
            db.review(c, pid, a)
            c.execute("update prospects set review_state=? where id=?", ("approved" if a == "approve" else "rejected", pid))
            if a == "reject":
                return True, "Rejected"
        if a == "sent_by_hand":
            c.execute("update prospects set review_state='sent' where id=?", (pid,))
            c.execute(
                "insert into sends(prospect_id,to_addr,from_addr,subject,body,status,at) values(?,?,?,?,?,?,?)",
                (pid, p["recipient"], "by hand", subject, body, "sent", time.time()),
            )
            return True, "Marked as sent"
        if a == "demo" and p["review_state"] not in ("approved", "sent"):  # not online yet: only the local switch
            c.execute("update prospects set demo_enabled=? where id=?", (int(bool(j.get("enabled"))), pid))
            db.review(c, pid, "demo on" if j.get("enabled") else "demo off")
            return True, "Demo switched " + ("on" if j.get("enabled") else "off")
    # these write through their own connections, after the decision above is committed
    if a == "approve":  # approving puts the demo online at <site.public>/demo/<token>
        publish.publish([pid])
        return True, "Approved, the demo is online: " + db.link(p["token"])
    if a == "demo":
        publish.switch(pid, bool(j.get("enabled")))
        with db.con() as c:
            db.review(c, pid, "demo on" if j.get("enabled") else "demo off")
        return True, "Demo switched " + ("on" if j.get("enabled") else "off")
    if a == "test":
        to = db.setting("test_to")
        return mail.send(pid, test_to=to) if to else (False, "Set 'Test emails to' first.")
    if a == "send":
        return mail.send(pid)
    return False, "Unknown action."


def run_task(fn):
    try:
        return True, fn()
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)[-300:]}"


class Handler(BaseHTTPRequestHandler):
    server_version, sys_version = "outreach", ""

    def log_message(self, fmt, *args):
        if "/api/" in self.path or self.path.startswith("/static/"):
            return
        sys.stderr.write(f"{fmt % args}\n")

    def reply(self, code, body=b"", ctype="application/json", headers=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self.reply(200, queue(parse_qs(u.query).get("state", ["pending"])[0]), TYPES[".html"])
        if u.path == "/analytics":
            return self.reply(200, analytics(), TYPES[".html"])
        if u.path.startswith("/static/"):
            return self.file(STATIC, u.path[8:])
        if u.path.startswith("/runs/"):
            return self.file(RUNS, u.path[6:], only=".html")
        if u.path.startswith("/api/demo/"):
            data = publish.page_data(u.path.rsplit("/", 1)[-1], preview="preview" in parse_qs(u.query, keep_blank_values=True))
            return self.reply(200, data) if data else self.reply(404, {"error": "not found"})
        if u.path.startswith("/demo/"):
            return self.file(STATIC, "demo.html", headers={"X-Robots-Tag": "noindex, nofollow"})
        return self.reply(404, "Not found", "text/plain")

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/api/demo/event":  # from the demo page (sendBeacon); the page sends nothing in ?preview
            publish.record(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), publish.MAX_BODY + 1)), self.headers.get("User-Agent"))
            return self.reply(204)
        if self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"):
            return self.reply(403, {"ok": False, "message": "forbidden"})
        try:
            j = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1 << 20)) or b"{}")
        except ValueError:
            return self.reply(400, {"ok": False, "message": "bad json"})
        if u.path == "/api/act":
            ok, msg = act(j)
        elif u.path == "/api/settings":
            db.setting("sender_name", (j.get("sender_name") or "").strip())
            db.setting("test_to", (j.get("test_to") or "").strip())
            ok, msg = True, "Saved"
        elif u.path == "/api/demo/book":
            ok = publish.record_booking(str(j.get("t") or ""), j)
            msg = "Booked" if ok else "This demo is not available."
        elif u.path == "/api/inbox":
            ok, n = run_task(inbox.check)
            msg = f"{n} new message(s)" if ok else n
        elif u.path == "/api/link":
            inbox.link(int(j["reply"]), int(j["pid"]))
            ok, msg = True, "Linked"
        else:
            return self.reply(404, {"ok": False, "message": "not found"})
        self.reply(200, {"ok": ok, "message": msg})

    def file(self, root, rel, only=None, headers=None):
        f = (root / rel).resolve()
        if not f.is_relative_to(root) or not f.is_file() or (only and f.suffix != only) or f.suffix == ".json":
            return self.reply(404, "Not found", "text/plain")
        self.reply(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"), headers)


def serve():
    print(f"review page: http://127.0.0.1:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
