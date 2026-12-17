# Cold email for AlexGPT: evidence, message design, expected performance and a system to run it

*Research paper, draft 1. Written 2026-12-06. Sources read on that date unless stated. Internal data read read-only. No email was sent while preparing it.*

## Abstract

AlexGPT sells AI assistants to small and medium Ukrainian businesses and has a directory of 6,605 company profiles [S90]. This paper asks how to turn that directory into booked calls with cold email, and what to expect.

**Benchmarks disagree on what a reply rate is.** Published cold-email reply rates range from 0.59% to 10.7% [S7] [S5]. Most of that spread comes from different units: per email, per contact, per recipient of a sequence, or a median across campaigns [S4] [S5] [S6] [S8].

**What the large vendor datasets agree on** [S4] [S5] [S6] [S7] [S8] [S9]:
- small campaigns and low daily volume per mailbox,
- two or three follow-ups,
- short bodies with one call to action,
- personalisation that uses facts about the company,
- no open tracking.

Controlled studies of email surveys point the same way on length, personalisation and reminders [S67].

**Expected performance.** Applied to the 1,771 reachable companies in the eight focus segments [S90], the evidence gives a per-recipient reply rate of about 0.6% (low), 3.0% (base) and 10.7% (high) for a three-email sequence. That is roughly 10, 53 and 190 replies [S92]. What share of replies become calls and paying clients is unknown.

**Cost and break-even.** The system in §5 costs about $0.04 per recipient before human review and about $0.21 with one minute of review [S92]. Break-even depends mainly on two unknowns: the close rate after a reply, and review time. The answer is therefore a formula and a grid, not a single number.

**The proposed system:**
- a fixed workflow, not an autonomous agent;
- every draft approved by a person;
- a sending domain kept separate from the company's main domain;
- a per-recipient link parameter, so replies, site visits and bookings can be joined back to the email that caused them.

**Contents.**
- §1 reviews the evidence and §2 turns it into rules.
- §3 applies the rules to three real companies.
- §4 derives the expected ranges.
- §5 designs the system.
- §6 sets out what to measure.

---

## 1. State of cold email: what the evidence says

### 1.1 Scope and how to read the evidence

This section covers only what moves replies and booked calls:
- conversion and reply rates,
- reachability (deliverability),
- follow-ups,
- length,
- personalisation,
- the call to action (CTA).

Each reference is labelled by tier:
- **(A)** is a peer-reviewed or controlled study.
- **(B)** is large-sample vendor data. It is correlational: senders who do X may differ from senders who don't in other ways.
- **(C)** is a primary source such as a mailbox provider's sender rules, an RFC or a price page.

The brief asks that (B) carry the most weight for email structure. (A) studies of *cold B2B email* barely exist in what was read. The closest are:
- randomised marketing-email experiments (B2C) [S1];
- an internal newsletter [S3];
- 32 trials of email *survey* invitations [S67].

So the (A) studies are used for the direction of an effect. (B) data is used for its size in cold outreach.

### 1.2 Reply rates: one word, four units

| Source | Unit | Reply rate |
|---|---|---|
| Hunter, 31M emails in 2025 | per recipient of a sequence | 4.5% average; 3% for sales sequences [S4] |
| Instantly, 2025 platform data | per email sent | 3.43% average; top 25% ≥5.5%; top 10% ≥10.7% [S5] |
| Smartlead, 850M+ emails, Jan–Jun 2026 | per contact, by step | 1.18% for email 1; 25 replies per 1,000 contacts after 3 emails [S6] |
| Woodpecker, last 90 days of 2025 | median across 56,614 campaigns | 1.5% [S8] |
| Belkins, 7.53M emails in 2025 | per email, by step | 0.59% at step 1 [S7] |

The same campaign scores very differently under these units:
- **Per email.** A sequence of three emails to one person counts three times in the denominator, which lowers the rate.
- **Per recipient.** It counts once.
- **Median of campaigns.** Big campaigns weigh the same as small ones, and the median sits below the mean when a few campaigns do very well [S8].

**This paper uses replies per recipient of a full sequence.** That is the unit that maps onto booked calls per company contacted. Figure F1 shows the published numbers side by side.

![F1](figures/f1_benchmarks.png)

*Figure F1. Published reply rates by source and unit [S4] [S5] [S6] [S7] [S8].*

### 1.3 Reachability comes first

A message that lands in spam cannot be replied to. Several of the largest gaps in the vendor data are deliverability effects, not copy effects:

- **Sending domain and provider.**
  - Custom domain 5.2% vs freemail 2.5% [S4].
  - Google Workspace 5.9% vs Microsoft 365 just over 4% [S4].
- **Daily volume per mailbox.**
  - 20–49 emails a day per account reply best, at 5.7% [S4].
  - 1–20 emails per mailbox a day get a 2.0% median vs 0.5% at 101–200 [S8].
- **Campaign size.**
  - 21–50 recipients 6.2% vs 500+ 2.4% [S4].
  - 0–50 prospects 2.7% vs 10,000+ 0.5% [S8].
- **Bounces.**
  - Campaigns with under 2% bounces get about 60% more replies than those over 20% [S8].
  - Instantly gives under 2% as the target [S5].
  - Hunter's average bounce is 3.6% [S4].
- **Warm-up.** New mailboxes start at 5–10 emails a day and rise over 4–6 weeks [S5]. Stable domain health is associated with 15–20% more replies [S5].
- **Contacts per company.** Writing to 1–2 people per company gets 5.1% vs 3.5% for 3 or more [S4].

**What the mailbox providers require of every sender** [S12] [S16]:
- SPF or DKIM;
- valid forward and reverse DNS;
- TLS;
- RFC 5322-compliant messages;
- a user-reported spam rate below 0.3%. Google asks senders to keep it below 0.1% and never reach 0.3% [S12].

**Senders of about 5,000 or more messages a day** to Gmail or Outlook also need SPF *and* DKIM, an aligned DMARC record (p=none is enough) and, for marketing mail, one-click unsubscribe [S12] [S15].
- Yahoo applies its bulk rules without naming a volume threshold [S16].
- One-click unsubscribe uses two headers, and both must be covered by the DKIM signature [S17].
- Google says it has been ramping up enforcement since November 2025 [S12].
- DMARC is now specified by RFC 9989, which obsoletes RFC 7489 and changes some tags [S75] [S18].

**How filters judge a message.**
- They look at more than content. Yahoo filters on URLs, content and user complaints, and judges by domain rather than IP [S22].
- Header and other non-content features are strong signals. One study cited in a review caught 92.5% of 10,024 junk emails from headers alone [S23].
- The number of links and attachments is one such feature [S23].
- Mailbox providers publish no numbers on how much a single link in a cold email hurts. The trade-off is argued in §2.

**When volume rises too fast.** Google says to wait 15 minutes after deferrals and grow daily volume by 25–100% [S13]. Low-volume senders may see no data in Postmaster Tools [S13] [S14].

### 1.4 Follow-ups

**Every large dataset finds follow-ups add replies, with each extra email adding less:**
- **Smartlead.** Per-step rates fall from 1.18% to 0.33% by step 7. Cumulative replies per 1,000 contacts go 12, 19, 25, 30 and 33 after one to five emails, and 40 after seven [S6].
- **Woodpecker.** Step medians fall from 1.0% to 0.3% [S8].
- **Belkins.** The rate falls from 0.59% at step 1 to 0.28% at step 6, while steps 2–6 bring 58.6% of all replies [S7].

**How many follow-ups.**
- **Hunter.** Three-email sequences reply at 6.8% vs 3.3% for one email. Sequences with more than three follow-ups reply less [S4].
- **Smartlead.** The median sequence length is 3 [S6].
- **Belkins.** The sweet spot is 3–5 steps, and steps 3–5 produce 53.5% of booked meetings [S7].
- **Instantly.** It puts it at 4–7 touches, but 58% of its replies come from step 1 [S5].

**Timing.** Smartlead finds 88.5% of replies arrive within 24 hours of an email [S6]. Replies on weekends are about 38% lower than on weekdays [S8].

**The controlled evidence agrees on the direction:**
- In postal surveys a follow-up contact raised response with OR 1.35 (95% CI 1.18–1.55) [S67].
- SMS reminders raise appointment attendance with RR 1.14 (1.03–1.26) [S28].

**What no source measures** is the annoyance and complaints that each extra email causes. Smartlead says so explicitly [S6]. The claim that long sequences raise complaints is not in the Belkins study it was attributed to [S7].

![F2](figures/f2_followups.png)

*Figure F2. Per-step reply rate [S6] [S8] and Smartlead's cumulative replies [S6].*

### 1.5 Length and the subject line

**Length.**
- Instantly's best first-touch emails are under 80 words [S5].
- In electronic-survey trials, a shorter questionnaire raised response with OR 1.73 (1.40–2.13). The postal figure was 1.64 [S67]. That is the length of what is asked of the reader, not of the email, so it supports a small ask more than a short email.
- An earlier study found response falls as email length rises; it is cited in [S3].

**Subject line.**
- Woodpecker finds 20–29 characters reply best [S8]. Hunter finds 5–6 words best [S4].
- "Quick question" replies at 2.5% vs a 2.9% baseline [S4].
- Putting the recipient's name in the subject raised opens from 9.05% to 10.80% and sales leads from 0.39% to 0.51% in randomised B2C experiments [S1]. Unsubscribes fell from 1.2% to 1.0% [S1].
- An internal-newsletter experiment found no significant effect of the subject line on opens [S3].
- The word "Survey" in an email subject lowered response, OR 0.81 [S67].

### 1.6 Personalisation and relevance

**What decision makers complain about.**
- 65% say cold emails are too sales-focused, and 61% say they are irrelevant [S4].
- 67% say they are more likely to reply when the email uses public information about them [S4].
- 69% of US decision makers are bothered if they learn AI wrote the email [S4].

**What the outcome data shows.**
- **Hunter.** Bodies with two custom attributes reply at 5.6% vs 3.6% with none. Manually edited emails reply at 5.2% vs 4.4% for fully automated ones [S4].
- **Gong** [S9].
  - One-to-one personalisation more than doubles replies for non-managers but adds only 50% for directors and above.
  - For directors and above, a company-specific topic triples replies.
  - Social proof from the same industry adds 88%.
- **Controlled trials.** A personalised email raised survey response with OR 1.24 (1.17–1.32) [S67]. A more interesting topic raised it with OR 1.85 [S67].

These are correlations, apart from [S67]. Senders who personalise may also be better at choosing whom to write to.

### 1.7 The call to action

- **One clear CTA.** Instantly recommends a single clear CTA [S5].
- **Open-ended questions.** The decision makers Hunter surveyed prefer open-ended CTAs [S4].
- **Deadlines and social proof.** In survey trials, a deadline raised response with OR 1.18 and a statement that others had responded with OR 1.52 [S67].
- **Signatures.** A male rather than female signature lowered response, OR 0.55 [S67].

These trials invited people to *give* something. A cold email offering a call is not the same act, so the sizes do not transfer.

### 1.8 What opens and clicks can tell you

**Opens are no longer a reliable signal.**
- Apple Mail Privacy Protection preloads tracking pixels, so mail is reported opened whatever the person does [S19].
- MPP does not affect delivery, bounce or click metrics [S20].
- Apple devices accounted for about 52% of opens in the figure Bloomreach cites [S20].
- Woodpecker tells its users to judge campaigns by replies, not opens [S8].
- Hunter finds campaigns *without* open tracking reply at 7.4% vs 4.4% with it [S4]. This is correlational, but it points the same way as the filtering evidence on non-content features [S23].

**Clicks are polluted too.** In B2B lists, security scanners follow links and can manufacture clicks [S21].

### 1.9 Gaps that matter for AlexGPT

- **No Ukrainian benchmarks.** None of the sources read reports reply rates for Ukrainian or Ukrainian-language cold email; the ledger records this gap [S90]. The benchmarks are global platform data dominated by English-language senders [S4] [S5] [S6] [S8].
- **Company-wide inboxes.** No source measures replies from generic inboxes such as info@ or office@. In our directory 42.8% of addresses are generic [S90].
- **The steps after a reply.** No source gives a reply-to-meeting or meeting-to-deal rate that applies to us. Belkins reports meetings by step but not the conversion rate [S7].

---

## 2. Message design specification

Each rule cites the §1 evidence it comes from. Rules marked **test** are where the evidence is weak or conflicting; §6 says how to test them. The tone rules are the ones the live website assistant already follows. The emails and the assistant speak for the same company [S91].

### 2.1 Who gets an email

| # | Rule | Evidence |
|---|---|---|
| R1 | One contact per company: the first listed address. If it is generic and the director's name is known, address the director by name in the greeting. | 1–2 contacts 5.1% vs 3+ 3.5% [S4] |
| R2 | Only registered, non-terminated companies with an email that is not a public or municipal body. | reachable definition [S90] |
| R3 | Verify every address (syntax and MX) before the first send; drop it if invalid. | bounce <2% ≈ +60% replies [S8]; target <2% [S5] |
| R4 | Send in small batches per segment, each a separate campaign of at most about 50 recipients at a time. | 21–50 recipients 6.2% [S4]; 0–50 prospects 2.7% [S8] |

### 2.2 How it is sent

| # | Rule | Evidence |
|---|---|---|
| R5 | A separate sending domain on Google Workspace, never the company's main domain. The booking codes and calendar invites depend on the main domain's reputation. | Workspace 5.9% [S4]; custom domain 5.2% vs freemail 2.5% [S4]; domain-level filtering [S22]; booking mail on the main domain [S91] |
| R6 | SPF, DKIM (2048-bit) and DMARC (p=none to start, per RFC 9989), aligned with the From domain, from day one, even below the bulk threshold. | [S12] [S16] [S75] |
| R7 | At most about 50 emails per mailbox per workday, counting follow-ups. Warm up from 5–10 a day over 4–6 weeks. | 20–49/day 5.7% [S4]; 1–20/day 2.0% [S8]; warm-up [S5]; ramp [S13] |
| R8 | Workdays only. | weekend replies −38% [S8] |
| R9 | No open-tracking pixel and no click-tracking redirect domain. | no tracking 7.4% vs 4.4% [S4]; MPP [S19] |
| R10 | Plain text, no images or attachments. | header and non-content features [S23] |
| R11 | Stop if the user-reported spam rate approaches 0.1%. Track complaints and "not interested" replies as a proxy, because Postmaster may show nothing at low volume. | [S12] [S13] [S14] |

### 2.3 What the message says

| # | Rule | Evidence |
|---|---|---|
| R12 | Email 1 is under 80 words, counted on the whole text. | <80 words [S5]; shorter OR 1.73 [S67] |
| R13 | Subject of 20–29 characters, naming the company and the topic. Never "Quick question". | [S8]; [S4]; name in subject [S1] |
| R14 | The opening sentence states one fact about the company, quoted or paraphrased from its own site or directory entry. A second fact ties it to the offer. Every fact must be traceable to a source field. | 2 attributes 5.6% vs 3.6% [S4]; company topic ×3 for directors [S9]; public-info personalisation [S4] |
| R15 | The offer is the one the website promises for that segment, in the site's own words. Clinics get answering and booking; B2B gets commercial offers (КП) from the price list. No features the site doesn't name. | niche mapping and promises [S91]; relevance [S4] [S67] |
| R16 | One CTA per email. Email 1 ends on an open, easy question about their work. Emails 2 and 3 each have one ask. | single CTA [S5]; open-ended CTAs [S4] |
| R17 | No prices, no discounts, no case numbers. Case numbers stay out until the owner marks them verified; several cases on the site still contain placeholders. | the website assistant's money rule and case status [S91] |
| R18 | Tone: formal "ви", plain and brief. No filler, sales words, dashes between clauses, lists or emojis. Ukrainian, also when the site is in Russian. | the website assistant's tone rules [S91] |
| R19 | One line that lets them stop the emails ("just write back and I won't write again"). | complaints are the provider metric [S12]; add one-click unsubscribe headers before volume nears the bulk thresholds, and Yahoo names none [S12] [S16] [S17] |
| R20 | Signed by a person with a name, not "the team". | manual edits 5.2% vs automated 4.4% [S4]; 69% dislike AI-written email [S4] |

### 2.4 The sequence

| # | Rule | Evidence |
|---|---|---|
| R21 | Three emails in total: day 0, about day 3 and about day 8, counted in workdays. **test** the gaps; no source read measures the best interval. | 3 emails 6.8% vs 1 email 3.3%, more follow-ups lower [S4]; median 3 [S6]; 3–5 [S7] |
| R22 | Each follow-up adds one new, relevant point. It never just "bumps" the thread. Email 3 is short, closes the sequence and asks which other task matters to them. | per-step decay [S6] [S8]; interesting topic OR 1.85 [S67] |
| R23 | The link appears only in email 2: the company website with a per-recipient code. Email 1 has no link. **test**: no source quantifies the cost of one link. | link features [S22] [S23]; attribution gap [S91] |
| R24 | Stop the sequence on any reply, bounce or out-of-office with a return date. Every reply goes to a person. | — (design rule) |

### 2.5 Why email 1 has no link

The site cannot see where a visitor came from unless the link carries a code [S91]. So a link is the only way to tie a visit or a booking to an email. Against that, links are one of the features filters weigh [S22] [S23], and click data is polluted by scanners [S21]. The rule above puts the link where it costs least: in a follow-up, inside a thread that already exists. The first email stays plain. This is a judgment from the sources, not a measured effect, so §6 tests it.

---

## 3. Worked examples

Three real companies were drawn from the directory, one each from dental (cluster 3), private clinics (10) and B2B wholesale (19) [S90]:
- Contact details are masked and directors' names are reduced to initials.
- In production the generator fills `{ім'я}` from the directory's head_name field, `{відправник}` with the sender's name and `{ref}` with the recipient's code.
- The facts used come from the directory profile and the site scan [S90].
- The drafts are in `research/examples_drafts.json`.
- The lint results come from `research/scripts/lint_drafts.py`, the same checks the §5 validator runs.

Each diagram goes from inputs, through decisions tagged with the §2 rule they follow, to the emails.

### 3.1 Dental: VELA DENT, Kyiv (record 13160)

**Inputs** [S90]:
- Profile:
  - an LLC that opened in 2025, on Obolon;
  - headcount 5;
  - head role "керівник", initials Л. І. В.;
  - email: a personal-style address on Gmail (masked here), not a generic inbox.
- Hours listed in the directory are Mon–Fri 09:00–21:00.
- About text: "відкрився у 2025 році", specialists with 8+ years' experience, a full range from hygiene to implants and orthodontics.
- Site scan:
  - WordPress;
  - no chat widget found;
  - no online booking system found;
  - a callback widget;
  - three lead forms (name, phone, problem, date);
  - booking buttons "ЗАПИСАТИСЯ НА КОНСУЛЬТАЦІЮ" and "ЗАПИСАТИСЯ НА ЧИСТКУ ЗУБІВ".

```mermaid
flowchart LR
  subgraph IN[Inputs]
    A1[Directory: dental LLC, Kyiv, opened 2025, 5 staff]
    A2[Site scan: 3 lead forms, callback widget, no chat or booking system found]
    A3[Hours in directory: Mon-Fri 09-21]
    A4[Email: personal address on gmail]
  end
  subgraph DEC[Decisions]
    D1[Offer = beauty niche: answering, booking, reminders. R15]
    D2[Fact 1: patients book via forms and callback. R14]
    D3[Fact 2: requests after closing time. R14, open question R16]
    D4[Subject 24 chars with clinic name. R13]
    D5[Follow-up angle: reminders raise attendance, cite Cochrane. R22]
    D6[Link only in email 2 with ref code. R23]
  end
  subgraph OUT[Emails]
    E1[Email 1, day 0: 57 words, no link]
    E2[Email 2, day 3: 45 words, link]
    E3[Email 3, day 8: 31 words, close and ask]
  end
  A2 --> D2
  A3 --> D3
  A1 --> D1
  A4 --> D4
  D1 --> E1
  D2 --> E1
  D3 --> E1
  D4 --> E1
  D5 --> E2
  D6 --> E2
  E2 --> E3
```

**Subject:** Заявки з сайту Vela Dent *(Requests from the Vela Dent site)*

**Email 1 (day 0)**
> Добрий день, {ім'я}.
>
> На сайті Vela Dent пацієнти записуються через форми та зворотний дзвінок. Ми налаштовуємо AI-асистентів для клінік, які відповідають пацієнтам удень і вночі, записують у вільні вікна та нагадують про візит.
>
> Хто у вас зараз відповідає на заявки, що приходять після закриття?
>
> Якщо тема не актуальна, просто напишіть, і я більше не турбуватиму.
>
> {відправник}, AlexGPT

*Gloss:* Patients book on your site through forms and a callback. We set up AI assistants for clinics that answer patients day and night, book them into free slots and remind them before the visit. Who answers the requests that come in after closing? If this isn't relevant, just say so and I won't write again.

**Email 2 (about day 3)**
> Добрий день, {ім'я}.
>
> Ще одна думка щодо Vela Dent. Огляд Cochrane показує, що нагадування перед прийомом збільшують кількість пацієнтів, які приходять на візит. Наш асистент може надсилати такі нагадування сам.
>
> Як це виглядає і коли можна поговорити безкоштовно, є тут: {сайт}/?r={ref}
>
> {відправник}, AlexGPT

*Gloss:* One more thought. A Cochrane review shows reminders before an appointment increase how many patients turn up. Our assistant can send those reminders itself. What it looks like, and when we can talk for free, is here: [link]. *(The Cochrane claim is [S28]; the email gives no number because RR 1.14 is modest and the trials were not in dentistry.)*

**Email 3 (about day 8)**
> Добрий день, {ім'я}.
>
> Це мій останній лист. Якщо запис пацієнтів зараз не болить, підкажіть, будь ласка, що найбільше забирає час у вашої команди? Можливо, з цим ми теж допоможемо.
>
> {відправник}, AlexGPT

*Gloss:* This is my last email. If booking isn't a pain right now, what takes most of your team's time? Maybe we can help with that too.

### 3.2 Private clinic: Oxford Medical, Lviv (record 10508)

**Inputs** [S90]:
- Profile:
  - an LLC founded in 2011;
  - headcount 50;
  - director, initials С. О. С.;
  - email: an address on Gmail (masked here).
- Two centres in Lviv.
- Hours Mon–Sat 09:00–19:00 and Sun 11:00–16:00.
- Departments from gynaecology, urology and dermatology to gastroenterology and cosmetology.
- Site scan:
  - no chat widget or online booking system found;
  - a callback widget;
  - messenger links;
  - buttons "Записатись через кол-центр" and "Хочу записатись до лікаря".

**What changes from the dental case:**
- The recipient is a director of a 50-person clinic. For directors and above, a company-specific topic matters more than generic personalisation [S9]. So email 1 names their own booking route, and email 2 is about their range of departments.

```mermaid
flowchart LR
  subgraph IN[Inputs]
    B1[Directory: clinic LLC, Lviv, 2 centres, 50 staff, director]
    B2[Site: booking via call centre and a doctor-request button]
    B3[Hours include Sunday]
    B4[Many departments]
  end
  subgraph DEC[Decisions]
    C1[Offer = beauty niche: answer in a minute, book into free slots. R15]
    C2[Company topic for a director: their booking route. R14, S9]
    C3[Open question: requests when the call centre is closed. R16]
    C4[Follow-up angle: routing patients to the right department. R22]
    C5[Escalation to an administrator stated, no promise of automation. R15, R17]
  end
  subgraph OUT[Emails]
    F1[Email 1: 68 words, no link]
    F2[Email 2: 51 words, link]
    F3[Email 3: 30 words]
  end
  B1 --> C2
  B2 --> C2
  B3 --> C3
  B4 --> C4
  C1 --> F1
  C2 --> F1
  C3 --> F1
  C4 --> F2
  C5 --> F2
  F2 --> F3
```

**Subject:** Запис в Оксфорд Медікал *(Booking at Oxford Medical)*

**Email 1**
> Добрий день, {ім'я}.
>
> На сайті Оксфорд Медікал пацієнти записуються через кол-центр і кнопку «Хочу записатись до лікаря», а центри у Львові працюють і в неділю. Ми налаштовуємо AI-асистентів, які відповідають пацієнтам за хвилину в месенджерах і на сайті та записують у вільні вікна.
>
> Що зараз відбувається зі зверненнями, які приходять, коли кол-центр уже не працює?
>
> Якщо тема не актуальна, просто напишіть, і я більше не турбуватиму.
>
> {відправник}, AlexGPT

*Gloss:* Patients book through your call centre and the "I want to see a doctor" button, and your Lviv centres open on Sundays too. We set up AI assistants that answer patients within a minute in messengers and on the site and book them into free slots. What happens now to requests that arrive when the call centre is closed?

**Email 2**
> Добрий день, {ім'я}.
>
> У вас багато відділень, від гінекології до косметології, і пацієнту не завжди просто зрозуміти, до кого записатися. Асистент може уточнити запит і запропонувати вільний час у потрібного лікаря, а складні питання передати адміністратору.
>
> Як це виглядає і коли можна поговорити безкоштовно, є тут: {сайт}/?r={ref}
>
> {відправник}, AlexGPT

*Gloss:* You have many departments, from gynaecology to cosmetology, and patients don't always know whom to book. The assistant can clarify the request, offer a free time with the right doctor and pass hard questions to an administrator. [link]

**Email 3**
> Добрий день, {ім'я}.
>
> Це мій останній лист. Якщо запис зараз працює добре, підкажіть, будь ласка, що найбільше забирає час у вашої команди? Можливо, з цим ми теж допоможемо.
>
> {відправник}, AlexGPT

### 3.3 B2B wholesale: Halpidshypnyk trading house, Lviv (record 7756)

**Inputs** [S90]:
- Profile:
  - a private enterprise (ПП) founded in 1992;
  - headcount 150;
  - director, initials Т. О. Е.;
  - email o\*\*\*@ on the company's own domain.
- Hours Mon–Fri 09:00–18:00.
- Bearings and drive parts from brands including SKF and NTN.
- The directory text says "директор і менеджери надають професійний підбір, комерційні пропозиції та інформацію про строки постачання".
- Selection by drawing or analogue.
- Site scan:
  - OpenCart with a cart;
  - no chat widget;
  - buttons "Замовити консультацію" and "НАДІСЛАТИ ЗАЯВКУ";
  - site language flag Russian. Per R18 the email is still in Ukrainian.

**What changes:**
- The niche is b2b. The offer there is commercial offers built from the client's prices, plus reports and overdue payments [S91].
- The offer is described as built from 1C prices. Nothing in this record says the company uses 1C, so the email says "from your price list".

```mermaid
flowchart LR
  subgraph IN[Inputs]
    G1[Directory: wholesaler, 150 staff, since 1992, director]
    G2[Text: director and managers prepare offers and delivery terms]
    G3[Text: selection by drawing or analogue, catalogue with filters]
    G4[Site language flag: ru]
  end
  subgraph DEC[Decisions]
    H1[Offer = b2b niche: offers from the price list in a minute. R15]
    H2[Fact quoted from their own text. R14]
    H3[Question: time per offer. R16]
    H4[Write in Ukrainian anyway. R18]
    H5[Follow-up: availability and analogue questions, technical ones to a specialist. R22]
    H6[Close: other b2b tasks, reports and overdue payments. R22]
  end
  subgraph OUT[Emails]
    K1[Email 1: 58 words]
    K2[Email 2: 45 words, link]
    K3[Email 3: 32 words]
  end
  G2 --> H2
  G1 --> H1
  G3 --> H5
  G4 --> H4
  H1 --> K1
  H2 --> K1
  H3 --> K1
  H4 --> K1
  H5 --> K2
  H6 --> K3
  K2 --> K3
```

**Subject:** КП для клієнтів Галпідшипника *(Offers for Halpidshypnyk's clients)*

**Email 1**
> Добрий день, {ім'я}.
>
> На сайті Галпідшипника сказано, що комерційні пропозиції та строки постачання клієнтам готують директор і менеджери. Ми налаштовуємо AI-асистентів, які складають КП з вашого прайсу за хвилину, а менеджер лише перевіряє і надсилає.
>
> Скільки часу у ваших менеджерів зараз іде на одну пропозицію?
>
> Якщо тема не актуальна, просто напишіть, і я більше не турбуватиму.
>
> {відправник}, AlexGPT

*Gloss:* Your site says the director and managers prepare offers and delivery terms for clients. We set up AI assistants that draft an offer from your price list in a minute; the manager only checks and sends it. How long does one offer take your managers now?

**Email 2**
> Добрий день, {ім'я}.
>
> Ще про Галпідшипник. Ви підбираєте підшипники за кресленням або аналогом. Асистент може відповідати на питання про наявність і аналоги з вашого каталогу, а технічні питання передавати фахівцю.
>
> Як це виглядає і коли можна поговорити безкоштовно, є тут: {сайт}/?r={ref}
>
> {відправник}, AlexGPT

*Gloss:* You select bearings by drawing or analogue. The assistant can answer questions about stock and analogues from your catalogue and pass technical questions to a specialist. [link]

**Email 3**
> Добрий день, {ім'я}.
>
> Це мій останній лист. Якщо пропозиції зараз не забирають багато часу, можливо, актуальніші звіти без Excel або щоденний список прострочених оплат? Підкажіть, що з цього болить більше.
>
> {відправник}, AlexGPT

*Gloss:* Last email. If offers don't take much time, maybe reports without Excel or a daily list of overdue payments matter more? Which hurts more?

### 3.4 Validator report

The checks below are deterministic. The lint script runs them on all nine emails.

| Check (rule) | Dental | Clinic | B2B |
|---|---|---|---|
| Subject length, 20–29 chars (R13) | 24 ✓ | 23 ✓ | 29 ✓ |
| Email 1 words, <80 (R12) | 57 ✓ | 68 ✓ | 58 ✓ |
| Emails 2 and 3 words | 45, 31 | 51, 30 | 45, 32 |
| Links in email 1 / 2 / 3 (R23) | 0 / 1 / 0 ✓ | 0 / 1 / 0 ✓ | 0 / 1 / 0 ✓ |
| One CTA per email (R16) | ✓ | ✓ | ✓ |
| Prices, percentages, case numbers (R17) | none ✓ | none ✓ | none ✓ |
| Dashes between clauses, emojis, lists (R18) | none ✓ | none ✓ | none ✓ |
| Every company fact traceable to a source field (R14) | ✓ | ✓ | ✓ |

What a person still has to judge:
- **Dental.** "Після закриття" assumes requests arrive after 21:00. The question form keeps it a question, not a claim.
- **Clinic.** The first-visit price and the free cosmetology consultation in the profile were left out (R17).
- **B2B.** Email 3 offers two tasks in one sentence. It is still one ask, but it is the borderline case for R16.

The 69% of decision makers who dislike AI-written email [S4] is why R20 and the human review in §5 exist. A reviewer should rewrite any sentence that sounds generated.

---

## 4. Expected performance

### 4.1 Method

The expected reply rate is a base rate times a set of multipliers, each with a low, base and high value. Every input is either cited or marked as an assumption. The script `research/scripts/paper_numbers.py` computes everything; its output is in `research/paper_numbers.md` [S92]. The result is a range, not a forecast: the market-transfer term alone spans a factor of three.

**Base rate: replies per recipient of a three-email sequence**

| Case | Value | Source |
|---|---|---|
| Low | 1.5% | Woodpecker median campaign [S8] |
| Base | 2.5% | Smartlead, 25 replies per 1,000 contacts after 3 emails [S6] |
| High | 4.5% | Hunter average per recipient [S4] |

**Table T5. Multipliers**

| Multiplier | Low | Base | High | Basis |
|---|---|---|---|---|
| Small campaigns, ≤50 new recipients a day per mailbox (R4, R7) | 1.0 | 1.2 | 1.4 | Hunter 6.2% for 21–50 recipients vs 4.5% average [S4]; Woodpecker 2.7% for 0–50 vs 1.5% median [S8] |
| Informative personalisation (R14) | 1.0 | 1.1 | 1.3 | Hunter 5.6% vs 3.6% [S4]; Gong [S9]; OR 1.24 [S67]. Base kept small because part of the gap is selection |
| Delivered share of directory addresses (R3) | 0.85 | 0.95 | 0.964 | **assumption**; high = 1 − Hunter's 3.6% bounce [S4] |
| Market and language transfer to Ukrainian SMBs | 0.5 | 1.0 | 1.5 | **assumption**; no Ukrainian benchmark was found (§1.9) |
| Generic-inbox share of the segment | 1 − g × 0.2 | 1 − g × 0.1 | 1.0 | **assumption**; g is the segment's generic-inbox share [S90]; no source measures it |

The high case is capped at Instantly's top-10% threshold, 10.7% [S5]. Without the cap it would exceed it, and a new sender should not plan on top-decile results.

### 4.2 Results per segment

| Segment | Reachable | Generic inbox | Low | Base | High | Replies (low – base – high) |
|---|---|---|---|---|---|---|
| Dental | 79 | 27.8% | 0.60% | 3.05% | 10.7% | 0 – 2 – 8 |
| Private clinics | 338 | 37.6% | 0.59% | 3.02% | 10.7% | 2 – 10 – 36 |
| Tourism | 184 | 31.0% | 0.60% | 3.04% | 10.7% | 1 – 6 – 20 |
| Real estate | 203 | 38.9% | 0.59% | 3.01% | 10.7% | 1 – 6 – 22 |
| Retail | 249 | 47.0% | 0.58% | 2.99% | 10.7% | 1 – 7 – 27 |
| B2B wholesale | 416 | 53.6% | 0.57% | 2.97% | 10.7% | 2 – 12 – 44 |
| Legal & accounting | 214 | 57.0% | 0.56% | 2.96% | 10.7% | 1 – 6 – 23 |
| Insurance | 88 | 58.0% | 0.56% | 2.95% | 10.7% | 0 – 3 – 9 |
| **All focus segments** | **1,771** | | | | | **10 – 53 – 190** |

Reachable counts and generic-inbox shares come from [S90]; rates and replies from [S92].

**What this means.**
- The segments barely differ in expected rate, because the one segment-specific input moves it by less than 0.1 point [S92]. They differ in size.
- **The real differences between segments are not in this model:**
  - how much the offer fits;
  - in dental and clinics, about half the scanned sites show a booking button but no chat or booking system, against 0.9–5.5% in the other segments except tourism (21.6%) [S92];
  - who reads the inbox.
- These are exactly what the first sends should measure (§6), not what a benchmark can supply.

![F3](figures/f3_expected.png)

*Figure F3. Expected replies per segment if every reachable company gets a three-email sequence [S92].*

![F5](figures/f5_reachable.png)

*Figure F5. Reachable companies per focus segment and their share of generic inboxes [S90] [S92].*

### 4.3 From replies to clients

Each step after a reply has an unknown rate. Here are the inputs, with what is known about each:

| Step | Rate | What is known |
|---|---|---|
| Reply is positive (interested or asks a question) | p_pos, unknown | No read source reports it for comparable senders |
| Positive reply or tracked site visit → booked call | p_call, unknown | The website assistant books a free call [S91] |
| Call → paid pilot | p_close, unknown | A paid pilot, then a launch and support; deal values in §5.5 |

Expected clients = recipients × r × p_call × p_close, where r is the reply rate and p_call is counted per reply. With the base 53 replies and illustrative values of p_call = 30% and p_close = 20%, that gives about 3 clients. These two values are not evidence; they show how fast the funnel narrows. The first 300–500 sends should replace them with measured values (§6).

**Throughput.** At 50 emails a day per mailbox and three emails per recipient, one mailbox reaches about 16.7 new companies a workday. All 1,771 focus companies take:
- 106 workdays with one mailbox;
- 53 with two;
- 35 with three [S92].


### 4.4 What can be learned from the sends

Larsen et al. give a sample size per variant of n = 16σ²/δ² for 80% power at α = 5% [S54]. For a reply rate, σ² = p(1 − p).

| Base reply rate | Detect +25% | Detect +50% | Detect +100% |
|---|---|---|---|
| 1% | 25,344 per arm | 6,336 per arm | 1,584 per arm |
| 2.8% | 8,887 | 2,222 | 555 |
| 5% | 4,864 | 1,216 | 304 |

All values are from [S92].

**What follows from the table:**
- The whole focus pool is 1,771 companies. A split test of two subject lines cannot find realistic differences in reply rate within one segment, or even across all of them.
- It can find only a doubling, and only if the base rate is high.
- An underpowered "no difference" is a known pitfall in its own right [S55].
- §6 therefore relies on qualitative review of replies, single changes made across the whole pool, and outcome logging, not on many small A/B tests.

---

## 5. System design

### 5.1 Principles

- **A workflow, not an agent.** The steps are known in advance, so a fixed chain of steps is simpler, cheaper and easier to test than an agent that chooses its own steps [S39].
- **Reliability.** Agents that act in a conversation with a user fail often and inconsistently. On τ-bench, gpt-4o solved 61.2% of retail tasks once and fewer than 25% reliably over 8 tries [S41]. Having to guide a user lowered success by 18–25% [S42].
- **No send tool for the model.** Prompt injection is the top risk in OWASP's LLM list and excessive agency has moved up to third [S43] [S44]. A scraped website is untrusted text. So:
  - the model that reads it has no tools;
  - no model can send email;
  - a person approves every send [S43].
- **Ground every fact.** Retrieval improves factual accuracy over a model's own memory [S40]. The website assistant already refuses to state a fact it cannot quote from the source [S91]. The outreach generator does the same with directory and site fields.
- **Reuse what runs.** The website assistant already keeps versioned prompts in a table, runs an eval loop with an Opus judge, and enforces a daily cost cap [S91]. Outreach reuses all of that.

### 5.2 Pipeline

```mermaid
flowchart TD
  S0[(Supabase: businesses, clusters, site signals)] --> S1[1 Select and filter<br/>deterministic: R1 to R4]
  S1 --> S2[2 Verify address<br/>syntax and MX check]
  S2 --> S3[3 Fact sheet<br/>Haiku: extract facts with source quotes]
  S3 --> S4[4 Write sequence<br/>Sonnet: 3 emails from cached rules and examples]
  S4 --> S5[5 Validate<br/>code: words, links, prices, dashes, quotes match source<br/>Haiku: tone and language]
  S5 -- fails --> S4
  S5 --> S6[6 Review in Telegram<br/>approve, edit, reject with reason]
  S6 -- reject --> L[(outreach.events)]
  S6 -- approve --> S7[7 Queue<br/>scheduled job: per-mailbox daily cap, workdays only]
  S7 --> S8[8 Send through Gmail API<br/>separate domain, Workspace]
  S8 --> S9[9 Watch inbox<br/>reply, bounce, auto-reply]
  S9 --> S10[10 Classify reply<br/>Haiku, then to a person]
  S10 --> L
  S8 --> L
  S9 -- reply or bounce --> STOP[Stop sequence]
```

**Phase 1, drafts only.** Step 8 writes Gmail drafts and a person sends them by hand. This matches the current rule that nothing is sent automatically. It also produces the "manually edited" pattern Hunter associates with higher replies [S4]. Phase 2 sends from the queue after Telegram approval, once the reject rate is low and stable.

**Subagents (steps with a model).**

| Step | Model | Input | Output | Why this model |
|---|---|---|---|---|
| 3 Fact sheet | Haiku 5.5 | activities_text, about_text, hours, site signals, segment offer | 3–6 facts, each with its source field and verbatim quote | extraction is cheap and checkable [S45] |
| 4 Writer | Sonnet 5.5 | fact sheet, segment offer from the site, rules R12–R24, 3 approved examples (cached) | subject and 3 emails in JSON | tone in Ukrainian matters most here; **test** Haiku as writer with the eval loop, at about 1/8 of the cost [S92] |
| 5 Checker | code, then Haiku 5.5 | draft and fact sheet | pass or fail with reasons | deterministic checks first; the model only judges tone and language |
| 10 Reply classifier | Haiku 5.5 | reply text | interested, question, not now, not interested, unsubscribe, auto-reply, bounce | routing only; a person reads every reply |

**Human review (step 6).**
- The archived plan for the website already describes the Telegram pattern: approve a draft in one tap, reject with a comment [S91]. The HITL middleware docs define the same choices: approve, edit, reject, respond [S70].
- n8n's advice is to start with human review on everything and reduce it as confidence grows [S69].
- Telegram limits a bot to about one message a second per chat [S49], which is enough for a review queue of tens a day.
- **Watch for automation bias.** Experts are subject to it, and training does not prevent it [S66]. Once the approval rate is high, the reviewer should get some drafts with planted errors to check that review is still real (§6).

**Data model, a new `outreach` schema next to the directory:**
- `outreach.recipients`: bd_id, segment, address hash, ref code, status.
- `outreach.messages`: recipient, step, subject, body, prompt version, model, token counts, cost, reviewer action and edit distance.
- `outreach.events`: sent, bounced, replied, reply class, unsubscribed, site visit, chat session, booking.

The ref code links an event to the website's chat sessions and bookings. A single shared pool with row-level ownership is enough. AWS calls this the "pool" model: cheapest, with the least isolation [S52]. AlexGPT is one tenant.

### 5.3 Cost minimisation

- **Order the steps.** Run the cheapest checks first. Filtering and address checks are code, and they drop recipients before any model call.
- **Cache the shared prompt.** The writer's rules and examples are the same for every recipient, so they are cached. A cache read costs a tenth of normal input on Haiku and a twentieth on Sonnet [S71] [S47].
- **Batch the drafts.** Drafts are not urgent, so they run through the Batch API at a 50% discount, and the discounts stack with caching [S71].
- **Escalate only when needed.** Use the cheap model unless the eval loop shows the expensive one is needed. Routing between models has saved up to 98.3% of cost on some tasks [S45] and 3.66× at 95% of quality on another [S46]. Those were benchmark tasks, not email writing.
- **Cap the spend.** The daily cost cap that already exists for the website assistant applies here too [S91].
- **Wait before optimising prompts.** Automatic prompt optimisers need a metric and examples. They can cost hundreds of dollars a run [S60] and need a few hundred labelled samples [S61]. They wait until §6 has that data.

### 5.4 Cost per recipient

**Prices.** Read on 2026-12-06:
- Claude API [S71]:
  - Haiku 5.5: $0.10 in / $0.50 out per million tokens, cache read $0.01.
  - Sonnet 5.5: $2 / $10, cache read $0.10.
  - Batch: −50%.
- Google Workspace Business Starter: €6.80 per user a month, excluding tax, as served for the Netherlands region [S72]. A Ukrainian billing price was not read.
- Gmail allows 2,000 messages a day per user, far above our cap [S73].
- Serverless hosting for the link and its tracking (Cloudflare Workers Paid): $5 a month minimum [S74].

**Table A1 (assumptions, also in Appendix B).** Token counts are estimates until the pilot logs real ones.

| Item | Value | Status |
|---|---|---|
| Fact sheet tokens | 4,000 in / 500 out | assumption |
| Writer tokens | 1,500 uncached + 2,500 cached in / 900 out | assumption |
| Checker tokens | 2,000 in / 200 out | assumption |
| Emails per mailbox per workday | 50, all steps | design choice (R7) |
| Workdays per month | 21 | assumption |
| EUR to USD | 1:1 | assumption; the euro amount is used as dollars |
| Reviewer time per recipient | 0, 0.5, 1 or 2 min | unknown, shown as a parameter |
| Reviewer cost | $10/hour | unknown, shown as a parameter |
| Sending domain | not priced | unknown; a registrar price was not read |

**Results** [S92]:

| Component | Per recipient |
|---|---|
| LLM, Sonnet writer, Batch | $0.0066 (without Batch $0.0132) |
| LLM, Haiku writer, Batch | $0.0008 |
| Mailbox: €6.80 ÷ 350 new recipients a month | €0.0194 |
| Hosting: $5 ÷ 350 | $0.0143 (zero at the margin if the website's hosting already covers it) |
| **Total before review** | **$0.040** |
| Total with 0.5 / 1 / 2 min review | $0.124 / $0.207 / $0.374 |

**Review time is the largest cost**, not the models. Reviewing all 1,771 focus companies takes 14.8 hours at 30 seconds each and 59 hours at 2 minutes each [S92]. Each new mailbox also spends 4–6 weeks warming up [S5], about €6.80–10.20 of subscription before it reaches full volume [S92].

### 5.5 Break-even

The campaign pays for itself when the expected value per recipient is at least the cost per recipient:

r × p_call × p_close × V ≥ c, so **r\* = c / (p_call × p_close × V)**

where:
- r is the reply rate;
- p_call × p_close is the share of replies that become paying clients;
- V is the value of a client;
- c is the cost per recipient.

**Values of V.** Three illustrative deal values: $100, $500 and $1,100. They are assumptions for a sensitivity
analysis, not prices or margins.

**Break-even reply rate, with 1 minute of review (c = $0.207)** [S92]:

| Replies that become clients | V = $100 | V = $500 | V = $1,100 |
|---|---|---|---|
| 2% | 10.35% | 2.07% | 0.94% |
| 5% | 4.14% | 0.83% | 0.38% |
| 10% | 2.07% | 0.41% | 0.19% |

**Reading the table.**
- If at least 5% of replies end in a $500 deal, break-even is 0.83%. That is below the base expected rate of about 3%.
- If every client is worth only $100, the campaign needs top-decile reply rates unless more than 10% of replies convert.
- The conversion rates are unknown (§4.3), so this is a sensitivity analysis, not a verdict. Figure F4 shows the full curves.

![F4](figures/f4_breakeven.png)

*Figure F4. Break-even reply rate against the share of replies that become clients, for three deal values [S92].*

---

## 6. Analytics for self-improvement

### 6.1 What to capture, beyond reply rate

| Signal | Why | Where it comes from |
|---|---|---|
| Hard and soft bounces per address source | bounces above 2% cost replies [S8] [S5]; tells which directory addresses are stale | Gmail API, step 9 |
| Reply class: interested, question, not now, not interested, unsubscribe, auto-reply | positive replies, not raw replies, lead to calls; "not interested" and unsubscribes are the complaint proxy that Postmaster won't show at low volume [S14] | classifier, confirmed by a person |
| Time to reply and which step got it | per-step decay [S6]; whether email 3 earns its place | events |
| Reviewer action: approved, edited (edit distance), rejected with reason | the cheapest quality label there is; the same approve/edit/reject data the HITL tools produce [S70] | step 6 |
| Visits from the ref link, separated from scanners | the only bridge from email to site; scanner clicks must be removed [S21] | the website's chat sessions, with ref |
| Chat sessions, booked calls, show-ups, pilots, payments | the outcome that pays; join by ref code to the email that caused it | the website's chat sessions and bookings, CRM notes |
| Segment, site signals, generic vs named inbox, fact types used | to find where the offer fits, which §4 could not model | outreach.recipients, outreach.messages |
| Prompt version and model per message | to tell a better prompt from a better segment | outreach.messages, like the website assistant's prompt versions [S91] |

**Opens are not on the list.**
- MPP makes them meaningless for a large share of readers [S19] [S20].
- Hunter's data links open tracking with fewer replies [S4].
- No pixel is sent (R9).

**Clicks count only after filtering.** A click within seconds of delivery, or with no session on the site after it, is treated as a scanner [S21].

### 6.2 The loop

```mermaid
flowchart LR
  A[Drafts and sends<br/>prompt vN] --> B[Events<br/>bounces, replies, ref visits, bookings]
  A --> R[Reviewer edits<br/>and reject reasons]
  B --> C[Weekly review<br/>read every reply, tag reasons]
  R --> C
  C --> D{Change one thing<br/>across the whole pool}
  D --> E[Eval loop<br/>synthetic recipients, Opus judge]
  E -- passes --> F[prompt vN+1 active]
  F --> A
  C --> G[Segment and offer decisions<br/>stop, expand, rewrite offer]
```

### 6.3 Rules for learning from small numbers

- **Change one thing at a time across the whole pool**, then compare it with the period before. Don't split a few hundred sends into arms. §4.4 shows such tests cannot detect realistic effects. "No significant difference" from an underpowered test is a known pitfall [S55]. The before-and-after comparison is confounded by time, so record the date of each change and read it alongside the qualitative evidence.
- **Don't use a bandit yet.** In an experiment with 1,119 students and three subject lines, no arm was significantly better, yet Thompson sampling heavily favoured one of them [S56]. Bandits suit organisations already testing at scale [S57].
- **Don't peek and stop early.** Repeatedly checking a test and stopping when it looks good inflates false positives [S54] [S55].
- **Expect novelty effects.** A new format can do well at first and then fade [S54] [S55].
- **Check the counts.** If the number of messages logged per arm or step doesn't match what was planned, find out why before reading results [S55].
- **Read the funnel to the end.** A subject that lifts replies but not bookings is not a win [S55].
- **Optimise prompts later.** Automatic prompt optimisation needs a few hundred labelled examples [S61]. Optimisers overfit by 5–20% between training and test scores [S58]. Wait until there are several hundred reviewed and outcome-labelled messages; until then, change prompts by hand from the weekly review.
- **Score leads later.** The literature mostly uses decision trees and logistic regression [S63]. It warns about small, imbalanced datasets [S65]. One SME reached good accuracy with gradient boosting on 16,600 CRM records [S64]. We will have hundreds of outcomes, not thousands, so a simple model on segment and site signals is the most that is justified.
- **Keep the reviewer honest.** Reviewers drift towards approving everything [S66]. Each week, slip one or two drafts with a planted error into the queue and record whether they are caught.

### 6.4 The first 300 sends

Sends 1–300 test the system, not the market. In that phase:
- **Review.** Read every reply. Log reviewer time per draft so §5's main cost becomes a measured number.
- **Measure.** Record the bounce rate per address type, and p_pos, p_call and p_close as they arrive.
- **Decide.** At 300 sends, update Tables T5 and A1 with measured values and re-run the script.

---

## Appendix A. Data used

| Item | Value | Source |
|---|---|---|
| Companies in the directory | 6,605 | [S90] |
| Reachable, all clusters | 5,455 | [S90] |
| Reachable in focus segments | 1,771 | [S90] |
| Companies with a description | 99.9% | [S90] |
| Companies with a website | 90.1% | [S90] |
| Companies with an email | 91.1% | [S90] |
| Generic addresses (info@, office@ and similar) | 42.8% of addresses | [S90] |
| Freemail addresses | 33.5% of addresses | [S90] |
| Sites scanned successfully | 1,673 of 1,919 | [S90] |
| Sites with a chat widget | 8–13% depending on segment | [S90] |

"Reachable" means:
- has an email;
- not terminated or terminating;
- not a municipal or public legal form (КНП, КП, ДП, ДУ, КЗ, КУ, ГО, ОСББ).


## Appendix B. Assumptions

| # | Assumption | Value | Where used | How to replace it |
|---|---|---|---|---|
| B1 | Delivered share of directory addresses | 0.85 / 0.95 / 0.964 | T5 | bounces in the first 300 sends |
| B2 | Market and language transfer | 0.5 / 1.0 / 1.5 | T5 | reply rate in the first 300 sends |
| B3 | Generic-inbox penalty | 0.8 / 0.9 / 1.0 on the generic share | T5 | reply rate by inbox type |
| B4 | Token counts per step | Table A1 | §5.4 | logged usage per message |
| B5 | Workdays per month | 21 | §5.4 | — |
| B6 | EUR = USD | 1:1 | §5.4 | current exchange rate |
| B7 | Reviewer time and rate | 0–2 min, $10/h | §5.4, §5.5 | logged review time |
| B8 | p_pos, p_call, p_close | unknown | §4.3, §5.5 | measured |
| B9 | Follow-up gaps | 3 and 5 workdays | R21 | — (not testable at this n; keep) |
| B10 | Sending domain cost | unknown | §5.4 | registrar price |

## Appendix C. Reproducing the numbers

```
.venv/bin/python research/scripts/data_analysis.py   # directory analysis, read-only
.venv/bin/python research/scripts/paper_numbers.py   # §4 and §5 numbers, figures F1–F5
python3 research/scripts/lint_drafts.py research/examples_drafts.json   # §3.4
python3 research/scripts/build_paper.py              # numbering of citations and the reference list
```

Both database scripts open a read-only transaction. No script sends email.

## Appendix D. Claims in the original reading list that the sources do not support

| Claim | What the source says |
|---|---|
| Irrelevance is the top complaint about cold email | Too sales-focused is first (65%); irrelevance second (61%) [S4] |
| Long sequences raise complaints (Belkins) | Not in the study [S7] |
| Routing saves 85%+ at 95% quality (RouteLLM) | Up to 3.66× cost saving at 95% quality [S46] |
| Bandits for cold-email subject lines (Yanez et al.) | The study is about reminder emails to students and found no significant arm [S56] |
| DMARC is RFC 7489 | RFC 7489 is obsoleted by RFC 9989 [S75] |

## Appendix E. Sources listed but not cited

These could not be read, so they are not cited:
- **S2** (Cochrane 2023 update; the 2009 version is cited instead).
- **S10, S11, S24, S27, S51, S53, S62.**

The reasons are in `research/source_ledger.md`.

---

## References

REFERENCES_PLACEHOLDER
