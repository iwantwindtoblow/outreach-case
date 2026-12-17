"""Weigh every page issue and walk outcome into the 2 or 3 issues that matter for this business, the angle of
the email, and a plan for the demo."""

import json

from . import llm
from .llm import BOOL, STR, arr, obj
from .sources import card

SYNTHESIS = obj(
    {
        "judgement": STR,
        "top_issues": arr(
            obj({"issue": STR, "why_its_a_gap": STR, "consequence": STR, "evidence": arr(obj({"url": STR, "excerpt": STR, "from": STR}))})
        ),
        "angle": STR,
        "weak_fit": BOOL,
        "mockup": obj(
            {"chat_scenes": arr(STR), "calculator_inputs": arr(obj({"name": STR, "default": STR, "source": STR})), "assets": arr(STR)}
        ),
    }
)


def digest(scout):
    """The scout's results, compacted for the models that come after it."""
    paths = [
        {
            "goal": g["goal"],
            "success_test": g["success_test"],
            "outcome": g["outcome"],
            "reason": g.get("reason", ""),
            "steps": [{k: t.get(k) for k in ("url", "clicked", "decision", "found_or_reason")} for t in g["trace"]],
        }
        for g in scout["goals"]
    ]
    pages = [
        {
            "url": a["url"],
            "kind": a["page_kind"],
            "issues": [{k: i[k] for k in ("issue", "why_it_matters", "where", "evidence_excerpt", "verified")} for i in a["issues"]],
            "works_well": a["works_well"],
        }
        for a in scout["audits"]
    ]
    facts = [f for a in scout["audits"] for f in a["facts"]][:80]
    return {
        "site_wide_contacts": scout.get("site_wide", [])[:25],
        "signals": scout["signals"],
        "niche": scout["gate"]["niche"],
        "paths": paths,
        "pages": pages,
        "facts": facts,
    }


def synthesize(p, scout, run_dir):
    return llm.call("synthesis", card(p) + "\n\n" + json.dumps(digest(scout), ensure_ascii=False), SYNTHESIS, run_dir, p["id"])
