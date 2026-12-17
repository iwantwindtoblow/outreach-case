# Automated client outreach: from a business directory to a personal email with a live demo

A complete outreach system built for a small automation agency, AlexGPT, which sells AI assistants to small and
medium Ukrainian businesses. It starts from nothing but a public business directory and ends with a personal email
to one business, written from what a simulated customer actually ran into on that business's website, with a link
to a personal demo of an assistant that fixes exactly those moments. A person approves every email. After sending, the
system tracks what happens: visits to the demo page, how far the visitor got, replies and booked calls.

It has been used for real: **on 15 December 2026 the first 7 emails were sent** to businesses from the directory.

## The system at a glance

```
 ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────────────────────────────────┐
 │ 1. scrape    │──►│ 2. analysis  │──►│ 3. research  │──►│ 4. pilot: hand-made emails, graded by a  │
 │ 6,605 company│   │ 25 segments, │   │ what works in│   │    person → a written rubric             │
 │ profiles     │   │ 8 chosen;    │   │ cold email;  │   └──────────────────┬───────────────────────┘
 │ via rotating │   │ scan of 1,919│   │ expected     │                      ▼
 │ VPN servers  │   │ websites     │   │ results, cost│   ┌──────────────────────────────────────────┐
 └──────────────┘   └──────────────┘   └──────────────┘   │ 5. outreach agent, per business:          │
                                                          │  browse the site as a customer → find the │
                                                          │  2–3 gaps → write email (code checks +    │
                                                          │  judge, 3 tries) → build demo data        │
                                                          │  → human review → publish demo + send     │
                                                          └──────────────────┬───────────────────────┘
                                                                             ▼
                                                          ┌──────────────────────────────────────────┐
                                                          │ 6. demo page: /demo/<token>, served by    │
                                                          │  the review server; tracks visits, chat   │
                                                          │  progress, calculator edits, bookings     │
                                                          │  → straight into the local database      │
                                                          └──────────────────────────────────────────┘
```

| Folder | What it is | Headline result |
|---|---|---|
| [`scrape/`](scrape/) | Crawler for the directory, a driver that operates a GUI-only VPN app through screenshots and OCR to rotate servers, the parser and the Postgres loader | 6,605 of 6,614 profiles in about 71 minutes over 33 VPN servers, never from the home IP |
| [`analysis/`](analysis/) | Embeddings and clustering of the companies, a scan of their websites for chat widgets, booking and calls to action, the reachable pool | 25 segments, 8 chosen for outreach, 1,771 reachable companies; about 9 in 10 have no chat widget |
| [`research/`](research/) | A sourced paper on cold email: benchmarks, message rules, expected reply rates, cost and break-even, analytics plan | ~0.6% / 3% / 10.7% reply-rate range for the focus pool; ~$0.04 per recipient before review |
| [`pilot/`](pilot/) | A 20-business pilot: the best emails a strong model could write by hand, a grading app, the person's grades turned into a rubric | All first drafts failed review; the failures became the hard rules the agent is judged by |
| [`outreach/`](outreach/) | The agent itself, a standalone Python package: customer simulation, email loop, demo data, review page, the personal demo pages and their tracking, Gmail sending, reply matching, analytics | About $0.02–0.05 per business on Claude Haiku; 7 emails sent, 0 bounces so far; demo links unguessable, switchable off, tracked |

Each folder has its own README with the design, the decisions, the numbers and how to run it.

## How one email is made

1. **Pick.** Businesses never contacted before, spread across the 8 focus segments.
2. **Visit the site as a customer.** A headless browser opens the site. A model decides whether the business is
   a fit and sets 3–4 goals its customers would have ("find the price of a consultation", "book a visit"). For
   each goal a navigator walks the site page by page and really clicks buttons and drop-downs. Every page reached
   is audited once for what a customer would miss there. Quotes are checked against the page text in code.
3. **Decide what matters.** A synthesis step weighs every walk and audit into the 2–3 gaps worth an email.
4. **Write and check.** The email is written in Ukrainian from the synthesis only. Code enforces what it can
   check for certain (length, bold phrases, no dashes, no prices or staff names, exactly one demo link). A judge
   model scores the rubric from the pilot; pass or fail is decided in code from the hard criteria. Up to 3 tries
   with the feedback, then the draft is marked failed for a person to edit.
5. **Build the demo.** The demo page data: what we noticed, how the assistant handles it, a chat that plays
   those moments on the business's own data, and a calculator of time and money saved. Every quoted price and
   every "from your site" number is checked against the site's facts.
6. **Review.** A local page shows each email next to its demo and the agent's walk report. The reviewer comments,
   edits, approves or rejects; every decision is stored. Approving publishes the demo at its link; sending is a
   separate button.
7. **Send and follow.** Gmail API, at most 10 a day, opt-out line in every email. The demo page records what the
   visitor does straight into the local database; replies are matched to the business by thread, known address
   or domain.

## Design decisions worth discussing

- **A fixed workflow with agentic steps, not an autonomous agent.** The order of stages is code; models make the
  judgements inside them (where to click, which gap matters, how to say it). Every stage's output is saved, so a
  bad email can be traced to the step that caused it.
- **Evidence over templates.** A "{company}, I saw your site" template was rejected in the pilot. The email may
  only say what the walk found, and the demo is built on the business's real data.
- **Quality first, then cost.** The pilot set the ceiling with a strong model and a person's grades; the agent
  then had to match that rubric on the cheapest model. Escalating failed emails to a bigger model was tried and
  removed: many failures turned out to be wrong checks in our own code, and an escalated business cost 3–6 times more.
- **Code decides what code can decide.** Word counts, link counts, quoted prices, staff names and quote
  verification are rules, not prompts. The judge's own "overall pass" is ignored; the verdict is computed from
  its per-criterion answers, after it was caught passing emails that failed hard criteria.
- **A person approves every send.** The volume is small on purpose (the research says small batches from a warm
  mailbox), and an unreviewed cold email under the company's name is not worth the risk.
- **Safety in code, not in prompts.** The crawler and the browser refuse to send a request from the home IP. The
  browser can only send GET requests, so it can never submit a form on a real business's site, and it never
  clicks buttons that would send, pay or request a call. Demo links are random tokens and can be switched off.

## Results so far

- **Data:** 6,605 company profiles; 91% with an email, 90% with a website; 5,455 reachable after removing
  public bodies and closed companies, 1,771 in the 8 focus segments.
- **Pipeline cost:** about $0.02–0.05 per business with an email, all on Claude Haiku; a site that blocks the
  browser costs nothing.
- **Sent:** 7 emails on 15 Dec 2026, 0 bounces so far; demo-page visits are being recorded. With this few sends no
  conclusion can be drawn about reply rates yet; the research explains how many are needed (§4, §6).
- **Known weak spots:** about 2 in 5 sites in the last batch block headless browsers; the judge has not yet been
  calibrated against a larger set of human grades; Telegram replies are linked by hand.

## What is not in this folder, and why

- **Data.** The scraped profiles, website scans, run outputs and the outreach database hold business contacts and
  directors' names. They stay on the machine that produced them. Aggregate results are in each README and in
  `analysis/results/`.
- **Secrets.** API keys, database URLs and the Gmail sign-in go in `.env` / `secrets/`, never in the repo.
- **Third-party texts.** The full texts of the papers the research cites are not included; `research/source_ledger.md`
  lists every source.
- **The agency's website.** When the emails were sent, the demo pages ran on the agency's own website. Here
  the same pages, from the same data, are served by the local review server instead, so the folder runs on its
  own and points to nothing of the agency's.
- **Code by other people.** See Credits.

## Credits

- The landing-page design critic that `analysis/design_batch.py` runs ("design agent") was written by another
  member of the agency's team and is not included.
- The demo page's chat format (a Telegram-style conversation with the booking card it fills and the table it
  writes to) follows a chat player built with other members of the team for the agency's website. The player in
  `outreach/outreach/static/demo.js` is a simplified re-implementation of it for running locally.
