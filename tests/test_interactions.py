import xml.etree.ElementTree as ET

from medevidence_agentbench import interactions as IX

LABELS = {
    "warfarin": "<doc><section><title>7 DRUG INTERACTIONS</title><text>Aspirin and other NSAIDs increase the risk of "
                "bleeding when used with warfarin. Monitor INR closely when starting any new medicine.</text></section></doc>",
    "aspirin": "<doc><section><title>Warnings</title><text>Taking this product with other medicines that thin the blood "
               "may increase bleeding risk; ask a doctor first.</text></section></doc>",
    "metformin": "<doc><section><title>Drug interactions</title><text>Carbonic anhydrase inhibitors may increase the "
                 "risk of lactic acidosis with metformin; monitor patients.</text></section></doc>",
}


class Fake:
    def search(self, drug):
        return [{"setid": drug, "title": drug.upper()}] if drug in LABELS else []

    def fetch_label(self, setid):
        return ET.fromstring(LABELS[setid])


def test_pairs_quote_labels_and_never_say_safe():
    rows = {r["pair"]: r for r in IX.check(["warfarin", "aspirin", "metformin", "unknownium"], Fake())}
    assert rows["warfarin + aspirin"]["status"] == "mentioned in a label"
    assert "Aspirin and other NSAIDs" in rows["warfarin + aspirin"]["evidence"][0]["sentence"]
    assert rows["warfarin + metformin"]["status"] == "not mentioned in the labels"
    assert rows["aspirin + unknownium"]["status"] == "label not found"
    md = IX.markdown(list(rows.values()))
    assert "safe" not in md.replace("does not mean safe", "") and md.count(IX.ASK) == 6
