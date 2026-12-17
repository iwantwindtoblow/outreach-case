# Source ledger

Read on 2026-12-06. IDs match `research/reading_list.md`. Extracted full texts are in `research/fulltext/` (PDF → text with `pdftotext`).

**Tiers used in the paper:**
- **A**: peer-reviewed or controlled study.
- **B**: large-sample vendor data (correlational).
- **C**: primary sources: mailbox-provider sender rules, RFCs, official product or API docs, and vendors' own descriptions of their products.

Practitioner commentary is marked C*; it is cited only for definitions or qualitative points, never for numbers.

**Read status:**
- **full**: the whole text was read.
- **partial**: the parts listed were read.
- **unavailable**: the source is not cited.

Only sources marked full or partial may be cited.

**Claim checks:** "Claim check" compares the bracketed claim in the original reading list with what the source actually says. ✗ means the claim does not match the source, and the source wins.

---

## 1. Cold outreach email

| ID | Source | Tier | Status | Key numbers (location) |
|---|---|---|---|---|
| S1 | Sahni, Wheeler & Chintagunta 2018, *Marketing Science* 37(2):236–258 | A | partial (journal and 2016 working-paper abstracts; publisher 403, WP PDF 404) | Randomised field experiments, three companies, emails "sent to millions". Recipient's name in subject: opens +20% (9.05%→10.80%); sales leads +31% (0.39%→0.51%); unsubscribes −17% (1.2%→1.0%) (abstract). **B2C marketing email, not cold B2B.** |
| S2 | Edwards et al., Cochrane MR000008 (pub5, 2023) | A | unavailable (Wiley 403). The 2009 version (pub4, = S67) was read in full instead; cite S67. | n/a |
| S3 | Kong et al., "Multi-Objective Personalization in Multi-Stakeholder Organizational Bulk E-mail", CSCW 2022 (arXiv 2302.11156) | A | partial (HTML §1–4 verbatim; §5–7 via summary; extracted text on file) | 8-week field experiment, internal university newsletter, 141 employees (§1, §4). Organisation-preferred top news raised recognition 46% vs 30%. Subject-line and order effects on opens not significant (§5). Cites Rettie 2002: response correlates negatively with email length (§2.2.2). **Opt-in newsletter, not cold email.** |
| S4 | Hunter, *State of Email Outreach 2026* (31M emails sent by Hunter users in 2025, plus surveys) | B | full | Reply rate is **per recipient of a sequence**: avg 4.5% (TL;DR). Open 30%, unsubscribe 1.6%, bounce 3.6%. Sales sequences 3%. 21–50 recipients 6.2% vs 500+ 2.4%. 20–49 emails/day/account 5.7%. Custom domain 5.2% vs freemail 2.5%. Google Workspace 5.9% vs Microsoft 365 "just over 4%". 1–2 contacts per company 5.1% vs 3+ 3.5%. No open tracking 7.4% vs tracking 4.4%. 3 emails 6.8% vs 1 email 3.3%; 3+ follow-ups reply lower. Subject 5–6 words best. "Quick question" subject 2.5% vs 2.9%. Body with 2 custom attributes 5.6% vs none 3.6%. Manually edited 5.2% vs fully automated 4.4%. Survey: 65% of decision makers say emails are too sales-focused (top complaint, ahead of irrelevance 61%); 69% of US decision makers are bothered if AI wrote it; 67% more likely to reply if personalised with public info; open-ended CTAs preferred. Claim check: "irrelevance top complaint" ✗ (it is second). |
| S5 | Instantly, *Cold Email Benchmark Report 2026* (platform data 1 Jan–18 Dec 2025) | B | full | Reply rate is **per email sent**: avg 3.43%. Top 10% ≥10.7% (text says >10%). Top 25% ≥5.5%. 58% of replies come from step 1. Sweet spot 4–7 touches. Elite first-touch emails <80 words. Single clear CTA. Bounce <2%. Warm-up 5–10/day rising over 4–6 weeks. Stable domain health +15–20% replies. |
| S6 | Smartlead, "Do cold email follow-ups work?" (850M+ emails, Jan–Jun 2026; senders with ≥500 emails) | B | full | Reply rate by step: 1.18%, 0.73%, 0.56%, 0.49%, 0.37%, 0.35%, 0.33%. Cumulative replies per 1,000 contacts: 1 email 12, 2 emails 19, 3 emails 25, 4 emails 30, 5 emails 33, 7 emails 40. 88.5% of replies arrive within 24 h of an email. Median sequence length 3. Cannot measure annoyance, unsubscribes or complaints (caveat). Claim check: "3 ≈ 2× of 1" holds (25/12 = 2.1×). |
| S7 | Belkins, "Sales follow-up statistics" (7.53M emails, 2025, managed B2B outreach) | B | full (charts only via alt text) | Step 1 reply 0.59% falling to 0.28% at step 6. Steps 2–6 = 58.6% of replies. Sweet spot 3–5 steps. Steps 3–5 = 53.5% of booked meetings. Cold calls connect 18.6% vs LinkedIn 5.04% vs email 0.45%. Claim check: "long sequences raise complaints" ✗ (not in source). |
| S8 | Woodpecker, *Cold email benchmarks* (platform data, last 90 days of 2025; per-company medians) | B | full | Median open 26% (37k campaigns); median reply 1.5% (56,614 campaigns). Subjects of 20–29 characters reply best (RoW 1.48%; US 0.78%). Weekend replies ≈38% lower than weekdays. Campaign size 0–50 prospects 2.7% vs 10k+ 0.5%. 1–20 emails/mailbox/day 2.0% vs 101–200 0.5%. Bounce <2% gets ≈60% more replies than >20%. Step medians 1.0, 0.9, 0.6, 0.5, 0.3, 0.3%. In 2-email campaigns the follow-up gets 1.4% vs 1.2% for email 1. Says to treat reply rate, not opens, as the metric (MPP). |
| S9 | Gong Labs, 30k+ prospecting emails, 250+ companies | B | full | One-to-one personalisation "more than doubles" replies for non-managerial personas; only +50% for directors and above. Company-specific topic "triples" replies for directors+. Industry-specific social proof +88% replies. Correlational; vendor classifiers. |
| S10 | Shane Snow / Fast Company, 1,000 cold emails | — | unavailable (403) | not cited |
| S11 | Digital Applied, AI SDR 100K analysis | — | unavailable (410 Gone) | not cited |

## 2. Deliverability and measurement

| ID | Source | Tier | Status | Key numbers (location) |
|---|---|---|---|---|
| S12 | Google, Email sender guidelines (answer/81126) and FAQ (answer/14229414) | C | full | **All senders:** SPF or DKIM; valid PTR; TLS; RFC 5322; spam rate <0.3% in Postmaster. Keep <0.10% and never reach 0.30%. **Bulk (≈5,000+/day to Gmail):** SPF and DKIM, DMARC (p=none ok), alignment, one-click unsubscribe for marketing mail, honour within 48 h. Ineligible for mitigation until <0.3% for 7 consecutive days. DKIM key ≥1024 bits (2048 recommended). Error codes 4.7.23–4.7.32 / 5.7.25–5.7.30. "Starting November 2025, Gmail is ramping up its enforcement." |
| S13 | Google, Top 10 Gmail sender issues | C | full | Ramp: after deferrals wait 15 min, then a common daily increase of 25–100%. Send ~1 msg/s consistently. Low-volume senders may see no Postmaster data. |
| S14 | Google Postmaster Tools dashboards | C | full | Spam rate = share of messages delivered to the inbox and then marked spam. Data hidden on low-volume days. Domain reputation Bad/Low/Medium/High. Updated within ~24 h. |
| S15 | Microsoft, Outlook requirements for high-volume senders (Apr 2025, updated 30 Apr 2025) | C | full | For >5,000/day: SPF pass, DKIM pass, DMARC ≥p=none aligned. Non-compliant mail goes to Junk after 5 May 2025; rejection code 550 5.7.515. SPF >10 DNS lookups may fail. |
| S16 | Yahoo Sender Hub (home, best practices, FAQ) | C | full (three pages) | All senders: SPF or DKIM, spam <0.3%, valid forward and reverse DNS, RFC 5321/5322. Bulk: DMARC ≥p=none, one-click unsubscribe, honour within 2 days. "We will not specify a volume threshold." DKIM ≥1024 bits. |
| S17 | RFC 8058 (one-click unsubscribe) | C | full | `List-Unsubscribe: <https://…>` and `List-Unsubscribe-Post: List-Unsubscribe=One-Click`. Both MUST be covered by a valid DKIM signature. No HTTPS redirect. No cookies or auth on the POST. |
| S18 | RFC 7489 (DMARC) | C | partial (§1–6.7) | `_dmarc` TXT; v and p tags required; adkim/aspf default relaxed; pct default 100. Pass if one aligned identifier passes. **Marked obsoleted by RFC 9989/9990/9991 (not read).** |
| S19 | Mailchimp, Apple MPP FAQ | C | full | Apple Mail preloads pixels, so mail is "reported as 'opened,' regardless of the contact's activity". Use clicks, bounces, unsubscribes, conversions. |
| S20 | Bloomreach, Working with Apple MPP (updated 2026-07-16) | C | full | MPP "doesn't affect delivery, bounce, or click metrics". Apple devices ≈52% of opens (citing Litmus 2021). |
| S21 | CMSWire, "Did Apple and Gmail break email measurement…" (27 Oct 2026, opinion) | C* | full | Gmail image proxy; security scanners "can manufacture clicks" in B2B lists; recommends replies and outcomes over opens. Its numbers are secondary (not used). |
| S22 | Dada et al. 2019, *Heliyon* (PMC6562150) | A (review) | partial (Europe PMC XML: abstract, §1–3.3) | Yahoo filters on "URL filtering, email content and spam complaints from users" and "by domains and not IP address" (§3.1.1.2). Gmail uses "hundreds of rules", domain reputation and links (§3.1.1.1). Feature types: content, sender, header (§3.2). |
| S23 | Bhowmick & Hazarika 2016, arXiv 1606.01042 | A (review) | partial (extracted PDF; §1–3.4 read, ML sections skimmed) | Header and non-content features are strong signals: a cited study filtered 92.5% of 10,024 junk emails using headers alone (§3.3). Non-content features include URL count and attachments (§3.4). |
| S24 | Tusher et al. 2024, *IEEE Access* 12:143627 | — | unavailable (IEEE returned an empty page; only title and DOI) | not cited |

## 3. Speed to lead, chatbots, market

| ID | Source | Tier | Status | Key numbers (location) |
|---|---|---|---|---|
| S25 | Oldroyd, McElheran & Elkington 2011, HBR | A | partial (abstract only) | "most companies are not responding nearly fast enough". 7× and 42 h are **not verifiable** from the primary text; cite only via S26 as secondary. |
| S26 | Callingly, "Speed to lead statistics (2026)" (vendor summary of HBR 2011 and the 2007 LRM study) | B (secondary) | full | HBR 2011 as reported: 2,241 firms audited, 37% answered within 1 h, 23% never answered, mean 42 h. LRM 2007: 5 vs 30 min → 100× contact, 21× qualification (live phone contact, not conversion). |
| S27 | Luo et al. 2019, *Marketing Science* (bot disclosure) | — | unavailable (403) | not cited |
| S28 | Gurol-Urganci et al., Cochrane CD007458 (2013) | A | partial (full abstract) | 8 RCTs, 6,615 participants. SMS reminders vs none RR 1.14 (95% CI 1.03–1.26; 7 studies, 5,841 participants). Attendance 67.8% (none), 78.6% (SMS), 80.3% (phone call). |
| S29 | Brynjolfsson, Li & Raymond, *Generative AI at Work* (NBER w31161; QJE 2025) | A | partial (extracted PDF: abstract and main results checked; Table 3 text) | 5,179 agents, 3M chats. Resolutions per hour +14% (Table 3: +13.8%); +34% for novice and low-skilled workers; resolution rate +1.3 pp. |
| S30 | HBS AI Institute summary of Zhang & Narayandas, *Management Science* 2025 | A (via summary) | partial (summary article; paper 403) | Field RCT, 138 agents, >250,000 conversations. AI suggestions → 22% faster replies (claimed "~20%" ≈ 22%). |
| S31 | Amershi et al. 2019, CHI, *Guidelines for Human-AI Interaction* | A | partial (extracted PDF: Table 1 and method §2–5 checked; blog listing) | 18 guidelines (G1–G18, Table 1). Evaluated by 49 practitioners against 20 products. |
| S32 | AI Beauty Bot (Altegio KB, updated 18 Nov 2026) | C | full | $79/$149/$219 per month per branch (225/450/675 conversations). Setup 5–15 min. Vendor claims: 2,600+ bookings. |
| S33 | ZiFlow (Altegio KB) | C | full | WhatsApp/Telegram AI employee; reminders 24 h and 2 h before; from 9,900 ₸/month; KZ/KG/UZ only. |
| S34 | ChatPlug (Altegio KB) | C | full | From $19/month; WhatsApp/Telegram; available in all countries; up to 10 min setup. |
| S35 | Stiker.AI (Altegio KB) | C | full | 20,000–49,000 ₸/month; Kazakhstan only. Vendor claims +80% lead-to-appointment, no-shows down to 4%. |
| S36 | Dconnect (Altegio KB) | C | full | Notifications only, not conversational; $19/month; vendor case studies in Kyiv (+21% and +11% revenue). |
| S37 | AiKlient (AlternativeTo listing) | C | full | Telegram/WhatsApp booking for solo masters; $17/month or €15/month (conflicting on the page). |
| S38 | Softalon (Product Hunt) | C | full | Instagram/WhatsApp/Messenger booking; 14-day trial; no price shown. |

## 4. Architecture, cost, security

| ID | Source | Tier | Status | Key numbers (location) |
|---|---|---|---|---|
| S39 | Anthropic, *Building Effective Agents* (Dec 2024) | C | full | Workflows vs agents. Patterns: prompt chaining, routing, parallelisation, orchestrator-workers, evaluator-optimizer, autonomous agents. "Simplest solution possible." |
| S40 | Lewis et al. 2020, RAG (NeurIPS) | A | partial (main text and appendices A–D) | NQ EM 44.5 (RAG-Seq) vs 34.5 for T5-11B. Human eval: RAG more factual in 42.7% vs BART 7.1% (Table 4). |
| S41 | Yao et al., τ-bench (ICLR 2025) | A | partial (main text; appendices B–D summarised) | gpt-4o pass^1 61.2 retail / 35.2 airline; pass^8 <25% retail. |
| S42 | Barres et al. 2025, τ²-bench | A | partial (HTML main body §1–5; appendices C–E not read) | Guiding a user drops pass^1 by 18% (gpt-4.1) and 25% (o4-mini). Performance near zero for >7 actions in Default mode. |
| S43 | HackerOne write-up of OWASP LLM Top 10 2025 | C | full | LLM01 Prompt Injection … LLM06 Excessive Agency. Mitigation: human approval for sensitive actions. |
| S44 | CSA on OWASP LLM Top 10 2026 (Oct 2026, secondary) | C | full | Prompt injection #1; excessive agency up from 6 to 3. Ranking weighted 75% community vote, 25% incident data (7,714 incidents). |
| S45 | Chen et al. 2023, FrugalGPT | A (preprint) | partial (§1–4 verbatim; §5 summarised) | Up to 98.3% cost saving matching GPT-4 on HEADLINES (Table 3); 59–98% across tasks. Classification/QA tasks only. |
| S46 | Ong et al. 2024, RouteLLM | A (preprint) | full | Up to 3.66× cost saving at 95% of GPT-4 quality on MT Bench (Table 6). Claim check: "85%+ while keeping 95%" ✗ (not in paper). |
| S47 | Anthropic prompt-caching docs (read 2026-12-06) | C | partial (~80% verbatim) | Cache write 1.25× (5 min) / 2× (1 h); read 0.1× (Opus/Sonnet 5.5: 0.05×). Minimum 512 tokens for Haiku/Sonnet/Opus 5.5. Haiku 5.5 $0.10 in / $0.50 out per MTok (≤100k-token prompts). Sonnet 5.5 $2/$10. Opus 5.5 $4/$20. |
| S48 | OpenAI prompt caching announcement (1 Oct 2024) | C | full | 50% discount on cached input; prompts ≥1,024 tokens. Prices are 2024 and not current. |
| S49 | Telegram Bots FAQ | C | full | ~1 msg/s per chat; 20 msg/min per group; ~30 msg/s bulk; webhooks vs getUpdates. |
| S50 | python-telegram-bot wiki, flood limits (Jun 2025) | C* | full | Limits undocumented and vary; handle RetryAfter; use a rate limiter. |
| S51 | AWS SaaS tenant isolation whitepaper | — | unavailable (only intro returned) | not cited; use S52 |
| S52 | AWS Guidance for Multi-Tenant Architectures | C | full | Silo / bridge / pool definitions; silo strongest isolation at highest cost; pool least isolation, cheapest. |

## 5. Experimentation and optimisation

| ID | Source | Tier | Status | Key numbers (location) |
|---|---|---|---|---|
| S53 | Kohavi, Tang & Xu 2020 (book) | — | unavailable (publisher 403) | not cited; S54 (same author group) covers it |
| S54 | Larsen, …, Kohavi, Stevens 2023, *The American Statistician* (arXiv 2212.11366) | A | partial (extracted PDF; §1–2, §4 peeking/sequential, §5 long-term, §6 interference, §7 read) | Sample size per variant n = 16σ²/δ² at 80% power and α = 5% (§2 example). "Peeking … seriously inflates false positive rates" (§4). Novelty and primacy effects (§5). Bandits and Thompson sampling are used in industry (§7). |
| S55 | Dmitriev et al. 2017, KDD, *A Dirty Dozen* | A | partial (extracted PDF: all 12 section titles, §5.4–5.6 in full) | Twelve pitfalls: 5.1 metric SRM, 5.2 ratio metrics, 5.3 telemetry loss, 5.4 underpowered "no change", 5.5 borderline p-value, 5.6 continuous monitoring/early stopping, 5.7 assuming homogeneous movement, 5.8 segment interpretation, 5.9 outliers, 5.10 novelty and primacy, 5.11 incomplete funnel metrics, 5.12 Twyman's law. Recommends ≥80% power (5.4). |
| S56 | Yanez et al. 2022 (arXiv 2208.05090) | A (workshop paper) | full (extracted PDF) | **Reminder emails to 1,119 students (not cold email), arms = 3 subject lines, metric = opens.** No arm differed significantly (all p > 0.017 Bonferroni, Table 2), yet Thompson sampling "extremely" favoured one arm. With small, non-significant differences, uniform random is preferable (§5). |
| S57 | Bain, "Rolling out multi-armed bandits" (Sep 2021) | C* | full | Bandits steer traffic to winners and cut the cost of testing; suited to organisations "already running tests at scale". No quantitative results. |
| S58 | Yang et al., OPRO (ICLR 2024) | A (preprint) | partial (HTML: main text and appendices A–D; tail of E not read) | GSM8K 80.2 vs 71.8 for "Let's think step by step" (+8.4 pp; Table 4). BBH up to +50%. Training accuracy 5–20% above test (overfitting). |
| S59 | Opsahl-Ong et al. 2024, MIPRO | A (preprint) | partial (main text; appendix C+ summarised) | Beats baselines on 5 of 7 programs, up to 13% (HoVer 39.0 vs 25.3 unoptimised). Uses 500 train / 500 dev examples. |
| S60 | DSPy docs (MIPROv2, metrics, choosing an optimizer) | C | full (4 pages) | Needs a metric and examples. "GEPA and MIPROv2 can spend hundreds of dollars in LM calls on a single run." |
| S61 | Ramnath et al. 2025, APO survey | A (survey) | partial (§1–11) | All APO methods assume a known task and an evaluation set. "A few hundred samples" are enough (APE, §3.1). |
| S62 | Matz et al. 2024, *Scientific Reports* | — | unavailable (redirects to login) | not cited |

## 6. Lead pipeline and human in the loop

| ID | Source | Tier | Status | Key numbers (location) |
|---|---|---|---|---|
| S63 | Wu, Andreev & Benyoucef 2023, *Inf. Technol. Manag.* (PMC9890437) | A (systematic review) | partial (Europe PMC XML: abstract, §1–2) | 44 studies. "decision tree and logistic regression are the most applied algorithms". Fourteen sales-performance metrics. |
| S64 | González-Flores et al. 2025, *Frontiers in AI* | A | partial (abstract, §1–5 verbatim) | One B2B SME; 23,154 CRM records → 16,600. Gradient boosting best (accuracy ≈0.98). Lead source most important. |
| S65 | Lee et al. 2026, *Malaysian J. Sci.* 45(SI1) | A (review) | partial (extracted PDF: abstract, §1–2, §5–6 skimmed) | Recurring issues: imbalanced data, small datasets, few public datasets. |
| S66 | Parasuraman & Manzey 2010, *Human Factors* 52(3) | A | partial (abstract via Europe PMC) | "Automation bias occurs in both naive and expert participants, cannot be prevented by training or instructions." |
| S67 | Edwards et al. 2009, Cochrane MR000008 (pub4) | A | full for abstract and results (extracted 1.5M-char PDF; analyses skimmed) | Postal (481 trials): follow-up contact OR 1.35 (1.18–1.55); pre-notification 1.45; shorter 1.64; personalised 1.14. **Electronic (32 trials):** shorter OR 1.73 (1.40–2.13); personalised 1.24 (1.17–1.32); more interesting topic 1.85; picture in email 3.05; "Survey" in subject 0.81; male signature 0.55; deadline 1.18; statement that others responded 1.52. |
| S68 | dev.to, Google ADK + Telegram HITL | C* | full | Approve/Reject inline buttons; resume via function-call ID; in-memory state. |
| S69 | n8n docs, HITL for tools | C | full | Approve/Deny per tool; "Start with human review enabled, then reduce oversight as confidence grows." |
| S70 | LangChain docs, HITL middleware | C | full | approve / edit / reject / respond; per-tool `interrupt_on`; checkpointing required. |

## 7. Current prices and standards for §5 (fetched 2026-12-06)

| ID | Source | Tier | Status | Key numbers (location) |
|---|---|---|---|---|
| S71 | Anthropic, Claude API pricing (platform.claude.com/docs/en/about-claude/pricing) | C | full (model and modifier tables) | Haiku 5.5, prompts ≤100k tokens: $0.10 in / $0.50 out per MTok; 5-min cache write $0.125; 1-h write $0.20; cache hit $0.01. Above 100k: $0.50 / $2.50. Sonnet 5.5 $2 / $10, cache hit $0.10. Opus 5.5 $4 / $20, cache hit $0.20. Batch API −50% on input and output (Haiku $0.05/$0.25, Sonnet $1/$5, Opus $2/$10). Modifiers stack. |
| S72 | Google Workspace pricing page | C | full (served for the Netherlands region, EUR) | Business Starter €6.80, Business Standard €13.60 per user/month, tax excluded; custom email domain included; 20% promotion from 20 Dec 2026. Annual-plan price not resolved from the page. |
| S73 | Google Workspace Admin Help, Gmail sending limits (answer/166852, updated 2026-12-03) | C | partial (read through a summarising fetch; numbers quoted from it) | 2,000 messages/day per user; 1,500 for mail merge; 500 for trial accounts; 3,000 external recipients/day, 2,000 of them unique. Exceeding a limit can block sending for up to 24 h. |
| S74 | Cloudflare Workers pricing (modified 2026-12-03) | C | full | Free: 100,000 requests/day, 10 ms CPU per invocation. Paid: $5/month minimum, 10M requests included then $0.30/M; 30M CPU-ms included then $0.02/M. Cron Triggers available. |
| S75 | RFC 9989, DMARC (Proposed Standard, May 2026) | C | partial (abstract, changes from RFC 7489, policy tags) | Obsoletes RFC 7489 and 9091. pct removed, replaced by t=y/n; rf and ri removed; np and psd added; reporting moved to RFC 9990/9991; DNS tree walk replaces the Public Suffix List; SPF alignment on MAIL FROM only. Supersedes S18 for the paper. |

---

### Still to fetch when drafting
- Done: pricing pages and RFC 9989 are S71–S75.
- Optional new sources to fill gaps: no read source gives cold-email benchmarks for Ukraine or for Ukrainian-language outreach.
