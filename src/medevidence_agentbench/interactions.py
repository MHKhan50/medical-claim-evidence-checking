"""Interactions between a person's medicines, from the official labels (DailyMed), for every pair in a list.

For each pair A and B, the label of A is searched for B in its interaction, contraindication and warning sections,
and the label of B for A. Matching sentences are shown word for word with the section and link. "Not mentioned"
is never reported as "safe": a label can miss an interaction or name it by drug class, so every result ends with
the pharmacist question. This is not the BNF; it is what the labels themselves say.
"""

from __future__ import annotations

import re
from itertools import combinations
from typing import Dict, List, Optional

from .core import DailyMedTool, RetrievalAgent

SECTIONS = re.compile(r"interaction|contraindicat|warning|precaution", re.I)
ASK = "Ask your pharmacist before taking these together, and bring this list."


def label_sections(drug: str, tool: Optional[DailyMedTool] = None) -> Dict:
    tool = tool or DailyMedTool()
    recs = tool.search(drug)
    for rec in recs[:3]:
        setid = rec.get("setid") or rec.get("setId")
        if not setid:
            continue
        root = tool.fetch_label(setid)
        secs = [(t, x) for t, x in RetrievalAgent(tool)._extract_sections(root) if SECTIONS.search(t)]
        if secs:
            return {"drug": drug, "title": rec.get("title", drug), "sections": secs,
                    "url": f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={setid}"}
    return {"drug": drug, "title": "", "sections": [], "url": ""}


def mentions(label: Dict, other: str) -> List[Dict]:
    pat = re.compile(rf"\b{re.escape(other)}\w*", re.I)
    out = []
    for title, text in label["sections"]:
        for sent in re.split(r"(?<=[.!?])\s+", text):
            if pat.search(sent):
                out.append({"section": title, "sentence": sent.strip()[:400], "label": label["title"],
                            "url": label["url"]})
    return out[:4]


def check(drugs: List[str], tool: Optional[DailyMedTool] = None) -> List[Dict]:
    labels = {d: label_sections(d, tool) for d in drugs}
    rows = []
    for a, b in combinations(drugs, 2):
        found = mentions(labels[a], b) + mentions(labels[b], a)
        missing = [d for d in (a, b) if not labels[d]["sections"]]
        status = "mentioned in a label" if found else ("label not found" if missing else "not mentioned in the labels")
        rows.append({"pair": f"{a} + {b}", "status": status, "evidence": found, "labels_missing": missing})
    return rows


def markdown(rows: List[Dict]) -> str:
    lines = ["# Medicine pairs checked against their labels", "",
             "Sentences are copied from the official labels on DailyMed. Not mentioned does not mean safe.", ""]
    for r in rows:
        lines.append(f"## {r['pair']}: {r['status']}")
        for e in r["evidence"]:
            lines.append(f"- \"{e['sentence']}\" ({e['section']}, [{e['label']}]({e['url']}))")
        if r["labels_missing"]:
            lines.append(f"- No label found for: {', '.join(r['labels_missing'])}")
        lines += [f"- {ASK}", ""]
    return "\n".join(lines)
