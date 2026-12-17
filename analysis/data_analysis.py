"""Phase 2: descriptive analysis of the scraped companies in Supabase (READ-ONLY) + local site-signal files.

    ../../.venv/bin/python data_analysis.py > ../data_analysis_raw.md

Never prints credentials. Every query runs inside a read-only transaction.
"""
import json
import re
from collections import Counter
from pathlib import Path

import pandas as pd
import psycopg

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / ".env"
DOCS_DATA = ROOT / "docs" / "data"

FREEMAIL = {"gmail.com", "ukr.net", "i.ua", "meta.ua", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com",
            "bigmir.net", "email.ua", "online.ua", "mail.ru", "yandex.ru", "yandex.ua", "rambler.ru", "live.com",
            "proton.me", "protonmail.com", "inbox.ru", "list.ru", "bk.ru", "ua.fm"}
ROLE_LOCAL = re.compile(r"^(info|office|sales|mail|contact|contacts|admin|support|hello|reception|kontakt|post|"
                        r"secretary|director|buh|accounting|zakaz|order|manager|hr|marketing|pr|service)\b", re.I)


def db_url():
    for line in ENV.read_text().splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip().strip("'\"")
    raise SystemExit("DATABASE_URL missing")


def q(con, sql):
    cur = con.execute(sql)
    return pd.DataFrame(cur.fetchall(), columns=[d.name for d in cur.description])


def md(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        lines.append("| " + " | ".join("" if (isinstance(v, float) and pd.isna(v)) else str(v) for v in row) + " |")
    return "\n".join(lines)


def main():
    with psycopg.connect(db_url(), connect_timeout=20) as con:
        con.execute("set transaction read only")
        biz = q(con, "select * from business_full")
        cl = q(con, "select bd_id, km, hdb from business_clusters where run = 'e5base_km25'")
        lab = q(con, "select cluster, name, business_model, offer_class from cluster_labels "
                     "where run = 'e5base_km25' and method = 'km'")
    n = len(biz)
    biz = biz.merge(cl, on="bd_id", how="left")
    print(f"# Raw output of data_analysis.py\n\nCompanies: {n}\n")

    # ---------------------------------------------------------------- clusters
    names = dict(zip(lab.cluster, lab.name))
    g = biz.groupby("km")
    t = pd.DataFrame({
        "cluster": g.size().index,
        "name": [names.get(c, "?") for c in g.size().index],
        "companies": g.size().values,
        "share_%": (g.size().values / n * 100).round(1),
        "median_headcount": g["headcount"].median().values,
        "with_email_%": (g["emails"].apply(lambda s: s.apply(lambda v: bool(v)).mean()) * 100).round(0).values,
        "with_website_%": (g["home_website"].apply(lambda s: s.notna().mean()) * 100).round(0).values,
    }).sort_values("companies", ascending=False)
    t = t.merge(lab.rename(columns={"cluster": "c2"})[["c2", "business_model", "offer_class"]],
                left_on="cluster", right_on="c2").drop(columns="c2")
    print("## Clusters (k-means, k=25)\n")
    print(md(t))
    print()

    # ---------------------------------------------------------------- field coverage
    def present(v):
        if v is None:
            return False
        if isinstance(v, float) and pd.isna(v):
            return False
        if isinstance(v, (list, tuple, dict, str)):
            return len(v) > 0
        return True

    fields = ["name", "legal_form", "status", "head_name", "head_role", "headcount", "company_size_class",
              "founded_year", "activities_text", "about_text", "keywords", "trade_marks", "primary_kved",
              "kved", "addresses", "phones", "emails", "websites", "home_website", "hours", "logo_url",
              "photo_url", "tags", "reviews_count", "rating_points", "branches_text", "quality_standards",
              "import_countries", "export_countries", "accountant_name", "plan_tier"]
    cov = pd.DataFrame({"field": fields,
                        "filled": [int(biz[f].apply(present).sum()) for f in fields]})
    cov["filled_%"] = (cov.filled / n * 100).round(1)
    print("## Field coverage (all companies)\n")
    print(md(cov.sort_values("filled_%", ascending=False)))
    print()

    # text lengths
    for f in ["activities_text", "about_text"]:
        w = biz[f].fillna("").str.split().str.len()
        print(f"- {f}: words median {w[w > 0].median():.0f}, p25 {w[w > 0].quantile(.25):.0f}, "
              f"p75 {w[w > 0].quantile(.75):.0f}; non-empty {int((w > 0).sum())}")
    both = (biz.activities_text.fillna("").str.len() > 0) | (biz.about_text.fillna("").str.len() > 0)
    print(f"- any description text: {int(both.sum())} ({both.mean()*100:.1f}%)")
    print(f"- reviews_count > 0: {int((biz.reviews_count.fillna(0) > 0).sum())}")
    print(f"- status counts: {dict(Counter(biz.status.fillna('null')))}")
    print(f"- plan_tier counts: {dict(Counter(biz.plan_tier.fillna('null')))}")
    print(f"- legal_form top: {dict(Counter(biz.legal_form.fillna('null')).most_common(10))}")
    hc = biz.headcount.dropna()
    bands = pd.cut(hc, [0, 9, 49, 249, 999, 10**7], labels=["1-9", "10-49", "50-249", "250-999", "1000+"])
    print(f"- headcount known: {len(hc)} ({len(hc)/n*100:.1f}%); bands: {dict(Counter(bands.astype(str)))}")
    print(f"- head_role top: {dict(Counter(biz.head_role.fillna('null')).most_common(8))}")
    print()

    # ---------------------------------------------------------------- emails
    rows = []
    for _, r in biz.iterrows():
        for e in (r.emails or []):
            e = str(e).strip().lower()
            if "@" not in e:
                continue
            local, dom = e.split("@", 1)
            rows.append({"bd_id": r.bd_id, "km": r.km, "email": e, "domain": dom,
                         "freemail": dom in FREEMAIL, "role": bool(ROLE_LOCAL.match(local))})
    em = pd.DataFrame(rows)
    per = em.groupby("bd_id").size()
    print("## Email addresses\n")
    print(f"- companies with >=1 email: {em.bd_id.nunique()} ({em.bd_id.nunique()/n*100:.1f}%); "
          f"addresses total {len(em)}; per company median {per.median():.0f}, max {per.max()}")
    print(f"- freemail share of addresses: {em.freemail.mean()*100:.1f}%; "
          f"role-based local part (info@, office@, sales@ …): {em.role.mean()*100:.1f}%")
    top = Counter(em.domain).most_common(12)
    print(f"- top domains: {top}")
    gm = em.domain.eq("gmail.com").mean() * 100
    ms = em.domain.isin({"outlook.com", "hotmail.com", "live.com"}).mean() * 100
    uk = em.domain.isin({"ukr.net", "i.ua", "meta.ua", "bigmir.net", "email.ua", "online.ua", "ua.fm"}).mean() * 100
    ru = em.domain.isin({"mail.ru", "yandex.ru", "yandex.ua", "rambler.ru", "inbox.ru", "list.ru", "bk.ru"}).mean() * 100
    print(f"- mailbox mix by address domain: gmail.com {gm:.1f}%, UA freemail (ukr.net, i.ua, meta.ua …) {uk:.1f}%, "
          f"RU freemail {ru:.1f}%, Outlook consumer {ms:.1f}%, company domains {100-em.freemail.mean()*100:.1f}% "
          "(their MX provider is unknown without DNS lookups)")
    # website vs email domain match
    def host(u):
        if not isinstance(u, str):
            return None
        u = re.sub(r"^https?://", "", u.strip().lower()).split("/")[0]
        return u[4:] if u.startswith("www.") else u
    biz["site_host"] = biz.home_website.apply(host)
    m = em.merge(biz[["bd_id", "site_host"]], on="bd_id")
    m["match"] = m.apply(lambda r: isinstance(r.site_host, str) and bool(r.site_host) and (r.domain == r.site_host or r.domain.endswith("." + r.site_host)
                                                           or r.site_host.endswith("." + r.domain)), axis=1)
    print(f"- addresses on the company's own website domain: {m.match.mean()*100:.1f}%")
    print()

    # ---------------------------------------------------------------- focus clusters
    FOCUS = [3, 10, 20, 0, 12, 19, 2, 22]
    f = biz[biz.km.isin(FOCUS)]
    em_f = em[em.km.isin(FOCUS)]
    print("## Focus clusters (decision of 2026-12-01)\n")
    rows = []
    for c in FOCUS:
        g = biz[biz.km == c]
        e = em[em.km == c]
        rows.append({"cluster": c, "name": names.get(c), "companies": len(g),
                     "email_%": round(g.emails.apply(present).mean() * 100),
                     "website_%": round(g.home_website.notna().mean() * 100),
                     "head_name_%": round(g.head_name.apply(present).mean() * 100),
                     "about_text_%": round(g.about_text.apply(present).mean() * 100),
                     "hours_%": round(g.hours.apply(present).mean() * 100),
                     "freemail_addr_%": round(e.freemail.mean() * 100) if len(e) else None,
                     "median_headcount": g.headcount.median()})
    print(md(pd.DataFrame(rows)))
    print(f"\nTotal in focus clusters: {len(f)}; with email: {int(f.emails.apply(present).sum())}")
    print()

    # ---------------------------------------------------------------- site signals (local)
    sig_f = DOCS_DATA / "site_signals.jsonl"
    if sig_f.exists():
        sig = pd.read_json(sig_f, lines=True)
        ok = sig[sig.ok == True]  # noqa: E712
        has = lambda c: ok[c].apply(lambda v: isinstance(v, list) and len(v) > 0) if c in ok else pd.Series(False, index=ok.index)
        print("## Website signals (local data/site_signals.jsonl, focus clusters only)\n")
        print(f"- rows {len(sig)}, loaded OK {len(ok)} ({len(ok)/len(sig)*100:.1f}%)")
        print(f"- columns: {list(sig.columns)}")
        out = []
        for c, g in ok.groupby("km"):
            row = {"cluster": c, "name": names.get(c), "scanned_ok": len(g)}
            for col in ["chat_widgets", "call_widgets", "messenger_links", "booking_systems", "cta_booking",
                        "cta_callback", "cta_lead", "lead_forms", "has_cart"]:
                if col in g:
                    row[col + "_%"] = round(g[col].apply(lambda v: (isinstance(v, list) and len(v) > 0) or (isinstance(v, (int, float)) and v == v and v > 0)).mean() * 100)
            out.append(row)
        print(md(pd.DataFrame(out)))
        print()
    lint_f = DOCS_DATA / "design_lint.jsonl"
    if lint_f.exists():
        lint = pd.read_json(lint_f, lines=True)
        okl = lint[lint.ok == True] if "ok" in lint else lint  # noqa: E712
        print("## Design lint scores (local data/design_lint.jsonl)\n")
        print(f"- rows {len(lint)}, ok {len(okl)}; score median {okl.score.median()}, p25 {okl.score.quantile(.25)}, "
              f"p75 {okl.score.quantile(.75)}")
        print(md(okl.groupby("km").score.agg(["count", "median"]).reset_index()))
        print()


if __name__ == "__main__":
    main()
