"""Print a compact view for the reasoning step and log the characters shown (= model input estimate).
view.py home <bd_id...> | view.py pages <bd_id...>"""
import json, re, sys
from pathlib import Path
R = Path(__file__).parent; ACCT = R / "acct_reads.json"
def clean(t, cap):
    out, seen = [], set()
    for l in t.splitlines():
        l = re.sub(r"\s+", " ", l).strip()
        if len(l) < 3 or l in seen: continue
        seen.add(l); out.append(l)
    s = "\n".join(out); return s[:cap] + ("\n[...cut]" if len(s) > cap else "")
acct = json.load(open(ACCT)) if ACCT.exists() else {}
cands = {c["bd_id"]: c for c in json.load(open(R / "candidates.json"))}
mode = sys.argv[1]
for b in sys.argv[2:]:
    d = R / "raw" / b; c = cands[int(b)]; log = json.load(open(d / "fetch_log.json"))
    if mode == "home":
        sig = {k: v for k, v in c["signals"].items() if k in ("call_widgets","booking_systems","messenger_links","cta_booking","cta_callback","cta_lead","lead_forms","has_cart") and v}
        hrs = c["hours"] if isinstance(c["hours"], str) else json.dumps(c["hours"], ensure_ascii=False)
        links = json.load(open(d / "links.json"))
        lk = "\n".join(f"{a} | {re.sub(r'^https?://[^/]+', '', u) or '/'}" for a, u in links[:90])
        s = (f"### {b} | km{c['km']} | {c['name']} | {c['site']} | head: {c['head_role']} {c['head_name']} | staff {c['headcount']}\n"
             f"hours: {hrs[:300]}\nsignals: {json.dumps(sig, ensure_ascii=False)}\nactivities: {c['activities'][:500]}\n"
             f"--- HOME TEXT\n{clean(open(d/'0.txt').read(), 3500)}\n--- LINKS\n{lk}\n")
    else:
        s = f"### {b} | {c['name']}\n" + "".join(f"--- PAGE {e['url']}\n{clean(open(d/e['file']).read(), 2500)}\n" for e in log if e.get("kind") == "pages" and e.get("file"))
    print(s); acct.setdefault(b, {})[mode] = len(s)
json.dump(acct, open(ACCT, "w"), indent=1)
