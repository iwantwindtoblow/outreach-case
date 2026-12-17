# Company context: what we sell and where outreach lands

**Source:** the agency's own website and its assistant's code, read on 2026-12-06. This is a generalised summary
for the case: the agency's price list, client cases, team, infrastructure and booking setup are left out on
purpose. The rubric (`pilot/rubric_v1.md`, H5) uses this file as the limit of what an email may claim.

## 1. What we sell

- **AlexGPT** is a small automation agency.
- **What it does:** AI assistants that take repeating work off small and medium Ukrainian businesses: client
  messages, requests (leads), documents, team AI skills, finding clients, operations, analytics and finance.
- **Integrations it works with** are the tools these businesses already use: messengers, accounting and CRM
  systems, booking systems, delivery services, spreadsheets.
- **How a client starts:** a free first call, then a short pilot on one task with one agreed number, then a
  launch and support.
- **Promises it makes:**
  - read-only access to a client's accounting system first;
  - nothing is written without a person confirming;
  - the client owns the system;
  - the assistant introduces itself as an assistant.

## 2. The conversion path after an email

When this was written, an email would lead to the agency's website, its chat assistant and a booked call. (The
agent later replaced the website link with a personal demo page per business; see `research/README.md`.)

- **Attribution gap:** the website kept no per-recipient link parameter, so a visit or booking that came from an
  email could not be traced back to it. §6 of the paper specifies a per-recipient code; the agent's demo pages
  solve it with a random token per business.

## 3. Tone rules already in force

These apply to outreach copy too, because the website's assistant and the emails speak for the same company:

- Warm, plain, brief, like a person texting a business owner they respect. Formal "ви" in Ukrainian.
- No filler, no sales gloss ("powerful, seamless, unlock"), no "not X but Y", no dashes between clauses, no emojis
  or lists.
- Never invent a service, client, number, feature or integration.
- No prices in the chat.
- Ukrainian for Ukrainian businesses. Russian only on request.

## 4. Proof assets, and how trustworthy they are

The agency's website shows client cases, but their numbers could not be verified: some are described as working
estimates, several still contain placeholders. **The paper treats case numbers as unverified. The generator must
not quote a case number in an email until the owner marks it verified.**

## 5. Infrastructure we can reuse

- **Versioned prompts and an eval loop:** the website's assistant is tested with synthetic customer personas, a
  cheap model playing the customer and a strong model grading against a strict rubric of failure conditions. The
  same method fits outreach drafts.
- **Cost control:** a daily cost cap, and every model call priced. Claude prices checked 2026-12-02:

  | Model | Input | Output | Cache read | Cache write | Unit |
  |---|---|---|---|---|---|
  | Haiku 5.5 | 0.10 | 0.50 | 0.01 | 0.125 | $/MTok |
  | Sonnet 5.5 | 2 | 10 | n/a | n/a | $/MTok |
  | Opus 5.5 | 4 | 20 | n/a | n/a | $/MTok |

  This matches the prompt-caching page read for S47.
- **Email sending:** the agency's own domain sends its booking codes. **Cold outreach should not go through that
  sender or domain.** A cold campaign that draws complaints would damage the reputation the booking codes rely
  on. §5 recommends a separate sending domain.
- **Human approval:** an earlier design of a team assistant in Telegram already had the pattern: outgoing messages
  wait for approval, approve a draft in one tap, reject with a comment. This is the reviewer UI for §5.

## 6. Mapping our clusters to offers (for offer choice in §2)

| Our k-means cluster | Offer |
|---|---|
| 3 dental, 10 private clinics | support + booking |
| 20 tourism and hospitality | support + booking |
| 12 retail and online stores | support, analytics |
| 19 B2B wholesale, 5/16/17 manufacturing | documents, analytics, finance |
| 2 legal and accounting, 0 real estate, 22 insurance | leads, documents |
| others | general wording plus the free call |

## 7. What this changes in the outline

- **§2 message design:** the call to action is the free call; prices are not mentioned in the email; case numbers
  are not quoted unless verified; offer choice follows the table above; tone follows §3.
- **§4 expected performance:** the funnel is reply **or** site visit → booked call.
- **§5 system design:** reuse the versioned prompts, the eval loop with a judge, the approval queue and the cost
  cap; add a separate sending domain.
- **§6 analytics:** add a per-recipient link parameter, join visits and bookings back to the outreach log, and
  filter clicks from security scanners [S21].
- **§5 unit economics:** deal values are inputs to the break-even; close rates stay unknown.
