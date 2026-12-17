"""Crawl the paid company pages through VPN Super, rotating servers when blocked.

    .venv/bin/python crawl.py [--limit N]          # resumable; Ctrl+C any time
    .venv/bin/python crawl.py --report             # per-IP / per-pause stats

Pacing: start at a 0.1 s pause between requests; each time a server gets blocked, the next
server tries the next pause up the ladder. Once a server survives SAFE_RUN requests at some
pause, pick the pause with the best real throughput (pages/sec incl. rotation time).

Everything stays local: data/crawl.db (queue, IPs, request log) and data/raw/paid/{code}.html.
Requests are bound to the VPN tunnel address, so nothing can leave via the home connection.
"""
import argparse
import csv
import os
import random
import sqlite3
import sys
import time
from pathlib import Path

import httpx

import vpn

ROOT = Path(__file__).parent
DATA = ROOT / "data"
CSV = DATA / "paid_companies_sort_12.csv"
DB = DATA / "crawl.db"
RAW = DATA / "raw" / "paid"
BLOCKED = DATA / "raw" / "_blocked"

def _env(key):
    if key in os.environ:
        return os.environ[key]
    env = ROOT / ".env"
    for line in env.read_text().splitlines() if env.exists() else []:
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"\'')
    return None


HOME_IP = _env("HOME_IP")      # your real IP (in .env): requests must never go out through it
LADDER = [0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5, 2.0]
SAFE_RUN = 300                 # requests without a block = pause considered safe
REQ_TIMEOUT = 25
ROTATION_COST = 60             # secs lost per burned server, incl. skipping servers in banned blocks
MAX_CONNECT_FAILS = 6          # consecutive servers that won't connect -> stop
IP_BUDGET = int(os.environ.get("IP_BUDGET", "60"))   # max servers we're willing to burn

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "uk-UA,uk;q=0.9,en;q=0.8",
}

SCHEMA = """
create table if not exists pages (
  code text primary key, code_type text, url text,
  status text not null default 'pending',      -- pending | done | missing
  attempts int not null default 0, http_status int, bytes int,
  ip_id int, fetched_at real);
create table if not exists ips (
  id integer primary key, ip text, server text, country text, tunnel_addr text,
  pause real, started_at real, ended_at real,
  ok int not null default 0, latency_sum real not null default 0,
  state text not null default 'alive',          -- alive | dead | connect_failed | retired
  end_reason text, rotate_secs real);
create table if not exists requests (
  id integer primary key, ip_id int, code text, ts real, pause real,
  outcome text, http_status int, latency real, error text);
"""


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    if not con.execute("select 1 from pages limit 1").fetchone():
        with open(CSV) as f:
            rows = [(r["code"], r["code_type"], r["url_uk"]) for r in csv.DictReader(f)]
        con.executemany("insert into pages(code, code_type, url) values (?,?,?)", rows)
        con.commit()
        log(f"queued {len(rows)} pages")
    return con


# ---------------------------------------------------------------- pacing
def choose_pause(con, remaining: int) -> tuple[float, str]:
    # pages each server delivered at each pause: blocked servers count fully; live ones only once past SAFE_RUN
    rows = con.execute("select pause, ok, state, latency_sum from ips where pause is not null "
                       "and (state='dead' or ok >= ?)", (SAFE_RUN,)).fetchall()
    by, lat_n, lat_s = {}, 0, 0
    for r in rows:
        by.setdefault(r["pause"], []).append(r["ok"])
        lat_n += r["ok"]
        lat_s += r["latency_sum"]
    latency = lat_s / lat_n if lat_n else 0.3
    rot = max(ROTATION_COST, con.execute("select avg(rotate_secs) from ips where rotate_secs is not null").fetchone()[0] or 0)

    good = {p: sum(v) / len(v) for p, v in by.items() if sum(v) / len(v) >= SAFE_RUN}
    if not good:                           # calibrating: next pause above everything tried so far
        tried = list(by) or [0]
        return next((p for p in LADDER if p > max(tried)), LADDER[-1]), "calibrating"

    used = con.execute("select count(*) from ips").fetchone()[0]
    best = best_tp = None
    for p, n in good.items():
        tp = n / (n * (p + latency) + rot)              # real pages/s incl. losing the server
        need = remaining / n
        if (best_tp is None or tp > best_tp) and used + need <= IP_BUDGET:
            best, best_tp, why = p, tp, f"~{n:.0f} pages/server, ~{need:.0f} more servers"
    if best is None:
        best = max(good)
        best_tp, why = 0, "server budget tight, slowest good pause"
    return best, f"{why}, {best_tp:.2f} pages/s est."


# ---------------------------------------------------------------- vpn session
class Session:
    def __init__(self, con):
        self.con = con
        tried = [r[0] for r in con.execute("select server from ips where server is not null")]
        self.subnet_hits = {}
        for r in con.execute("select country, count(*) from ips where end_reason='subnet blocked' group by country"):
            self.subnet_hits[r[0]] = r[1]
        self.sw = vpn.Switcher(tried=set(tried),
                               exhausted={c for c, n in self.subnet_hits.items() if c and n >= 2})
        self.ip_id = None
        self.client = None
        self.pause = None

    def end(self, state, reason):
        if self.ip_id:
            self.con.execute("update ips set state=?, end_reason=?, ended_at=? where id=?",
                             (state, reason, time.time(), self.ip_id))
            self.con.commit()
        if self.client:
            self.client.close()
        self.ip_id = self.client = None

    def adopt_current(self):
        """Use the server we're already connected to, if it's untried/alive."""
        if vpn.status() != "Connected":
            return False
        addr = vpn.tunnel_address()
        ip = vpn.public_ip_via(addr) if addr else None
        if not ip or ip == HOME_IP:
            return False
        row = self.con.execute("select * from ips where ip=? order by id desc limit 1", (ip,)).fetchone()
        if row and row["state"] == "dead":
            return False
        subnet = ip.rsplit(".", 1)[0] + "."
        if self.con.execute("select 1 from ips where ip like ? and state='dead'", (subnet + "%",)).fetchone():
            return False
        if row and row["state"] == "alive":
            self.ip_id, self.pause = row["id"], row["pause"]
            self.client = httpx.Client(transport=httpx.HTTPTransport(local_address=addr, retries=0),
                                       headers=HEADERS, timeout=REQ_TIMEOUT, follow_redirects=True)
            log(f"== resuming {row['server']} {ip}  pause {self.pause}s")
            return True
        self._start(addr, ip, row["server"] if row else None, row["country"] if row else None, None)
        return True

    def rotate(self):
        fails = 0
        while True:
            t0 = time.time()
            country, server = self.sw.select_next()
            got = vpn.wait_connected(None, HOME_IP)
            if not got:
                fails += 1
                self.con.execute("insert into ips(server, country, started_at, ended_at, state, end_reason) "
                                 "values (?,?,?,?, 'connect_failed', 'no connection')",
                                 (server, country, t0, time.time()))
                self.con.commit()
                log(f"  {server}: failed to connect ({fails})")
                if fails >= MAX_CONNECT_FAILS:
                    raise RuntimeError("too many servers failed to connect")
                continue
            addr, ip = got
            subnet = ip.rsplit(".", 1)[0] + "."
            dead = self.con.execute("select 1 from ips where ip like ? and state='dead'", (subnet + "%",)).fetchone()
            if dead:
                self.con.execute("insert into ips(ip, server, country, started_at, ended_at, state, end_reason) "
                                 "values (?,?,?,?,?, 'dead', 'subnet blocked')", (ip, server, country, t0, time.time()))
                self.con.commit()
                self.subnet_hits[country] = self.subnet_hits.get(country, 0) + 1
                log(f"  {server} -> {ip}: {subnet}x already blocked ({self.subnet_hits[country]} in {country})")
                if self.subnet_hits[country] >= 2:
                    log(f"  leaving {country}")
                    self.sw.leave_country(country)
                continue
            self._start(addr, ip, server, country, time.time() - t0)
            return

    def _start(self, addr, ip, server, country, rotate_secs):
        remaining = self.con.execute("select count(*) from pages where status='pending'").fetchone()[0]
        self.pause, why = choose_pause(self.con, remaining)
        cur = self.con.execute(
            "insert into ips(ip, server, country, tunnel_addr, pause, started_at, rotate_secs) values (?,?,?,?,?,?,?)",
            (ip, server, country, addr, self.pause, time.time(), rotate_secs))
        self.con.commit()
        self.ip_id = cur.lastrowid
        self.client = httpx.Client(transport=httpx.HTTPTransport(local_address=addr, retries=0),
                                   headers=HEADERS, timeout=REQ_TIMEOUT, follow_redirects=True)
        log(f"== {server or '?'} {ip}  pause {self.pause}s  [{why}]")


# ---------------------------------------------------------------- fetching
def classify(code, resp):
    if resp.status_code in (404, 410):
        return "missing"
    real_page = code in resp.text and "<title>" in resp.text
    if resp.status_code == 200 and real_page:
        return "ok"
    if resp.status_code >= 500 and real_page:     # site bug on this one page, not a block
        return "page_error"
    return "blocked"


def run(limit=None):
    if not HOME_IP:
        sys.exit("Set HOME_IP=<your real public IP> in .env first (check it with the VPN off).")
    RAW.mkdir(parents=True, exist_ok=True)
    BLOCKED.mkdir(parents=True, exist_ok=True)
    con = db()
    s = Session(con)
    if not s.adopt_current():
        s.rotate()
    done_now = 0
    since_repace = 0
    pending = [dict(r) for r in con.execute("select code, url from pages where status='pending'")]
    con.execute("update pages set attempts=0 where status='pending'")
    random.shuffle(pending)
    log(f"{len(pending)} pending")
    i = 0
    strike = None
    try:
        while i < len(pending) and (limit is None or done_now < limit):
            page = pending[i]
            if con.execute("select attempts from pages where code=?", (page["code"],)).fetchone()[0] >= 3:
                con.execute("update pages set status='error' where code=?", (page["code"],))
                con.commit()
                i += 1
                continue
            t = time.time()
            err = resp = None
            try:
                resp = s.client.get(page["url"])
                outcome = classify(page["code"], resp)
            except httpx.TimeoutException as e:
                outcome, err = "timeout", repr(e)
            except (httpx.HTTPError, OSError) as e:
                outcome, err = ("vpn_down" if vpn.status() != "Connected" else "conn_error"), repr(e)
            lat = time.time() - t
            con.execute("insert into requests(ip_id, code, ts, pause, outcome, http_status, latency, error) "
                        "values (?,?,?,?,?,?,?,?)",
                        (s.ip_id, page["code"], t, s.pause, outcome, resp.status_code if resp else None, lat, err))
            con.execute("update pages set attempts=attempts+1 where code=?", (page["code"],))

            if outcome in ("ok", "missing"):
                if outcome == "ok":
                    (RAW / f"{page['code']}.html").write_text(resp.text)
                con.execute("update pages set status=?, http_status=?, bytes=?, ip_id=?, fetched_at=? where code=?",
                            ("done" if outcome == "ok" else "missing", resp.status_code, len(resp.content),
                             s.ip_id, time.time(), page["code"]))
                con.execute("update ips set ok=ok+1, latency_sum=latency_sum+? where id=?", (lat, s.ip_id))
                con.commit()
                strike = None
                i += 1
                done_now += 1
                since_repace += 1
                if done_now % 25 == 0:
                    left = len(pending) - i
                    log(f"  {done_now} fetched this run, {left} left (last latency {lat:.2f}s)")
                if since_repace >= SAFE_RUN:        # re-evaluate pace periodically
                    since_repace = 0
                    remaining = len(pending) - i
                    new, why = choose_pause(con, remaining)
                    if new != s.pause:
                        log(f"  pause {s.pause} -> {new} [{why}]")
                        s.pause = new
                        con.execute("update ips set pause=? where id=?", (new, s.ip_id))
                time.sleep(s.pause)
                continue

            if resp is not None:
                (BLOCKED / f"{s.ip_id}_{page['code']}_{resp.status_code}.html").write_text(resp.text)
            ok = con.execute("select ok from ips where id=?", (s.ip_id,)).fetchone()[0]

            if outcome == "page_error":                 # broken page: skip it, server is fine
                con.execute("update pages set status='error', http_status=? where code=?",
                            (resp.status_code, page["code"]))
                con.commit()
                log(f"  page {page['code']} returns {resp.status_code} (site error), skipped")
                strike = None
                i += 1
                time.sleep(s.pause)
                continue

            # ---- suspected block: needs failures on two different pages in a row
            if outcome != "vpn_down" and strike is None:
                strike = page["code"]
                log(f"  suspect {outcome} on {page['code']} after {ok} ok ({resp.status_code if resp else err}), "
                    f"probing next page")
                pending.append(pending.pop(i))          # retry this page at the end
                con.commit()
                time.sleep(max(s.pause, 1.0))
                continue
            con.commit()
            log(f"  {outcome} after {ok} ok ({resp.status_code if resp else err}) -> server dead")
            s.end("retired" if outcome == "vpn_down" else "dead", outcome)
            strike = None
            since_repace = 0
            s.rotate()
    except KeyboardInterrupt:
        log("interrupted")
    finally:
        if s.ip_id:
            con.execute("update ips set ended_at=? where id=?", (time.time(), s.ip_id))
            con.commit()
        report(con)


def report(con=None):
    con = con or db()
    print("\npages:", dict(con.execute("select status, count(*) from pages group by status").fetchall()))
    print("\nper server:")
    print(f"{'id':>3} {'server':<14} {'ip':<16} {'pause':>5} {'ok':>5} {'state':<14} {'reason':<12} {'avg lat':>7}")
    for r in con.execute("select * from ips order by id"):
        lat = r["latency_sum"] / r["ok"] if r["ok"] else 0
        print(f"{r['id']:>3} {str(r['server']):<14} {str(r['ip']):<16} {str(r['pause']):>5} {r['ok']:>5} "
              f"{r['state']:<14} {str(r['end_reason'] or ''):<12} {lat:7.2f}")
    print("\nper pause:")
    for r in con.execute("select pause, count(*) n, sum(ok) ok, sum(state='dead') bans, avg(case when state='dead' then ok end) avg_ok_before_ban "
                         "from ips where pause is not null group by pause order by pause"):
        print(f"  {r['pause']}s: servers={r['n']} pages={r['ok']} blocked={r['bans']} avg_before_block={r['avg_ok_before_ban']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()
    if a.report:
        report()
    else:
        try:
            run(a.limit)
        except RuntimeError as e:
            log("STOPPED:", e)
            sys.exit(1)
