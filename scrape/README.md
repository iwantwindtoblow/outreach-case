# scrape: the business directory, crawled through a rotating VPN

This folder turns a public Ukrainian business directory (ua-region.com.ua) into a Postgres database of 6,605
company profiles. It has four steps: crawl, parse, load and report. The interesting part is the crawl: the
directory blocks an IP after a few hundred fast requests, and the only VPN available was a GUI-only app, so the
crawler drives that app through screenshots, OCR and synthetic mouse clicks to change servers by itself.

## Result

| | |
|---|---|
| Profiles queued | 6,614 (paid listings, from a prepared CSV of company codes) |
| Fetched and parsed | 6,605; 9 failed for good (3 attempts each) |
| Requests | 6,653 in total, so under 1% were retries |
| Wall time | about 71 minutes, 30 Nov 2026, 20:58–22:09 |
| VPN servers used | 33 in 5 countries; 27 ended dead (blocked or banned subnet), 4 retired, 2 still alive at the end |
| Server switch | 12–26 s, average 19 s, fully automatic |
| Requests from the home IP | none: every request is bound to the VPN tunnel address |

How fast each pause was, from [`stats/by_pause.csv`](stats/by_pause.csv):

| Pause between requests | Servers | Pages | Servers blocked | Pages before a block (avg) |
|---|---|---|---|---|
| 0.1 s | 5 | 903 | 2 | 360 |
| 0.2 s | 14 | 5,569 | 12 | 464 |
| 0.3 s | 2 | 133 | 1 | 133 |
| 0.4 s | 1 | 0 | 0 | — |

Most of the crawl ran at 0.2 s: about 460 pages per server before the site blocked it, which was the best
throughput once the cost of switching servers is counted. Per-server detail is in
[`stats/servers.csv`](stats/servers.csv) (server IPs shown to their /24 range, the level at which blocks were applied).

## Files

| File | What it does |
|---|---|
| [`crawl.py`](crawl.py) | The crawler: queue, pacing, block detection, server rotation, request log. Resumable at any point. |
| [`vpn.py`](vpn.py) | Drives the VPN Super app: reads its window with OCR, clicks through to an untried server, waits for the tunnel, checks the public IP. |
| [`tools/ocr.swift`](tools/ocr.swift) | Apple Vision text recognition on a screenshot; prints each text with its position. |
| [`tools/click.swift`](tools/click.swift), [`tools/scroll.swift`](tools/scroll.swift) | Synthetic mouse click and scroll (CoreGraphics events). |
| [`tools/rotate_vpn.sh`](tools/rotate_vpn.sh) | The first version: fixed click coordinates for London servers only. Kept to show where `vpn.py` started. |
| [`parse.py`](parse.py) | Saved HTML → one JSON record per company (BeautifulSoup). |
| [`load.py`](load.py) | JSON records → Postgres, in one transaction. |
| [`schema/schema.sql`](schema/schema.sql) | The database schema the loader fills. |
| [`schema/001_load_prep.sql`](schema/001_load_prep.sql) | Changes made before the first load: extra profile fields, per-business addresses. |
| `stats/` | Exported crawl statistics (per server, per pause). |

## How the crawler works

**The queue.** `data/crawl.db` (SQLite) holds every page with its status (`pending`, `done`, `missing`,
`error`), every server used, and one row per request: time, pause, outcome, HTTP status, latency. Pages are
shuffled, so a block never hits one alphabetical range. Ctrl+C at any time, run again and it resumes.

**Never from the home IP.** The home IP is set in `.env`. Before using a server the crawler reads the tunnel's
local address from the VPN app's settings file and asks ipify for the public IP *through that address*
(`curl --interface`). If it equals the home IP, the server is not used. Every request then goes through an httpx
client bound to the tunnel address (`local_address=`), so if the tunnel drops the request fails instead of
silently going out through the home connection.

**Telling a block from a broken page.** A response counts as a real page only if it has a `<title>` and the
company's code. A 404 means the profile no longer exists. A 5xx *with* a real page is a bug on that one page:
skip it, keep the server. Anything else is a suspected block, but one failure isn't enough: the crawler moves
that page to the end of the queue and tries the next one. Only two failures on two different pages in a row mark
the server dead. Early in the run 4 servers were retired as false alarms caused by single broken pages; the 5xx rule now handles that case.

**Choosing the pause.** The pause between requests climbs a ladder (0.1, 0.2, 0.3 … 2.0 s). A new server tries
the next step above any pause that got blocked before it delivered `SAFE_RUN` (300) pages. Once some pause has
proven safe, the crawler picks the one with the best real throughput:

```
pages per second = n / (n × (pause + latency) + rotation cost)
```

where *n* is how many pages a server delivers at that pause before being blocked, and rotation cost is the time
lost switching servers (at least 60 s, measured on the fly). It also checks the choice fits the server budget
(`IP_BUDGET`, 60 by default). The pause is re-evaluated every 300 pages.

**Banned subnets.** The directory blocks whole /24 ranges, not single IPs. If a new server's IP is in a subnet
that already had a dead server, it is marked dead without sending a request. Two such hits in a country and the
crawler leaves that country for good. 12 of the 33 servers ended this way.

## How the VPN driver works

VPN Super has no command line or API: it's an iOS app running on macOS. So `vpn.py` operates it the way a person
would:

1. **See.** `screencapture` the app's window, then run [`tools/ocr.swift`](tools/ocr.swift) (Apple Vision) to get
   every piece of text with its position.
2. **Understand the screen.** From the text it works out where it is: the main screen, the connection report, the
   server list, or an ad. It navigates to "Change location", scrolling to the top if needed and pressing Escape
   on pop-ups. In the list, country headers sit further left than server rows and have a "Delay:" line next to
   them; that's how it tells the two apart.
3. **Act.** It clicks the first server not tried yet in the current country, expanding the country if it's
   collapsed and scrolling down if the list continues. When a country runs out of servers, it collapses it and
   moves to the next one. **Russia and Switzerland are never used.**
4. **Check.** It waits until macOS reports the VPN connected (`scutil --nc status`), reads the tunnel address, and
   confirms the public IP is new and isn't the home IP. A server that fails to connect is logged and skipped; six
   in a row stops the crawl.

The first version, [`tools/rotate_vpn.sh`](tools/rotate_vpn.sh), clicked fixed coordinates and only knew the
London servers. Replacing coordinates with OCR is what made it work across countries, scrolling and pop-ups.

## Parse and load

`parse.py` reads each saved page and writes `data/parsed/companies.jsonl`: name, legal form and code, status,
founding date, size, director, accountant, activities (КВЕД codes, primary first), addresses split into region,
district and settlement, phones, emails, websites (typed: own site, Instagram, Facebook, Telegram, YouTube, other), opening hours per
weekday, keywords, tags, rating, reviews, branches, import and export countries. It prints a coverage report per
field.

`load.py` copies every record into temporary staging tables with Postgres COPY, then fills the real tables with
set-based SQL in one transaction: upsert businesses by `source_id`, replace each loaded business's child rows,
share phones, emails, websites and activity codes between businesses. `--dry-run` does everything and rolls back,
printing table counts before and after.

## Running it

Needs macOS (for the VPN driver), Python 3.11+, `httpx`, `beautifulsoup4`, `psycopg`, and VPN Super with
Accessibility and Screen Recording permission for the terminal.

```bash
cd tools && swiftc -O ocr.swift -o ocr && swiftc -O click.swift -o click && swiftc -O scroll.swift -o scroll && cd ..
echo "HOME_IP=<your public IP with the VPN off>" >> .env
python crawl.py --limit 50      # try a few pages first
python crawl.py                 # the full queue; Ctrl+C and rerun to resume
python crawl.py --report        # per-server and per-pause statistics
python parse.py                 # data/raw/paid/*.html -> data/parsed/companies.jsonl
python load.py --dry-run        # check counts, roll back
python load.py                  # load into DATABASE_URL
```

The scripts are unchanged from the working repo, so the `data/` paths refer to that layout. The source CSV and
everything under `data/` are not included: they hold company contacts and directors' names.

## Limits and what I'd change

- **Tied to one app and one OS.** The driver depends on VPN Super's layout and on macOS. A VPN with a command line
  (WireGuard, OpenVPN configs) or a proxy pool would replace `vpn.py` with a few lines.
- **The VPN's IP ranges are shared.** Most servers belong to a few providers' /24 ranges, so blocks spread across
  "different" servers; that is what the subnet rule works around.
- **One request at a time.** Fine for 6,600 pages in 71 minutes. Much larger crawls would want several tunnels in
  parallel.
