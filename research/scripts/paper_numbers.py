"""Every computed number and figure in docs/outreach_paper.md (§4, §5) comes from this script.

    ../../.venv/bin/python paper_numbers.py   # prints the numbers (research/paper_numbers.md) and writes docs/figures/*.png

Benchmark inputs are typed in from research/source_ledger.md with their source ids. Assumptions are marked ASSUMPTION
and are the parameters the paper's assumptions table lists. Supabase is read read-only for per-segment shares.
"""
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import psycopg  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

# palette: dataviz reference slots 1-3, validated light (contrast WARN -> every mark direct-labelled + tables in text)
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
    "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 150, "savefig.bbox": "tight", "axes.titlesize": 11, "axes.titleweight": "bold",
    "axes.titlecolor": INK, "axes.titlelocation": "left",
})


def note(fig, text):
    fig.text(0.01, -0.02, text, ha="left", va="top", fontsize=7.5, color=INK2, wrap=True)


# ------------------------------------------------------------------ §1 benchmarks (F1)
BENCH = [  # label, value %, unit, source
    ("Belkins: step 1 only, per email", 0.59, "per email"),
    ("Smartlead: 1 email, per contact", 1.2, "per contact"),
    ("Woodpecker: median campaign", 1.5, "per campaign, median"),
    ("Smartlead: 3-email sequence, per contact", 2.5, "per contact"),
    ("Hunter: sales sequences, per recipient", 3.0, "per recipient"),
    ("Instantly: all emails, per email", 3.43, "per email"),
    ("Hunter: all sequences, per recipient", 4.5, "per recipient"),
    ("Hunter: 3-email sequences, per recipient", 6.8, "per recipient"),
    ("Instantly: top-10% senders, per email", 10.7, "per email"),
]


def fig_benchmarks():
    fig, ax = plt.subplots(figsize=(8, 4.2))
    labels = [b[0] for b in BENCH]
    vals = [b[1] for b in BENCH]
    ax.barh(labels, vals, color=BLUE, height=0.55)
    for i, v in enumerate(vals):
        ax.text(v + 0.15, i, f"{v:g}%", va="center", fontsize=9, color=INK)
    ax.set_xlabel("Reply rate (%)")
    ax.set_xlim(0, 12.5)
    ax.grid(axis="y", visible=False)
    ax.set_title("F1. Published cold-email reply rates measure different things")
    note(fig, "Units differ: per email sent, per contact, per recipient of a sequence, or a median across campaigns. "
              "Sources: Belkins 2025, Smartlead Jan–Jun 2026, Woodpecker Q4 2025, Hunter 2025, "
              "Instantly 2025.")
    fig.savefig(FIG / "f1_benchmarks.png")
    plt.close(fig)


# ------------------------------------------------------------------ §1 follow-ups (F2)
SMARTLEAD_STEP = [1.18, 0.73, 0.56, 0.49, 0.37, 0.35, 0.33]          # [S6] per-step reply %
WOODPECKER_STEP = [1.0, 0.9, 0.6, 0.5, 0.3, 0.3]                    # [S8] median per-step reply %
SMARTLEAD_CUM = {1: 12, 2: 19, 3: 25, 4: 30, 5: 33, 7: 40}          # [S6] replies per 1,000 contacts


def fig_followups():
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.5, 3.6))
    s = range(1, 8)
    a1.plot(list(s), SMARTLEAD_STEP, color=BLUE, lw=2, marker="o", ms=5, label="Smartlead")
    a1.plot(list(range(1, 7)), WOODPECKER_STEP, color=ORANGE, lw=2, marker="s", ms=5, label="Woodpecker")
    a1.text(7.15, SMARTLEAD_STEP[-1], "Smartlead", va="center", fontsize=8.5, color=INK)
    a1.text(6.15, WOODPECKER_STEP[-1] - 0.06, "Woodpecker", va="center", fontsize=8.5, color=INK)
    a1.set_xlabel("Email in the sequence")
    a1.set_ylabel("Reply rate of that email (%)")
    a1.set_xlim(0.6, 8.4)
    a1.set_ylim(0, 1.35)
    a1.legend(frameon=False, fontsize=8, loc="upper right")
    a1.set_title("Each extra email gets fewer replies")
    k = list(SMARTLEAD_CUM)
    v = list(SMARTLEAD_CUM.values())
    a2.plot(k, v, color=BLUE, lw=2, marker="o", ms=5)
    for x, y in zip(k, v):
        a2.text(x, y + 1.6, str(y), ha="center", fontsize=8.5, color=INK)
    a2.set_xlabel("Emails sent to each contact")
    a2.set_ylabel("Replies per 1,000 contacts")
    a2.set_ylim(0, 48)
    a2.set_title("…but the total keeps rising, more slowly")
    fig.suptitle("F2. Follow-up emails: per-step decay and cumulative replies", x=0.01, ha="left",
                 fontweight="bold", fontsize=11, color=INK)
    fig.tight_layout()
    note(fig, "Left: reply rate of each step (Smartlead, 850M+ emails, Jan–Jun 2026; Woodpecker medians, campaigns "
              "with 4–6 steps, Q4 2025). Right: Smartlead's cumulative replies, assuming every contact gets every step.")
    fig.savefig(FIG / "f2_followups.png")
    plt.close(fig)


# ------------------------------------------------------------------ data per segment
FOCUS = {3: "Dental", 10: "Private clinics", 20: "Tourism", 0: "Real estate", 12: "Retail", 19: "B2B wholesale",
         2: "Legal & accounting", 22: "Insurance"}
PUBLIC = {"КНП", "КП", "ДП", "ДУ", "КЗ", "КУ", "ГО", "ОСББ"}
ROLE = re.compile(r"^(info|office|sales|mail|contact|contacts|admin|support|hello|reception|kontakt|post|secretary|"
                  r"director|buh|accounting|zakaz|order|manager|hr|marketing|pr|service)\b", re.I)


def segment_data():
    env = (ROOT / ".env").read_text().splitlines()
    url = next(l.split("=", 1)[1].strip().strip("'\"") for l in env if l.startswith("DATABASE_URL="))
    with psycopg.connect(url, connect_timeout=20) as con:
        con.execute("set transaction read only")
        cur = con.execute("""select b.bd_id, b.legal_form, b.status, b.emails, b.about_text, b.head_name, b.hours,
                                    b.home_website, k.km
                             from business_full b join business_clusters k on k.bd_id = b.bd_id and k.run = 'e5base_km25'
                             where k.km = any(%s)""", (list(FOCUS),))
        d = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    d = d[d.emails.apply(bool) & ~d.status.isin(["terminated", "terminating"]) & ~d.legal_form.isin(PUBLIC)]
    d["first"] = d.emails.apply(lambda e: e[0].lower())
    d["role"] = d["first"].apply(lambda e: bool(ROLE.match(e.split("@")[0])))
    d["gmail"] = d["first"].str.endswith("@gmail.com")
    d["ukrnet"] = d["first"].str.endswith("@ukr.net")
    sig = pd.read_json(ROOT / "docs" / "data" / "site_signals.jsonl", lines=True)
    sig = sig[sig.ok == True]  # noqa: E712
    gap = sig.assign(gap=sig.apply(lambda r: (len(r.chat_widgets) == 0) and (len(r.booking_systems) == 0)
                                   and (len(r.cta_booking) > 0), axis=1))[["bd_id", "gap"]]
    d = d.merge(gap, on="bd_id", how="left")
    rows = []
    for km, name in FOCUS.items():
        g = d[d.km == km]
        rows.append({"km": km, "segment": name, "reachable": len(g), "role_pct": round(g.role.mean() * 100, 1),
                     "gmail_pct": round(g.gmail.mean() * 100, 1), "ukrnet_pct": round(g.ukrnet.mean() * 100, 1),
                     "about_pct": round(g.about_text.notna().mean() * 100, 1),
                     "booking_gap_pct_of_scanned": round(g.gap.dropna().mean() * 100, 1) if g.gap.notna().any() else None})
    return pd.DataFrame(rows)


def fig_coverage(seg):
    fig, ax = plt.subplots(figsize=(8, 3.8))
    s = seg.sort_values("reachable")
    ax.barh(s.segment, s.reachable, color=BLUE, height=0.55)
    for i, (r, p) in enumerate(zip(s.reachable, s.role_pct)):
        ax.text(r + 5, i, f"{r}  ({p:g}% to a generic inbox)", va="center", fontsize=8.5, color=INK)
    ax.set_xlim(0, 620)
    ax.set_xlabel("Reachable companies")
    ax.grid(axis="y", visible=False)
    ax.set_title("F5. Reachable companies per focus segment")
    note(fig, "Reachable = has an email, not terminated, not a public or municipal legal form. Generic inbox = the "
              "first address starts with info@, office@, sales@ and similar. Supabase, read 2026-12-06.")
    fig.savefig(FIG / "f5_reachable.png")
    plt.close(fig)


# ------------------------------------------------------------------ §4 expected replies (F3)
BASE = {"low": 1.5, "base": 2.5, "high": 4.5}            # % per recipient of a 3-email sequence; [S8], [S6], [S4]
ADJ = {  # multiplier: (low, base, high), source / status
    "small campaigns, <=50 new/day/mailbox": ((1.0, 1.2, 1.4), "[S4] 6.2 vs 4.5; [S8] 2.7 vs 1.5"),
    "informative personalisation": ((1.0, 1.1, 1.3), "[S4] 5.6 vs 3.6; [S9]; [S67] OR 1.24"),
    "delivered share (directory addresses)": ((0.85, 0.95, 0.964), "ASSUMPTION; high = 1 - Hunter bounce 3.6% [S4]"),
    "market and language transfer (UA SMBs)": ((0.5, 1.0, 1.5), "ASSUMPTION; no UA benchmark read"),
}
CAP = 10.7  # Instantly top-10% threshold [S5]


def role_factor(role_pct, low=0.8, base=0.9):
    """Generic inbox penalty, applied to the generic share only (ASSUMPTION; direction from [S4] survey/practice)."""
    r = role_pct / 100
    return (1 - r * (1 - low), 1 - r * (1 - base), 1.0)


def expected(seg):
    out = []
    for _, s in seg.iterrows():
        rf = role_factor(s.role_pct)
        vals = {}
        for i, k in enumerate(["low", "base", "high"]):
            v = BASE[k] * rf[i]
            for (m, _src) in ADJ.values():
                v *= m[i]
            vals[k] = min(v, CAP)
        out.append({"segment": s.segment, "reachable": s.reachable,
                    **{f"{k}_%": round(v, 2) for k, v in vals.items()},
                    **{f"replies_{k}": round(s.reachable * vals[k] / 100, 1) for k in vals}})
    return pd.DataFrame(out)


def fig_expected(exp):
    fig, ax = plt.subplots(figsize=(8, 3.9))
    e = exp.iloc[::-1].reset_index(drop=True)
    for i, r in e.iterrows():
        ax.plot([r.replies_low, r.replies_high], [i, i], color=BLUE, lw=2, solid_capstyle="round")
        ax.plot(r.replies_base, i, "o", color=BLUE, ms=8, mec="white", mew=2)
        ax.text(r.replies_high + 0.8, i, f"{r.replies_low:.0f} – {r.replies_base:.0f} – {r.replies_high:.0f}  "
                f"(of {r.reachable})", va="center", fontsize=8.5, color=INK)
    ax.set_yticks(range(len(e)))
    ax.set_yticklabels(e.segment)
    ax.set_xlim(0, 62)
    ax.set_xlabel("Expected replies if every reachable company gets a 3-email sequence")
    ax.grid(axis="y", visible=False)
    ax.set_title("F3. Expected replies per segment: low – base – high")
    note(fig, "Per-recipient rate low 0.6%, base 3.0%, high 10.7% in every segment (Table T5); segments differ by size, "
              "not by rate, because the only segment-specific input (share of generic inboxes) moves the rate by <0.1 "
              "points. Base rates,,; high capped at Instantly's top-10% threshold. Rounded.")
    fig.savefig(FIG / "f3_expected.png")
    plt.close(fig)


# ------------------------------------------------------------------ §4.4 power
def n_per_arm(p, rel_lift):
    """n = 16 sigma^2 / delta^2 [S54], sigma^2 = p(1-p) for a rate, 80% power, alpha 5%, two arms."""
    delta = p * rel_lift
    return 16 * p * (1 - p) / delta ** 2


# ------------------------------------------------------------------ §5 unit economics (F4)
PRICE = {  # $/MTok, Claude API pricing page read 2026-12-06 [S71]
    "haiku": {"in": 0.10, "out": 0.50, "cache_read": 0.01},
    "sonnet": {"in": 2.0, "out": 10.0, "cache_read": 0.10},
}
BATCH = 0.5  # [S71] 50% off input and output
TOKENS = {  # ASSUMPTION per recipient; to be measured in the pilot (cost.json style logging)
    "extract": {"model": "haiku", "in": 4000, "cached": 0, "out": 500},
    "write": {"model": "sonnet", "in": 1500, "cached": 2500, "out": 900},
    "check": {"model": "haiku", "in": 2000, "cached": 0, "out": 200},
}
WORKSPACE_EUR = 6.80          # Business Starter, per user/month, EUR (NL page) [S72]
EMAILS_PER_MAILBOX_DAY = 50   # design choice inside [S4] 20-49 best and [S13] ramp; all steps counted
WORKDAYS = 21                 # ASSUMPTION
STEPS = 3


def llm_cost(writer="sonnet", batch=True):
    total = 0.0
    for step, t in TOKENS.items():
        m = PRICE[writer if step == "write" else t["model"]]
        c = (t["in"] * m["in"] + t["cached"] * m["cache_read"] + t["out"] * m["out"]) / 1e6
        total += c * (BATCH if batch else 1)
    return total


def mailbox_cost_per_recipient():
    new_per_month = EMAILS_PER_MAILBOX_DAY / STEPS * WORKDAYS
    return WORKSPACE_EUR / new_per_month, new_per_month


def breakeven(c, conv, value):
    """Reply rate at which expected value per recipient equals cost: r* = c / (P(call|reply) P(close|call) V)."""
    return c / (conv * value)


def fig_breakeven(c_by_review, lo, hi):
    fig, ax = plt.subplots(figsize=(8, 3.9))
    conv = [x / 10 for x in range(5, 301)]
    c = c_by_review[1.0]
    styles = [(100, BLUE, "-", 3.0), (500, ORANGE, "--", 1.5), (1100, AQUA, ":", 1.0)]
    for v, col, ls, lx in styles:
        ys = [breakeven(c, k / 100, v) * 100 for k in conv]
        ax.plot(conv, ys, color=col, lw=2, ls=ls, label=f"deal value \\${v:,}")
        ly = breakeven(c, lx / 100, v) * 100
        ax.text(lx + 0.4, ly + 0.15, f"\\${v:,}", fontsize=8.5, color=INK)
    ax.axhspan(lo, hi, color="#cce3fd", alpha=0.45, lw=0)
    ax.text(29.5, hi - 0.3, f"expected reply range, {lo:.1f}–{hi:.1f}% (F3)", fontsize=8.5, color=INK2, ha="right",
            va="top")
    ax.set_xlim(0, 30)
    ax.set_ylim(0, 12)
    ax.set_xlabel("Share of replies that become a paying client, P(call | reply) × P(close | call), %")
    ax.set_ylabel("Break-even reply rate (%)")
    ax.legend(frameon=False, fontsize=8, loc="center right")
    ax.set_title("F4. Break-even reply rate with 1 minute of human review per recipient")
    note(fig, f"Above a curve the campaign pays for itself. Cost per recipient c = \\${c:.3f}: LLM + mailbox + hosting + 1 min "
              "review at \\$10/h (assumptions in Table A1). Deal values \\$100, \\$500 and \\$1,100 are illustrative "
              "assumptions. Curves above 12% run off the chart.")
    fig.savefig(FIG / "f4_breakeven.png")
    plt.close(fig)


def main():
    out = []
    p = out.append
    fig_benchmarks()
    fig_followups()
    seg = segment_data()
    fig_coverage(seg)
    p("## Segment data\n")
    p(seg.to_string(index=False))
    exp = expected(seg)
    fig_expected(exp)
    p("\n## Expected reply rates (per recipient, 3-email sequence)\n")
    p(exp.to_string(index=False))
    p(f"\nTotal replies over all focus segments: low {exp.replies_low.sum():.0f}, base {exp.replies_base.sum():.0f}, "
      f"high {exp.replies_high.sum():.0f} (of {exp.reachable.sum()} reachable)")
    p("\n## Power (80%, alpha 5%, two arms) [S54]\n")
    for base in (0.01, 0.028, 0.05):
        p("p=%.3f: " % base + ", ".join(f"+{int(l*100)}% -> n/arm {n_per_arm(base, l):,.0f}" for l in (0.25, 0.5, 1.0)))
    p("\n## Unit economics\n")
    for w in ("sonnet", "haiku"):
        p(f"LLM per recipient, writer={w}: ${llm_cost(w, True):.4f} (batch), ${llm_cost(w, False):.4f} (no batch)")
    mb, npm = mailbox_cost_per_recipient()
    p(f"Mailbox: {npm:.0f} new recipients/month/mailbox -> EUR {mb:.4f} per recipient")
    c_by_review = {}
    for mins in (0.0, 0.5, 1.0, 2.0):
        c = llm_cost("sonnet", True) + mb + 5 / npm + mins / 60 * 10.0  # + hosting share [S74]
        c_by_review[mins] = c
        p(f"cost/recipient with {mins} min review at $10/h (EUR~USD parity ASSUMPTION): ${c:.3f}")
    for conv in (0.02, 0.05, 0.10):
        for v in (100, 500, 1100):
            p(f"  break-even reply rate, review 1 min, conv {conv:.0%}, V ${v}: {breakeven(c_by_review[1.0], conv, v)*100:.2f}%")
    fig_breakeven(c_by_review, exp['low_%'].min(), CAP)
    p("\n## Rollout and fixed costs\n")
    total = int(exp.reachable.sum())
    per_day = EMAILS_PER_MAILBOX_DAY / STEPS
    for mb_n in (1, 2, 3):
        p(f"{mb_n} mailbox(es): {per_day*mb_n:.1f} new recipients/workday -> {total/(per_day*mb_n):.0f} workdays for all "
          f"{total} focus companies; fixed EUR {WORKSPACE_EUR*mb_n:.2f}/month mailboxes + USD 5.00 hosting [S74]")
    p(f"Hosting USD 5/month spread over {npm:.0f} recipients/month (1 mailbox): USD {5/npm:.4f} per recipient")
    p(f"Warm-up overhead, 4-6 weeks per mailbox [S5]: EUR {WORKSPACE_EUR*1.0:.2f}-{WORKSPACE_EUR*1.5:.2f} per mailbox")
    for mins in (0.5, 1.0, 2.0):
        p(f"Review hours for all {total} recipients at {mins} min each: {total*mins/60:.1f} h")
    text = "\n".join(out)
    (ROOT / "research" / "paper_numbers.md").write_text("# Output of research/scripts/paper_numbers.py\n\n```\n" + text + "\n```\n")
    print(text)


if __name__ == "__main__":
    main()
