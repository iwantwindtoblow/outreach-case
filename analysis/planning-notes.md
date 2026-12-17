Agency Lead Engine: Plan & Recommendations
Summary of the brainstorm on turning ~7,000 scraped Ukrainian business entries into a targeted, agentic outreach pipeline. Interpersonal and revenue topics are intentionally left out, and so are internal notes on competitors, pricing and delivery.
1. Core principle
The pre-outreach analytics only needs to answer one question: who do we contact first, and with which offer? Anything that doesn't feed that decision is trivia. There's no outcome data yet (nobody has been contacted), so:
• Phase 1: build a rule-based fit score from explicit hypotheses.
• Phase 2: treat the first outreach round as an experiment that generates labelled data (replied / call booked / closed, per segment and offer).
• Phase 3: use that labelled data to build a real fit model across all 7,000.
2. Data we have
• Hard/discrete: head count, primary industry, secondary industries/sub-industries, areas of operation.
• Contact: emails, phone numbers.
• Website URL (every entry has one).
• Free text: ~400-word company description (richest signal; use it).
Descriptive stats (e.g. "half are agencies") are useful only to find the dominant segments, not as insights in themselves.
3. Step-by-step data work
1.  Finish the scrape; dedupe and check missing fields.
2.  Descriptive pass: distribution of industries, sub-industries, head count bands, regions. Identify the biggest/dominant segments.
3.  LLM feature extraction from the description (fixed schema, structured JSON output). Suggested fields:
    ◦ Business model: B2B / B2C / marketplace / mixed
    ◦ Main conversion action: booking/appointment, purchase, lead form, info only
    ◦ Size band (cross-check with head count)
    ◦ Signals of internal complexity: many locations, document-heavy work, compliance/audit, logistics, large catalog
    ◦ Likely pain points (short list)
4.  Website analysis layer: extend a teammate's UI/UX agent with an extra prompt/layer so one scan returns:
    ◦ UI/UX issues + an overall website quality score
    ◦ Has chatbot? (yes/no)
    ◦ Has booking/contact/lead forms?
    ◦ Business type confirmation (B2B/B2C/marketplace)
    ◦ Does this business type need a chatbot/booking assistant?
5.  Combine into classes (section 4) and a fit score (section 5).
4. Classes: based on what we'd sell, not industry
Industry is a proxy. The class is effectively the offer; the industry shapes how the offer is phrased and which demo asset is shown.
Class
Typical businesses
Primary offer
A. Conversion/booking B2C
Clinics, salons, services, hospitality
Booking/info chatbot + website redo
B. Marketplaces / catalog-heavy
Shops, catalogs, marketplaces
Website redo + navigation/search assistant
C. B2B sellers
Manufacturing, steel, wholesale, industrial
Agentic lead-gen / automated outreach system
D. Larger companies (~50+ staff)
Any industry
Internal tools: document processing, audit, CI/CD, workflow automation
Notes:
• Class D needs aren't visible from the website, so outreach is a discovery conversation rather than a fixed pitch.
• Refine/split classes once the descriptive pass shows the dominant industries (aim for ~10-15 meaningful segments, e.g. "small clinics with weak sites", "mid-size B2B manufacturers").
• Let the agents propose the classification first, then review what comes back.
5. Fit score
Simple and consistent beats clever. Example point system:
• Weak website / many UI/UX issues: +
• No chatbot where the business type needs one: +
• Booking/conversion-driven business: +
• Reasonable head count (can afford it): +
• Clear B2B sales motion (for class C): +
Rank all 7,000 within each class. The scoring engine passes results to the orchestrator, which decides whether to reach out.
6. Trial batch
• Don't just take the top 100 overall. Take ~20-30 from the top of each class/segment so the trial tests every hypothesis.
• Human review of the first batch before anything is sent.
• Track per lead: segment, offer, asset shown, reply, call booked, closed, objections/pain points mentioned.
7. Demo assets / gallery
• Build a gallery web page where each company sees assets relevant to it (heavy-industry B2B gets an industrial example, not a coffee-shop one).
• Pick the top 5-6 segments by size and fit score; build 2-3 assets each. Don't try to cover everything.
• Live demos where possible: e.g. a working chatbot auto-trained on the lead's own website, generated per lead.
• Real showcases: audit platforms (internal + financial), CI/CD audit, document processing.
• Public agent repos can be rebuilt into demos, but label them as demos. No invented impact numbers or fake case studies.
8. Technical cost planning (to do)
• Estimate LLM API cost per lead: description extraction + website scan + offer/message generation, times ~7,000.
• Estimate per-client running costs for deployed chatbots/agents (tokens per conversation, hosting).
• Decide what can run locally (e.g. open models for classification/extraction, embeddings) vs. what needs frontier APIs (outreach copy, complex agents).
• Use cheap models for bulk passes and stronger ones only for top-ranked leads.
9. Immediate next steps
1.  Finish scrape + clean.
2.  Descriptive pass to find dominant segments.
3.  Define the extraction schema and run the LLM classification.
4.  Add the chatbot/business-type layer to the UI/UX tool.
5.  Fit score + trial batch selection.
6.  API cost / local-model estimates.
7.  Build assets for the top segments.


Where embeddings help your plan

Finding segments (steps 2 and 4). Your notes say "let the agents propose the classification first" and aim for 10–15 segments. Clustering the descriptions finds groups the KVED codes miss, like "dental clinics", "metal-structure manufacturers" or "online shops for tactical gear". An LLM then names each cluster from a sample of its members. That's a better starting point than guessing classes up front.
Lookalikes later (Phase 3). After the first outreach round, "find more companies like the ones that replied" is exactly what embeddings do well. That's the payoff of having them ready.
Search. "Show me everyone who does logistics with multiple warehouses" works without exact keywords.