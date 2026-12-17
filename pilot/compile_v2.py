"""Adds v2 (from parts/v2_*.json) to results.json and costs.json. Run after compile.py (which rebuilds v1)."""
import json, re, time, subprocess
from pathlib import Path
from ground import norm
R = Path(__file__).parent
T = lambda n: int(open(R / n).read().strip())
def tok(s):
    cyr = len(re.findall(r"[Ѐ-ӿ]", s)); return round(cyr / 2.5 + (len(s) - cyr) / 4)
def tok_chars(n, cyr_share=0.75): return round(n * cyr_share / 2.5 + n * (1 - cyr_share) / 4)
P = {"opus": (4.0, 20.0), "sonnet": (2.0, 10.0), "haiku": (0.10, 0.50)}
CACHE_HIT = {"opus": 0.20, "sonnet": 0.10, "haiku": 0.01}
usd = lambda m, i, o: i / 1e6 * P[m][0] + o / 1e6 * P[m][1]
SYS = 1500; RUBRIC = tok(open(R / "rubric_v1.md").read()); CTX = 1200   # company context excerpt (assumed tokens)
SKILL = 9000   # human-copywriting SKILL.md + ai-tells + full-guide, read once per batch; amortised per prospect below
THINK = {"judge": 2500, "write": 2000, "mockup": 800, "verify": 400}
items = json.load(open(R / "parts/v2_a.json")) + json.load(open(R / "parts/v2_b.json"))
reads = json.load(open(R / "acct_reads_v2.json"))
results = json.load(open(R / "results.json")); byid = {r["bd_id"]: r for r in results}
pc = json.load(open(R / "prose_check_v2.json")) if (R / "prose_check_v2.json").exists() else {}
SECS = T("t_v2_written") - T("t_v2_start"); n = len(items)
rows = []
for it in items:
    b = it["bd_id"]; d = R / "raw" / str(b); log = json.load(open(d / "fetch_log.json"))
    texts = [norm(open(d / e["file"]).read()) for e in log if e.get("file") and e.get("kind") != "pages_failed"]
    if (d / "links.json").exists(): texts.append(norm(" ".join(a + " " + u for a, u in json.load(open(d / "links.json")))))
    allt = " ".join(texts)
    g = [{"quote": ev["quote"], "url": ev["url"], "found": norm(ev["quote"]) in allt} for gp in it["gaps"] for ev in gp["evidence"]]
    judge_out = tok(json.dumps({"judgement": it["judgement"], "gaps": it["gaps"]}, ensure_ascii=False))
    email_out = tok(it["email"]["subject"] + it["email"]["body_uk"] + it["email"]["gloss_en"])
    mock_out = tok(json.dumps(it["mockup"], ensure_ascii=False))
    ver_out = tok(it["self_check"] + " ".join(it["verify_flags"]))
    view_in = tok_chars(reads[str(b)])
    steps = [
     {"step": "judge gaps", "in": SYS + view_in, "out": judge_out + THINK["judge"], "note": "page view + v1 facts -> judgements with internal evidence"},
     {"step": "write (human-copywriting)", "in": SYS + RUBRIC + CTX + SKILL // n + judge_out, "out": email_out + THINK["write"], "note": "rubric v1 + company context + copywriting skill (amortised)"},
     {"step": "mockup plan", "in": SYS + view_in + judge_out, "out": mock_out + THINK["mockup"], "note": "demo scenes, calculator inputs, assets"},
     {"step": "verify", "in": SYS + RUBRIC + email_out, "out": ver_out + THINK["verify"], "note": "code grounding + prose_check + self-check"}]
    w = sum(s["out"] for s in steps)
    for s in steps: s["secs"] = round(SECS / n * s["out"] / w, 1); s["usd"] = round(usd("opus", s["in"], s["out"]), 4)
    rows.append({"bd_id": b, "name": byid[b]["name"], "steps": steps, "tot_in": sum(s["in"] for s in steps), "tot_out": sum(s["out"] for s in steps),
                 "tot_usd": round(sum(s["usd"] for s in steps), 4), "tot_secs": round(sum(s["secs"] for s in steps), 1)})
    body = it["email"]["body_uk"]
    byid[b]["v2"] = {**it, "grounding": g, "prose_check": pc.get(str(b), []),
                    "word_count": len(re.findall(r"\w+", body.replace("**", ""))), "homepage_only": byid[b]["homepage_only"]}
tot = {"in": sum(r["tot_in"] for r in rows), "out": sum(r["tot_out"] for r in rows), "usd": round(sum(r["tot_usd"] for r in rows), 3)}
tot["usd_batch"] = round(tot["usd"] / 2, 3)
# Haiku cascade for v2 (same assumptions as v1 plus a mockup stage); measured v2 sizes
avg = lambda f: round(sum(f(it) for it in items) / n)
view_avg = round(sum(tok_chars(v) for v in reads.values()) / len(reads))
judge_avg = avg(lambda it: tok(json.dumps({"judgement": it["judgement"], "gaps": it["gaps"]}, ensure_ascii=False)))
email_avg = avg(lambda it: tok(it["email"]["subject"] + it["email"]["body_uk"] + it["email"]["gloss_en"]))
mock_avg = avg(lambda it: tok(json.dumps(it["mockup"], ensure_ascii=False)))
A = {"gate_skip_rate": 0.20, "retry_rate": 0.40, "escalation_rate": 0.15, "cached_system_tokens": 2000, "playbook_tokens": 1500,
     "rubric_tokens": RUBRIC, "style_guide_tokens": 3000, "haiku_thinking_per_call": 600, "judges": 3, "escalation_model": "sonnet"}
def stage(name, model, fresh, cached, out, mult=1.0, note=""):
    return {"stage": name, "model": model, "fresh_in": round(fresh * mult), "cached_in": round(cached * mult), "out": round(out * mult),
            "usd": round((fresh / 1e6 * P[model][0] + cached / 1e6 * CACHE_HIT[model] + out / 1e6 * P[model][1]) * mult, 5), "note": note}
go = 1 - A["gate_skip_rate"]; th = A["haiku_thinking_per_call"]; C = A["cached_system_tokens"]
H = [stage("gate", "haiku", 1800, C, 80 + th, 1, "directory facts + signals + first part of homepage"),
     stage("scout: pick pages", "haiku", view_avg // 2, C, 100 + th, go, "homepage + anchors -> up to 3 URLs"),
     stage("scout: judge gaps with quotes", "haiku", view_avg, C + A["playbook_tokens"], judge_avg + th, go, "niche playbook cached: what customers need before booking"),
     stage("grounding check", "haiku", 0, 0, 0, go, "code"),
     stage("writer", "haiku", judge_avg, C + A["rubric_tokens"] + A["style_guide_tokens"], email_avg + th, go, "rubric + style guide cached"),
     stage("mockup planner", "haiku", judge_avg + view_avg // 2, C, mock_avg + th, go, ""),
     stage("jury (3 judges, rubric v1)", "haiku", (email_avg + judge_avg) * 3, A["rubric_tokens"] * 3, 250 * 3, go, "majority vote on hard criteria"),
     stage("retry with jury feedback", "haiku", judge_avg + 400 + (email_avg + judge_avg) * 3, C + A["rubric_tokens"] * 4 + A["style_guide_tokens"], email_avg + th + 750, go * A["retry_rate"], "40% need one rewrite"),
     stage("escalation: writer on Sonnet", "sonnet", judge_avg + 400, C + A["rubric_tokens"] + A["style_guide_tokens"], email_avg + 2000, go * A["escalation_rate"], "15% fail twice"),
     stage("escalation: jury again", "haiku", (email_avg + judge_avg) * 3, A["rubric_tokens"] * 3, 750, go * A["escalation_rate"], "")]
h_tot = {"fresh_in": sum(s["fresh_in"] for s in H), "cached_in": sum(s["cached_in"] for s in H), "out": sum(s["out"] for s in H), "usd": round(sum(s["usd"] for s in H), 5)}
h_tot["usd_batch"] = round(h_tot["usd"] / 2, 5)
costs = json.load(open(R / "costs.json"))
costs["v2"] = {"generated": time.strftime("%Y-%m-%d %H:%M"), "n": n,
  "method": ["Same token method as v1 (Cyrillic ~2.5 chars/token, other ~4). Inputs: characters shown by view2.py (acct_reads_v2.json) + assumed system prompt, rubric_v1.md (measured), company-context excerpt and the copywriting skill (read once, amortised over 20).",
             f"Assumed thinking tokens per call, billed as output: {THINK}.",
             f"Model wall time: {SECS} s from the start of v2 (after reading grades) to the last email written, split per prospect by output size. Includes reading the skill files and all 20 page views.",
             "No new fetches: the VPN was disconnected, so v2 reused raw/ (5 full looks, 15 homepage only). Fetch time is therefore zero for v2.",
             "v2 replaces the v1 'reason' and 'write' steps; a production run would pay v2 only, not v1 + v2."],
  "rows": rows, "totals": tot,
  "per_prospect": {"avg_usd": round(tot["usd"] / n, 4), "avg_usd_batch": round(tot["usd"] / n / 2, 4), "avg_in": round(tot["in"] / n), "avg_out": round(tot["out"] / n),
                   "avg_model_secs": round(SECS / n, 1)},
  "haiku": {"assumptions": A, "measured": {"view_tokens_avg": view_avg, "judgement_out": judge_avg, "email_out": email_avg, "mockup_out": mock_avg},
            "stages": H, "total": h_tot, "caveat": "Equivalent quality is not shown. The cost-descent step must measure Haiku against the user's v2 grades."}}
json.dump(results, open(R / "results.json", "w"), ensure_ascii=False, indent=1)
json.dump(costs, open(R / "costs.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"v2_totals": tot, "per": costs["v2"]["per_prospect"], "haiku": h_tot, "v1_per": costs["per_prospect"]["avg_usd"], "v1_haiku": costs["haiku"]["total"]["usd"],
                  "grounding_fail": sum(1 for r in results for x in r["v2"]["grounding"] if not x["found"]), "secs": SECS}, indent=1))
