"""Every model call goes through call(): the stage's tier from config.yaml, its system prompt from
prompts/<stage>.md (cached), an answer forced into a JSON schema, and one log line per call in
data/runs/<run>/calls.jsonl with the real usage and cost."""

import hashlib
import json
import time
from pathlib import Path

import anthropic

from .config import CFG, PROMPTS, env


# JSON-schema helpers for the structured answers
def obj(props, required=None):
    return {"type": "object", "properties": props, "required": required or list(props), "additionalProperties": False}


def arr(item):
    return {"type": "array", "items": item}


def enum(*values):
    return {"type": "string", "enum": list(values)}


STR, BOOL, INT, NUM = {"type": "string"}, {"type": "boolean"}, {"type": "integer"}, {"type": "number"}


class SpendCapExceeded(RuntimeError):
    pass


_client = None


def client():
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=env("CLAUDE_API_KEY"), max_retries=3, timeout=180)
    return _client


def spent(run_dir):
    f = Path(run_dir) / "calls.jsonl"
    return sum(json.loads(line)["cost_usd"] for line in f.open()) if f.exists() else 0.0


def cost(model, u):
    p_in, p_out, p_read, p_write = CFG["prices"][model]
    return (u["input"] * p_in + u["output"] * p_out + u["cache_read"] * p_read + u["cache_write"] * p_write) / 1e6


def call(stage, user, schema, run_dir, prospect_id):
    """Ask the model for one stage and return its parsed JSON answer."""
    cap = CFG["limits"]["spend_usd_per_run"]
    if spent(run_dir) >= cap:
        raise SpendCapExceeded(f"spend cap ${cap} reached for this run")
    tier_name = CFG["stages"][stage]
    t = CFG["tiers"][tier_name]
    system = (PROMPTS / f"{stage}.md").read_text()
    kw = dict(
        model=t["model"],
        max_tokens=t["max_tokens"],
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        messages=[{"role": "user", "content": user if isinstance(user, str) else json.dumps(user, ensure_ascii=False)}],
        thinking={"type": t["thinking"]},
        output_config={"effort": t["effort"], "format": {"type": "json_schema", "schema": schema}},
    )
    t0, note = time.time(), ""
    try:
        r = client().messages.create(**kw)
    except anthropic.BadRequestError as e:
        if t["thinking"] != "disabled":
            raise
        note = f"disabled thinking rejected ({e.message[:80]}); fell back to adaptive, low effort"
        kw["thinking"], kw["output_config"]["effort"] = {"type": "adaptive"}, "low"
        r = client().messages.create(**kw)
    u = {
        "input": r.usage.input_tokens,
        "output": r.usage.output_tokens,
        "cache_read": r.usage.cache_read_input_tokens or 0,
        "cache_write": r.usage.cache_creation_input_tokens or 0,
    }
    log = {
        "ts": time.strftime("%H:%M:%S"),
        "prospect": prospect_id,
        "stage": stage,
        "tier": tier_name,
        "model": r.model,
        "prompt": hashlib.sha1(system.encode()).hexdigest()[:8],
        **u,
        "cost_usd": round(cost(t["model"], u), 6),
        "secs": round(time.time() - t0, 2),
        "stop_reason": r.stop_reason,
        "note": note,
    }
    Path(run_dir).mkdir(parents=True, exist_ok=True)
    with (Path(run_dir) / "calls.jsonl").open("a") as f:
        f.write(json.dumps(log, ensure_ascii=False) + "\n")
    if r.stop_reason == "refusal":
        raise RuntimeError(f"{stage}: the model refused")
    return json.loads("".join(b.text for b in r.content if b.type == "text"))
