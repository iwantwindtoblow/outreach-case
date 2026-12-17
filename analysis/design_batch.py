"""Run the design agent (design_agent/, `agent` CLI) on a sample of sites per cluster and collect scores.

    ../.venv/bin/python design_batch.py lint --clusters 3 10 20 0 12 19 2 22 --per-cluster 20
    ../.venv/bin/python design_batch.py run  --clusters 3 10 20 0 12 19 2 22 --per-cluster 3   # + Claude UX critic

`lint` = rule checks only (free). `run` = rules + LLM UX critique (needs ANTHROPIC_API_KEY in ../.env).
Samples are the same random companies as site_signals.py (seed 0), so both layers describe the same sites.
Results: ../data/design_<mode>.jsonl (one line per site, resumable); full agent runs in ../data/design_runs/.

Site score (0-100, higher = cleaner site): 100 - (6 x high + 2 x medium + 0.5 x low issue groups), floored at 0.
"""
import argparse
import json
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from site_signals import BOT_CHECK, OUT as SIGNALS, focus_rows  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
AGENT = ROOT / ".venv" / "bin" / "agent"
RUNS = ROOT / "data" / "design_runs"
WEIGHTS = {"high": 6, "med": 2, "low": 0.5}


def bot_checked(run_dir: Path) -> bool:
    title = json.loads((run_dir / "01_fetch.json").read_text()).get("title", "")
    return not title.strip() or bool(BOT_CHECK.search(title))


def summarize(run_dir: Path) -> dict:
    hl = json.loads((run_dir / "10_highlight.json").read_text())
    issues = hl["issues"]
    sev = {s: sum(1 for i in issues if i["severity"] == s) for s in WEIGHTS}
    rules: dict[str, int] = {}
    for i in issues:
        rules[i["rule"]] = rules.get(i["rule"], 0) + 1
    out = {"issues": len(issues), **{f"n_{k}": v for k, v in sev.items()},
           "elements": sum(len(i.get("element_ids") or [1]) for i in issues),
           "rules": rules, "score": max(0.0, 100 - sum(WEIGHTS[k] * v for k, v in sev.items())),
           "ux_issues": [{"severity": i["severity"], "title": i.get("title"), "message": i["message"][:400]}
                         for i in issues if i.get("source") == "ux"]}
    cost = run_dir / "cost.json"
    if cost.exists():
        out["llm_cost_usd"] = json.loads(cost.read_text()).get("total_usd")
    return out


def one(mode: str, row: dict, timeout: int) -> dict:
    out_dir = RUNS / mode / str(row["bd_id"])
    res = {"bd_id": int(row["bd_id"]), "km": int(row["km"]), "url": row["url"], "mode": mode}
    t0 = time.time()
    try:
        p = subprocess.run([str(AGENT), mode, row["url"], "--out", str(out_dir)], cwd=ROOT,
                           capture_output=True, text=True, timeout=timeout)
        runs = sorted(out_dir.glob("*/10_highlight.json"))
        if p.returncode == 0 and runs and bot_checked(runs[-1].parent):
            res.update(ok=False, error="bot_check", run_dir=str(runs[-1].parent.relative_to(ROOT)))
        elif p.returncode == 0 and runs:
            res.update(ok=True, run_dir=str(runs[-1].parent.relative_to(ROOT)), **summarize(runs[-1].parent))
        else:
            res.update(ok=False, error=(p.stderr or p.stdout).strip().splitlines()[-1][:300] if (p.stderr or p.stdout) else f"exit {p.returncode}")
    except subprocess.TimeoutExpired:
        res.update(ok=False, error=f"timeout {timeout}s")
    res["seconds"] = round(time.time() - t0, 1)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["lint", "run"])
    ap.add_argument("--clusters", type=int, nargs="+", required=True)
    ap.add_argument("--per-cluster", type=int, default=20)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=240)
    a = ap.parse_args()

    out_path = ROOT / "data" / f"design_{a.mode}.jsonl"
    prev = [json.loads(l) for l in out_path.open()] if out_path.exists() else []
    done = {r["bd_id"] for r in prev}
    good = {}
    for r in prev:
        good[r["km"]] = good.get(r["km"], 0) + bool(r.get("ok"))
    # sample only sites the signals scan loaded as real pages (no bot check / errors), seed 0 order
    loaded = ({json.loads(l)["bd_id"] for l in SIGNALS.open() if json.loads(l).get("ok")}
              if SIGNALS.exists() else None)
    rows = []
    for r in focus_rows(a.clusters, limit=10**6):   # seed-0 shuffled order, same as the first sample
        k = int(r["km"])
        if int(r["bd_id"]) in done or (loaded is not None and int(r["bd_id"]) not in loaded):
            continue
        if good.get(k, 0) < a.per_cluster:
            rows.append(r)
            good[k] = good.get(k, 0) + 1
    print(f"{len(rows)} sites to run ({len(done)} done)", flush=True)
    with out_path.open("a") as f, ThreadPoolExecutor(a.workers) as ex:
        for n, res in enumerate(ex.map(lambda r: one(a.mode, r, a.timeout), rows), 1):
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            f.flush()
            print(f"  {n}/{len(rows)} km{res['km']:>2} {'ok ' if res['ok'] else 'ERR'} "
                  f"{res.get('score', '')!s:>5} {res['url'][:50]} {res.get('error', '')[:80]}", flush=True)


if __name__ == "__main__":
    main()
