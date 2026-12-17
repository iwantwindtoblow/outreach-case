"""The email: written from the synthesis only, then checked in code, then by a rubric judge (prompts/judge.md),
and rewritten with that feedback. After the last try the draft is kept, marked failed, for a person to edit."""

import json
import re

from . import llm
from .config import CFG
from .llm import BOOL, STR, arr, obj

EMAIL = obj({"subject": STR, "body": STR, "gloss_en": STR})
VERDICT = obj({"criteria": arr(obj({"id": STR, "pass": BOOL, "note": STR})), "overall_pass": BOOL, "feedback": STR})
CAPITAL_WORD = r"[А-ЯІЇЄҐ][а-яіїєґ']{3,}"


def write(p, syn, run_dir, feedback=None, site_title=""):
    payload = {
        "recipient": {"name": p.get("head_name"), "role": p.get("head_role") or None},
        "brand_as_in_directory": p["name"].split(",")[0].split("—")[0].strip(),
        "homepage_title": site_title,
        "site": p["site"],
        "synthesis": {k: syn[k] for k in ("judgement", "top_issues", "angle", "weak_fit")},
        "demo_contains": syn["mockup"]["chat_scenes"][:3] + syn["mockup"]["assets"][:3],
    }
    user = json.dumps(payload, ensure_ascii=False)
    if feedback:
        user += f"\n\nYOUR PREVIOUS DRAFT FAILED REVIEW. Fix exactly this:\n{feedback}"
    return llm.call("writer", user, EMAIL, run_dir, p["id"])


def code_checks(email, facts, recipient=""):
    """The rules code can check for certain, before any model reads the email."""
    body = email["body"]
    plain = body.replace("**", "")
    words = len(re.findall(r"\w+", plain))
    bolds = len(re.findall(r"\*\*[^*]+\*\*", body))
    fails = []
    if re.search(r"[—–]", body) or re.search(r"\w - \w", plain):
        fails.append("dash between clauses")
    if not 120 <= words <= 260:
        fails.append(f"length {words} words (target 150–230)")
    if not 2 <= bolds <= 3:
        fails.append(f"{bolds} bold phrases (want 2–3)")
    if body.count("{demo_link}") != 1:
        fails.append("{demo_link} must appear exactly once")
    if re.search(r"https?://", body):
        fails.append("contains a raw URL")
    if re.search(r"\d[\d\s]*(грн|₴|\$|uah|usd)", plain, re.I):
        fails.append("price in the email")
    staff = {
        w
        for f in facts
        if f["kind"].lower() in ("person", "specialist", "doctor", "staff", "name", "people")
        for w in re.findall(CAPITAL_WORD, f["text"])
    }
    addressee = set(re.findall(CAPITAL_WORD, recipient or ""))  # the director we greet is not "staff named from the site"
    leaked = sorted(n for n in staff if n in plain and not any(n.startswith(m[:4]) for m in addressee))
    if leaked:
        fails.append(f"staff names from the site in the email: {leaked}")
    unquoted = re.sub(r"«[^»]*»|\"[^\"]*\"|“[^”]*”", "", plain)  # a customer's own words in quotes may say "я"
    if re.search(r"(?<![\w'’ʼ])(я|мені|мною|мене)(?![\w'’ʼ])", unquoted, re.I):
        fails.append("first person singular (use 'ми')")
    return {"words": words, "bolds": bolds, "fails": fails}


def judge(p, email, syn, facts, run_dir, code):
    user = json.dumps(
        {
            "CODE_CHECKS": code,
            "email": email,
            "synthesis": {k: syn[k] for k in ("judgement", "top_issues", "angle")},
            "facts_from_site": facts[:40],
        },
        ensure_ascii=False,
    )
    return llm.call("judge", user, VERDICT, run_dir, p["id"])


def hard_pass(verdict):
    """Pass or fail is decided here from the judge's per-criterion verdicts, never from its own overall flag:
    every hard criterion (H...) must pass; soft ones (S...) are advice."""
    return all(c["pass"] for c in verdict["criteria"] if c["id"].strip().upper().startswith("H"))


def compose(p, scout, syn, facts, run_dir):
    """Write, check, retry with the feedback. Returns every attempt; the last one is the result."""
    attempts, feedback = [], None
    for n in range(CFG["limits"]["email_tries"]):
        email = write(p, syn, run_dir, feedback, scout.get("home_title", ""))
        code = code_checks(email, facts, p.get("head_name") or "")
        verdict = judge(p, email, syn, facts, run_dir, code)
        ok = not code["fails"] and hard_pass(verdict)
        attempts.append({"attempt": n, "email": email, "code": code, "judge": verdict, "pass": ok})
        if ok:
            break
        failed = [f"{c['id']}: {c['note']}" for c in verdict["criteria"] if not c["pass"]]
        feedback = "; ".join(code["fails"]) + ("\n" if code["fails"] else "") + "; ".join(failed) + "\n" + verdict["feedback"]
    return attempts
