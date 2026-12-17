# analysis: who to contact first, and what to say

With 6,605 company profiles loaded, the question was not "what's interesting in this data" but **who do we
contact first, and with which offer**. Nobody had been contacted yet, so there was no outcome data to learn
from. This folder holds the work that answered it with what we did have: the companies' own descriptions and
their websites.

## The decision it produced

On 1 Dec 2026 the first wave was narrowed to **8 of 25 segments**, in priority order:

| # | Segment | Why | Reachable companies |
|---|---|---|---|
| 3 | Dental clinics | Appointment-driven, high ticket; top priority | 79 |
| 10 | Private health clinics | Booking-driven, compete for patients | 338 |
| 20 | Tourism and hospitality | Booking and enquiry-driven | 184 |
| 0 | Real estate | High-value leads, enquiry forms | 203 |
| 12 | Retail and online shops | Catalogue, search, product questions | 249 |
| 19 | B2B wholesale | A sales process to support | 416 |
| 2 | Legal and accounting | Document-heavy work, client intake | 214 |
| 22 | Insurance | Lead intake, documents | 88 |

**1,771 reachable companies** in total: with an email, not closed or closing, and not a public or municipal body.
Left out on purpose: public hospitals (cluster 4: municipal, buy through tenders), councils, schools and
utilities, and IT and marketing agencies (cluster 15: mostly competitors).

## How

### 1. Segments from descriptions, not activity codes

Activity codes (КВЕД) are coarse and often wrong for what a company really does. Instead, each company gets one
embedding from its name, main activity code, description, "about" text and keywords (multilingual-e5-base, up to
400 words). Then:

- **k-means, k = 25** is the main segmentation: every company gets a segment. k was chosen from a sweep of
  silhouette scores (low for every method, as usual with overlapping text) and agreement with the activity-code
  divisions, used only as a reference, since the point was to find groups the codes miss.
- **Ward** clustering gave nearly the same groups; **HDBSCAN** on a 10-d UMAP projection found tighter niches but
  left about 20% unassigned. Both are kept as alternatives.
- A local model (qwen2.5 7B via Ollama) named each cluster from 15 sample companies and guessed its business
  model. The names were reviewed by hand; the model's guesses about offer type were too rough to use.
- The notebook also samples 10 websites per cluster, which is how the final choice was made: by looking at what
  the businesses actually are.

Everything computed (embeddings, cluster assignments, names, sweeps) is stored in Supabase, so the notebook
loads results instead of recomputing them.

### 2. What their websites already have

[`site_signals.py`](site_signals.py) opens each homepage in headless Chromium, waits for late-loading widgets
and records:

- **chat widgets**, recognised by vendor (Jivo, Tawk, Tidio, Bitrix24, Binotel and others) from scripts, iframes
  and network requests, and messenger links;
- **booking systems** (Doc.ua, Helsi, Altegio, hotel booking engines, Calendly …);
- **calls to action**, counted only in clickable elements ("записатися", "замовити дзвінок"): a phone number in
  the footer doesn't count;
- **lead forms**, excluding search and newsletter forms; shop signals; the site platform.

A site that blocks the scanner is recorded as "not scanned", never as "has no chat". 1,919 sites in the focus
segments were scanned and 1,673 loaded:

| # | Segment | Sites | Chat widget | Booking system | "Book" button | Lead form |
|---|---|---|---|---|---|---|
| 3 | Dental | 102 | 9% | 6% | 52% | 58% |
| 10 | Private clinics | 334 | 12% | 4% | 60% | 61% |
| 20 | Tourism | 176 | 10% | 11% | 31% | 34% |
| 0 | Real estate | 187 | 13% | 1% | 2% | 49% |
| 12 | Retail | 225 | 8% | 1% | 7% | 33% |
| 19 | B2B wholesale | 368 | 11% | 1% | 1% | 49% |
| 2 | Legal | 198 | 8% | 1% | 8% | 58% |
| 22 | Insurance | 83 | 10% | 1% | 1% | 52% |

About 9 in 10 have no chat widget, and most booking businesses ask visitors to book without a booking system.
That made the gap concrete enough to build an offer around. The outreach agent's first step reuses these signals.

[`design_batch.py`](design_batch.py) ran a separate landing-page critic (the "design agent", written by another
member of the team and not included here) on a sample of the same sites: median score 69/100 across 133 sites. It was
left out of the outreach: the emails deliberately don't comment on how a site looks, only on what a customer
can and can't do there.

### 3. What the data can support

[`data_analysis.py`](data_analysis.py) is a read-only descriptive pass over the database and the scan results.
Its write-up is [`results/data_analysis.md`](results/data_analysis.md). The findings that shaped the outreach:

- **The profiles are rich enough to personalise from:** 99.9% have description text, 97% the director's name,
  91% an email, 90% a website. Reviews are empty everywhere and rating is under 7%, so neither is used.
- **42.8% of addresses are role-based** (info@, office@): they reach a shared inbox, not the director we greet.
- **Who hosts the mail:** about 20% Gmail, 13% Ukrainian freemail (ukr.net, i.ua …), the rest company domains of
  unknown hosting. Gmail's sender rules apply to at least a fifth of recipients.
- **Dental loses 39% of its companies** to the reachability filter: many are municipal clinics.

## Files

| File | What it is |
|---|---|
| [`clustering.ipynb`](clustering.ipynb) | Embeddings, cluster sweep, k-means / Ward / HDBSCAN, cluster names, website samples, the focus decision, maps. Outputs cleared: they show company data. |
| [`store.py`](store.py) | Reads and writes the analysis tables in Supabase (embeddings via pgvector). |
| [`site_signals.py`](site_signals.py) | The website scan described above. Resumable. |
| [`design_batch.py`](design_batch.py) | Runs the external design critic on a sample per segment. |
| [`data_analysis.py`](data_analysis.py) | The descriptive pass; every query in a read-only transaction. |
| [`sql/analysis_tables.sql`](sql/analysis_tables.sql) | Tables for embeddings, cluster runs, cluster names and stored artefacts. |
| [`sql/business_full.sql`](sql/business_full.sql) | One view with a row per business and its related data as lists; obeys row-level security. |
| [`results/cluster_names_km25.json`](results/cluster_names_km25.json) | The 25 cluster names and the model's rough labels. |
| [`results/data_analysis.md`](results/data_analysis.md) | The full descriptive write-up. |
| [`planning-notes.md`](planning-notes.md) | The plan written before any of this: phases, offer classes, fit score, trial batch. Internal business notes (competitors, delivery, people) removed. |

## Running it

```bash
pip install -r requirements.txt        # enough to run the notebook against stored results
jupyter notebook clustering.ipynb      # set RECOMPUTE = True to recompute (needs sentence-transformers, umap-learn, Ollama)
python site_signals.py --clusters 3 10 20 0 12 19 2 22 --workers 6
python data_analysis.py > data_analysis_raw.md
```

Needs `DATABASE_URL` in `.env`. The scripts are unchanged from the working repo, so their data paths refer to
that layout; the scan outputs themselves are not included because they list companies' sites and contacts.

## Limits

- **Clusters are approximate.** Cluster 21 is a mix of sparse profiles, and the automatic names needed fixing.
- **One page per site.** The scan reads homepages only, so a chat widget installed only on inner pages is missed.
  The outreach agent later walks the whole site for each business it contacts.
- **No outcome data yet.** The segment choice is a hypothesis; the first sends are meant to test it, segment by
  segment.
