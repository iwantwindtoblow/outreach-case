"""Parse saved ua-region company pages into records shaped like seed.sql.

    .venv/bin/python parse.py                 # data/raw/paid/*.html -> data/parsed/companies.jsonl + report
    .venv/bin/python parse.py FILE.html       # print one record

Each record = businesses columns + nested lists for kved / addresses / phones / emails /
websites / hours, plus a few extras the page has (accountant, branches, rating...).
"""
import csv
import html as htmllib
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).parent
RAW = ROOT / "data" / "raw" / "paid"
OUT = ROOT / "data" / "parsed" / "companies.jsonl"
CSV = ROOT / "data" / "paid_companies_sort_12.csv"
BASE = "https://www.ua-region.com.ua/"

WEEKDAYS = {"понеділок": 1, "вівторок": 2, "середа": 3, "четвер": 4, "п'ятниця": 5, "п’ятниця": 5,
            "субота": 6, "неділя": 7}
TIERS = {"effective": "effective", "optimal": "optimal", "gold": "gold", "vip": "vip"}
STATUS = [("в стані припинення", "terminating"), ("припинено", "terminated"), ("зареєстровано", "registered")]
ADDR_KIND = {"адреса": "single", "фактична адреса": "actual", "юридична адреса": "legal", "поштова адреса": "postal"}
LEGAL_FORMS = {"ТОВ", "ПП", "АТ", "ПрАТ", "ПАТ", "ФОП", "ДП", "КП", "ТДВ", "СТОВ", "ФГ", "КНП", "ВАТ", "ЗАТ", "ПТ", "ГО", "ОСББ", "СП"}
LEGAL_FORMS_CI = {f.upper(): f for f in LEGAL_FORMS}
LEGAL_FORMS_FULL = [   # most specific first
    ("ТОВАРИСТВО З ОБМЕЖЕНОЮ ВІДПОВІДАЛЬНІСТЮ", "ТОВ"), ("ТОВАРИСТВО З ДОДАТКОВОЮ ВІДПОВІДАЛЬНІСТЮ", "ТДВ"),
    ("ПРИВАТНЕ АКЦІОНЕРНЕ ТОВАРИСТВО", "ПрАТ"), ("ПУБЛІЧНЕ АКЦІОНЕРНЕ ТОВАРИСТВО", "ПАТ"),
    ("АКЦІОНЕРНЕ ТОВАРИСТВО", "АТ"), ("КОМУНАЛЬНЕ НЕКОМЕРЦІЙНЕ ПІДПРИЄМСТВО", "КНП"),
    ("ДЕРЖАВНЕ ПІДПРИЄМСТВО", "ДП"), ("КОМУНАЛЬНЕ ПІДПРИЄМСТВО", "КП"), ("ПРИВАТНЕ ПІДПРИЄМСТВО", "ПП"),
    ("ФЕРМЕРСЬКЕ ГОСПОДАРСТВО", "ФГ"), ("ГРОМАДСЬКА ОРГАНІЗАЦІЯ", "ГО"), ("ФІЗИЧНА ОСОБА-ПІДПРИЄМЕЦЬ", "ФОП"),
]
SETTLEMENT =re.compile(r"^(м\.|с\.|смт\.?|с-ще|селище|сел\.)\s*(.+)$")


def clean(s):
    if s is None:
        return None
    s = re.sub(r"\s+", " ", htmllib.unescape(s).replace("\xa0", " ")).strip()
    return s or None


def ddmmyyyy(s):
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", s or "")
    return date(int(m[3]), int(m[2]), int(m[1])).isoformat() if m else None


def site_type(url):
    u = url.lower()
    for k in ("instagram", "facebook", "telegram", "youtube", "tiktok", "linkedin", "viber"):
        if k in u or (k == "telegram" and "t.me/" in u):
            return k if k in ("instagram", "facebook", "telegram", "youtube") else "other"
    return "home"


def parse_address(raw, kind):
    raw = clean(raw)
    a = {"kind": kind, "raw": raw, "postcode": None, "oblast": None, "raion": None,
         "settlement_type": None, "settlement": None, "street_line": None}
    parts = [p.strip() for p in raw.split(",")]
    if parts and re.fullmatch(r"\d{5}", parts[0]):
        a["postcode"] = parts.pop(0)
    rest = []
    for p in parts:
        if a["settlement"] is None and re.search(r"\bобл\.?$|область$", p):
            a["oblast"] = p
        elif a["settlement"] is None and re.search(r"\bр-н\.?$|район$", p):
            a["raion"] = p
        elif a["settlement"] is None and (m := SETTLEMENT.match(p)):
            a["settlement_type"] = m[1].rstrip(".") if m[1] != "с-ще" else "с-ще"
            a["settlement"] = m[2]
        else:
            rest.append(p)
    a["street_line"] = ", ".join(rest) or None
    return a


def parse(html_text, code, code_type=None, url=None):
    soup = BeautifulSoup(html_text, "lxml")
    r = {"source_id": code, "source_url": url or BASE + code}
    r["business_id_type"] = code_type if code_type in ("edrpou", "rnokpp") else None
    r["business_id"] = code if r["business_id_type"] else None

    ld = {}
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            d = json.loads(s.string or "", strict=False)
        except Exception:
            continue
        if isinstance(d, dict) and d.get("@type") == "Organization":
            ld = d
            break

    h1 = soup.find("h1")
    r["name"] = clean(h1.get_text()) if h1 else clean(ld.get("name"))

    # sidebar label -> data blocks (contacts, dossier, hours, marketing info)
    fields = {}
    for item in soup.select(".company-sidebar__item"):
        lab = item.select_one(".company-sidebar__label")
        if not lab:
            h3 = item.find("h3")
            if h3:
                fields.setdefault("_id", h3)
            continue
        key = clean(lab.get_text()).rstrip(":").strip().lower() if clean(lab.get_text()) else ""
        data = item.select_one(".company-sidebar__data")
        if data is None:                                  # value is a bare text node after the label
            lab.extract()
            data = item
        fields.setdefault(key, data)                      # first occurrence (page repeats contacts block)

    def text(key):
        el = fields.get(key)
        return clean(el.get_text(" ")) if el is not None else None

    r["legal_name"] = text("юридична назва") or clean(ld.get("legalName"))
    lf = None
    for cand in (ld.get("legalName") or "", r["legal_name"] or ""):
        tail = cand.rsplit(",", 1)[-1].strip() if "," in cand else ""
        tail = LEGAL_FORMS_CI.get(tail.upper(), tail if tail in LEGAL_FORMS else None)
        if tail:
            lf = tail
            break
    if lf is None:
        up = (r["legal_name"] or "").upper()
        lf = next((abbr for full, abbr in LEGAL_FORMS_FULL if full in up), None)
    if lf is None and r["business_id_type"] == "rnokpp":
        lf = "ФОП"
    r["legal_form"] = lf

    # status: from the FAQ text
    body_text = clean(soup.get_text(" ")) or ""
    m = re.search(r"має офіційний статус\s*[—–-]\s*([^.]+?)\s*\.", body_text)
    r["status_raw"] = m[1].strip() if m else None
    r["status"] = None
    if r["status_raw"]:
        low = r["status_raw"].lower()
        r["status"] = next((v for k, v in STATUS if k in low), "other")

    head = text("керівник")
    r["head_name"], r["head_role"] = None, None
    if head:
        name, _, role = head.partition(" — ")
        r["head_name"], r["head_role"] = name.strip() or None, role.strip() or None
    r["accountant_name"] = text("бухгалтер")
    hc = text("кількість працівників")
    r["headcount"] = int(re.sub(r"\D", "", hc)) if hc and re.search(r"\d", hc) else None
    r["company_size_class"] = None
    fy = text("заснована")
    r["founded_year"] = int(fy[:4]) if fy and re.match(r"\d{4}", fy) else None
    r["registration_date"] = ddmmyyyy(text("дата реєстрації"))
    r["source_updated_on"] = ddmmyyyy(text("дата оновлення"))

    # long text sections keyed by their <h2>
    sections = {}
    for h2 in soup.find_all("h2"):
        title = clean(h2.get_text())
        nxt = h2.find_next_sibling()
        if title and title not in sections:
            sections[title] = (h2, nxt)

    def section_text(title):
        h2, nxt = sections.get(title, (None, None))
        if h2 is None:
            return None
        if title == "Ключові слова":                      # bare text right after the h2
            return clean(h2.next_sibling if isinstance(h2.next_sibling, str) else (nxt.get_text(" ") if nxt else ""))
        if nxt is None or nxt.name != "div":
            return None
        for a in nxt.select("a.js-zoom-images"):
            a.decompose()
        for br in nxt.find_all("br"):
            br.replace_with("\n")
        return "\n".join(l for l in (clean(x) for x in nxt.get_text().split("\n")) if l) or None

    r["activities_text"] = section_text("Діяльність")
    r["about_text"] = section_text("Про компанію")
    r["branches_text"] = section_text("Філії та представництва")
    kw = section_text("Ключові слова")
    r["keywords"] = [k.strip() for k in kw.split(",") if k.strip()] if kw else []
    r["tags"] = [clean(a.get_text()) for a in soup.select(".b-taglist a.tag")]
    tm = text("торгові марки")
    r["trade_marks"] = [t.strip() for t in re.split(r"[;,]", tm) if t.strip()] if tm else []
    r["import_countries"] = text("країни імпорту")
    r["export_countries"] = text("країни експорту")
    r["quality_standards"] = text("стандарти якості")

    label = soup.select_one("a.ui-label[href*='/paket-']")
    r["plan_tier"] = None
    r["rating_points"] = None
    if label:
        m = re.search(r"/paket-(\w+)", label["href"])
        r["plan_tier"] = TIERS.get(m[1]) if m else None
        m = re.search(r"(\d+)\s*пункт", label.get("title", ""))
        r["rating_points"] = int(m[1]) if m else None

    # KVED (first listed = primary)
    r["kved"] = []
    h2, ul = sections.get("Види діяльності КВЕД", (None, None))
    if ul is not None:
        for i, a in enumerate(ul.select("a[href^='/kved/']")):
            num = a.select_one(".number-kved")
            code_k = clean(num.get_text()) if num else a["href"].rsplit("/", 1)[-1]
            if num:
                num.extract()
            r["kved"].append({"code": code_k, "name": clean(a.get_text()), "is_primary": i == 0, "position": i})

    # addresses
    r["addresses"] = []
    for label_text, kind in ADDR_KIND.items():
        v = text(label_text)
        if v:
            r["addresses"].append(parse_address(v, kind))

    # phones / fax (tel: links carry E.164)
    r["phones"] = []
    for key, kind in (("телефони", "phone"), ("телефон", "phone"), ("факс", "fax")):
        el = fields.get(key)
        if el is None:
            continue
        for pos, a in enumerate(el.select("a[href^='tel:']")):
            num = a["href"][4:].strip()
            r["phones"].append({"number": num, "kind": kind, "position": pos, "display": clean(a.get_text())})

    el = fields.get("електронна пошта")
    emails = [a["href"][7:].strip().lower() for a in el.select("a[href^='mailto:']")] if el is not None else []
    if not emails and ld.get("email"):
        emails = [e.strip().lower() for e in str(ld["email"]).split(",") if "@" in e]
    r["emails"] = list(dict.fromkeys(emails))

    urls = []
    for key in ("веб-сайт", "веб-сайти"):
        el = fields.get(key)
        if el is not None:
            urls += [a["href"].strip() for a in el.find_all("a", href=True)]
    if not urls:
        urls = [u for u in ld.get("sameAs", []) if isinstance(u, str)]
    r["websites"] = [{"url": u, "type": site_type(u), "position": i} for i, u in enumerate(dict.fromkeys(urls))]

    r["hours"] = []
    for day, n in WEEKDAYS.items():
        v = text(day)
        if v and n not in {h["weekday"] for h in r["hours"]}:
            m = re.search(r"(\d{1,2}:\d{2})\s*[—–-]\s*(\d{1,2}:\d{2})", v)
            r["hours"].append({"weekday": n, "opens": m[1] if m else None, "closes": m[2] if m else None, "raw": v})

    m = re.search(r"(\d+)\s+відгук\w*\s*\(середня оцінка\s*-\s*([\d.]+)\)", body_text)
    r["reviews_count"] = int(m[1]) if m else None
    r["reviews_avg"] = float(m[2]) if m else None

    r["logo_url"] = next((img["src"] for img in soup.select(".company-sidebar__logo img") if img.get("src")), None)
    r["photo_url"] = ld.get("image")
    return r


def main():
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
        print(json.dumps(parse(p.read_text(), p.stem), ensure_ascii=False, indent=1))
        return
    meta = {}
    with open(CSV) as f:
        for row in csv.DictReader(f):
            meta[row["code"]] = (row["code_type"], row["url_uk"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fill = Counter()
    n = fails = 0
    with open(OUT, "w") as out:
        for p in sorted(RAW.glob("*.html")):
            ct, url = meta.get(p.stem, (None, None))
            try:
                rec = parse(p.read_text(), p.stem, ct, url)
            except Exception as e:
                fails += 1
                print("FAIL", p.name, repr(e))
                continue
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
            for k, v in rec.items():
                if v not in (None, [], ""):
                    fill[k] += 1
    print(f"parsed {n}, failed {fails} -> {OUT}")
    for k, c in sorted(fill.items(), key=lambda x: -x[1]):
        print(f"  {k:<20} {c:>5}  {c / max(n, 1):6.1%}")


if __name__ == "__main__":
    main()
