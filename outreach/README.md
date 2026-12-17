# Outreach bot

Writes a personal cold email to a small business about what its customers miss on its website, with a link to a
live demo of an AI assistant fixing exactly that. A person approves every email before it is sent, then the bot
tracks what happens: demo-page visits, replies and booked calls.

## How it works

```
prospect ──► scout ──► synthesis ──► email ──► demo ──► review ──► publish + send ──► visits, replies ──► analytics
            browser    2–3 issues    write,    page     (you)      demo page at        recorded in the
            + models   that matter   check,    data                /demo/<token>;      local database
                                     judge ×3                      Gmail API
```

1. **Scout** (`scout.py`, `browser.py`). A headless browser opens the site. A model decides whether the business
   is a fit, then sets 3–4 goals a real customer would have ("find the price of X", "book a visit"). For each goal
   a navigator walks the site like a first-time visitor, clicking links and really clicking buttons and drop-downs
   to see what they do. Every page reached is audited once for what a customer would miss there; quotes are
   checked against the page text in code.
2. **Synthesis** (`synthesis.py`). Weighs all walks and page audits into the 2–3 issues that matter, the angle,
   and a plan for the demo.
3. **Email** (`writer.py`). Written in Ukrainian from the synthesis only. Code checks the rules it can check for
   certain (length, bold phrases, no dashes, no prices or staff names, the demo link exactly once), then a judge
   scores a rubric (`prompts/judge.md`). Pass or fail is decided in code from the hard criteria. Up to 3 tries with
   the feedback; after that the draft is kept, marked failed, for a person to edit.
4. **Demo** (`demo.py`). The data for the prospect's own demo page: what we noticed and how the assistant solves
   it, a chat that plays those moments on the business's real data, and a calculator. Code checks every quoted
   price and every "from your site" number against the site's facts.
5. **Review** (`review.py`, `python -m outreach review`). A local page where you read each email next to its
   demo, comment, edit, approve, reject, and send. Every decision is stored and never overwritten. Approving
   publishes the demo; sending is a separate step.
6. **After sending**. The same server serves each demo page at `/demo/<token>` and writes what the visitor does
   (visits, time on page, chat progress, calculator changes, booking clicks, bookings) straight into the local
   database; `inbox.py` matches replies to prospects by Gmail thread, then known address, then domain.
   `/analytics` shows the funnel by cluster.

Every model call is logged with its real cost (`data/runs/<run>/calls.jsonl`); a run stops at a spend cap. All
stages run on Claude Haiku; tiers and models are set per stage in `config.yaml`.

## Safety rules, enforced in code

- **Never from the home IP.** The browser checks the public IP before its first request and every 10 after, and
  stops the run if it matches `HOME_IP` or cannot be checked. Run with the VPN on.
- **Never acts on a business's site.** The browser only sends GET, HEAD and OPTIONS requests, so it cannot
  submit a form; buttons that would send, pay, subscribe or request a call are never clicked.
- **Nothing is sent without approval.** A real send needs an approved prospect, a signature name, and stays
  under `email.daily_cap` sends per 24 hours. Every email ends with an opt-out line.
- **Demo links can't be guessed.** Each demo has a random token, never the source id, and can be switched off.

## Layout

```
outreach/
  sources.py     where prospects come from (one loader per source; today the business directory export)
  browser.py     page reading, real clicks, the home-IP guard        signals.py  what a site already has
  scout.py       fit gate, goals, walks, page audits
  synthesis.py   the 2–3 issues that matter
  writer.py      email: write, code checks, judge, retries
  demo.py        demo page data
  pipeline.py    one prospect end to end; parallel runs
  db.py          the local SQLite database (data/outreach.db)
  publish.py     demos online at /demo/<token> (publish, switch off/on), visitor events and bookings stored
  mail.py        Gmail API: sign-in, compose, send        inbox.py   reply matching
  review.py      the review page, analytics and the demo pages (static/ holds their HTML, CSS and JS)
  report.py      a run's walk report
  llm.py         the one model-call function        config.py   paths, settings, secrets
prompts/         one system prompt per stage
config.yaml      models per stage, prices, limits, sender, demo link base
tests/           the code-only rules
data/            prospects, runs and the database (not committed)
secrets/         Gmail OAuth files (not committed)
```

## The demo page

Every email links to a page built for that one business: `<site.public>/demo/<token>`
([`static/demo.html`](outreach/static/demo.html), [`demo.js`](outreach/static/demo.js)). It is served by the
review server from the local database, so in this folder the link is `http://127.0.0.1:8040/demo/<token>`.

| Block | Content |
|---|---|
| What we noticed | 2–3 issues. Each says what a customer runs into (as our opinion, neutral), how the assistant handles it, and what that saves. |
| The chat | One continuous conversation of 16–18 messages with one customer on the business's real data: questions, follow-ups, an honest "the site doesn't say" where it doesn't, at least one scene after closing time, and the customer leaving their contact near the end. Played slowly enough that every message can be read, with the booking card it fills and the table it writes to. |
| The calculator | Four results on top (staff hours saved, their cost, enquiries answered out of hours, possible extra revenue), then the inputs, each editable. Numbers taken from their site are tagged as such; the rest are our stated assumptions, explained in one fold-out. The formulas are fixed in code, never written by a model. |
| Preparation | One line: we take care of everything from data to integration, adapted to their needs. |
| Booking | A short form (name, email, a convenient time) to book a call. |

**Who can open it.** The page's data comes from `GET /api/demo/<token>`. A demo is online once the prospect is
approved (approving "publishes" it), while it is switched on (`python -m outreach off 7` / `on 7`, or the button
on the review page) and until it expires; otherwise the page shows "Демо не знайдено". The token is random
(12 characters) and the response replaces the data's internal id with it, so a business's directory number is
never sent out. The page is `noindex`. The review page's own links add `?preview`, which shows any demo, published
or not, and records nothing.

**What is tracked.** No cookies: the token says which business the page is for, and a random id per tab tells
visits apart. Events are sent to `POST /api/demo/event` and stored in the `events` table.

| Event | When | Data |
|---|---|---|
| `open` | the page loads | screen width, phone or desktop, language, referrer |
| `beat` | every 15 s while the tab is in view | seconds in view, how far down, chat step reached |
| `section` | a block comes into view the first time | which block |
| `calc` | a calculator number changes | which field, from what, to what |
| `toggle` | a fold-out opens or closes | which one |
| `click` | a button or link | its text, which block, chat step |
| `leave` | the tab is hidden or closed | total seconds in view |
| `booking` | the booking form is sent | name, email, time; recorded by the server, not the browser |

Safeguards: events use `sendBeacon`, so the last one survives closing the tab. A link scanner runs no
JavaScript, so it can fetch the page but never reports a visit. The server stores events only for demos that are
online, and refuses booking events from the browser, unknown kinds, bodies over 4 KB and more than 600 events per
visit. A booking's email is added to the prospect's contacts, so a reply from that address is matched too.

## Setup

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
cp .env.example .env                     # CLAUDE_API_KEY, HOME_IP
# put the prospect list at data/candidates.json
# set email.from in config.yaml, put the Google OAuth client (Desktop app) at secrets/gmail_client.json, then:
.venv/bin/python -m outreach gmail auth  # sign in once as the sending address
```

## Use

```sh
.venv/bin/python -m outreach run --new 5       # build 5 new prospects (VPN on): emails + demos, pending review
.venv/bin/python -m outreach review            # http://127.0.0.1:8040: review, approve, send, analytics, demo pages
.venv/bin/python -m outreach inbox             # new replies, matched to prospects
.venv/bin/python -m outreach off 7             # take prospect 7's demo offline (on 7: back)
.venv/bin/python -m pytest                     # code-only tests
```
