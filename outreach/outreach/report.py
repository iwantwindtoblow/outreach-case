"""A readable HTML report of one run: for each prospect, the customer goals and how each walk went, the problems
found per page, what the agent concluded, every writing attempt with its review, and the final email."""

import html
import json

from .config import RUNS


def e(s):
    return html.escape(str(s or ""))


OUT = {
    "success": ("found it", "ok"),
    "fail": ("gave up", "bad"),
    "stuck": ("got stuck", "warn"),
    "left_site": ("left the site", "warn"),
    "stopped": ("stopped by a safety rule", "warn"),
}
CODE_GUESS = ("step limit", "invalid element", "same thing twice")  # walk endings decided by our code


def short(url):
    u = url.split("://", 1)[-1].rstrip("/")
    return u.split("/", 1)[1] if "/" in u else "homepage"


def para(text):
    out = []
    for p in e(text).split("\n\n"):
        p = p.replace("**", "\x00")
        parts = p.split("\x00")
        p = "".join(f"<b>{x}</b>" if i % 2 else x for i, x in enumerate(parts))
        out.append(f"<p>{p.replace(chr(10), '<br>')}</p>")
    return "".join(out)


def _prospect(r, calls):
    pid, sc = r["id"], r["scout"]
    if sc.get("status") != "ok":
        why = (
            f"{e(sc.get('reason'))}: the site refused our browser, nothing was read and nothing was spent."
            if sc.get("status") == "blocked"
            else f"not a fit: {e((sc.get('gate') or {}).get('reason'))}"
        )
        return (
            f"<section id='p{pid}'><h2>{e(r['name'])}</h2><div class='meta'><a href='{e(r['site'])}' target=_blank>{e(r['site'])}</a></div>"
            f"<p><span class='tag bad'>{e(sc.get('status'))}</span> {why}</p></section>"
        )
    cost = sum(c["cost_usd"] for c in calls if c["prospect"] == pid)
    fin, att = r.get("final") or {}, r.get("attempts", [])
    verdict = "<span class='tag ok'>email passed</span>" if fin.get("pass") else "<span class='tag bad'>needs a person</span>"
    h = [
        f"<section id='p{pid}'><h2>{e(r['name'])}</h2>",
        f"<div class='meta'><a href='{e(r['site'])}' target=_blank>{e(r['site'])}</a> · {e(sc['gate']['niche'])}</div>",
        f"<div class='meta'>{verdict} after {len(att)} attempt(s) · {sc.get('pages_fetched')} pages read · ${cost:.3f} · {r.get('secs')} s</div>",
    ]

    # 1. the customer's walks
    h.append("<h3>1 · What our pretend customer tried</h3>")
    for i, g in enumerate(sc["goals"], 1):
        lab, cls = OUT.get(g["outcome"], (g["outcome"], "warn"))
        reason = g.get("reason", "")
        guess = any(k in reason for k in CODE_GUESS)
        h.append(
            f"<div class='goal'><div class='gh'><span class='n'>{i}</span> {e(g['goal'])} <span class='tag {cls}'>{lab}</span></div>"
            f"<div class='why'>Why a customer cares: {e(g['why_customer_cares'])}</div><ol class='path'>"
        )
        for t in g["trace"]:
            step = f"on <b>{e(short(t['url']))}</b>"
            if t.get("clicked"):
                step += f" → clicked “{e(t['clicked'])}”"
            if t.get("click_result"):
                step += f" <span class='tag {'ok' if t['click_result']['kind'] in ('revealed', 'navigated', 'form') else 'warn'}'>{e(t['click_result']['note'])}</span>"
            h.append(f"<li>{step}<div class='s'>{e(t.get('found_or_reason'))}</div></li>")
        h.append("</ol>")
        if reason:
            h.append(
                f"<div class='end {'guess' if guess else ''}'>Ended: {e(reason)}"
                + (" <b>⚠ Stopped by our code's rule, not by what's on the site. This may not be a real problem.</b>" if guess else "")
                + "</div>"
            )
        h.append("</div>")

    # 2. pages
    h.append("<h3>2 · Problems spotted on each page</h3>")
    for a in sc["audits"]:
        n = len(a["issues"])
        h.append(f"<details><summary><b>{e(short(a['url']))}</b> · {e(a['page_kind'])} · {n} issue(s)</summary><ul>")
        for i in a["issues"]:
            mark = "<span class='tag ok'>quote found</span>" if i["verified"] else "<span class='tag warn'>not verified</span>"
            ex = f"<div class='q'>“{e(i['evidence_excerpt'])}”</div>" if i["evidence_excerpt"] else ""
            h.append(f"<li>{mark} {e(i['issue'])}<div class='s'>{e(i['why_it_matters'])}</div>{ex}</li>")
        if a["works_well"]:
            h.append("<li class='good'>Works well: " + e("; ".join(a["works_well"])) + "</li>")
        h.append("</ul></details>")

    # 3. synthesis
    s = r.get("synthesis")
    if s:
        h.append("<h3>3 · What the agent concluded</h3>" + f"<p class='j'>{e(s['judgement'])}</p><ol>")
        for t in s["top_issues"]:
            h.append(
                f"<li><b>{e(t['issue'])}</b><div class='s'>Why it's a gap: {e(t['why_its_a_gap'])}</div>"
                f"<div class='s'>Cost to them: {e(t['consequence'])}</div></li>"
            )
        h.append(f"</ol><p class='s'>Angle: {e(s['angle'])}</p>")

    # 4. attempts
    h.append("<h3>4 · Writing and review</h3><div class='atts'>")
    for a in att:
        fails = [c for c in a["judge"]["criteria"] if not c["pass"]]
        hard = [c for c in fails if c["id"].upper().startswith("H")]
        h.append(
            f"<div class='att'><b>Attempt {a['attempt'] + 1}</b> · {a['code']['words']} words · "
            f"<span class='tag {'ok' if a['pass'] else 'bad'}'>{'pass' if a['pass'] else 'fail'}</span>"
        )
        for f in a["code"]["fails"]:
            h.append(f"<div class='s'>Code check failed: {e(f)}</div>")
        for c in fails:
            h.append(f"<div class='s'>{'<b>Blocking</b> ' if c in hard else 'Minor '}{e(c['id'])}: {e(c['note'])}</div>")
        h.append("</div>")
    h.append("</div>")

    # 5. email
    if fin:
        em = fin["email"]
        h.append(
            f"<h3>5 · Final email</h3><div class='mail'><div class='subj'>{e(em['subject'])}</div>{para(em['body'])}</div>"
            f"<details><summary>English gloss</summary>{para(em.get('gloss_en'))}</details>"
            f"<p class='s'>Judge's note: {e(fin['judge']['feedback'])}</p>"
        )
    h.append("</section>")
    return "".join(h)


def write(run_id):
    rd = RUNS / run_id
    f = rd / "calls.jsonl"
    calls = [json.loads(line) for line in f.read_text().splitlines()] if f.exists() else []
    recs = sorted((json.loads(f.read_text()) for f in rd.glob("*.json") if f.stem.isdigit()), key=lambda r: r["id"])
    recs = [r for r in recs if r.get("scout")]
    nav = "".join(f"<a href='#p{r['id']}'>{e(r['name'].split(',')[0].split('—')[0].strip().title())}</a>" for r in recs)
    total = sum(c["cost_usd"] for c in calls)
    page = f"""<!DOCTYPE html><html lang=en><meta charset=utf-8><title>Run {e(run_id)}</title><style>
body{{font:15px/1.55 -apple-system,system-ui,sans-serif;color:#1d1d1f;background:#f5f5f2;margin:0}}
main{{max-width:860px;margin:0 auto;padding:24px}} nav{{position:sticky;top:0;background:#f5f5f2;padding:10px 0;border-bottom:1px solid #ddd;z-index:2}}
nav a{{margin-right:14px;color:#0b57d0;text-decoration:none}} section{{background:#fff;border-radius:10px;padding:22px 26px;margin:22px 0;box-shadow:0 1px 3px #0001}}
h1{{font-size:22px}} h2{{margin:0 0 4px;font-size:20px}} h3{{margin:26px 0 8px;font-size:15px;color:#555;text-transform:uppercase;letter-spacing:.04em}}
.meta{{color:#666;font-size:13px}} .s{{color:#555;font-size:13.5px}} .tag{{font-size:12px;padding:1px 8px;border-radius:10px;margin-left:4px;white-space:nowrap}}
.ok{{background:#e3f4e6;color:#1e6b2e}} .bad{{background:#fde3e1;color:#a1271b}} .warn{{background:#fff1d6;color:#8a5a00}}
.goal{{border-left:3px solid #ddd;padding:4px 0 4px 14px;margin:14px 0}} .gh{{font-weight:600}} .n{{color:#999;margin-right:4px}}
.why{{color:#666;font-size:13px;margin:2px 0}} .path{{margin:6px 0;padding-left:22px}} .path li{{margin:4px 0}}
.end{{font-size:13.5px;color:#444}} .end.guess{{color:#8a5a00}} details{{margin:6px 0}} summary{{cursor:pointer}}
ul{{padding-left:20px}} li{{margin:6px 0}} .q{{font-size:13px;color:#777;font-style:italic}} .good{{color:#1e6b2e;list-style:none}}
.j{{background:#f7f7f4;padding:10px 14px;border-radius:8px}} .att{{border:1px solid #eee;border-radius:8px;padding:8px 12px;margin:6px 0}}
.mail{{border:1px solid #ddd;border-radius:8px;padding:16px 20px;background:#fcfcfa}} .subj{{font-weight:600;margin-bottom:8px}}
</style>
<nav><main style='padding:0 24px'>{nav}</main></nav><main>
<h1>Run {e(run_id)}: {len(recs)} prospects · ${total:.3f} total</h1>
<p class=s>Each card follows the pipeline in order: the customer goals the agent set and how each walk went, the problems found per page,
what it concluded, every writing attempt with the review, and the email. An orange ⚠ marks a walk that ended on a rule in our code,
not on something the agent saw on the site. Tags after a click show what really happened when it was clicked.</p>
{"".join(_prospect(r, calls) for r in recs)}</main></html>"""
    out = rd / "report.html"
    out.write_text(page)
    return out
