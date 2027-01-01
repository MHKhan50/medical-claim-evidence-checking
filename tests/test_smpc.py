from medevidence_agentbench.core import AgentOrchestrator
from medevidence_agentbench.smpc import SmPCRetriever, sections

SMPC = """SUMMARY OF PRODUCT CHARACTERISTICS
4.1 Therapeutic indications
Treatment of type 2 diabetes mellitus in adults, particularly in overweight patients, when diet and exercise alone do
not result in adequate glycaemic control.
4.3 Contraindications
Hypersensitivity to the active substance. Severe renal failure (GFR below 30 ml/min). Diabetic ketoacidosis.
4.8 Undesirable effects
Very common: gastrointestinal disorders such as nausea, vomiting, diarrhoea, abdominal pain and loss of appetite.
Lactic acidosis is very rare.
"""


def test_smpc_sections_and_claim_check(tmp_path):
    f = tmp_path / "metformin_smpc.txt"
    f.write_text(SMPC)
    assert [s[0] for s in sections(SMPC)] == ["4.1", "4.3", "4.8"]
    res = AgentOrchestrator(SmPCRetriever(f)).run("metformin", "metformin commonly causes nausea and diarrhoea")
    top = res["evidence"][0]
    assert top["section_title"].startswith("4.8") and top["source_url"] == "smpc:metformin_smpc.txt#section-4.8"
    assert res["citation_audit"]["status"] == "verified_source_urls"
