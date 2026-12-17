"""The personal demo page's data (the page at /demo/<token>, served by the review server): what we noticed and how
the assistant solves it, a chat that plays those moments on the business's real data, and a calculator of the time
and money saved. The model writes the content; code converts it to the page's format, checks every quoted price
against the site's facts, and keeps "from your site" only on numbers that really are on the site."""

import json
import re

from . import llm
from .llm import INT, NUM, STR, arr, enum, obj
from .sources import card
from .synthesis import digest

CALC_KEYS = ["enquiries", "repeat", "minutes", "after", "hourly", "value", "lost"]
PREP = "Усю підготовку, від даних до інтеграції з вашими системами, ми беремо на себе й підлаштовуємо під ваші потреби."
KV = obj({"key": STR, "value": STR})
DEMO = obj(
    {
        "brand": STR,
        "bot_name": STR,
        "intro": STR,
        "issues": arr(obj({"scene": STR, "noticed": STR, "solved": STR, "saves": STR})),
        "fields": arr(obj({"key": STR, "label": STR})),
        "table": obj({"title": STR, "cols": arr(STR), "rows": arr(arr(STR)), "added": arr(STR), "confirmed": STR}),
        "beats": arr(
            obj(
                {
                    "scene": INT,
                    "from": enum("in", "bot", "none"),
                    "text": STR,
                    "time": STR,
                    "day": STR,
                    "buttons": arr(STR),
                    "tap": INT,
                    "fills": arr(KV),
                    "row": enum("none", "add", "confirm"),
                    "focus": enum("none", "buttons", "card", "table"),
                }
            )
        ),
        "calc": arr(obj({"key": enum(*CALC_KEYS), "value": NUM, "source": enum("site", "assumption"), "note": STR})),
    }
)


def opening_hours(p):
    h = p.get("hours")
    if isinstance(h, list) and h:
        return {"open": h[0]["opens"][:5], "close": h[0]["closes"][:5]}
    return None


def to_page(p, m, facts):
    """The model's answer -> the page's data, plus the problems code found in it."""
    flags, n, beats = [], len(m["issues"]), []
    for b in m["beats"]:
        if not 0 <= b["scene"] < n:
            flags.append(f"beat in scene {b['scene']} (only {n} issues)")
            continue
        o = {"scene": b["scene"]}
        if b["from"] != "none":
            o["from"] = b["from"]
        for k in ("text", "time", "day"):
            if b[k].strip():
                o[k] = b[k].strip()
        if b["buttons"]:
            o["buttons"] = b["buttons"]
        if b["tap"] >= 0:
            o["tap"] = b["tap"]
        if b["fills"]:
            o["fills"] = {f["key"]: f["value"] for f in b["fills"]}
        for k in ("row", "focus"):
            if b[k] != "none":
                o[k] = b[k]
        if o.get("from") or o.get("day"):
            beats.append(o)
    site_text = re.sub(r"\s", "", " ".join(f["text"] for f in facts))
    for b in beats:  # every price the assistant quotes must be on their site
        if b.get("from") == "bot":
            for num in re.findall(r"(\d[\d\s]{2,})\s*(?:грн|₴)", b.get("text", "")):
                if re.sub(r"\s", "", num) not in site_text:
                    flags.append(f"price {num.strip()} грн not in the site facts")
    if not any(b.get("row") == "add" for b in beats):
        flags.append("no row added to the table")
    calc = []
    for c in m["calc"]:
        if c["source"] == "site" and re.sub(r"\D", "", str(int(c["value"]))) not in re.sub(r"\D", "", site_text):
            c = {**c, "source": "assumption", "note": c["note"] + " (на сайті цього числа не знайшли)"}
        calc.append({k: c[k] for k in ("key", "value", "source", "note")})
    missing = set(CALC_KEYS) - {c["key"] for c in calc}
    if missing:
        flags.append(f"calculator keys missing: {sorted(missing)}")
    chat = {
        "bot": {"name": m["bot_name"], "status": "бот"},
        "scenes": [i["scene"] for i in m["issues"]],
        "fields": m["fields"],
        "table": m["table"],
        "beats": beats,
    }
    if opening_hours(p):
        chat["hours"] = opening_hours(p)
    page = {"brand": m["brand"], "site": p["site"], "intro": m["intro"], "issues": m["issues"], "chat": chat, "calc": calc, "prep": PREP}
    return page, flags


def build(p, scout, syn, run_dir):
    """Returns (page data, problems left after one retry)."""
    facts = digest(scout)["facts"]
    user = (
        card(p)
        + f"\nOPENING HOURS: {opening_hours(p) or 'unknown'}\nHOMEPAGE TITLE: {scout.get('home_title', '')}\n\n"
        + json.dumps(
            {
                "synthesis": {k: syn[k] for k in ("top_issues", "angle", "mockup")},
                "site_wide_contacts": scout.get("site_wide", [])[:25],
                "facts": facts,
            },
            ensure_ascii=False,
        )
    )
    for _ in range(2):
        page, flags = to_page(p, llm.call("demo", user, DEMO, run_dir, p["id"]), facts)
        if not flags:
            break
        user += "\n\nYOUR LAST DRAFT HAD THESE PROBLEMS, fix them: " + "; ".join(flags)
    return page, flags
