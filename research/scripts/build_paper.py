"""Builds docs/outreach_paper.md from research/paper_src.md.

[S#] tags become [n], numbered by first appearance, and the reference list is generated with tier labels.
Fails if a cited source has no entry here, or if an entry is not marked full or partial in the ledger.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ACC = "accessed 2026-12-06"

REF = {  # id: (tier, citation, url)
    "S1": ("A", "Sahni N.S., Wheeler S.C., Chintagunta P. (2018). Randomised field experiments on name personalisation in marketing email. *Marketing Science* 37(2):236–258. Abstracts read.", "https://econpapers.repec.org/RePEc:inm:ormksc:v:37:y:2018:i:2:p:236-258"),
    "S3": ("A", "Kong R., Zhang C.C. et al. (2022). Multi-objective personalization in multi-stakeholder organizational bulk e-mail: a field experiment. CSCW. arXiv 2302.11156.", "https://arxiv.org/pdf/2302.11156"),
    "S4": ("B", "Hunter (2026). The State of Email Outreach 2026. Data from 31M emails sent in 2025, plus surveys.", "https://hunter.io/the-state-of-cold-email"),
    "S5": ("B", "Instantly (2026). Cold Email Benchmark Report 2026. Platform data, 1 Jan–18 Dec 2025.", "https://instantly.ai/cold-email-benchmark-report-2026"),
    "S6": ("B", "Smartlead (2026). Do cold email follow-ups work? 850M+ emails, Jan–Jun 2026.", "https://www.smartlead.ai/benchmarks/do-cold-email-follow-ups-work"),
    "S7": ("B", "Belkins (2025). Sales follow-up statistics. 7.53M emails.", "https://belkins.io/blog/sales-follow-up-statistics"),
    "S8": ("B", "Woodpecker (2026). Cold email benchmarks. Platform data, last 90 days of 2025.", "https://woodpecker.co/cold-email-benchmarks/"),
    "S9": ("B", "Gong Labs. 4 data-backed ways to increase your email reply rate. 30k+ prospecting emails, 250+ companies.", "https://www.gong.io/blog/4-data-backed-ways-to-increase-your-email-reply-rate-and-book-that-meeting"),
    "S12": ("C", "Google. Email sender guidelines and FAQ (Workspace Admin Help 81126, 14229414).", "https://support.google.com/a/answer/14229414"),
    "S13": ("C", "Google. Top 10 Gmail sender issues (Gmail Help 15256272).", "https://support.google.com/mail/answer/15256272"),
    "S14": ("C", "Google. Postmaster Tools dashboards (Gmail Help 14668346).", "https://support.google.com/mail/answer/14668346"),
    "S15": ("C", "Microsoft (2025). Strengthening the email ecosystem: Outlook's new requirements for high-volume senders.", "https://techcommunity.microsoft.com/blog/exchange/strengthening-email-ecosystem-outlooks-new-requirements-for-high-volume-senders/4399730"),
    "S16": ("C", "Yahoo. Sender Hub: best practices and FAQ.", "https://senders.yahooinc.com/"),
    "S17": ("C", "Levine J., Herkula T. (2017). RFC 8058: Signaling one-click functionality for list email headers.", "https://datatracker.ietf.org/doc/html/rfc8058"),
    "S18": ("C", "Kucherawy M., Zwicky E. (2015). RFC 7489: DMARC. Obsoleted by RFC 9989. §1–6.7 read.", "https://datatracker.ietf.org/doc/html/rfc7489"),
    "S19": ("C", "Mailchimp. Apple Mail Privacy Protection FAQ.", "https://mailchimp.com/help/apple-privacy-faq/"),
    "S20": ("C", "Bloomreach (updated 2026-07-16). Working with Apple Mail Privacy Protection.", "https://documentation.bloomreach.com/engagement/docs/working-with-apple-mail-privacy-protection"),
    "S21": ("C*", "CMSWire (27 Oct 2026). Did Apple and Gmail break email measurement or just expose it? Opinion; cited for a qualitative point only.", "https://www.cmswire.com/digital-marketing/did-apple-and-gmail-break-email-measurement-or-just-expose-it/"),
    "S22": ("A", "Dada E.G. et al. (2019). Review of machine learning for email spam filtering. *Heliyon* (PMC6562150). Abstract and §1–3.3 read.", "https://pubmed.ncbi.nlm.nih.gov/31211254/"),
    "S23": ("A", "Bhowmick A., Hazarika S.M. (2016). Machine learning for e-mail spam filtering: review, techniques and trends. arXiv 1606.01042.", "https://arxiv.org/abs/1606.01042"),
    "S28": ("A", "Gurol-Urganci I. et al. (2013). Mobile phone messaging reminders for attendance at healthcare appointments. Cochrane CD007458. Abstract read.", "https://www.cochrane.org/evidence/CD007458_mobile-phone-messaging-reminders-attendance-healthcare-appointments"),
    "S39": ("C", "Anthropic (2024). Building effective agents.", "https://www.anthropic.com/research/building-effective-agents"),
    "S40": ("A", "Lewis P. et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. NeurIPS.", "https://arxiv.org/abs/2005.11401"),
    "S41": ("A", "Yao S. et al. (2025). τ-bench: a benchmark for tool-agent-user interaction. ICLR.", "https://arxiv.org/abs/2406.12045"),
    "S42": ("A", "Barres V. et al. (2025). τ²-bench: evaluating conversational agents in a dual-control environment.", "https://arxiv.org/pdf/2506.07982"),
    "S43": ("C", "HackerOne. OWASP Top 10 for LLM applications 2025.", "https://www.hackerone.com/ai/owasp-top-10-llms-2025"),
    "S44": ("C", "Cloud Security Alliance (Oct 2026). The OWASP Top 10 for LLM applications 2026: what changed and why it matters.", "https://cloudsecurityalliance.org/articles/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters"),
    "S45": ("A", "Chen L., Zaharia M., Zou J. (2023). FrugalGPT. Preprint, arXiv 2305.05176.", "https://arxiv.org/abs/2305.05176"),
    "S46": ("A", "Ong I. et al. (2024). RouteLLM: learning to route LLMs with preference data. Preprint, arXiv 2406.18665.", "https://arxiv.org/html/2406.18665v3"),
    "S47": ("C", "Anthropic. Prompt caching (Claude API docs).", "https://platform.claude.com/en/docs/build-with-claude/prompt-caching"),
    "S49": ("C", "Telegram. Bots FAQ.", "https://core.telegram.org/bots/faq"),
    "S52": ("C", "AWS. Guidance for multi-tenant architectures on AWS.", "https://docs.aws.amazon.com/solutions/multi-tenant-architectures-on-aws/"),
    "S54": ("A", "Larsen N. et al. (2023). Statistical challenges in online controlled experiments: a review of A/B testing methodology. *The American Statistician*, doi 10.1080/00031305.2023.2257237. arXiv 2212.11366.", "https://arxiv.org/pdf/2212.11366.pdf"),
    "S55": ("A", "Dmitriev P., Gupta S., Kim D.W., Vaz G. (2017). A dirty dozen: twelve common metric interpretation pitfalls in online controlled experiments. KDD.", "https://www.microsoft.com/en-us/research/uploads/prod/2020/08/2017-08-KDDMetricInterpretationPitfalls.pdf"),
    "S56": ("A", "Yanez F.J., Zavaleta-Bernuy A., Han Z. et al. (2022). Increasing students' engagement to reminder emails through multi-armed bandits. Workshop paper, arXiv 2208.05090.", "https://arxiv.org/pdf/2208.05090"),
    "S57": ("C*", "Bain & Company (2021). Rolling out multi-armed bandits for fast, adaptive experimentation. Qualitative point only.", "https://bain.com/insights/rolling-out-multiarmed-bandits-for-fast-adaptive-experimentation"),
    "S58": ("A", "Yang C. et al. (2024). Large language models as optimizers (OPRO). ICLR.", "https://arxiv.org/pdf/2309.03409"),
    "S60": ("C", "DSPy documentation: optimizers (MIPROv2), metrics.", "https://dspy.ai"),
    "S61": ("A", "Ramnath K. et al. (2025). Survey of automatic prompt optimization. arXiv 2502.16923. §1–11 read.", "https://arxiv.org/html/2502.16923v1"),
    "S63": ("A", "Wu M., Andreev P., Benyoucef M. (2023). Systematic review of lead scoring models (44 studies). *Information Technology and Management* (PMC9890437). Abstract and §1–2 read.", "https://pmc.ncbi.nlm.nih.gov/articles/PMC9890437/"),
    "S64": ("A", "González-Flores et al. (2025). Machine-learning lead scoring in one B2B SME. *Frontiers in Artificial Intelligence*. Abstract and §1–5 read.", "https://www.frontiersin.org/articles/10.3389/frai.2025.1554325/full"),
    "S65": ("A", "Lee J.Y. et al. (2026). Predictive lead scoring models: a contemporary review of identified gaps and future directions. *Malaysian Journal of Science* 45(SI1):44–57.", "https://ajap.um.edu.my/index.php/MJS/article/view/61395"),
    "S66": ("A", "Parasuraman R., Manzey D.H. (2010). Complacency and automation bias in human use of automation. *Human Factors* 52(3). Abstract read.", "https://pubmed.ncbi.nlm.nih.gov/21077562/"),
    "S67": ("A", "Edwards P.J. et al. (2009). Methods to increase response to postal and electronic questionnaires. Cochrane MR000008.pub4.", "https://researchonline.lshtm.ac.uk/id/eprint/5119"),
    "S69": ("C", "n8n documentation. Human-in-the-loop for AI tool calls.", "https://docs.n8n.io/build/integrate-ai/ai-examples/human-in-the-loop-for-tools"),
    "S70": ("C", "LangChain documentation. Human-in-the-loop middleware.", "https://docs.langchain.com/oss/python/langchain/human-in-the-loop.md"),
    "S71": ("C", "Anthropic. Claude API pricing. Prices as of 2026-12-06.", "https://platform.claude.com/docs/en/about-claude/pricing"),
    "S72": ("C", "Google Workspace. Pricing (served for the Netherlands region, EUR). Prices as of 2026-12-06.", "https://workspace.google.com/pricing"),
    "S73": ("C", "Google Workspace Admin Help. Gmail sending limits in Google Workspace (updated 2026-12-03). Read through a summarising fetch.", "https://support.google.com/a/answer/166852"),
    "S74": ("C", "Cloudflare. Workers pricing (modified 2026-12-03).", "https://developers.cloudflare.com/workers/platform/pricing/"),
    "S75": ("C", "IETF (May 2026). RFC 9989: Domain-based Message Authentication, Reporting, and Conformance (DMARC). Proposed Standard.", "https://datatracker.ietf.org/doc/html/rfc9989"),
    "S90": ("I", "AlexGPT company directory in Supabase, read-only, 2026-12-06: `research/data_analysis.md`, `research/scripts/data_analysis.py`, site scan `docs/data/site_signals.jsonl`.", None),
    "S91": ("I", "The agency's website and assistant code, read 2026-12-06: offers, case status, tone and money rules, design notes; summarised and generalised in `research/company_context.md`.", None),
    "S92": ("I", "Output of `research/scripts/paper_numbers.py` (2026-12-06), saved in `research/paper_numbers.md`.", None),
}

LABEL = {"A": "(A) peer-reviewed or controlled", "B": "(B) large-sample vendor data, correlational",
         "C": "(C) primary source", "C*": "(C) practitioner commentary, qualitative only",
         "I": "internal data"}


def main():
    src = (ROOT / "research" / "paper_src.md").read_text()
    ledger = (ROOT / "research" / "source_ledger.md").read_text()
    order = []
    for m in re.finditer(r"\[(S\d+)\]", src):
        if m.group(1) not in order:
            order.append(m.group(1))
    for sid in order:
        assert sid in REF, f"no reference entry for {sid}"
        if REF[sid][0] != "I":
            row = re.search(rf"^\| {sid} \|.*$", ledger, re.M)
            assert row and re.search(r"\| (full|partial)", row.group(0)), f"{sid} not full/partial in ledger"
    num = {sid: i + 1 for i, sid in enumerate(order)}
    body = re.sub(r"\[(S\d+)\]", lambda m: f"[{num[m.group(1)]}]", src)
    body = re.sub(r"\](\s?)\[(\d+)\]", r"]\1[\2]", body)
    lines = ["Tiers: **(A)** peer-reviewed or controlled study; **(B)** large-sample vendor data, correlational; "
             "**(C)** primary source (provider rules, RFCs, official docs and price pages). "
             "Internal sources are AlexGPT's own data and code. All web sources " + ACC + ".", ""]
    for sid in order:
        tier, cit, url = REF[sid]
        lines.append(f"[{num[sid]}] {LABEL[tier]}. {cit}" + (f" <{url}>" if url else "") + f" (ledger {sid})")
        lines.append("")
    body = body.replace("REFERENCES_PLACEHOLDER", "\n".join(lines).rstrip() + "\n")
    out = ROOT / "docs" / "outreach_paper.md"
    out.write_text(body)
    print(f"{out}: {len(order)} references, {len(re.findall(r'\[\d+\]', body))} citation marks")


if __name__ == "__main__":
    main()
