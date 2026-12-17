# Outline: docs/outreach_paper.md (for approval before drafting)

**Working title:** *Evidence-based cold email outreach for an AI-assistant agency: message design, expected performance, system design and self-improvement for 6,605 Ukrainian companies*

**Front matter**
- Abstract, about 200 words.
- Scope and conventions:
  - Evidence tiers A/B/C, as in research/source_ledger.md.
  - Reply rate is **per recipient** (Hunter [S4]) or **per email sent** (Instantly [S5]); every benchmark is converted to per recipient.
  - Data is read-only.
  - No email is ever sent; the system produces drafts only.
- Contributions, in 4 bullets.

---

## 1. State of cold email (scope: conversion, reachability, LLM personalisation only)

1.1 **Reply-rate benchmarks and what they measure**
- Hunter 4.5% per recipient; sales sequences 3% [S4]
- Instantly 3.43% per email; top 10% ≥10.7% [S5]
- Woodpecker median 1.5% per company [S8]
- Smartlead per-step rates [S6]; Belkins step data [S7]
- Why the definitions differ, and the conversion to a single unit
- Figure F1: benchmark ranges on one per-recipient scale

1.2 **Reachability**
- Authentication: SPF/DKIM/DMARC, alignment, PTR, TLS [S12, S16, S18]
- Spam-rate thresholds: 0.1% target, 0.3% ceiling [S12, S14, S16]
- Who counts as a bulk sender: 5,000/day for Google and Microsoft; Yahoo sets no threshold [S12, S15, S16]
- Warm-up and ramp [S5, S13]
- Volume per mailbox per day [S4, S8]
- Bounce rates [S5, S8]
- Freemail vs own domain as sender [S4]
- How filters work: content, header, URL and sender-reputation features [S22, S23]
- One-click unsubscribe [S17] and when it is required [S12]
- Table T1: requirements by provider

1.3 **Follow-ups**
- Per-step decay [S6, S7, S8]
- Cumulative gain: 3 emails ≈ 2× the replies of 1 [S4, S6]
- Too many steps: Hunter shows lower reply rates past 3 [S4]; Instantly says 4–7 [S5]; the paper reconciles the two
- Controlled evidence: Cochrane, follow-up contact OR 1.35 [S67]
- Figure F2: per-step and cumulative curves

1.4 **Length, subject line and CTA**
- Under 80 words [S5]; shorter questionnaires OR 1.73 [S67]; 61–80 words [S4]
- Subject length: 20–29 characters [S8]; 5–6 words [S4]
- "Quick question" subject [S4]; "Survey" in the subject OR 0.81 [S67]
- Single CTA with an open-ended ask [S4, S5]
- No open tracking [S4]

1.5 **Personalisation, and what an LLM adds**
- Name in the subject: +31% leads, B2C [S1]
- Informative vs name-only personalisation [S3, S9]
- Personalised e-questionnaires OR 1.24 [S67]
- Two custom attributes +56% [S4]; manual editing +18% [S4]
- 69% of US decision makers dislike AI-written emails [S4]
- Fewer contacts per company and smaller campaigns reply better [S4, S8]

1.6 **Measurement caveat (forward reference to §6)**
- Opens are inflated by Apple MPP [S19, S20] and security scanners [S21]

1.7 **Evidence summary**
- Table T2: every guideline, its effect size, tier and transferability to Ukrainian SMB recipients

## 2. Message design spec (derived from §1)

2.1 **Output schema** (JSON the generator must return)
- subject, opener, body, CTA, signature, follow-ups[2]
- Each field has hard limits, e.g. subject ≤ 6 words / ~30 characters; first email ≤ 80 words; one CTA; no links or images in email 1

2.2 **Sequence**
- 3 emails in total, with gaps at business-day intervals
- Each follow-up adds a new angle, not a "bump"
- Stop on a reply, a bounce or an opt-out
- Exact gaps are set from [S6] (88.5% of replies within 24 h) and stated as a design choice

2.3 **Input fields → decisions matrix** (Table T3)
- head_name → greeting
- activities_text / about_text → the observation in the opener
- site signals (no chat widget, booking CTA without a booking system, hours) → pain hypothesis and offer
- cluster → offer class and proof asset
- email local part (role vs personal) → framing ("could you forward to …")

2.4 **Rules**
- Fallbacks when fields are missing
- Banned content: invented numbers, fake case studies, "Survey"-style subjects
- Language: Ukrainian, formal "Ви"
- Footer: sender identity and an opt-out line

2.5 **Validator checks**
- Deterministic checks run before human review: length, link count, spam-word list, every claim traceable to an input field

## 3. Worked examples (real Supabase records, drafts only)

- 3.1 One dental clinic (#3)
- 3.2 Private clinic (#10) **or** another segment (to confirm)
- 3.3 B2B wholesaler (#19) **or** another segment (to confirm)

For each example:
- The input record. Contact details masked in the paper: email shown as `i***@domain`; the director's name kept or initialed (to confirm).
- A Mermaid decision diagram: input → decisions, each tagged with its §1/§2 guideline.
- Email 1, follow-up 1 and follow-up 2 in Ukrainian, with an English gloss.
- A validator report.

## 4. Expected performance for our segments

4.1 **Base rates**
- Per-recipient sequence reply rate from [S4] (3% sales; 4.5% overall)
- Cross-checked against [S5, S6, S8]

4.2 **Stated adjustments**, each a multiplier with low/base/high values and its source:
- 3-step sequence [S4, S6]
- Small campaigns and low per-mailbox volume [S4, S8]
- Personalisation level [S4, S9, S67]
- Role-based addresses, 42.8% (§data); direction known, size unknown, so flagged as an assumption
- Freemail recipients and ukr.net (unknown)
- Language and market transfer (unknown; wide range)

4.3 **Range per focus segment**
- Low/base/high reply rate, then positive-reply rate [S8: "good" 11% positive]
- Then calls booked (Belkins meeting data [S7]; otherwise an explicit assumption)
- Table T4, and Figure F3: range bars per segment

4.4 **Sample-size reality check**
- n = 16σ²/δ² [S54] applied to our pool sizes (79–416 reachable per segment)
- Which differences we can and cannot detect

## 5. System design (all architecture lives here)

5.1 **Pipeline** (Mermaid)
- Select → enrich (site scan) → research summary → draft → validate → human review queue → send (manual, later) → log
- Workflow over agent, per [S39]
- Grounding on retrieved company text [S40]
- Agent unreliability numbers [S41, S42]

5.2 **Components / subagents**
- Extractor (cheap model)
- Writer (stronger model)
- Validator (code plus a cheap model)
- Reviewer UI (Telegram approve/edit/reject [S68–S70])
- Automation-bias mitigations [S66]

5.3 **Security**
- Scraped website text is untrusted input: prompt injection [S43, S44]
- No send permission for the LLM: excessive agency [S43, S44]

5.4 **Cost minimisation**
- Cascade/routing [S45, S46]
- Prompt caching of the static system prompt [S47]
- Batch processing

5.5 **Unit economics** (assumptions table A1; every input cited or marked unknown)
- Tokens per email, measured on the 3 worked examples
- Current Claude API prices [S47 plus the pricing page, dated]
- Sending infrastructure cost (dated pricing page)
- Reviewer minutes per draft (unknown → parameter)
- Formulas:
  - Cost per recipient
  - Cost per reply
  - Break-even reply rate = cost per recipient ÷ (P(call | reply) × P(close | call) × deal value)
  - Sensitivity chart F4
- Deal value and close rate are unknown → shown as a formula plus a grid

5.6 **Deployment notes** (serverless hosting, cron, rate limits [S49, S50])
- Kept brief

## 6. Analytics for self-improvement

6.1 **What to capture per message**
- Delivery
- Bounce type, by recipient provider/domain
- Complaint and opt-out
- Reply (yes/no, time to reply)
- Reply intent and sentiment (LLM-classified, human-checked)
- Objection type
- Call booked, closed
- Message features used
- Data fields available
- **Not opens** [S19, S20, S21]; why clicks are also suspect [S21]

6.2 **Metrics and pitfalls**
- Dmitriev's 12 pitfalls, mapped to outreach [S55]
- Peeking [S54]
- Novelty [S54, S55]

6.3 **Experiment design at our scale**
- Power with n of 80–400 per arm [S54]
- Why bandits mislead at small n [S56] and when they fit [S57]
- Recommendation: fixed A/B on one variable per wave, with Bonferroni correction

6.4 **Feedback loops**
- To §2: rules and templates
- To §5: prompts, via prompt optimisation once 100s of labelled outcomes exist [S58–S61]
- To lead scoring: logistic regression / trees once labels exist [S63–S65]

6.5 **Dashboard spec** (Figure F5 mock)

---

## Appendices
- A. Full source ledger summary (tiers and read status)
- B. Data dictionary and coverage (from research/data_analysis.md)
- C. Prompt templates and the JSON schema
- D. Validator rules
- E. Glossary: SPF, DKIM, DMARC, MPP, pass^k

## References
- Numbered [n], each labelled (A)/(B)/(C) and given the access date

## Figures planned (docs/figures/*.png)
| Figure | Content |
|---|---|
| F1 | Benchmark reply-rate ranges |
| F2 | Follow-up step curves |
| F3 | Expected reply ranges per segment |
| F4 | Break-even sensitivity |
| F5 | Analytics dashboard mock |
| F6 | Data coverage per focus segment |

Mermaid diagrams: the §3 decision flows ×3, the §5 pipeline, and the §6 feedback loop.
