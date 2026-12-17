# Data analysis: the scraped company base

**Run on:** 2026-12-06, read-only.

**Sources:**
- Supabase `business_full` view and `business_clusters` / `cluster_labels`, clustering run `e5base_km25`.
- Local files from the website scanner: `docs/data/site_signals.jsonl` and `docs/data/design_lint.jsonl`.

**Script:** `research/scripts/data_analysis.py`. Its raw output is in `research/data_analysis_raw.md`.

Every number below comes from those two files or from the reachability query in §6.

## 1. Population

- **6,605 companies.** All are paid-profile entries on ua-region.com.ua, crawled in late Nov 2026.
- **Legal form.** The most common forms are:
  - ТОВ (LLC): 4,088
  - ПП: 367
  - ПрАТ: 290
  - КНП (municipal non-profit): 218
  - ФОП (sole proprietor): 210
  - АТ: 135
  - КП: 121
  - Missing: 1,001
- **Status.** 5,563 registered, 122 terminating, 147 terminated, 35 other, 738 missing.
- **Headcount.** Known for 2,831 companies (42.9%):

  | Band | Companies |
  |---|---|
  | 1–9 | 654 |
  | 10–49 | 841 |
  | 50–249 | 664 |
  | 250–999 | 409 |
  | 1000+ | 263 |

  Most known companies are SMEs. The 1000+ tail is mostly utilities, food manufacturers and public bodies.

## 2. Industry clusters (k-means, k = 25, on multilingual-e5-base description embeddings)

| # | Cluster (LLM-named, reviewed 2026-12-01) | Companies | % | Median headcount | With email | With website |
|---|---|---|---|---|---|---|
| 19 | B2B wholesalers and service providers | 445 | 6.7 | 16 | 96% | 96% |
| 10 | Private health clinics and centres | 420 | 6.4 | 31.5 | 85% | 90% |
| 8 | Public services and media | 395 | 6.0 | 44 | 92% | 86% |
| 11 | Food and beverage manufacturers | 373 | 5.6 | 287 | 91% | 93% |
| 16 | Manufacturing B2B | 373 | 5.6 | 87.5 | 91% | 88% |
| 17 | Manufacturing (smaller) | 368 | 5.6 | 29.5 | 93% | 95% |
| 15 | IT and business solutions | 353 | 5.3 | 14 | 96% | 97% |
| 18 | Logistics and automotive supply | 350 | 5.3 | 57 | 92% | 91% |
| 7 | Agricultural machinery and supplies | 348 | 5.3 | 70 | 91% | 87% |
| 5 | Wholesale and industrial | 302 | 4.6 | 20 | 95% | 93% |
| 12 | Retail and wholesale brands, online stores | 298 | 4.5 | 128 | 86% | 92% |
| 24 | Educational institutions | 262 | 4.0 | 283 | 94% | 93% |
| 0 | Real estate development and services | 252 | 3.8 | 21 | 87% | 88% |
| 4 | Public hospitals | 250 | 3.8 | 450 | 93% | 74% |
| 2 | Legal and accounting services | 234 | 3.5 | 10 | 95% | 89% |
| 20 | Tourism and hospitality | 233 | 3.5 | 50 | 85% | 81% |
| 13 | Pharmaceutical manufacturers and wholesalers | 217 | 3.3 | 146 | 90% | 96% |
| 14 | Energy providers and services | 203 | 3.1 | 91 | 99% | 95% |
| 6 | Telecom providers | 201 | 3.0 | 18 | 97% | 98% |
| 23 | Gas and energy sector | 154 | 2.3 | 70 | 87% | 79% |
| 1 | Financial services | 151 | 2.3 | 87 | 95% | 97% |
| 3 | Dental clinics | 129 | 2.0 | 13 | 83% | 88% |
| 21 | Wholesale and manufacturing (sparse profiles) | 115 | 1.7 | 43 | 66% | 68% |
| 22 | Insurance | 108 | 1.6 | 69.5 | 91% | 95% |
| 9 | Water utilities | 71 | 1.1 | 631.5 | 96% | 92% |

Notes:
- The B2B/B2C and offer-class labels come from a 7B local model. They are rough; for example, it labelled #12 as "B, C".
- The focus decision of 2026-12-01 uses clusters 3, 10, 20, 0, 12, 19, 2 and 22.

## 3. Field coverage (what the message generator can use)

| Field | Filled | Use in outreach |
|---|---|---|
| name | 100% | Company name in subject/opener |
| activities_text (what the company does) | 99.7%, median 154 words (IQR 49–223) | Main personalisation source |
| about_text | 50.6%, median 95 words | Second personalisation source |
| any description text | 99.9% | Every company can get a content-based opener |
| phones | 99.5% | Not used for email |
| primary_kved / kved (activity codes) | 97.3% | Segment check |
| head_name (director's name) | 97.2% | Greeting by name |
| head_role | 59.7% (mostly "директор") | Greeting by role |
| logo_url | 95.2% | Not used |
| emails | 91.1% | Recipient |
| home_website | 90.1% | Site scan and site-based observation |
| hours | 51.6% | "After hours" angle for booking businesses |
| headcount | 42.9% | Size band and offer choice |
| founded_year | 35.5% | Optional |
| keywords | 31.8% | Optional |
| reviews | 0% (`reviews_count` is 0 everywhere; the table is empty) | **Unavailable** |
| rating, plan tier, trade marks, branches | under 7% | Not usable at scale |

## 4. Email addresses (deliverability and personalisation)

- **Coverage.** 6,019 companies (91.1%) have at least one address. There are 6,578 addresses, with a median of 1 per company.
- **Role-based addresses.** 42.8% of addresses are role-based (info@, office@, sales@ …). These reach a shared inbox, not the director whose name we have.
- **Recipient mailbox providers, by address domain:**
  - gmail.com: 19.9%
  - Ukrainian freemail (ukr.net, i.ua, meta.ua …): 13.4%
  - Outlook consumer: 0.1%
  - Company domains: 66.5% of addresses. Their mail host (Google Workspace, Microsoft 365, local hosting) is **unknown** without MX lookups (a possible next step).
  - Overall freemail: 33.5% of addresses.
- **Own domain.** 49.3% of addresses are on the company's own website domain.
- **Implication.** Gmail's rules apply directly to at least 20% of recipients, and to more once Workspace-hosted company domains are counted. ukr.net is the second-largest single mailbox provider, and none of the sources read covers its filtering.

## 5. Website signals (local scan of focus clusters only)

1,919 sites scanned; 1,673 loaded OK (87.2%). Sites that blocked the scanner count as "not scanned", never as "no chatbot".

| # | Segment | Scanned OK | Chat widget | Call-back widget | Messenger links | Booking system | "Book" CTA | Lead form | Cart |
|---|---|---|---|---|---|---|---|---|---|
| 3 | Dental | 102 | 9% | 34% | 38% | 6% | 52% | 58% | 4% |
| 10 | Private clinics | 334 | 12% | 44% | 47% | 4% | 60% | 61% | 5% |
| 20 | Tourism | 176 | 10% | 14% | 38% | 11% | 31% | 34% | 3% |
| 0 | Real estate | 187 | 13% | 27% | 33% | 1% | 2% | 49% | 2% |
| 12 | Retail | 225 | 8% | 13% | 51% | 1% | 7% | 33% | 32% |
| 19 | B2B wholesale | 368 | 11% | 25% | 35% | 1% | 1% | 49% | 24% |
| 2 | Legal | 198 | 8% | 12% | 38% | 1% | 8% | 58% | 1% |
| 22 | Insurance | 83 | 10% | 19% | 37% | 1% | 1% | 52% | 1% |

- **Language.** Site languages are mostly Ukrainian (`uk` / `uk-UA`, 1,135 sites), then Russian (174) and English (72).
- **Design rule check.** 133 sites were rule-checked. Median score 69/100; dental is lowest at a median of 60.5 across 14 sites.
- **Implication.** About 9 in 10 focus companies show no chat widget, and most booking businesses ask visitors to book but have no booking system. That gap is a concrete, checkable observation that an opener can state for each company.

## 6. Reachable pool

Definition of reachable: has an email, is not terminated or terminating, and is not a public or municipal legal form (КНП, КП, ДП, ДУ, КЗ, КУ, ГО, ОСББ).

- **All clusters:** 5,455 of 6,605 are reachable.
- **Focus clusters:** 1,771 reachable:

  | # | Segment | Companies | Reachable |
  |---|---|---|---|
  | 3 | Dental | 129 | 79 |
  | 10 | Private clinics | 420 | 338 |
  | 20 | Tourism | 233 | 184 |
  | 0 | Real estate | 252 | 203 |
  | 12 | Retail | 298 | 249 |
  | 19 | B2B wholesale | 445 | 416 |
  | 2 | Legal | 234 | 214 |
  | 22 | Insurance | 108 | 88 |

- **Dental loses 39% of its companies.** Many are municipal dental polyclinics (КНП).

## 7. Gaps and caveats

- **No outcome data.** Nobody has been contacted, so every performance number in the paper must come from external benchmarks plus stated adjustments.
- **Clusters are noisy.** The k-means labels are approximate; for example, #21 is a mix of sparse profiles.
- **Directory data may be stale.** `source_updated_on` varies by company. Addresses taken from a directory will bounce at some unknown rate, so expect a bounce rate above zero and verify addresses before sending.
- **Website signals are incomplete.** They cover only the 8 focus clusters, and only the homepage.
