"""Paths, settings and secrets: everything the bot reads from outside its code is named here."""

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RUNS = DATA / "runs"
SECRETS = ROOT / "secrets"
PROMPTS = ROOT / "prompts"
CFG = yaml.safe_load((ROOT / "config.yaml").read_text())


def path(p):
    """A path from config.yaml, relative to the repo root."""
    return (ROOT / p).resolve()


def env(key):
    value = os.environ.get(key)
    if not value:
        raise RuntimeError(f"{key} is not set: add it to .env (see .env.example)")
    return value


def _load_dotenv():
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))


_load_dotenv()
