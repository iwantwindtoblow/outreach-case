"""Builds docs/outreach_paper.pdf from docs/outreach_paper.md (run build_paper.py first).

    python3 research/scripts/build_latex.py

Markdown -> pandoc (default template + docs/paper_tex/preamble.tex + filter.lua) -> docs/paper_tex/outreach_paper.tex
-> tectonic (XeTeX) -> docs/outreach_paper.pdf. Mermaid blocks are replaced, in order, by the TikZ drawings in
docs/paper_tex/diagrams/; keep the two in step when a diagram changes.
"""
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEX = ROOT / "docs" / "paper_tex"
DIAGRAMS = ["d1_dental", "d2_clinic", "d3_b2b", "d4_pipeline", "d5_loop"]


def raw(s):
    return "`" + s + "`{=latex}"


def prepare(md):
    # title, subtitle, abstract -> YAML metadata
    title = re.search(r"^# (.+)$", md, re.M).group(1)
    md = md.replace(f"# {title}\n", "", 1)
    sub = re.search(r"^\*(Research paper.+?)\*\s*$", md, re.M)
    md = md.replace(sub.group(0), "", 1)
    a0 = md.index("## Abstract")
    a1 = md.index("\n---\n", a0)
    abstract = md[a0 + len("## Abstract"):a1].strip()
    md = md[:a0] + md[a1:]
    md = re.sub(r"^---\s*$", "", md, flags=re.M)  # horizontal rules

    # mermaid -> TikZ files, in order
    blocks = re.findall(r"```mermaid\n.*?```", md, re.S)
    assert len(blocks) == len(DIAGRAMS), f"{len(blocks)} mermaid blocks, {len(DIAGRAMS)} TikZ diagrams"
    for b, d in zip(blocks, DIAGRAMS):
        md = md.replace(b, "```{=latex}\n\\input{diagrams/" + d + ".tex}\n```", 1)

    # image + italic caption paragraph -> one captioned figure
    md = re.sub(r"!\[F\d\]\((figures/[^)]+)\)\n\n\*(Figure .+?)\*\n", lambda m: f"![{m.group(2)}](../{m.group(1)})\n", md)

    # references: "[n] text" paragraphs -> hanging entries with anchors
    r0 = md.index("## References")
    head, refs = md[:r0], md[r0:]
    refs = re.sub(r"^\[(\d+)\] ", lambda m: raw(f"\\refitem{{{m.group(1)}}}") + " ", refs, flags=re.M)
    intro_end = refs.index(raw("\\refitem{1}"))
    refs = refs[:intro_end] + "```{=latex}\n\\begin{refs}\n```\n\n" + refs[intro_end:].rstrip() + \
        "\n\n```{=latex}\n\\end{refs}\n```\n"
    # in-text citations -> links (outside code blocks)
    parts = re.split(r"(```.*?```)", head, flags=re.S)
    parts = [p if p.startswith("```") else re.sub(r"\[(\d+)\](?!\()", lambda m: raw(f"\\citeref{{{m.group(1)}}}"), p)
             for p in parts]
    md = "".join(parts) + refs

    # pipe tables: column widths in proportion to their longest cell
    def widen(m):
        rows = [r for r in m.group(0).strip("\n").split("\n")]
        cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
        n = len(cells[0])
        longest = [max(len(re.sub(r"`[^`]*`\{=latex\}", "[00]", c[i])) if i < len(c) else 0 for c in cells
                       if not set(c[0]) <= set("-: ")) for i in range(n)]
        if max(len(r) for r in rows) <= 72:
            return m.group(0)
        dashes = [max(6, min(70, l)) for l in longest]
        rows[1] = "|" + "|".join("-" * d for d in dashes) + "|"
        return "\n".join(rows) + "\n"
    md = re.sub(r"(?m)(^\|.*\|\n)(^\|[-:| ]+\|\n)((?:^\|.*\|\n)+)", widen, md)

    yaml = ("---\n"
            f"title: \"{title.split(':')[0]}\"\n"
            f"subtitle: \"{title.split(':', 1)[1].strip().capitalize()}\"\n"
            "author: \"AlexGPT research\"\n"
            f"date: \"{sub.group(1)}\"\n"
            "abstract: |\n" + "\n".join("  " + l for l in abstract.splitlines()) + "\n---\n\n")
    return yaml + md


def main():
    md = (ROOT / "docs" / "outreach_paper.md").read_text()
    title_short = re.search(r"^# (.+?):", md, re.M)
    pre = TEX / "paper_prepared.md"
    pre.write_text(prepare(md))
    out = TEX / "outreach_paper.tex"
    subprocess.run(["pandoc", str(pre), "-o", str(out), "--standalone", "--from", "markdown+lists_without_preceding_blankline-blank_before_blockquote",
                    "--shift-heading-level-by=-1", "--toc", "-V", "toc-depth=1", "--lua-filter", str(TEX / "filter.lua"),
                    "-H", str(TEX / "preamble.tex"), "-V", "documentclass=article", "-V", "papersize=a4",
                    "-V", "fontsize=11pt", "-V", "geometry:margin=2.3cm", "-V", "geometry:top=2.6cm",
                    "-V", "colorlinks=true", "-V", "linkcolor=accent", "-V", "urlcolor=accent",
                    "-V", "toccolor=ink", "--columns=72"], check=True)
    tex = out.read_text()
    # pandoc puts the abstract inside \maketitle's block; box it, and start §1 on a fresh page after the contents
    tex = tex.replace("\\begin{abstract}", "\\begin{absbox}\\textsf{\\textbf{Abstract}}\\par\\smallskip").replace(
        "\\end{abstract}", "\\end{absbox}")
    tex = tex.replace("\\tableofcontents\n", "\\clearpage\\tableofcontents\n}\n\\clearpage\n{", 1)
    out.write_text(tex)
    subprocess.run(["tectonic", "--keep-logs", out.name], cwd=TEX, check=True)
    shutil.copy(TEX / "outreach_paper.pdf", ROOT / "docs" / "outreach_paper.pdf")
    print("docs/outreach_paper.pdf")


if __name__ == "__main__":
    main()
