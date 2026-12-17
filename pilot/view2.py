"""v2 compact view for the judgement step; logs characters shown to acct_reads_v2.json (model-input estimate)."""
import json, re, sys
from pathlib import Path
R = Path(__file__).parent; ACCT = R / "acct_reads_v2.json"
def clean(t, cap):
    out, seen = [], set()
    for l in t.splitlines():
        l = re.sub(r"\s+", " ", l).strip()
        if len(l) < 3 or l in seen: continue
        seen.add(l); out.append(l)
    s = "\n".join(out); return s[:cap] + (" [...]" if len(s) > cap else "")
acct = json.loads(ACCT.read_text()) if ACCT.exists() else {}
res = {r["bd_id"]: r for r in json.load(open(R / "results.json"))}
cands = {c["bd_id"]: c for c in json.load(open(R / "candidates.json"))}
for b in sys.argv[1:]:
    r = res[int(b)]; c = cands[int(b)]; d = R / "raw" / b; log = json.load(open(d / "fetch_log.json"))
    links = json.load(open(d / "links.json")) if (d / "links.json").exists() else []
    hrs = c["hours"] if isinstance(c["hours"], str) else json.dumps(c["hours"], ensure_ascii=False)
    s = (f"##### {b} | {r['niche']} | {c['name']} | {c['site']} | head {c['head_name']} | staff {c['headcount']}\n"
         f"hours: {hrs[:200]}\nOBS: {json.dumps(r['observations'], ensure_ascii=False)}\n"
         f"SPEC: " + " || ".join(f"{x['fact']} «{x['quote']}» {x['url']}" for x in r["specifics"]) + "\n"
         f"HOME: {clean(open(d/'0.txt').read(), 1800)}\n"
         f"LINKS: " + " ; ".join(a for a, u in links[:70] if a) + "\n")
    for e in log:
        if e.get("kind") == "pages" and e.get("file"):
            s += f"PAGE {e['url']}: {clean(open(d/e['file']).read(), 1000)}\n"
    print(s); acct[b] = len(s)
ACCT.write_text(json.dumps(acct, indent=1))
