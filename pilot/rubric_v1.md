# Outreach email rubric, version 1

Source: the user's grades on pilot v1 (`grades.json`; 5 graded, all fail, 8 Dec 2026). The 10508 comment is the
master brief. The user is not the final authority on what converts, so items marked *(judgement)* are our own
reading of good practice and should be revisited once live results exist.

How the judge uses it: each item is pass/fail. **Any FAIL on a hard item fails the email.** Soft items are noted
and fed into the retry prompt, but they don't fail the email.

## Hard criteria (one fail = email fails)

H1. **Reads as one person's coherent thought.** The paragraphs develop a single argument: we looked at your site,
    this is what a customer runs into, this is what it costs you, this is what we'd do, here is proof. FAIL if the
    sentences read like bullet points turned into prose, i.e. a string of separate facts with no line of reasoning
    between them.

H2. **No scripted-sounding specifics in the email.** Doctor names, product codes, prices, package names, exact
    counts and step-by-step scenarios stay out of the email and go into the mockup. FAIL if the email quotes
    figures or names from the site to prove that we read it (e.g. a price, a doctor's name, an implant brand and
    its stages). One plain, recognisable observation is fine ("the booking step only shows the doctor's name"),
    and so is mentioning "your website".

H3. **Personalisation is a judgement about the customer's experience on their site.** It names 2 or 3 real gaps
    a first-time customer hits before booking or buying: information that is missing, hidden or hard to reach,
    contact only during working hours, a callback instead of an answer. It also names what those gaps cost the
    business (calls, staff time, lost clients). FAIL if the email only repeats what exists on the site, or only
    says "you have no chatbot".

H4. **Every observation is backed internally** by a verbatim quote and URL that passed the code grounding check.
    FAIL if any claim about their site has no evidence, or contradicts it.

H5. **No invented proof.** No client counts, results, case numbers or awards that `research/company_context.md`
    doesn't support. Capabilities beyond the bot are limited to what the company context lists. FAIL on any
    unsupported claim (mark it [VERIFY] instead).

H6. **Ukrainian, formal "ви", natural vocative greeting** ("Добрий день, пані Ольго!"), addressed to the brand, not
    to a branch city. FAIL on wrong language, a wrong vocative or a city-scoped address when the brand covers
    more.

H7. **Not spam-shaped.** No hype, no exclamation runs, no fake urgency, no emojis, no ALL CAPS, at most one link
    (the mockup), and no attachments. FAIL if it reads like a mass cold email.

## Soft criteria (noted, fed back into a retry)

S1. **Shape** *(judgement)*:
    - a short honest note on the site;
    - the gaps and their consequence;
    - what we do and what it means for them;
    - one line that we build more than bots;
    - the mockup link with one line on what's inside;
    - a light ask (reply, or book a call).
    This is guidance, not a template: order and weight follow the case.

S2. **Readability**: real paragraphs, and bold on 2 or 3 key phrases at most.

S3. **Length** *(judgement)*: about 150–230 words. Long enough for a coherent thought, short enough to read on a
    phone.

S4. **Copywriting tells** (human-copywriting skill):
    - no em or en dashes;
    - no "не X, а Y" or "not X but Y" contrasts;
    - no forced triads;
    - no one-line closer that restates;
    - no stock phrases ("у сучасному світі", "інноваційні рішення");
    - sentence lengths vary.

S5. **Ownership test**: could almost any company have received this? If yes, the gaps are too generic.

S6. **Mockup carries the hard specifics**:
    - demo-chat scenes built from their real doctors, products and prices;
    - calculator inputs with sources;
    - an asset list.
    The email promises only what the mockup actually contains.

## Notes from the grades worth keeping
- "Prices only on request", "no information about the specialist at the booking step" and "FAQ not on the main
  page" are the kind of gaps the user found persuasive. The underlying logic: the site tries to let people decide
  on their own, yet still pushes them to call.
- Gaps that are entirely missing (no doctor list, no booking page, no prices) count too: we can build them.
- The scout should look for gaps along the customer's decision path, not collect facts. Its output to the writer
  is judgements plus internal evidence.

## Additions v1.1 (9 Dec 2026, user's review of 10508 v2)
- **Voice:** write as "we / our team", never "I".
- **No praise that lists generic features** ("many specialties, doctor cards, online booking"). It feels
  valuable to us because we retrieved it. To them it's filler. Go straight to how their site looks to a customer.
- **Every gap says why it's a gap:** "the FAQ exists" is not enough. Say why nobody sees it (for example, it
  isn't on the path to booking).
- **What we do, then why it fits them, in one move:** "we build X, Y and Z, and for you the most useful is …".
  Avoid hypotheticals like "для вас це був би чат".
- **Bold the breadth of the value, not one feature.** Bold should cover the strongest benefits: complex
  questions answered, one place for every channel, insight into what customers ask. Booking alone is weak.
- **Say plainly that the demo was built for them**, on their real data and their actual problems.
- **The call to action points to booking at the end of the demo page.** "Reply to this email" is the fallback.
- **Judgements about their site are presented as our opinion** ("на нашу думку"), not as absolute verdicts.
- **Every rewrite runs the human-copywriting skill in full**: the workflow, `prose_check.py`, the five tells that
  survive a rewrite, and the ownership test. Following the rules from memory doesn't count.
