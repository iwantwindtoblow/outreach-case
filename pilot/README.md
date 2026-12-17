# pilot: find out what a good email is before automating it

The obvious way to build an outreach generator is to write a prompt and tune it until the output looks fine. I
did the reverse. First, the best emails a strong model could write with no cost limit, for 20 real businesses.
Then a person grades them. The grades become a written rubric. Only then is the cheap automated pipeline built,
and it is held to that rubric.

```
 ceiling                 grades                   rubric                  agent
 strong model, no   ──►  a person marks each  ──► hard rules (fail) +  ──► cheapest model that
 cost limit, 20          email pass/fail with     soft rules (feedback)    still passes the rubric;
 real businesses         comments                 + additions per round    judge checked against grades
```

## What happened

**Choosing the 20.** [`pick_prospects.py`](pick_prospects.py) took a fixed quota from each of the 8 focus
segments (3 private clinics, 2 dental, 3 tourism, 2 real estate, 3 retail, 3 wholesale, 2 legal, 2 insurance).
Each pick had a Ukrainian-language site with no chat widget, an email, the director's name, and wasn't closed or
public. The database was read in a read-only transaction. One clinic (Oxford Medical) was fixed in advance as the
reference case; the rest were random with a fixed seed, plus 4 reserves per segment.

**The ceiling.** For each business, [`fetch.py`](fetch.py) saved the homepage and a few chosen pages (refusing to
run from the home IP, and flagging captcha and bot-check pages). [`view.py`](view.py) printed a compact version of
each page for the model and logged how many characters it was shown, so the cost of each email could be
estimated afterwards. The model wrote each email together with the evidence behind it: a verbatim quote and URL
for every claim about the site. [`ground.py`](ground.py) then checked every quote against the saved pages in code.

**The grades.** [`app/`](app/) is a small local grading app: each business with its email, evidence and cost, and
a pass/fail with a comment. **All 5 graded v1 emails failed.** They were accurate, but they read like a list of
facts about the site: "I saw your prices, your doctors, your FAQ". The reviewer's comment on the reference clinic
became the brief: write about what a customer runs into before booking, and what that costs the business.

**The rubric.** [`rubric_v1.md`](rubric_v1.md) turns the grades into rules. ("The user" in it is the person
grading.)

- **Hard criteria, one fail fails the email:** H1 reads as one person's coherent thought; H2 no scripted specifics
  (prices, doctors' names, product codes stay in the demo, not the email); H3 personalisation is a judgement
  about the customer's experience, with what it costs; H4 every observation is backed by a checked quote; H5 no
  invented proof; H6 Ukrainian, formal, correct greeting; H7 not spam-shaped.
- **Soft criteria, fed back into a retry:** shape, readability, length, copywriting tells, the ownership test
  ("could any company have received this?"), and that the demo carries the hard specifics.
- **Additions after the second round:** write as "we", skip praise that lists features, say why each gap is a
  gap, present judgements as our opinion, and point the call to action at booking on the demo page.

A second round (v2) applied the brief; [`view2.py`](view2.py) and [`compile_v2.py`](compile_v2.py) are its
versions of the view and accounting steps.

## What carried into the agent

The rubric is the agent's judge prompt, almost unchanged, with one hard rule added later (H8, tone: no judgement of how the site looks, and consequences
stated as possibilities rather than verdicts on the business's customers). Grounding moved from
a separate script into the scout: every quote is checked against the page it came from. The cost accounting here
gave the baseline the cheap version was measured against: the agent now runs on Claude Haiku at about
$0.02–0.05 per business.

## Files

| File | What it does |
|---|---|
| [`pick_prospects.py`](pick_prospects.py) | Picks the 20 (plus reserves) by segment quota. |
| [`fetch.py`](fetch.py) | Saves homepages and chosen pages with Playwright; IP check; bot-check detection. |
| [`view.py`](view.py), [`view2.py`](view2.py) | Compact page views for the model; log characters shown for cost estimates. |
| [`ground.py`](ground.py) | Checks every quoted claim against the saved pages. |
| [`compile.py`](compile.py), [`compile_v2.py`](compile_v2.py) | Build the app's results and the cost accounting per round. |
| [`app/`](app/) | The grading app: `python app/serve.py` → http://localhost:8020. |
| [`rubric_v1.md`](rubric_v1.md) | The rubric, with the additions from each round. |

Not included: the candidates, saved pages, emails and grades. They name real businesses and their directors.
The scripts are unchanged from the working repo, so their paths refer to that layout.
