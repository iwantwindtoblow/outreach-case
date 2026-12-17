# research: what cold email can be expected to do, before sending any

Before building the agent, I wanted to know what "good" looks like for cold email to Ukrainian SMEs, what results
are realistic for our 1,771 reachable companies, and what the system would cost. The answer is a sourced paper:
[`outreach_paper.md`](outreach_paper.md), also as a [PDF](outreach_paper.pdf).

## What the paper finds

- **Reply rate means four different things.** Published figures run from 0.59% to 10.7%. Most of the spread is
  units: per email, per contact, per recipient of a sequence, or a median across campaigns. The paper converts every
  benchmark to "replies per recipient".
- **The large datasets agree on how to write and send:** small campaigns, low daily volume per mailbox, two or
  three follow-ups, short bodies with one call to action, personalisation built on facts about the company, no
  open tracking. Controlled studies of email surveys point the same way on length, personalisation and reminders.
- **Expected results for the focus pool:** about 0.6% (low), 3.0% (base) and 10.7% (high) of recipients replying
  to a three-email sequence. That is roughly 10, 53 or 190 replies from 1,771 companies. How many of those become
  calls and paying clients is unknown; the paper says so instead of guessing.
- **Cost:** about $0.04 per recipient before human review, about $0.21 with one minute of review. Break-even
  depends mostly on two unknowns, the close rate after a reply and review time, so it is given as a formula and a
  grid.
- **System design:** a fixed workflow rather than an autonomous agent, a person approving every draft, a sending
  domain separate from the main one, and a per-recipient token so visits, replies and bookings can be joined back
  to the email that caused them. The outreach agent follows this design.
- **What to measure, and how carefully:** with a few hundred sends per segment, only large differences can be
  detected. §6 sets the minimum sample sizes and the rules for not over-reading small numbers.

The paper also works through three real companies from the directory (a dental clinic, a private clinic, a B2B
wholesaler): inputs, decisions and the resulting emails. Their contact details are masked and directors' names
reduced to initials.

## How it was made trustworthy

- **Every source is in the ledger.** [`source_ledger.md`](source_ledger.md) lists 75 sources with a tier and a read
  status: 41 read in full, 26 in part (the parts read are listed), 8 unavailable and therefore not cited.
  - **A**: peer-reviewed or controlled studies;
  - **B**: large vendor datasets (correlational, so weighted for structure, not causation);
  - **C**: primary sources such as Gmail's and Outlook's sender rules and RFCs.
- **Citations are checked by a script.** The paper is written in [`paper_src.md`](paper_src.md) with source tags;
  [`scripts/build_paper.py`](scripts/build_paper.py) numbers them, builds the reference list and fails if a cited
  source isn't in the ledger as read.
- **Every computed number comes from one script.** [`scripts/paper_numbers.py`](scripts/paper_numbers.py) takes
  the benchmark inputs (each tagged with its source), the assumptions (each marked `ASSUMPTION` and listed in the
  paper's table) and per-segment shares from the database, read-only. It prints
  [`paper_numbers.md`](paper_numbers.md) and draws the figures.
- **The worked examples were checked like real emails.** [`scripts/lint_drafts.py`](scripts/lint_drafts.py) runs
  the same deterministic checks the system design specifies: length, links, questions, prices.

## Files

| File | What it is |
|---|---|
| [`outreach_paper.md`](outreach_paper.md), [`.pdf`](outreach_paper.pdf) | The paper. |
| [`paper_src.md`](paper_src.md) | Its source, with `[S#]` tags. |
| [`outline.md`](outline.md) | The outline agreed before drafting. |
| [`reading_list.md`](reading_list.md) | The starting reading list, with IDs. |
| [`source_ledger.md`](source_ledger.md) | Every source: tier, read status, what was taken from it. |
| [`paper_numbers.md`](paper_numbers.md) | Output of the numbers script. |
| [`company_context.md`](company_context.md) | What the agency sells and where outreach lands, from its website's code; generalised for this case (no prices, cases, team or infrastructure). |
| [`figures/`](figures/) | Benchmarks, follow-ups, expected replies, break-even, reachable pool. |
| [`paper_tex/`](paper_tex/) | LaTeX preamble, pandoc filter and TikZ diagrams for the PDF. |
| `scripts/` | Build, numbers and lint scripts described above. |

## Building it

```bash
python scripts/paper_numbers.py     # numbers + figures (needs DATABASE_URL for segment shares)
python scripts/build_paper.py       # paper_src.md -> outreach_paper.md
python scripts/build_latex.py       # -> PDF via pandoc + tectonic
```

The scripts are unchanged from the working repo, so their paths refer to that layout. The full texts of the
sources were extracted locally for reading and are not included: they belong to their authors; the ledger links
to each one.

## How it held up

Written on 6 Dec 2026, before the agent existed. Most of it carried over directly: the human approval step, the
token per recipient, the daily cap, small batches. Two things changed once real sites were in front of the agent.
The paper's first email had no link; the agent's emails link to a personal demo page instead, because the demo is
the evidence. And facts now come from walking the site as a customer, not from the directory entry and a homepage
scan.
