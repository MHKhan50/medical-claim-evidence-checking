import json

from medevidence_agentbench import report

ROWS = [{"drug": "ibuprofen", "label": "supported"}, {"drug": "ibuprofen", "label": "contradicted"},
        {"drug": "metformin", "label": "not enough evidence"}, {"drug": "", "label": "not checked"}]


def test_counts_and_tables(tmp_path):
    by = report.counts(ROWS)
    assert by["ibuprofen"]["supported"] == 1 and by["(no drug named)"]["not checked"] == 1
    md = report.table_md(by)
    assert "| **All** | **1** | **1** | **1** | **1** | **4** |" in md
    tex = report.table_tex(by)
    assert r"\toprule" in tex and "All & 1 & 1 & 1 & 1 & 4" in tex


def test_write_makes_figures_in_four_colours(tmp_path):
    f = tmp_path / "checked.json"
    f.write_text(json.dumps(ROWS))
    out = report.write(report.load(f), tmp_path / "r")
    assert all((tmp_path / "r" / n).exists() for n in ("verdicts.png", "by_drug.png", "table.md", "table.tex"))
    assert set(report.COLOUR.values()) == {"#5BAE5B", "#D62828", "#F2B705", "#1F5AA6"}
    assert len(out["figures"]) == 2
