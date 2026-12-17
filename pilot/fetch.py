"""Shallow fetch. Usage: fetch.py home <bd_id...>  |  fetch.py pages <bd_id> <url...>
Saves raw/<bd_id>/<n>.txt (+ links.json for home) and appends timings to raw/<bd_id>/fetch_log.json."""
import asyncio, json, os, re, sys, time, subprocess
from pathlib import Path
from urllib.parse import urlparse, urldefrag
from playwright.async_api import async_playwright
ROOT = Path(__file__).parent; HOME_IP = os.environ["HOME_IP"]  # your real IP, from the environment
CHALLENGE = re.compile(r"security check|captcha|just a moment|attention required|verify you are human|ddos-guard|checking your browser", re.I)
def ip_ok():
    for _ in range(3):
        ip = subprocess.run(["curl","-s","--max-time","10","https://api.ipify.org"],capture_output=True,text=True).stdout.strip()
        if ip: return ip != HOME_IP
        time.sleep(2)
    return False
async def grab(page, url):
    t0 = time.time(); status = None
    try:
        r = await page.goto(url, wait_until="commit", timeout=20000); status = r.status if r else None
    except Exception as e: return {"url": url, "error": str(e)[:100], "secs": round(time.time()-t0,1)}
    try: await page.wait_for_load_state("domcontentloaded", timeout=12000)
    except Exception: pass
    await page.wait_for_timeout(1500)
    title = await page.title(); text = await page.evaluate("document.body?document.body.innerText:''")
    links = await page.evaluate("[...document.querySelectorAll('a[href]')].map(a=>[(a.innerText||a.title||'').trim().replace(/\\s+/g,' ').slice(0,80),a.href])")
    blocked = bool(CHALLENGE.search(title + " " + text[:600])) and len(text) < 3000
    return {"url": page.url, "status": status, "title": title, "text": text, "links": links, "blocked": blocked, "secs": round(time.time()-t0,1)}
async def main():
    if not ip_ok(): print("IP CHECK FAILED"); return
    mode = sys.argv[1]; cands = {c["bd_id"]: c for c in json.load(open(ROOT/"candidates.json"))}
    async with async_playwright() as p:
        b = await p.chromium.launch(); ctx = await b.new_context(locale="uk-UA", viewport={"width":1366,"height":900})
        await ctx.route(re.compile(r"\.(png|jpe?g|gif|webp|svg|woff2?|ttf|mp4|webm)(\?|$)", re.I), lambda r: r.abort())
        page = await ctx.new_page()
        jobs = [(int(x), cands[int(x)]["site"]) for x in sys.argv[2:]] if mode == "home" else [(int(sys.argv[2]), u) for u in sys.argv[3:]]
        for i, (bid, url) in enumerate(jobs):
            if i and i % 10 == 0 and not ip_ok(): print("IP CHECK FAILED"); break
            d = ROOT/"raw"/str(bid); d.mkdir(parents=True, exist_ok=True)
            logf = d/"fetch_log.json"; log = json.load(open(logf)) if logf.exists() else []
            r = await grab(page, url); n = len(log)
            if "text" in r:
                (d/f"{n}.txt").write_text(r["text"])
                if mode == "home":
                    host = urlparse(r["url"]).netloc.replace("www.","")
                    seen, links = set(), []
                    for a, h in r["links"]:
                        h = urldefrag(h)[0]
                        if urlparse(h).netloc.replace("www.","") == host and h not in seen and a and not re.search(r"\.(pdf|jpg|png|zip)$", h, re.I):
                            seen.add(h); links.append([a, h])
                    json.dump(links[:150], open(d/"links.json","w"), ensure_ascii=False)
            entry = {k: r.get(k) for k in ("url","status","title","blocked","secs","error")}; entry.update(file=f"{n}.txt" if "text" in r else None, chars=len(r.get("text","")), kind=mode, requested=url)
            log.append(entry); json.dump(log, open(logf,"w"), ensure_ascii=False, indent=1)
            print(bid, mode, entry["status"], "BLOCKED" if r.get("blocked") else "", entry["chars"], entry["secs"], (r.get("error") or "")[:60], flush=True)
            await asyncio.sleep(1)
        await b.close()
asyncio.run(main())
