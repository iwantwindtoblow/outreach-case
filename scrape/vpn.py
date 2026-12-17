"""Drive the VPN Super app (iOS app on macOS) by screenshots + OCR + synthetic clicks.

Never touches Russia (doesn't work) or Switzerland (kept in reserve).
Requires: Accessibility + Screen Recording permission for the host app (VS Code / Terminal).
"""
import json
import plistlib
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

TOOLS = Path(__file__).parent / "tools"
SCRATCH = Path("/tmp/vpn_ocr.png")
VPN_UUID = "6B2F6581-8ED3-4553-A4C5-28F741F29005"
GROUP_PLIST = Path.home() / "Library/Group Containers/group.mobi.mobilejump.vpn/Library/Preferences/group.mobi.mobilejump.vpn.plist"
EXCLUDED = ("russia", "switzerland")
SERVER_X_MIN = 0.12          # server rows are indented (x≈0.149); country rows sit at x≈0.094
NOISE = re.compile(r"^(delay|free$|premium$|history$|fastest location|quality servers|change location|vpn super|<$|v$|\^$)", re.I)


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def sh(*args, timeout=20) -> str:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout.strip()


@dataclass
class Txt:
    x: float
    y: float
    w: float
    h: float
    t: str

    @property
    def cy(self):
        return self.y + self.h / 2


# ---------------------------------------------------------------- low level
def window_rect():
    out = sh("osascript", "-e", "with timeout of 10 seconds",
             "-e", 'tell application "System Events" to tell process "vpn" to get {position, size} of window 1',
             "-e", "end timeout")
    x, y, w, h = (int(v) for v in out.split(", "))
    return x, y, w, h


def focus():
    subprocess.run(["open", "-a", "VPN Super"])
    time.sleep(0.5)


def read_screen():
    focus()
    rect = window_rect()
    x, y, w, h = rect
    subprocess.run(["screencapture", "-x", f"-R{x},{y},{w},{h}", str(SCRATCH)], check=True)
    rows = []
    for line in sh(str(TOOLS / "ocr"), str(SCRATCH)).splitlines():
        nums, _, text = line.partition("\t")
        a, b, c, d = map(float, nums.split())
        rows.append(Txt(a, b, c, d, text.strip()))
    rows.sort(key=lambda r: r.y)
    return rect, rows


def click(rect, fx, fy, wait=1.2):
    focus()
    x, y, w, h = rect
    subprocess.run([str(TOOLS / "click"), str(round(x + fx * w)), str(round(y + fy * h))])
    time.sleep(wait)


def scroll(rect, lines):
    focus()
    x, y, w, h = rect
    subprocess.run([str(TOOLS / "scroll"), str(x + w // 2), str(y + h // 2), str(lines)])
    time.sleep(0.8)


def find(rows, pattern):
    rx = re.compile(pattern, re.I)
    return next((r for r in rows if rx.search(r.t)), None)


# ---------------------------------------------------------------- status
def status() -> str:
    return sh("scutil", "--nc", "status", VPN_UUID).splitlines()[0]


def tunnel_address() -> str | None:
    try:
        d = plistlib.load(open(GROUP_PLIST, "rb"))
        return json.loads(d["OpenVPN.ServerConfiguration"])["ipv4"]["address"]
    except Exception:
        return None


def public_ip_via(local_addr: str) -> str | None:
    out = sh("curl", "-s", "--interface", local_addr, "--max-time", "8", "https://api.ipify.org")
    return out if re.fullmatch(r"[\d.]+", out or "") else None


# ---------------------------------------------------------------- navigation
def goto_list():
    for _ in range(6):
        rect, rows = read_screen()
        if find(rows, r"^change location$"):
            if not find(rows, r"^quality servers$"):          # not at top: scroll up
                scroll(rect, 60)
                continue
            return rect, rows
        if find(rows, r"connection (details|report)"):
            back = find(rows, r"^<$")
            click(rect, back.x + back.w / 2 if back else 0.038, back.cy if back else 0.099)
            continue
        loc = find(rows, r"^location:?$")
        if loc:
            click(rect, 0.5, loc.cy)
            continue
        # unknown screen (ad / popup): try Escape, then the top-left back arrow
        sh("osascript", "-e", 'tell application "System Events" to key code 53')
        time.sleep(1)
    raise RuntimeError("could not reach the Change Location screen")


def country_rows(rows):
    """Country headers: un-indented names followed by a 'Delay:' line."""
    out = []
    for i, r in enumerate(rows):
        if r.x < SERVER_X_MIN and not NOISE.search(r.t) and i + 1 < len(rows) \
                and any(n.t.lower().startswith("delay") and abs(n.y - r.y) < 0.04 for n in rows[i + 1:i + 3]):
            out.append(r)
    return out


def chevron_click(rect, rows, country: Txt):
    badge = min((r for r in rows if r.t.lower() == "free" and abs(r.cy - country.cy) < 0.03 and r.x > country.x),
                key=lambda r: r.x, default=None)
    fx = (badge.x + badge.w + 0.032) if badge else country.x + country.w + 0.09
    click(rect, fx, country.cy)


def server_rows(rows):
    return [r for r in rows if r.x >= SERVER_X_MIN and r.x < 0.5 and not NOISE.search(r.t)
            and re.search(r"[A-Za-z]", r.t) and re.search(r"\d", r.t)]


class Switcher:
    def __init__(self, tried: set[str], exhausted: set[str] | None = None):
        self.tried = {norm(s) for s in tried}      # server names already used (alive or dead)
        self.exhausted = set(exhausted or ())
        self.country: str | None = None

    def _pick_country(self, countries):
        for c in countries:
            n = norm(c.t)
            if any(e in n for e in EXCLUDED) or n in self.exhausted:
                continue
            return c
        return None

    def leave_country(self, country: str):
        """Mark a country as used up and collapse its server list so other countries are visible."""
        self.exhausted.add(country)
        if self.country == country:
            self.country = None
        rect, rows = goto_list()
        c = next((c for c in country_rows(rows) if norm(c.t) == country), None)
        if c is not None:
            below = [r for r in rows if r.y > c.y + 0.03]
            nxt = next((x for x in country_rows(rows) if x.y > c.y), None)
            if [s for s in server_rows(below) if nxt is None or s.y < nxt.y]:
                chevron_click(rect, rows, c)

    def select_next(self) -> tuple[str, str]:
        """Click an untried server in an allowed country. Returns (country, server)."""
        rect, rows = goto_list()
        for _round in range(40):
            countries = country_rows(rows)
            cur = next((c for c in countries if norm(c.t) == self.country), None)
            if self.country is None or (cur is None and self.country in self.exhausted):
                cur = self._pick_country(countries)
                if cur is None:
                    raise RuntimeError("no allowed countries left")
                self.country = norm(cur.t)
            if cur is not None:
                below = [r for r in rows if r.y > cur.y + 0.03]
                nxt = next((c for c in countries if c.y > cur.y), None)
                servers = [s for s in server_rows(below) if nxt is None or s.y < nxt.y]
                if not servers:                       # collapsed -> expand
                    chevron_click(rect, rows, cur)
                    rect, rows = read_screen()
                    continue
            else:                                     # header scrolled off the top
                nxt = countries[0] if countries else None
                servers = [s for s in server_rows(rows) if nxt is None or s.y < nxt.y]
            fresh = [s for s in servers if norm(s.t) not in self.tried]
            if fresh:
                s = fresh[0]
                click(rect, 0.5, s.cy, wait=0.5)
                self.tried.add(norm(s.t))
                return self.country, s.t
            if nxt is not None and servers:           # whole server block seen -> country exhausted
                self.exhausted.add(self.country)
                scroll(rect, 60)
                rect, rows = read_screen()
                c = next((c for c in country_rows(rows) if norm(c.t) == self.country), None)
                if c:
                    chevron_click(rect, rows, c)      # collapse it
                self.country = None
                rect, rows = goto_list()
                continue
            scroll(rect, -6)
            rect, rows = read_screen()
        raise RuntimeError("could not find an untried server")


def wait_connected(prev_ip: str | None, home_ip: str, timeout=35) -> tuple[str, str] | None:
    """Wait until the tunnel is up with a public IP that isn't home. Returns (tunnel_addr, public_ip)."""
    time.sleep(3)
    end = time.time() + timeout
    while time.time() < end:
        if status() == "Connected":
            addr = tunnel_address()
            ip = public_ip_via(addr) if addr else None
            if ip and ip != home_ip:
                return addr, ip
        time.sleep(1.5)
    return None


if __name__ == "__main__":                       # manual test: switch once
    import os
    import sys
    sw = Switcher(tried=set(sys.argv[1:]))
    print("selected", sw.select_next())
    print("connected", wait_connected(None, os.environ["HOME_IP"]))
