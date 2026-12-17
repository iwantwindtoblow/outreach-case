"""The customer simulation: is this business a fit (gate), what would a customer come to its site for (goals),
then one walk per goal, page by page and click by click, like a first-time visitor (navigator). Every page the
walks reach gets one audit of what a customer would miss there, shared across goals (page_audit)."""

import json
from urllib.parse import urlparse

from . import llm
from .browser import Site, label, view
from .config import CFG
from .llm import BOOL, INT, STR, arr, enum, obj
from .sources import card

GATE = obj({"fit": BOOL, "niche": STR, "reason": STR})
GOALS = obj({"goals": arr(obj({"goal": STR, "why_customer_cares": STR, "success_test": STR}))})
# Order matters: the model reasons first, then names the element, then gives its number; code cross-checks the two.
NAV = obj({"found_or_reason": STR, "status": enum("continue", "success", "fail"), "choice_text": STR, "choice": INT})
AUDIT = obj(
    {
        "page_kind": STR,
        "issues": arr(obj({"issue": STR, "why_it_matters": STR, "where": STR, "evidence_excerpt": STR})),
        "works_well": arr(STR),
        "facts": arr(obj({"kind": STR, "text": STR})),
    }
)


def short(url):
    return url.split("://", 1)[-1].split("/", 1)[-1] or "homepage"


class Scout:
    def __init__(self, prospect, run_dir):
        self.p, self.run_dir, self.L = prospect, run_dir, CFG["limits"]
        self.pid = prospect["id"]
        self.site = Site(prospect["site"], self.L["pages_per_prospect"], self.L["page_text_chars"], self.L["clickables"])
        self.audits = {}

    def ask(self, stage, user, schema):
        return llm.call(stage, user, schema, self.run_dir, self.pid)

    def audit(self, page):
        if page["url"] in self.audits:
            return self.audits[page["url"]]
        a = self.ask("page_audit", card(self.p) + "\n\n" + view(page, with_clicks=False), AUDIT)
        txt = page.get("text", "")
        for i in a["issues"]:  # code check: an excerpt is evidence only if it is really on the page
            ex = i["evidence_excerpt"].strip()
            i["verified"] = bool(ex) and ex in txt
        a["issues"] = a["issues"][:6]
        a["works_well"] = a["works_well"][:3]
        a["facts"] = a["facts"][:15]
        a["url"] = page["url"]
        self.audits[page["url"]] = a
        return a

    def walk(self, home, goal):
        page, trace, visited, tried, warned = home, [], {home["url"]}, set(), set()
        for step in range(self.L["steps_per_goal"]):
            self.audit(page)
            path = " -> ".join(t["url"] for t in trace) or "(start)"
            d = self.ask(
                "navigator",
                f"GOAL: {goal['goal']}\nSUCCESS TEST: {goal['success_test']}\nPATH SO FAR: {path}\n"
                f"VISITED: {sorted(visited)}\nALREADY TRIED (page: element): {[f'{short(u)}: {t}' for u, t, *_ in tried] or 'nothing'}\n\nCURRENT PAGE:\n{view(page)}",
                NAV,
            )
            rec = {
                "step": step,
                "url": page["url"],
                "title": page.get("title", ""),
                "decision": d["status"],
                "found_or_reason": d["found_or_reason"],
            }
            if d["status"] != "continue":
                trace.append(rec)
                return {"outcome": d["status"], "trace": trace}
            c = page["clicks"][d["choice"]] if 0 <= d["choice"] < len(page["clicks"]) else None
            want = (d.get("choice_text") or "").strip().lower()
            if want and (not c or want not in label(c).lower()):  # number and name disagree: trust the name
                hit = [x for x in page["clicks"] if want in label(x).lower() or label(x).lower() in want]
                if hit:
                    rec["fixed_choice"] = f"number {d['choice']} did not match '{d['choice_text']}'"
                    c = hit[0]
            rec["clicked"] = label(c) if c else f"invalid choice {d['choice']}"
            trace.append(rec)
            if not c:
                return {"outcome": "stuck", "reason": f"navigator chose an invalid element ({d['choice']})", "trace": trace}
            move = (page["url"], c["text"], c["href"], c.get("ctx", ""))
            if move in tried:
                if move in warned:
                    return {"outcome": "stuck", "reason": f"chose the same thing twice ({label(c)})", "trace": trace}
                rec["note"] = f"re-picked an already tried element ({label(c)}); asked again"
                page = {**page, "text": f"NOTE: '{label(c)}' was already tried. Pick something else or return fail.\n" + page["text"]}
                warned.add(move)
                continue
            tried.add(move)
            href = c["href"] or ""
            if not href or c.get("in_page"):  # a button, drop-down or same-page anchor: really click it and look
                r = self.site.click(page["url"], c, self.L["clicks_per_prospect"])
                rec["click_result"] = {k: r[k] for k in ("kind", "note") if k in r}
                if r["kind"] == "refused":
                    return {"outcome": "stopped", "reason": r["note"], "trace": trace}
                if r["kind"] == "navigated":
                    href = r["url"]
                elif r["kind"] == "popup" and not self.site.same_site(r["url"]):
                    return {"outcome": "left_site", "reason": r["note"], "trace": trace}
                elif r["kind"] == "popup":
                    href = r["url"]
                else:  # revealed / form / nothing: same page, new state; the navigator sees what happened
                    key = f"{page['url']}#click:{c['text'][:40]}"
                    shown = r.get("text", "")
                    if r["kind"] == "form" and r.get("fields"):
                        shown = "FORM FIELDS: " + " | ".join(", ".join(f) for f in r["fields"]) + "\n" + shown
                    state = {
                        **page,
                        "url": page["url"],
                        "text": (f"AFTER CLICKING '{c['text']}': {r['note']}\n{shown}\n\n--- REST OF THE PAGE ---\n" + page["text"])[:9000],
                    }
                    if shown.strip():
                        self.audit(
                            {
                                "url": key,
                                "title": page.get("title", ""),
                                "forms": r.get("fields", []),
                                "text": f"(what appeared after clicking '{c['text']}' on {page['url']})\n{shown}",
                            }
                        )
                    page = state
                    continue
            if href.startswith(("tel:", "viber:", "whatsapp:")) or any(h in href for h in ("t.me/", "wa.me/", "m.me/")):
                return {"outcome": "fail", "reason": f"next step is a phone call or messenger: '{c['text']}' ({href[:40]})", "trace": trace}
            # going back to a page already seen is allowed (served from cache, no fetch); repeating the same choice is not
            if not self.site.same_site(href):
                return {"outcome": "left_site", "reason": f"went to {urlparse(href).netloc}", "trace": trace}
            nxt = self.site.get(href)
            if nxt.get("error"):
                return {"outcome": "stuck", "reason": f"{nxt['error']} at {href}", "trace": trace}
            visited.add(nxt["url"])
            page = nxt
        return {"outcome": "stuck", "reason": "step limit", "trace": trace}

    def run(self):
        out = {}
        try:
            home = self.site.get(self.p["site"])
            if home.get("error"):
                out.update(status="blocked", reason=home["error"])
                return out
            out["signals"] = home["signals"]
            out["home_title"] = home.get("title", "")
            g = self.ask(
                "gate",
                card(self.p) + f"\nSIGNALS: {json.dumps(home['signals'], ensure_ascii=False)}\n\n" + view(home, with_clicks=False)[:4000],
                GATE,
            )
            out["gate"] = g
            if not g["fit"]:
                out["status"] = "gated_out"
                return out
            goals = self.ask(
                "goals",
                card(self.p) + f"\nNICHE: {g['niche']}\nSIGNALS: "
                f"{json.dumps(home['signals'], ensure_ascii=False)}\n\nHOMEPAGE:\n{view(home)}",
                GOALS,
            )["goals"][:4]
            out["goals"] = []
            for goal in goals:
                out["goals"].append({**goal, **self.walk(home, goal)})
            out["audits"] = list(self.audits.values())
            out["site_wide"] = list(self.site.site_wide)
            out["pages_fetched"] = len({v["url"] for v in self.site.cache.values() if not v.get("error")})
            out["status"] = "ok"
        finally:
            self.site.close()
        return out
