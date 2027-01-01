"""Charts and tables from checked claims, for a report or a paper.

    python -m medevidence_agentbench.cli post @posts.txt --drugs ibuprofen,metformin --json checked.json
    python -m medevidence_agentbench.cli report checked.json --out report/

Writes verdicts.png (how many claims were supported, contradicted, not enough evidence or not checked), by_drug.png
(the same per drug), and the table in Markdown and LaTeX. The four colours are the project's: green supported,
red contradicted, yellow not enough evidence, blue not checked.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

ORDER = ["supported", "contradicted", "not enough evidence", "not checked"]
COLOUR = {"supported": "#5BAE5B", "contradicted": "#D62828", "not enough evidence": "#F2B705",
          "not checked": "#1F5AA6"}


def counts(rows: list[dict]) -> dict[str, dict[str, int]]:
    by = defaultdict(Counter)
    for r in rows:
        label = r.get("label") if r.get("label") in ORDER else "not checked"
        by[r.get("drug") or "(no drug named)"][label] += 1
    return {d: {k: c.get(k, 0) for k in ORDER} for d, c in sorted(by.items())}


def table_md(by: dict[str, dict[str, int]]) -> str:
    head = "| Drug | " + " | ".join(o.capitalize() for o in ORDER) + " | Total |\n|---|" + "---:|" * (len(ORDER) + 1)
    rows = [f"| {d} | " + " | ".join(str(c[o]) for o in ORDER) + f" | {sum(c.values())} |" for d, c in by.items()]
    tot = {o: sum(c[o] for c in by.values()) for o in ORDER}
    rows.append("| **All** | " + " | ".join(f"**{tot[o]}**" for o in ORDER) + f" | **{sum(tot.values())}** |")
    return head + "\n" + "\n".join(rows) + "\n"


def table_tex(by: dict[str, dict[str, int]]) -> str:
    def esc(s: str) -> str:
        return s.replace("&", r"\&").replace("%", r"\%").replace("_", r"\_")
    lines = [r"\begin{tabular}{l" + "r" * (len(ORDER) + 1) + "}", r"\toprule",
             "Drug & " + " & ".join(o.capitalize() for o in ORDER) + r" & Total \\", r"\midrule"]
    lines += [f"{esc(d)} & " + " & ".join(str(c[o]) for o in ORDER) + f" & {sum(c.values())} \\\\"
              for d, c in by.items()]
    tot = {o: sum(c[o] for c in by.values()) for o in ORDER}
    lines += [r"\midrule", "All & " + " & ".join(str(tot[o]) for o in ORDER) + f" & {sum(tot.values())} \\\\",
              r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines) + "\n"


def charts(by: dict[str, dict[str, int]], out: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    out.mkdir(parents=True, exist_ok=True)
    tot = {o: sum(c[o] for c in by.values()) for o in ORDER}
    fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=150)
    ax.bar(range(len(ORDER)), [tot[o] for o in ORDER], color=[COLOUR[o] for o in ORDER], edgecolor="white")
    ax.set_xticks(range(len(ORDER)), [o.capitalize() for o in ORDER], fontsize=9)
    ax.set_ylabel("Claims")
    ax.set_title("Claims checked against the drug label")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for i, o in enumerate(ORDER):
        ax.text(i, tot[o], str(tot[o]), ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    p1 = out / "verdicts.png"
    fig.savefig(p1)
    plt.close(fig)
    drugs = list(by)
    fig, ax = plt.subplots(figsize=(6.4, max(2.4, 0.55 * len(drugs) + 1.2)), dpi=150)
    left = [0] * len(drugs)
    for o in ORDER:
        vals = [by[d][o] for d in drugs]
        ax.barh(drugs, vals, left=left, color=COLOUR[o], label=o.capitalize(), edgecolor="white")
        left = [a + b for a, b in zip(left, vals)]
    ax.set_xlabel("Claims")
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="lower right")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    p2 = out / "by_drug.png"
    fig.savefig(p2)
    plt.close(fig)
    return [p1, p2]


def write(rows: list[dict], out: Path) -> dict[str, str]:
    by = counts(rows)
    out.mkdir(parents=True, exist_ok=True)
    (out / "table.md").write_text(table_md(by), encoding="utf-8")
    (out / "table.tex").write_text(table_tex(by), encoding="utf-8")
    figs = charts(by, out)
    return {"table_md": str(out / "table.md"), "table_tex": str(out / "table.tex"), "figures": [str(f) for f in figs]}


def load(path: Path) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))
