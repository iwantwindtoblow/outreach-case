import json, re, random, sys
sys.path.insert(0, "research/scripts")
import psycopg
from data_analysis import db_url, q
QUOTA = {10:3, 3:2, 20:3, 0:2, 12:3, 19:3, 2:2, 22:2}
PUBLIC = re.compile(r"^(КНП|КП|ДП|ДУ|КЗ|КУ|ГО|ОСББ)$")
sig = {}
for l in open("docs/data/site_signals.jsonl"):
    r = json.loads(l)
    if r.get("ok"): sig[r["bd_id"]] = r
pre = {}
for bid, s in sig.items():
    if s.get("km") in QUOTA and str(s.get("lang","")).lower().startswith("uk") and not s.get("chat_widgets"): pre.setdefault(s["km"], []).append(bid)
random.seed(7)
ids = [10508] + [x for km, l in pre.items() for x in random.sample(l, min(len(l), 25))]
with psycopg.connect(db_url(), connect_timeout=20) as con:
    con.execute("set default_transaction_read_only = on")
    b = q(con, "select bd_id,name,legal_form,status,head_name,head_role,headcount,emails,home_website,hours,activities_text from business_full where bd_id in (%s)" % ",".join(map(str, set(ids))))
b["km"] = b.bd_id.map(lambda x: sig[x]["km"])
def ok(r):
    s = sig.get(r.bd_id)
    return (s and str(s.get("lang","")).lower().startswith("uk") and r.emails is not None and len(r.emails) > 0 and r.head_name
            and r.status not in ("terminated","terminating") and not PUBLIC.match(str(r.legal_form or ""))
            and r.home_website and not s.get("chat_widgets"))
c = b[b.apply(ok, axis=1)]
random.seed(20261208)
out = []
for km, n in QUOTA.items():
    pool = c[c.km == km]
    if km == 10:
        om = pool[pool.bd_id == 10508]; rest = pool[pool.bd_id != 10508]
        pick = list(om.bd_id) + random.sample(list(rest.bd_id), min(len(rest), n - 1 + 4))
    else:
        pick = random.sample(list(pool.bd_id), min(len(pool), n + 4))
    for i, bid in enumerate(pick):
        r = b[b.bd_id == bid].iloc[0]
        out.append({"bd_id": int(bid), "km": int(km), "rank": i, "primary": i < n, "name": r["name"], "legal_form": r.legal_form,
                    "head_name": r.head_name, "head_role": r.head_role, "headcount": None if r.headcount != r.headcount else r.headcount,
                    "emails": list(r.emails), "site": r.home_website, "hours": r.hours, "activities": (r.activities_text or "")[:1500],
                    "signals": sig[int(bid)]})
    print(km, "eligible", len(pool))
json.dump(out, open("research/pilot20/candidates.json","w"), ensure_ascii=False, indent=1, default=str)
for o in out:
    if o["primary"]: print(o["km"], o["bd_id"], o["name"][:50], o["site"])
