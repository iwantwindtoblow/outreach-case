"""Where prospects come from. The rest of the bot only sees the prospect dict made here, so a new source
(Google Maps, Instagram, ...) only needs one more loader that fills the same fields:

  id, source_ref   the source's own id, and "<source>:<id>"
  name, site       business name and website
  emails           every address the source lists
  head_name, head_role, headcount, hours, activities   context for the agents (any may be missing)
  cluster          a grouping used to spread picks and to compare results

Today there is one source: the business directory export in data/candidates.json.
"""

import json

from .config import CFG, path


def _from_directory(c):
    return {
        "id": c["bd_id"],
        "source_ref": f"directory:{c['bd_id']}",
        "name": c["name"],
        "site": c.get("site"),
        "emails": c.get("emails") or [],
        "head_name": c.get("head_name") if isinstance(c.get("head_name"), str) else None,
        "head_role": c.get("head_role"),
        "headcount": c.get("headcount"),
        "hours": c.get("hours"),
        "activities": c.get("activities"),
        "cluster": c.get("km"),
        "rank": c.get("rank"),
        "pilot": c.get("primary"),
    }


def load():
    """All prospects, by id."""
    return {p["id"]: p for p in map(_from_directory, json.loads(path(CFG["source"]["candidates"]).read_text()))}


def pick_new(n, done):
    """n prospects not processed before, spread across clusters, best-ranked first within each cluster.
    The 20 pilot businesses are left out: they were used to build the pipeline."""
    by_cluster = {}
    for p in sorted(load().values(), key=lambda p: p["rank"] or 0):
        if p["site"] and not p["pilot"] and p["source_ref"] not in done:
            by_cluster.setdefault(p["cluster"], []).append(p["id"])
    picked = []
    while len(picked) < n and any(by_cluster.values()):
        for k in sorted(by_cluster, key=lambda k: (k is None, k or 0)):
            if by_cluster[k] and len(picked) < n:
                picked.append(by_cluster[k].pop(0))
    return picked


def card(p):
    """The short description of a business every agent gets."""
    hours = json.dumps(p["hours"], ensure_ascii=False)[:300] if p.get("hours") else "unknown"
    return (
        f"BUSINESS: {p['name']} | site {p['site']} | director: {p.get('head_name') or 'unknown'} ({p.get('head_role') or ''}) | "
        f"staff: {p.get('headcount')}\nDIRECTORY HOURS: {hours}\nDIRECTORY ACTIVITIES: {(p.get('activities') or '')[:600]}"
    )
