"""One prospect, end to end: scout the site -> synthesis -> email (write, check, judge, retry) -> demo data ->
stored in the local database as pending, for your review. Nothing is published or sent here.

Each prospect runs in its own process (the browser is not thread-safe); a run writes data/runs/<run_id>/:
<id>.json per prospect, calls.jsonl (every model call with its cost) and report.html (how each walk went).
"""

import json
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import db, demo, report, sources, writer
from .config import CFG, ROOT, RUNS
from .scout import Scout
from .synthesis import digest, synthesize


def process(pid, run_id):
    p = sources.load()[pid]
    run_dir = RUNS / run_id
    t0, page = time.time(), None
    rec = {
        "id": pid,
        "source_ref": p["source_ref"],
        "name": p["name"],
        "site": p["site"],
        "head": p["head_name"],
        "cluster": p["cluster"],
        "run_id": run_id,
    }
    try:
        scout = rec["scout"] = Scout(p, run_dir).run()
        if scout["status"] == "ok":
            syn = synthesize(p, scout, run_dir)
            attempts = writer.compose(p, scout, syn, digest(scout)["facts"], run_dir)
            page, rec["demo_flags"] = demo.build(p, scout, syn, run_dir)
            rec.update(synthesis=syn, attempts=attempts, final=attempts[-1], status="passed" if attempts[-1]["pass"] else "failed")
            rec["token"] = db.new_token()
        else:
            rec["status"] = scout["status"]  # blocked or gated_out: nothing to send
    except Exception as e:
        rec.update(status="error", error=f"{type(e).__name__}: {e}", trace=traceback.format_exc()[-1500:])
    rec["forward_to_telegram"] = rec["status"] in ("blocked", "failed") or (
        rec["status"] == "passed" and CFG["forward_to_telegram"] == "all"
    )
    rec["secs"] = round(time.time() - t0, 1)
    rec["cost_usd"] = run_cost(run_dir, pid)
    (run_dir / f"{pid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    if rec["status"] != "error":  # an error is ours to fix, so the prospect stays free to run again
        rec["token"] = db.save(rec, p, page)
    return rec


def run_cost(run_dir, pid):
    f = run_dir / "calls.jsonl"
    calls = map(json.loads, f.read_text().splitlines()) if f.exists() else []
    return round(sum(c["cost_usd"] for c in calls if c["prospect"] == pid), 5)


def run(ids, run_id, parallel=3):
    (RUNS / run_id).mkdir(parents=True, exist_ok=True)
    print("prospects:", ids, flush=True)

    def one(pid):
        r = subprocess.run(
            [sys.executable, "-m", "outreach", "run-one", str(pid), "--run", run_id], capture_output=True, text=True, cwd=ROOT
        )
        return r.stdout.strip() or f"{pid}: failed\n{r.stderr[-800:]}"

    with ThreadPoolExecutor(parallel) as ex:
        for line in ex.map(one, ids):
            print(line, flush=True)
    print("report:", report.write(run_id))
