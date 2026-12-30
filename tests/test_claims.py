import xml.etree.ElementTree as ET

from medevidence_agentbench.claims import (card, check_text, child_warning, evidence_sensitivity, label_version,
                                           numbers_check, split_claims, stance, to_english)
from medevidence_agentbench.core import Evidence

URL = "https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=x"
PREG = Evidence("Ibuprofen is not recommended in the third trimester of pregnancy. Use the lowest dose.", "Ibuprofen",
                URL, 0.6, "Pregnancy")
DOSE = Evidence("Adults: 200 mg to 400 mg every 4 to 6 hours. Do not exceed 1200 mg in 24 hours.", "Ibuprofen", URL,
                0.5, "Dosage")


def test_language_and_splitting():
    assert to_english("Kya ibuprofen hamal mein mehfooz hai") == "kya ibuprofen pregnancy mein safe hai"
    assert "breastfeeding" in to_english("doodh pilane ke dauran")
    parts = split_claims("Ibuprofen is safe in pregnancy and it helps fever. Paracetamol is fine for kids; take 2000 mg.",
                         ["ibuprofen", "paracetamol"])
    assert [p["drug"] for p in parts] == ["ibuprofen", "ibuprofen", "paracetamol", "paracetamol"]


def test_stance_numbers_children():
    assert stance("Ibuprofen is safe in pregnancy", [PREG])["label"] == "contradicted"
    assert stance("Ibuprofen is not safe in pregnancy", [PREG])["label"] == "supported"
    assert stance("Ibuprofen cures baldness", [])["label"] == "not enough evidence"
    assert "trimester" in stance("ibuprofen pregnancy safe", [PREG])["evidence"]
    n = numbers_check("take 400 mg, up to 3000 mg a day", [DOSE])
    assert n["numbers"][0]["in_label"] and not n["numbers"][1]["in_label"] and "pharmacist" in n["status"]
    assert child_warning("bachon ko kitni khurak") and child_warning("adults only") is None


def test_check_text_and_card():
    rows = check_text("Ibuprofen hamal mein mehfooz hai.", ["ibuprofen"], lambda d, c: [PREG],
                      lambda d: {"version": "12"}, lang="ur-roman")
    r = rows[0]
    assert r["label"] == "contradicted" and "pharmacist" in r["plain"] and r["label_version"] == {"version": "12"}
    assert check_text("This pill is great.", ["ibuprofen"], lambda d, c: [])[0]["label"] == "not checked"
    assert "#D62828" in card(r)


def test_sensitivity_and_version():
    def lazy(claim, ev):
        return "supported"

    def reader(claim, ev):
        return stance(claim, ev)["label"]
    assert evidence_sensitivity("x", [PREG], lazy)["reads_evidence"] is False
    assert evidence_sensitivity("Ibuprofen is safe in pregnancy", [PREG], reader)["reads_evidence"] is True
    root = ET.fromstring('<document xmlns="urn:hl7-org:v3"><effectiveTime value="20250114"/><versionNumber value="7"/>'
                         '</document>')
    assert label_version(root) == {"effective": "2025-01-14", "version": "7"}
