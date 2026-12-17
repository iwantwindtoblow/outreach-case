"""Builds results.json (for the app) and costs.json (accounting) from parts/*.json, raw/, acct_reads.json and timing stamps."""
import json, re, time, glob
from pathlib import Path
from ground import check
R = Path(__file__).parent
nn = lambda v: None if v is None or v != v or str(v) == "nan" else v
T = lambda n: int(open(R / n).read().strip())
cands = {c["bd_id"]: c for c in json.load(open(R / "candidates.json"))}
items = [it for f in sorted(glob.glob(str(R / "parts/b*.json"))) for it in json.load(open(f))]
order = [c["bd_id"] for c in json.load(open(R / "candidates.json")) if c["primary"]]
items.sort(key=lambda it: order.index(it["bd_id"]))
reads = json.load(open(R / "acct_reads.json"))
batch_of = {it["bd_id"]: i // 5 + 1 for i, it in enumerate(sorted(items, key=lambda x: [b for b in range(1,5) if any(y["bd_id"]==x["bd_id"] for y in json.load(open(R/f"parts/b{b}.json")))][0]))}
for b in range(1, 5):
    for y in json.load(open(R / f"parts/b{b}.json")): batch_of[y["bd_id"]] = b

# ---- token estimate: Cyrillic ~2.5 chars/token, other ~4 chars/token (stated estimate)
def tok(s):
    cyr = len(re.findall(r"[Ѐ-ӿ]", s)); return round(cyr / 2.5 + (len(s) - cyr) / 4)
def tok_chars(n, cyr_share=0.75): return round(n * cyr_share / 2.5 + n * (1 - cyr_share) / 4)
P = {"opus": (4.0, 20.0), "sonnet": (2.0, 10.0), "haiku": (0.10, 0.50)}       # $/MTok, source S71 (research/source_ledger.md)
CACHE_HIT = {"opus": 0.20, "sonnet": 0.10, "haiku": 0.01}
usd = lambda m, i, o: i / 1e6 * P[m][0] + o / 1e6 * P[m][1]
SYS = 1500          # assumed system prompt + instructions per call (tokens)
THINK = {"reason": 2000, "write": 1000, "select": 300, "verify": 300}   # assumed hidden reasoning tokens per call (billed as output)

# ---- timing
MODEL_SECS = (T("t_model_end") - T("t_select_start"))   # first homepage view -> last result written (includes tool overhead)
per_prospect_secs = MODEL_SECS / 20
results, rows = [], []
for it in items:
    b = it["bd_id"]; c = cands[b]; d = R / "raw" / str(b); log = json.load(open(d / "fetch_log.json"))
    pages = [e for e in log if e.get("kind") == "pages" and e.get("file")]
    fetch_secs = sum(e["secs"] or 0 for e in log if e.get("secs") is not None)
    t0 = time.time(); g = check(it); ground_secs = time.time() - t0
    t0 = time.time()
    for e in log:
        if e.get("file"): re.sub(r"\s+", " ", open(d / e["file"]).read())
    clean_secs = time.time() - t0
    home_in = tok_chars(reads[str(b)]["home"]); pages_in = tok_chars(reads[str(b)].get("pages", 0)) if pages else 0
    reason_out = tok(json.dumps({k: it[k] for k in ("gate", "observations", "specifics", "offer")}, ensure_ascii=False))
    write_out = tok(it["email"]["subject"] + it["email"]["body_uk"] + it["email"]["gloss_en"])
    verify_out = tok(it["self_check"])
    steps = []
    steps.append({"step": "fetch", "secs": round(fetch_secs, 1) if not log[0].get("reused") else None, "in": 0, "out": 0, "note": "reused from earlier full crawl" if log[0].get("reused") else f"{len([e for e in log if e.get('file')])} page(s), Playwright via VPN"})
    steps.append({"step": "clean", "secs": round(clean_secs, 3), "in": 0, "out": 0, "note": "code"})
    w_sel = (60 + THINK["select"]) if pages else 0; w_all = w_sel + reason_out + THINK["reason"] + write_out + THINK["write"]
    sec = lambda w: round(per_prospect_secs * w / w_all, 1)
    if pages: steps.append({"step": "select pages", "secs": sec(w_sel), "in": SYS + home_in, "out": 60 + THINK["select"], "note": f"{len(pages)} page(s) chosen"})
    else: steps.append({"step": "select pages", "secs": 0, "in": 0, "out": 0, "note": "skipped: VPN dropped, homepage only"})
    steps.append({"step": "reason / extract", "secs": sec(reason_out + THINK["reason"]), "in": SYS + home_in + pages_in, "out": reason_out + THINK["reason"], "note": "gate, observations, quotes, offer"})
    steps.append({"step": "write", "secs": sec(write_out + THINK["write"]), "in": SYS + reason_out + 600, "out": write_out + THINK["write"], "note": "subject, body, English gloss"})
    steps.append({"step": "verify", "secs": round(ground_secs, 3), "in": SYS + write_out + reason_out, "out": verify_out + THINK["verify"], "note": "code grounding check + self-check"})
    for s in steps: s["usd"] = round(usd("opus", s["in"], s["out"]), 4)
    rows.append({"bd_id": b, "name": c["name"], "steps": steps,
                 "tot_in": sum(s["in"] for s in steps), "tot_out": sum(s["out"] for s in steps),
                 "tot_usd": round(sum(s["usd"] for s in steps), 4), "tot_secs": round(sum(s["secs"] or 0 for s in steps), 1),
                 "pages_used": 1 + len(pages)})
    em = c["emails"][0]; masked = em[0] + "***@" + em.split("@")[1]
    results.append({**it, "name": c["name"], "site": c["site"], "km": c["km"], "head": nn(c["head_name"]), "head_role": nn(c["head_role"]),
                    "to_email_masked": masked, "pages": [e["url"] for e in log if e.get("file") and e.get("kind") != "pages_failed"],
                    "homepage_only": not pages, "grounding": g, "swap_note": c.get("swap_note"), "no_name": bool(c.get("no_name_test"))})
n = len(rows)
tot = {"in": sum(r["tot_in"] for r in rows), "out": sum(r["tot_out"] for r in rows), "usd": round(sum(r["tot_usd"] for r in rows), 3)}
tot["usd_batch"] = round(tot["usd"] / 2, 3)
fetch_times = [s["secs"] for r in rows for s in r["steps"] if s["step"] == "fetch" and s["secs"] is not None]
deep = [r for r in rows if r["pages_used"] > 1]; shallow = [r for r in rows if r["pages_used"] == 1]
avg = lambda rs, k: round(sum(r[k] for r in rs) / len(rs), 4) if rs else None

# ---- Haiku cascade estimate (per prospect), using measured input sizes
home_avg = round(sum(tok_chars(reads[str(r["bd_id"])]["home"]) for r in rows) / n)
pages_avg = round(sum(tok_chars(reads[str(r["bd_id"])].get("pages", 0)) for r in deep) / len(deep))
facts_out = round(sum(tok(json.dumps({k: it[k] for k in ("observations", "specifics")}, ensure_ascii=False)) for it in items) / n)
offer_out = round(sum(tok(json.dumps(it["offer"], ensure_ascii=False)) for it in items) / n)
email_out = round(sum(tok(it["email"]["subject"] + it["email"]["body_uk"] + it["email"]["gloss_en"]) for it in items) / n)
A = {"gate_skip_rate": 0.20, "retry_rate": 0.40, "escalation_rate": 0.15, "cached_system_tokens": 2000, "playbook_tokens": 1500, "rubric_tokens": 1500,
     "haiku_thinking_per_call": 500, "judges": 3, "escalation_model": "sonnet"}
def stage(name, model, fresh_in, cached_in, out, mult=1.0, note=""):
    cost = (fresh_in / 1e6 * P[model][0] + cached_in / 1e6 * CACHE_HIT[model] + out / 1e6 * P[model][1]) * mult
    return {"stage": name, "model": model, "fresh_in": round(fresh_in * mult), "cached_in": round(cached_in * mult), "out": round(out * mult), "usd": round(cost, 5), "note": note}
go = 1 - A["gate_skip_rate"]; th = A["haiku_thinking_per_call"]
H = [
 stage("gate", "haiku", 300 + min(home_avg, 1500), A["cached_system_tokens"], 80 + th, 1, "directory facts + signals + first 1.5k tokens of homepage; skips ~20%"),
 stage("scout: pick pages", "haiku", home_avg, A["cached_system_tokens"], 100 + th, go, "homepage + link anchors -> up to 3 URLs"),
 stage("scout: extract facts with quotes", "haiku", home_avg + pages_avg, A["cached_system_tokens"], facts_out + th, go, "homepage + 3 pages"),
 stage("grounding check", "haiku", 0, 0, 0, go, "code, no tokens"),
 stage("strategist", "haiku", facts_out + 300, A["cached_system_tokens"] + A["playbook_tokens"], offer_out + th, go, "facts + cached niche playbook -> offer"),
 stage("writer", "haiku", facts_out + offer_out, A["cached_system_tokens"], email_out + th, go, "tone rules cached"),
 stage("jury (3 judges)", "haiku", (email_out + facts_out) * A["judges"], A["rubric_tokens"] * A["judges"], 200 * A["judges"], go, "rubric cached; majority vote"),
 stage("retry with feedback (writer + jury)", "haiku", (facts_out + offer_out + 300) + (email_out + facts_out) * 3, A["cached_system_tokens"] + A["rubric_tokens"] * 3, email_out + th + 600, go * A["retry_rate"], "40% need one rewrite"),
 stage("escalation: strategist + writer on Sonnet", "sonnet", facts_out * 2 + offer_out + 300, A["cached_system_tokens"] * 2 + A["playbook_tokens"], offer_out + email_out + 2000, go * A["escalation_rate"], "15% fail twice -> stronger model"),
 stage("escalation: jury again", "haiku", (email_out + facts_out) * 3, A["rubric_tokens"] * 3, 600, go * A["escalation_rate"], ""),
]
h_tot = {"fresh_in": sum(s["fresh_in"] for s in H), "cached_in": sum(s["cached_in"] for s in H), "out": sum(s["out"] for s in H), "usd": round(sum(s["usd"] for s in H), 5)}
h_tot["usd_batch"] = round(h_tot["usd"] / 2, 5)
costs = {"generated": time.strftime("%Y-%m-%d %H:%M"), "n": n,
 "pricing": {"source": "research/source_ledger.md S71 (Anthropic pricing page; matches labs pricing.ts checked 2026-12-02)", "opus_5_5": "$4 in / $20 out per MTok", "sonnet_5_5": "$2 / $10", "haiku_5_5": "$0.10 / $0.50, cache hit $0.01", "batch": "-50% on input and output"},
 "method": ["Tokens are ESTIMATES from characters actually read and written: Cyrillic ~2.5 chars/token, other ~4 chars/token.",
            f"Every model call adds an assumed {SYS}-token system prompt; hidden reasoning is unmeasurable here, so assumed thinking tokens are added as output: {THINK}.",
            f"Model-step wall time: {MODEL_SECS} s from the first homepage view to the last result written, for 20 prospects (includes tool overhead), split per prospect by output size. It is the time Opus (me) spent in this session, not API latency.",
            "Fetch time is measured per page. Oxford Medical reused the earlier full crawl (several hours for ~500 pages), so its fetch time is not attributable.",
            "The VPN dropped after the first 5 prospects; the other 15 were done from the homepage only (no 'select pages' step, no extra pages)."],
 "rows": rows, "totals": tot,
 "per_prospect": {"avg_usd": round(tot["usd"] / n, 4), "avg_usd_batch": round(tot["usd"] / n / 2, 4), "avg_in": round(tot["in"] / n), "avg_out": round(tot["out"] / n),
                  "deep_avg_usd": avg(deep, "tot_usd"), "shallow_avg_usd": avg(shallow, "tot_usd"), "deep_n": len(deep), "shallow_n": len(shallow),
                  "avg_fetch_secs_per_page": round(sum(fetch_times) / sum(r["pages_used"] for r in rows if r["steps"][0]["secs"] is not None), 1),
                  "avg_model_secs": round(sum(s["secs"] or 0 for r in rows for s in r["steps"] if s["step"] not in ("fetch", "clean")) / n, 1)},
 "haiku": {"assumptions": A, "measured_inputs": {"home_tokens_avg": home_avg, "three_pages_tokens_avg": pages_avg, "facts_out": facts_out, "offer_out": offer_out, "email_out": email_out},
           "stages": H, "total": h_tot,
           "caveat": "Equivalent quality is NOT shown; this is the token budget of a cascade designed to reach it. The cost-descent step (eval-first method) must measure the pass rate against these 20 graded outputs."}}
json.dump(results, open(R / "results.json", "w"), ensure_ascii=False, indent=1, allow_nan=False)
json.dump(costs, open(R / "costs.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({"n": n, "totals": tot, "per_prospect": costs["per_prospect"], "haiku_total": h_tot, "grounding_fail": sum(1 for r in results for g in r["grounding"] if not g["found"])}, indent=1))
