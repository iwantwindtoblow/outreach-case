"""The browser: render a page, strip what carries no value, and return a compact text view plus a numbered list
of clickable things; really click buttons and drop-downs and report what changed. One Site per prospect; pages
are cached by URL, and lines already seen on an earlier page of the same site (menus, repeated blocks) are dropped.

Safety, enforced here and not left to the agents:
  - no request leaves from the home IP (HOME_IP in .env): the public IP is checked before the first request and
    every 10 after, and the run stops if it matches or cannot be checked;
  - the browser sends only GET, HEAD and OPTIONS: it can never submit a form;
  - buttons that would send, pay, subscribe or call back are never clicked.
"""

import re
import time
import urllib.request
from urllib.parse import urldefrag, urlparse

from playwright.sync_api import sync_playwright

from . import signals as sig
from .config import env

SKIP_LINK = re.compile(
    r"skip to|перейти до (вмісту|змісту)|до основного|пропустити|cookie|кукі|файли cookie|відхилити|прийняти( все)?$|accept|reject|згод|налаштування конфіденц",
    re.I,
)
SKIP_RES = re.compile(r"\.(png|jpe?g|gif|webp|svg|woff2?|ttf|mp4|webm|ico)(\?|$)", re.I)

CLICK_SEL = "a[href], button, input[type=submit], [role=button], summary, [aria-expanded], [onclick]"
EXTRACT_JS = r"""
() => {
  const CLICK_SEL = 'a[href], button, input[type=submit], [role=button], summary, [aria-expanded], [onclick]';
  const clicks = [];
  const seen = new Set();
  const all = document.querySelectorAll(CLICK_SEL);
  for (let idx = 0; idx < all.length; idx++) {
    const el = all[idx];
    const text = (el.innerText || el.value || el.getAttribute('aria-label') || el.title || '').replace(/\s+/g,' ').trim().slice(0,70);
    let href = el.href || '';
    if (/^javascript:/i.test(href)) href = '';
    const zone = el.closest('header,nav,[role=navigation]') ? 'menu' : el.closest('footer') ? 'footer' : 'main';
    const submit = el.type === 'submit' || (el.tagName === 'BUTTON' && el.closest('form') && (el.getAttribute('type') || 'submit') === 'submit');
    // context: the heading of the card/block this element sits in, so 18 x "Детальніше" become distinguishable
    let ctx = '';
    for (let a = el.parentElement, d = 0; a && d < 6 && a !== document.body; a = a.parentElement, d++) {
      const hs = a.querySelectorAll('h1,h2,h3,h4,h5,h6,strong,b,[class*=title]');
      const own = [...hs].filter(h => !h.contains(el) && (h.innerText || '').trim());
      if (own.length > 3) break;              // reached a whole section, not one card
      if (own.length) { ctx = own[0].innerText.replace(/\s+/g,' ').trim().slice(0,60); break; }
    }
    const key = text + '|' + href + '|' + ctx;
    if ((!text && !href) || seen.has(key)) continue;
    seen.add(key); clicks.push({text, href, zone, idx, submit, ctx});
  }
  const forms = [...document.querySelectorAll('form')].map(f => [...f.querySelectorAll('input,select,textarea')]
      .filter(i => !['hidden','submit'].includes(i.type))
      .map(i => (i.labels && i.labels[0] && i.labels[0].innerText) || i.placeholder || i.name || i.type).map(s => (s||'').trim().slice(0,40)))
      .filter(f => f.length);
  // site-wide contacts live in the header/footer we strip below: keep a compact record of them first
  const chromeEls = [...document.querySelectorAll('header,footer,nav,[role=navigation],[class*=footer],[class*=header],[class*=contact]')];
  const links = [...document.querySelectorAll('a[href]')].map(a => a.href)
      .filter(h => /^(tel:|mailto:|viber:)|t\.me\/|wa\.me\/|instagram\.com|facebook\.com|tiktok\.com|youtube\.com|m\.me\//i.test(h));
  const chromeText = chromeEls.map(e => e.innerText || '').join('\n').split('\n').map(s => s.replace(/\s+/g,' ').trim())
      .filter(s => /\d{3}.*\d{2}|@|вул\.|просп|пл\.|м\.\s|графік|пн|вт|ср|чт|пт|сб|нд|цілодобово|\d{1,2}[:.]\d{2}/i.test(s) && s.length < 120);
  const root = document.body.cloneNode(true);
  root.querySelectorAll('script,style,svg,noscript,iframe,nav,header,footer,[role=navigation],template,link,meta').forEach(e => e.remove());
  const out = [];
  const walk = (n) => {
    for (const c of n.children) {
      const t = c.tagName;
      if (/^H[1-4]$/.test(t)) { const s = c.innerText.replace(/\s+/g,' ').trim(); if (s) out.push('#'.repeat(+t[1]) + ' ' + s); continue; }
      if (['P','LI','TD','TH','DT','DD','LABEL','BLOCKQUOTE','FIGCAPTION','SUMMARY'].includes(t)) {
        const s = c.innerText.replace(/\s+/g,' ').trim(); if (s) out.push((t==='LI'?'- ':'') + s); continue; }
      if (c.children.length === 0) { const s = (c.innerText||'').replace(/\s+/g,' ').trim(); if (s) out.push(s); continue; }
      walk(c);
    }
  };
  walk(root);
  return {title: document.title, lines: out, clicks, forms, lang: document.documentElement.lang || '', site_links: [...new Set(links)], site_text: [...new Set(chromeText)]};
}
"""


DANGER = re.compile(
    r"відправ|надісла|send|submit|оплат|pay|замовити дзвінок|передзвон|call ?back|підписат|subscribe|видалит|delete|вийти|logout|оформити замовлення|checkout",
    re.I,
)
STATE_JS = r"""
() => {
  const vis = e => e.checkVisibility ? e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) : !!e.offsetParent;
  const lines = document.body.innerText.split('\n').map(s => s.replace(/\s+/g,' ').trim()).filter(s => s.length > 1);
  const forms = [...document.querySelectorAll('form')].filter(vis).map(f => [...f.querySelectorAll('input,select,textarea')]
      .filter(i => !['hidden','submit'].includes(i.type) && vis(i))
      .map(i => ((i.labels && i.labels[0] && i.labels[0].innerText) || i.placeholder || i.name || i.type || '').trim().slice(0,40)))
      .filter(f => f.length);
  const dialogs = [...document.querySelectorAll('[role=dialog],dialog,[aria-modal=true],.modal,.popup')].filter(vis).length;
  const expanded = [...document.querySelectorAll('[aria-expanded=true],details[open]')].length;
  return {lines, forms, dialogs, expanded, height: document.body.scrollHeight};
}
"""
NEAR_JS = r"""
(t) => {
  const el = [...document.querySelectorAll('body *')].find(e => e.children.length < 4 && (e.innerText||'').trim().startsWith(t));
  let box = el; for (let i = 0; i < 4 && box && (box.innerText||'').length < t.length + 40; i++) box = box.parentElement;
  return box ? box.innerText.replace(/[ \t]+/g,' ').trim() : '';
}
"""


class Site:
    def __init__(self, start_url, page_limit=12, text_chars=7000, max_clicks=90):
        self.host = urlparse(start_url).netloc.removeprefix("www.")
        self.cache, self.seen_lines, self.fetches = {}, set(), 0
        self.site_wide = []  # contacts from header/footer, shared by every page of the site
        self.page_limit, self.text_chars, self.max_clicks = page_limit, text_chars, max_clicks
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()
        self.ctx = self.browser.new_context(locale="uk-UA", viewport={"width": 1366, "height": 900})
        self.ctx.route(SKIP_RES, lambda r: r.abort())
        self.ctx.route("**/*", lambda r: r.abort() if r.request.method not in ("GET", "HEAD", "OPTIONS") else r.fallback())
        self.clicks_done = 0

    def close(self):
        self.browser.close()
        self.pw.stop()

    def same_site(self, url):
        return urlparse(url).netloc.removeprefix("www.") == self.host

    def guard(self):
        """Every 10th request: stop unless traffic leaves from somewhere other than home (local test pages exempt)."""
        if self.fetches % 10 or self.host.split(":")[0] in ("localhost", "127.0.0.1"):
            return
        try:
            ip = urllib.request.urlopen("https://api.ipify.org", timeout=10).read().decode().strip()
        except OSError:
            ip = ""
        if not ip or ip == env("HOME_IP"):
            raise RuntimeError("VPN check failed: stopping before any request leaves from the home IP")

    def get(self, url):
        url = urldefrag(url)[0]
        if url in self.cache:
            return self.cache[url]
        if len(self.cache) >= self.page_limit:
            return {"url": url, "error": "page_limit"}
        self.guard()
        self.fetches += 1
        page, reqs = self.ctx.new_page(), []
        page.on("request", lambda r: reqs.append(r.url))
        t0, status = time.time(), None
        try:
            r = page.goto(url, wait_until="domcontentloaded", timeout=25000)
            status = r.status if r else None
            page.wait_for_timeout(1500)
            d = page.evaluate(EXTRACT_JS)
            html = page.content()
            final = page.url
        except Exception as e:
            page.close()
            out = {"url": url, "error": str(e)[:120]}
            self.cache[url] = out
            return out
        page.close()
        if sig.BOT_CHECK.search(d["title"] + " " + " ".join(d["lines"][:15])) or status in (403, 429):
            out = {"url": url, "error": "bot_check", "status": status}
            self.cache[url] = out
            return out
        lines = [line for line in d["lines"] if line not in self.seen_lines and len(line) >= 2]
        self.seen_lines.update(lines)
        for item in [link.split("?")[0] for link in d.get("site_links", [])] + d.get("site_text", []):
            if item not in self.site_wide:
                self.site_wide.append(item)
        text = "\n".join(lines)
        text = text[: self.text_chars] + ("\n[…cut]" if len(text) > self.text_chars else "")
        clicks = [c for c in d["clicks"] if c["text"] and not (c["href"] or "").startswith("mailto") and not SKIP_LINK.search(c["text"])]
        for c in clicks:  # a link to this same page (#anchor) is an in-page click, not a new page
            if c["href"] and urldefrag(c["href"])[0] in (url, final):
                c["in_page"] = True
        n = {}
        for c in clicks:
            n[c["text"]] = n.get(c["text"], 0) + 1
        for c in clicks:
            c["dup"] = n[c["text"]] > 1
        main = [c for c in clicks if c["zone"] == "main"]
        other = [c for c in clicks if c["zone"] != "main"]
        clicks = (main + other)[: self.max_clicks]
        out = {
            "site_wide": self.site_wide,
            "url": final,
            "requested": url,
            "status": status,
            "title": d["title"],
            "text": text,
            "forms": d["forms"][:4],
            "clicks": clicks,
            "secs": round(time.time() - t0, 1),
            "signals": sig.detect(html, reqs, d["clicks"], "\n".join(d["lines"])),
        }
        self.cache[url] = out
        if final != url:
            self.cache[final] = out
        return out

    def click(self, page_url, c, max_clicks=10):
        """Really click one element on a page and report what changed. Never types, never submits, never sends a
        non-GET request (blocked at the browser level). Returns kind: navigated | revealed | form | popup | nothing | refused."""
        if c.get("submit") or DANGER.search(c["text"]):
            return {"kind": "refused", "note": f"not clicked: '{c['text']}' would send something to the business"}
        if self.clicks_done >= max_clicks:
            return {"kind": "refused", "note": "click budget for this site used up"}
        self.guard()
        self.clicks_done += 1
        self.fetches += 1
        page, pops = self.ctx.new_page(), []
        page.on("popup", lambda pg: pops.append(pg))
        try:
            page.goto(page_url, wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(1500)
            before = page.evaluate(STATE_JS)
            el = page.locator(CLICK_SEL).nth(c["idx"])
            got = (
                el.evaluate(
                    "e => (e.innerText || e.value || e.getAttribute('aria-label') || e.title || '').replace(/\\s+/g,' ').trim().slice(0,70)"
                )
                if el.count()
                else None
            )
            if got != c["text"]:  # DOM shifted since extraction: fall back to the visible element with that exact text
                el = page.get_by_text(c["text"], exact=True).first
                if not el.count():
                    return {"kind": "nothing", "note": f"could not find '{c['text']}' again on the page"}
            try:
                el.scroll_into_view_if_needed(timeout=3000)
                el.click(timeout=4000)
            except Exception:
                el.click(timeout=4000, force=True)
            page.wait_for_timeout(1500)
            if pops:
                u = pops[0].url
                [x.close() for x in pops]
                return {"kind": "popup", "url": u, "note": f"opened a new tab: {u[:90]}"}
            if urldefrag(page.url)[0] != urldefrag(page_url)[0]:
                return {"kind": "navigated", "url": page.url, "note": f"went to {page.url[:90]}"}
            after = page.evaluate(STATE_JS)
            old = set(before["lines"])
            new = [line for line in after["lines"] if line not in old]
            forms = [f for f in after["forms"] if f not in before["forms"]]
            if forms or after["dialogs"] > before["dialogs"]:
                return {
                    "kind": "form",
                    "fields": forms[:2],
                    "text": "\n".join(new)[:1500],
                    "note": "opened a form/pop-up" + (f" asking for: {', '.join(forms[0])}" if forms else ""),
                }
            if new:
                return {"kind": "revealed", "text": "\n".join(new)[:2500], "note": f"{len(new)} new line(s) of text appeared"}
            if abs(after["height"] - before["height"]) > 20 or after["expanded"] != before["expanded"]:
                near = page.evaluate(NEAR_JS, c["text"])
                return {"kind": "revealed", "text": near[:2500], "note": "a section expanded (its text was already in the page)"}
            return {"kind": "nothing", "note": "clicking it changed nothing visible"}
        except Exception as e:
            return {"kind": "nothing", "note": f"click failed: {str(e)[:100]}"}
        finally:
            page.close()


GENERIC = re.compile(
    r"^(детальніше|докладніше|більше|дізнатися більше|читати( далі)?|переглянути|view all|learn more|more|read more|перейти|ще)$", re.I
)


def label(c):
    """Button text plus the card it belongs to, when the text alone doesn't say where it leads."""
    ctx = c.get("ctx") or ""
    useful = c.get("dup") or GENERIC.search(c["text"])
    return f"{c['text']} · {ctx}" if useful and ctx and ctx.lower() not in c["text"].lower() else c["text"]


def view(p, with_clicks=True):
    """The compact text a model sees for one page."""
    s = f"URL: {p['url']}\nTITLE: {p.get('title', '')}\n"
    if p.get("forms"):
        s += "FORMS: " + " | ".join(", ".join(f) for f in p["forms"]) + "\n"
    if p.get("site_wide"):
        s += "SITE-WIDE (header/footer contacts, present on every page): " + " | ".join(p["site_wide"][:25])[:900] + "\n"
    s += "TEXT:\n" + p.get("text", "") + "\n"
    if with_clicks:
        s += "CLICKABLE:\n" + "\n".join(f"[{i}] ({c['zone']}) {label(c)} -> {c['href'][:90]}" for i, c in enumerate(p["clicks"]))
    return s
