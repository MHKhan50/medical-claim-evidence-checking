import json

from medevidence_agentbench import research_link as RL

PAPERS = {"papers": [
    {"title": "Metformin and lactic acidosis risk in chronic kidney disease", "abstract": "cohort", "year": 2021,
     "doi": "10.1/a", "citations": 40},
    {"title": "Lactic acidosis in sepsis", "abstract": "no drug", "year": 2019, "doi": "10.1/b", "citations": 90},
    {"title": "Warfarin dosing", "abstract": "", "year": 2020, "doi": "", "citations": 5}]}


def test_related_papers_need_the_drug_and_are_kept_apart(tmp_path):
    (tmp_path / "papers.json").write_text(json.dumps(PAPERS))
    ps = RL.related(RL.load(tmp_path), "metformin causes lactic acidosis", must="metformin")
    assert [p["doi"] for p in ps] == ["10.1/a"]
    md = RL.markdown(ps)
    assert "https://doi.org/10.1/a" in md and "kept apart from the primary evidence" in md
    assert RL.markdown([]) == ""
