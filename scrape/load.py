"""Load data/parsed/companies.jsonl into Supabase Postgres (DATABASE_URL in .env).

    .venv/bin/python load.py --dry-run     # do everything, print counts, roll back
    .venv/bin/python load.py               # commit

Bulk-COPYs into temp staging tables, then fills the real tables with set-based SQL in one
transaction. Re-runnable: businesses upsert on source_id; each loaded business's child rows
(kved links, addresses, phones/emails/websites links, hours) are replaced.
Addresses are per-business (never shared). Phones, emails, websites and kved are shared lookups.
"""
import argparse
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import psycopg

ROOT = Path(__file__).parent
JSONL = ROOT / "data" / "parsed" / "companies.jsonl"
CRAWL_DB = ROOT / "data" / "crawl.db"

# KVED-2010 division (first two digits) -> section letter
SECTIONS = [(1, 3, "A"), (5, 9, "B"), (10, 33, "C"), (35, 35, "D"), (36, 39, "E"), (41, 43, "F"),
            (45, 47, "G"), (49, 53, "H"), (55, 56, "I"), (58, 63, "J"), (64, 66, "K"), (68, 68, "L"),
            (69, 75, "M"), (77, 82, "N"), (84, 84, "O"), (85, 85, "P"), (86, 88, "Q"), (90, 93, "R"),
            (94, 96, "S"), (97, 98, "T"), (99, 99, "U")]


def section(code):
    try:
        d = int(code.split(".")[0])
    except ValueError:
        return None
    return next((s for lo, hi, s in SECTIONS if lo <= d <= hi), None)


BIZ_COLS = ["source_id", "business_id", "business_id_type", "source_url", "name", "legal_name", "legal_form",
            "status", "status_raw", "head_name", "head_role", "headcount", "company_size_class", "founded_year",
            "registration_date", "source_updated_on", "activities_text", "about_text", "keywords", "trade_marks",
            "plan_tier", "accountant_name", "rating_points", "reviews_count", "reviews_avg", "branches_text",
            "logo_url", "photo_url", "tags", "import_countries", "export_countries", "quality_standards"]

ARRAY_COLS = {"keywords", "trade_marks", "tags"}

STAGING = f"""
create temp table s_biz (like businesses including defaults) on commit drop;
alter table s_biz drop column bd_id;
create temp table s_kvedref (code text, name text, section char(1)) on commit drop;
create temp table s_kved (source_id text, code text, is_primary bool, position smallint) on commit drop;
create temp table s_addr (source_id text, kind text, raw text, postcode text, oblast text, raion text,
                          settlement_type text, settlement text, street_line text) on commit drop;
create temp table s_phone (source_id text, number text, kind text, position smallint) on commit drop;
create temp table s_email (source_id text, email text, position smallint) on commit drop;
create temp table s_web (source_id text, url text, type text, position smallint) on commit drop;
create temp table s_hours (source_id text, weekday smallint, opens time, closes time) on commit drop;
"""

MERGE = f"""
insert into kved (code, name, section)
select distinct on (code) code, coalesce(name, ''), section from s_kvedref where section is not null
order by code, name is null
on conflict (code) do update set name = excluded.name where excluded.name <> '';

insert into businesses ({", ".join(BIZ_COLS)}, scraped_at)
select {", ".join(BIZ_COLS)}, scraped_at from s_biz
on conflict (source_id) do update set
  {", ".join(f"{c} = excluded.{c}" for c in BIZ_COLS if c != "source_id")}, scraped_at = excluded.scraped_at;

create temp table m on commit drop as
  select s.source_id, b.bd_id from s_biz s join businesses b using (source_id);
create index on m (source_id);

-- replace children of the businesses being loaded
delete from business_kved     where bd_id in (select bd_id from m);
delete from business_phones   where bd_id in (select bd_id from m);
delete from business_emails   where bd_id in (select bd_id from m);
delete from business_websites where bd_id in (select bd_id from m);
delete from business_hours    where bd_id in (select bd_id from m);
with d as (delete from business_addresses where bd_id in (select bd_id from m) returning address_id)
delete from addresses where id in (select address_id from d);

insert into business_kved (bd_id, kved_code, is_primary, position)
select distinct on (m.bd_id, k.code) m.bd_id, k.code, k.is_primary, k.position
from s_kved k join m using (source_id) join kved on kved.code = k.code
order by m.bd_id, k.code, k.position;

-- addresses: one row per business+kind, ids pre-assigned so links can be made
alter table s_addr add column id bigint;
update s_addr set id = nextval(pg_get_serial_sequence('addresses', 'id'));
insert into addresses (id, raw, postcode, oblast, raion, settlement_type, settlement, street_line)
select id, raw, postcode, oblast, raion, settlement_type, settlement, street_line from s_addr
where source_id in (select source_id from m);
insert into business_addresses (bd_id, address_id, kind)
select m.bd_id, a.id, a.kind from s_addr a join m using (source_id);

insert into phones (number) select distinct number from s_phone on conflict (number) do nothing;
insert into business_phones (bd_id, phone_id, kind, position)
select distinct on (m.bd_id, p.id, s.kind) m.bd_id, p.id, s.kind, s.position
from s_phone s join m using (source_id) join phones p on p.number = s.number
order by m.bd_id, p.id, s.kind, s.position;

insert into emails (email) select distinct email from s_email on conflict (email) do nothing;
insert into business_emails (bd_id, email_id, position)
select distinct on (m.bd_id, e.id) m.bd_id, e.id, s.position
from s_email s join m using (source_id) join emails e on e.email = s.email
order by m.bd_id, e.id, s.position;

insert into websites (url, type) select distinct on (url) url, type from s_web on conflict (url) do nothing;
insert into business_websites (bd_id, website_id, position)
select distinct on (m.bd_id, w.id) m.bd_id, w.id, s.position
from s_web s join m using (source_id) join websites w on w.url = s.url
order by m.bd_id, w.id, s.position;

insert into business_hours (bd_id, weekday, opens, closes)
select distinct on (m.bd_id, h.weekday) m.bd_id, h.weekday, h.opens, h.closes
from s_hours h join m using (source_id) order by m.bd_id, h.weekday;
"""

COUNT_TABLES = ["kved", "businesses", "business_kved", "addresses", "business_addresses", "phones",
                "business_phones", "emails", "business_emails", "websites", "business_websites", "business_hours"]


def load_env():
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and line.split("=", 1)[0].isupper():
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    load_env()

    fetched = {}
    if CRAWL_DB.exists():
        for code, ts in sqlite3.connect(CRAWL_DB).execute("select code, fetched_at from pages where fetched_at is not null"):
            fetched[code] = datetime.fromtimestamp(ts, timezone.utc)
    recs = [json.loads(l) for l in open(JSONL)]
    now = datetime.now(timezone.utc)
    print(f"{len(recs)} records from {JSONL.name}")

    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=20) as con:
        before = {t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in COUNT_TABLES}
        con.execute(STAGING)
        with con.cursor() as cur:
            with cur.copy(f"copy s_biz ({', '.join(BIZ_COLS)}, scraped_at) from stdin") as cp:
                for r in recs:
                    row = [r.get(c, [] if c in ARRAY_COLS else None) for c in BIZ_COLS]
                    cp.write_row(row + [fetched.get(r["source_id"], now)])
            with cur.copy("copy s_kvedref from stdin") as cp:
                for r in recs:
                    for k in r["kved"]:
                        cp.write_row([k["code"], k["name"], section(k["code"])])
            with cur.copy("copy s_kved from stdin") as cp:
                for r in recs:
                    for k in r["kved"]:
                        cp.write_row([r["source_id"], k["code"], k["is_primary"], k["position"]])
            with cur.copy("copy s_addr from stdin") as cp:
                for r in recs:
                    for x in r["addresses"]:
                        cp.write_row([r["source_id"], x["kind"], x["raw"], x["postcode"], x["oblast"], x["raion"],
                                      x["settlement_type"], x["settlement"], x["street_line"]])
            with cur.copy("copy s_phone from stdin") as cp:
                for r in recs:
                    for x in r["phones"]:
                        cp.write_row([r["source_id"], x["number"], x["kind"], x["position"]])
            with cur.copy("copy s_email from stdin") as cp:
                for r in recs:
                    for i, e in enumerate(r["emails"]):
                        cp.write_row([r["source_id"], e, i])
            with cur.copy("copy s_web from stdin") as cp:
                for r in recs:
                    for x in r["websites"]:
                        cp.write_row([r["source_id"], x["url"], x["type"], x["position"]])
            with cur.copy("copy s_hours from stdin") as cp:
                for r in recs:
                    for h in r["hours"]:
                        cp.write_row([r["source_id"], h["weekday"], h["opens"], h["closes"]])
        con.execute(MERGE)

        after = {t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in COUNT_TABLES}
        bad_kved = con.execute("select count(distinct code) from s_kvedref where section is null").fetchone()[0]
        print(f"\n{'table':<20}{'before':>8}{'after':>8}")
        for t in COUNT_TABLES:
            print(f"{t:<20}{before[t]:>8}{after[t]:>8}")
        if bad_kved:
            print(f"\n{bad_kved} KVED codes skipped (unknown section)")
        if a.dry_run:
            con.rollback()
            print("\nDRY RUN: rolled back, nothing saved")
        else:
            con.commit()
            print("\ncommitted")


if __name__ == "__main__":
    sys.exit(main())
