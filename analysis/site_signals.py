"""Detect conversion tooling on company websites: chat widgets, booking systems, active calls to action.

    ../.venv/bin/python site_signals.py --clusters 3 10 20 0 12 19 2 22 [--limit N] [--workers 6]

Opens each homepage in headless Chromium, waits for late-loading widgets, and records:
  * chat widgets (vendor scripts / iframes / network requests) and messenger links (Telegram, Viber, ...)
  * booking systems (Doc.ua, Helsi, Altegio, hotel booking engines, Calendly, ...)
  * ACTIVE calls to action in clickable elements only (buttons, links, submit inputs): "записатися",
    "замовити дзвінок", "залишити заявку", ... A phone number or email in the footer does NOT count.
  * lead forms (forms with a phone/email/name field, search and newsletter-only forms excluded)
  * shop signals (cart / add-to-cart) and the site platform (Tilda, WordPress, Horoshop, ...)

Output: ../data/site_signals.jsonl, one line per company (resumable: already-scanned bd_ids are skipped).
"""
import argparse
import asyncio
import json
import re
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

sys.path.insert(0, str(Path(__file__).parent))
import store  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "data" / "site_signals.jsonl"

# ---------------------------------------------------------------- vendor fingerprints (matched on URLs + HTML)
CHAT_WIDGETS = {
    "jivo": r"jivosite\.com|jivo\.chat|code\.jivo",
    "tawk": r"tawk\.to",
    "tidio": r"tidio\.co|tidiochat",
    "crisp": r"crisp\.chat",
    "helpcrunch": r"helpcrunch\.com",
    "intercom": r"intercom(cdn)?\.(io|com)|widget\.intercom",
    "livechat": r"livechatinc\.com|cdn\.livechat",
    "chatra": r"chatra\.io",
    "bitrix24": r"site_button/loader|crm/form/loader|bitrix24\.[a-z.]+/b\d+|imopenlines",
    "kommo_amocrm": r"amocrm\.(ru|com)|kommo\.com",
    "sendpulse": r"sendpulse\.com/.*(chat|widget)|sp-chat",
    "replain": r"replain\.cc",
    "carrotquest": r"carrotquest\.(io|app)",
    "facebook_chat": r"customerchat|xfbml\.customerchat",
    "getbutton_elfsight": r"getbutton\.io|static\.elfsight\.com|elfsightcdn",
    "smartsupp": r"smartsupp\.com",
    "zendesk": r"zdassets\.com|zopim",
    "hubspot_chat": r"js\.usemessages\.com",
    "freshchat": r"freshchat|wchat\.freshchat",
    "chaport": r"chaport\.com",
    "umnico": r"umnico\.com",
    "wazzup": r"wazzup24",
}
# call tracking / "call me back" pop-ups: a conversion tool, but not a chat
CALL_WIDGETS = {
    "binotel": r"binotel\.(com|ua)",
    "ringostat": r"ringostat\.(com|net)",
    "callback_widget": r"callbackhunter|callbackkiller|calltouch|getcall|leadback|callback\.(ua|pro)",
}
BOOKING = {
    "doc_ua": r"doc\.ua",
    "helsi": r"helsi\.me",
    "likarni": r"likarni\.com",
    "altegio_yclients": r"altegio\.(com|app)|yclients\.com|n\d+\.yclients",
    "easyweek": r"easyweek\.(io|com\.ua)",
    "booksy": r"booksy\.com",
    "fresha": r"fresha\.com",
    "dikidi": r"dikidi\.(net|ru)",
    "calendly": r"calendly\.com",
    "cal_com": r"cal\.com/",
    "simplybook": r"simplybook\.(me|it)",
    "hotel_engine": r"travelline|exely\.com|bnovo|otelms|servio|wubook|hotelcloud|roomlynx|beds24|cloudbeds",
    "booking_com": r"booking\.com/hotel",
    "restaurant_booking": r"choiceqr|resto\.ua|tableapp|restoplace|reservation\.([a-z]+)",
}
MESSENGER = {
    "telegram": r"(?:https?://)?(t\.me|telegram\.me)/",
    "viber": r"viber://",
    "whatsapp": r"wa\.me/|api\.whatsapp\.com|whatsapp://",
    "messenger": r"m\.me/",
}
PLATFORM = {
    "tilda": r"tildacdn|tilda\.ws",
    "wordpress": r"wp-content|wp-includes",
    "woocommerce": r"woocommerce",
    "wix": r"wixstatic|parastorage|wix\.com",
    "webflow": r"webflow\.(com|io)",
    "horoshop": r"horoshop",
    "prom": r"prom\.ua|my\.prom",
    "shopify": r"cdn\.shopify|myshopify",
    "opencart": r"catalog/view/theme|route=product|opencart",
    "bitrix_cms": r"/bitrix/(templates|js|cache)",
    "joomla": r"/media/jui/|joomla",
    "drupal": r"drupal\.js|/sites/default/files",
    "squarespace": r"squarespace",
}

# ---------------------------------------------------------------- CTA wording (uk / ru / en), clickable text only
CTA = {
    "booking_cta": r"запис(атися|атись|уватися)?\s+(на\s+)?(прийом|консультац|огляд|візит)|онлайн[\s-]?запис|записатис|записатьс|"
                   r"запис(ь|аться)\s+на\s+прием|онлайн[\s-]?запись|забронюв|бронюванн|забронир|бронирован|"
                   r"book\s+(now|an?\s+appointment|online|a\s+table|a\s+room)|make\s+an?\s+appointment|^book$|reserve",
    "callback_cta": r"замовити\s+(дзвінок|зворотн)|зворотн(ій|ий)\s+дзвінок|передзвон|заказать\s+(звонок|обратн)|"
                    r"обратный\s+звонок|перезвон|request\s+a\s+call|call\s*back",
    "lead_cta": r"залиш(ити|те)\s+заявк|оставить\s+заявк|оставьте\s+заявк|(отримати|получить|замовити|заказать|безкоштовн\w*|бесплатн\w*)\s+консультац|"
                r"отримати\s+(пропозиц|прайс|розрахун)|получить\s+(предложен|прайс|расчет)|розрахувати\s+вартість|"
                r"рассчитать\s+стоимость|get\s+a\s+(quote|consultation)|request\s+a\s+quote|send\s+request|надіслати\s+заявк|отправить\s+заявк",
    "buy_cta": r"(в|до)\s+кошик|додати\s+в\s+кошик|в\s+корзину|добавить\s+в\s+корзину|add\s+to\s+cart|купити\s+зараз|купить\s+сейчас|оформити\s+замовлення|оформить\s+заказ",
}
CART = r"кошик|корзин|cart|checkout"

# Bot-protection / error pages served instead of the real site. These are NOT bypassed: the site is
# recorded as not scanned (ok=False, error="bot_check"), never as "no chatbot".
BOT_CHECK = re.compile(r"перевірка безпеки|проверка безопасности|security check|just a moment|checking your browser|"
                       r"verify you are human|attention required|access denied|ddos-guard|bitninja|captcha", re.I)

COLLECT_JS = r"""
() => {
  const vis = (el) => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
                        return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const clickTexts = [];
  for (const el of document.querySelectorAll('a, button, [role=button], input[type=submit], input[type=button]')) {
    if (!vis(el)) continue;
    const t = (el.innerText || el.value || el.getAttribute('aria-label') || el.title || '').trim().replace(/\s+/g, ' ');
    if (t && t.length <= 80) clickTexts.push(t);
  }
  const forms = [];
  for (const f of document.querySelectorAll('form')) {
    const ins = [...f.querySelectorAll('input, textarea, select')].filter(i => i.type !== 'hidden');
    const desc = ins.map(i => `${i.type}|${i.name}|${i.placeholder || ''}`.toLowerCase());
    forms.push({n: ins.length, fields: desc.slice(0, 12), action: (f.getAttribute('action') || '').slice(0, 120)});
  }
  const hrefs = [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).slice(0, 3000);
  const iframes = [...document.querySelectorAll('iframe')].map(i => i.src).filter(Boolean);
  return {clickTexts, forms, hrefs, iframes, lang: document.documentElement.lang || ''};
}
"""


def first_match(patterns: dict, haystack: str) -> list[str]:
    return [k for k, rx in patterns.items() if re.search(rx, haystack, re.I)]


def classify(page: dict, html: str, requests: list[str]) -> dict:
    tech = "\n".join(requests) + "\n" + "\n".join(page["iframes"]) + "\n" + html
    hrefs = "\n".join(h for h in page["hrefs"] if h)
    clicks = page["clickTexts"]
    cta = {k: sorted({t for t in clicks if re.search(rx, t, re.I)})[:5] for k, rx in CTA.items()}

    def is_lead_form(f):
        fields = " ".join(f["fields"])
        if f["n"] == 0 or re.search(r"search|пошук|поиск|\|q\||\|s\|", fields):
            return False
        has_contact = re.search(r"\btel\b|phone|телефон|tel\||email|e-mail|пошт|почт", fields)
        only_email = f["n"] <= 2 and "email" in fields and not re.search(r"tel|phone|телефон|name|ім|имя", fields)
        return bool(has_contact) and not only_email          # newsletter-only forms excluded

    lead_forms = [f for f in page["forms"] if is_lead_form(f)]
    return {
        "chat_widgets": first_match(CHAT_WIDGETS, tech),
        "call_widgets": first_match(CALL_WIDGETS, tech),
        "booking_systems": first_match(BOOKING, tech + "\n" + hrefs),
        "messenger_links": first_match(MESSENGER, hrefs),
        "platform": first_match(PLATFORM, tech),
        "cta_booking": cta["booking_cta"],
        "cta_callback": cta["callback_cta"],
        "cta_lead": cta["lead_cta"],
        "cta_buy": cta["buy_cta"],
        "lead_forms": len(lead_forms),
        "lead_form_fields": [f["fields"] for f in lead_forms[:3]],
        "has_cart": bool(re.search(CART, hrefs, re.I)) or bool(cta["buy_cta"]),
        "lang": page["lang"],
    }


async def scan_one(browser, row, timeout_ms=25000):
    res = {"bd_id": int(row["bd_id"]), "url": row["url"], "km": int(row["km"]), "scanned_at": time.time()}
    ctx = await browser.new_context(viewport={"width": 1366, "height": 900}, locale="uk-UA",
                                    user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                                               "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
    page = await ctx.new_page()
    requests: list[str] = []
    page.on("request", lambda r: requests.append(r.url))
    try:
        resp = await page.goto(row["url"], timeout=timeout_ms, wait_until="domcontentloaded")
        res["status"] = resp.status if resp else None
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        await page.mouse.wheel(0, 2500)          # many widgets load on scroll / after a delay
        await page.wait_for_timeout(3500)
        res["final_url"] = page.url
        res["title"] = (await page.title())[:200]
        if BOT_CHECK.search(res["title"]):
            res["ok"], res["error"] = False, "bot_check"
            return res
        data = await page.evaluate(COLLECT_JS)
        html = await page.content()
        res.update(classify(data, html, requests))
        res["ok"] = res["status"] is not None and res["status"] < 400
    except Exception as e:
        res["ok"] = False
        res["error"] = type(e).__name__ + ": " + str(e).splitlines()[0][:200]
    finally:
        await ctx.close()
    return res


async def run(rows, workers):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        done = {json.loads(l)["bd_id"] for l in OUT.open()}
    todo = [r for r in rows if int(r["bd_id"]) not in done]
    print(f"{len(rows)} sites, {len(done)} already scanned, {len(todo)} to go", flush=True)
    sem = asyncio.Semaphore(workers)
    n = 0
    t0 = time.time()
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        with OUT.open("a") as out:
            async def one(r):
                nonlocal n
                async with sem:
                    res = await scan_one(browser, r)
                out.write(json.dumps(res, ensure_ascii=False) + "\n")
                out.flush()
                n += 1
                if n % 25 == 0:
                    print(f"  {n}/{len(todo)}  {(time.time() - t0) / n:.1f}s/site", flush=True)
            await asyncio.gather(*(one(r) for r in todo))
        await browser.close()


def focus_rows(clusters, run="e5base_km25", limit=None):
    df = store.read_sql("""
        select c.bd_id, c.km, coalesce(f.home_website, f.websites->0->>'url') as url
        from business_clusters c join business_full f using (bd_id)
        where c.run = %s and c.km = any(%s)""", (run, list(clusters)))
    df = df[df["url"].notna()]
    df["url"] = df["url"].where(df["url"].str.startswith(("http://", "https://")), "http://" + df["url"])
    if limit:
        df = df.sample(frac=1, random_state=0).groupby("km").head(limit)
    return df.to_dict("records")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--clusters", type=int, nargs="+", required=True)
    ap.add_argument("--limit", type=int, help="max sites per cluster (random, seed 0)")
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    asyncio.run(run(focus_rows(a.clusters, limit=a.limit), a.workers))
