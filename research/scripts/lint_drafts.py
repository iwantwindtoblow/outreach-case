"""Deterministic checks for the §3 drafts (the same checks the §5 validator runs before human review)."""
import json, re, sys
from pathlib import Path
d = json.loads(Path(sys.argv[1]).read_text())
for key, v in d.items():
    s = v["subject"]
    print(f"\n{key}: subject '{s}' = {len(s)} chars, {len(s.split())} words")
    for i, e in enumerate(v["emails"], 1):
        words = len(re.findall(r"[\w'’{}.-]+", e))
        links = len(re.findall(r"\{сайт\}|https?://", e))
        q = e.count("?")
        price = bool(re.search(r"\$|грн|€|\bвід \d|\d+\s*%", e))
        digits = re.findall(r"\d+", e)
        dash = bool(re.search(r"\s[—–-]\s", e))
        emoji = bool(re.search(r"[\U0001F300-\U0001FAFF☀-➿]", e))
        print(f"  email {i}: {words} words, links {links}, questions {q}, price {price}, digits {digits}, "
              f"clause dash {dash}, emoji {emoji}")
