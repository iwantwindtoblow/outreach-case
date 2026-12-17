"""Grounding check: every quote must appear verbatim (whitespace-normalised) in a page fetched for that prospect."""
import json, re, sys, glob
from pathlib import Path
R = Path(__file__).parent
norm = lambda s: re.sub(r"\s+", " ", s).strip()
def check(item):
    d = R / "raw" / str(item["bd_id"]); log = json.load(open(d / "fetch_log.json"))
    texts = {e["url"]: norm(open(d / e["file"]).read()) for e in log if e.get("file") and e.get("kind") != "pages_failed"}
    if (d / "links.json").exists(): texts["links"] = norm(" ".join(a + " " + u for a, u in json.load(open(d / "links.json"))))
    alltext = " ".join(texts.values()); out = []
    for s in item["specifics"]:
        q = norm(s["quote"]); ok = q in alltext
        out.append({"quote": s["quote"], "found": ok, "loose": ok or q.replace("’","'").replace("ʼ","'") in alltext.replace("’","'").replace("ʼ","'")})
    return out
if __name__ == "__main__":
    for f in sys.argv[1:]:
        for it in json.load(open(f)):
            for r in check(it):
                if not r["found"]: print(it["bd_id"], "MISSING" if not r["loose"] else "APOSTROPHE-ONLY", r["quote"][:70])
    print("checked")
