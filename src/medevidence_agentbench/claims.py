"""Checking claims people actually make: a post or a question in English, Urdu or Roman Urdu is split into single
claims; each is checked against label evidence as supported, contradicted or not enough evidence, with the label
sentence, the label version and date, a separate check for numbers (doses), a note for children, and a plain answer
for a patient. Also tests of whether a verdict really depends on the evidence.

Research only: the label is the source, a pharmacist or doctor gives advice.
"""
from __future__ import annotations

import html
import re
from collections.abc import Sequence
from typing import Callable, Dict, List, Optional

from .core import Evidence

# --------------------------------------------------------------------------- language

ROMAN_URDU = {  # Roman Urdu or Urdu words -> English label words used for retrieval
    "hamal": "pregnancy", "haamla": "pregnancy", "hamla": "pregnancy", "حمل": "pregnancy",
    "doodh pilana": "breastfeeding", "doodh pilane": "breastfeeding", "دودھ پلانا": "breastfeeding",
    "bachay": "children", "bachon": "children", "bacha": "child", "بچوں": "children", "بچے": "children",
    "gurday": "kidney", "gurde": "kidney", "گردے": "kidney", "jigar": "liver", "جگر": "liver",
    "khurak": "dose", "خوراک": "dose", "nuksan": "harm", "نقصان": "harm", "mehfooz": "safe", "محفوظ": "safe",
    "sharab": "alcohol", "شراب": "alcohol", "neend": "drowsiness", "نیند": "drowsiness", "khoon": "bleeding",
    "خون": "bleeding", "dil": "heart", "دل": "heart", "bukhar": "fever", "بخار": "fever", "dard": "pain",
    "درد": "pain", "ulti": "vomiting", "قے": "vomiting", "ziabetus": "diabetes", "sugar": "diabetes",
    "blood pressure": "blood pressure", "bp": "blood pressure", "roza": "fasting", "روزہ": "fasting",
    "nahi": "not", "نہیں": "not", "na": "not",
}


def to_english(text: str) -> str:
    """Swap Roman Urdu and Urdu medical words for the English words a label uses (keeps unknown words)."""
    out = " " + text.lower() + " "
    for k in sorted(ROMAN_URDU, key=len, reverse=True):
        out = re.sub(rf"(?<!\w){re.escape(k)}(?!\w)", ROMAN_URDU[k], out)
    return " ".join(out.split())


def split_claims(text: str, drugs: Sequence[str] = ()) -> List[Dict[str, str]]:
    """Single claims from a post or a sentence: split on sentence ends, ';', ' but ', and ' and ' between two
    different claims. Each claim is tied to the drug it names (or the last drug named)."""
    parts = re.split(r"(?<=[.!?۔])\s+|;\s*|\s+but\s+|\s+lekin\s+|\s+magar\s+", text.strip())
    out, last = [], ""
    for p in parts:
        p = p.strip(" .!?۔")
        if len(p) < 6:
            continue
        for sub in re.split(r"\s+and\s+(?=(?:it|this|they|is|are|can|may|should|causes?|helps?)\b)", p):
            sub = sub.strip()
            found = next((d for d in drugs if re.search(rf"\b{re.escape(d)}\b", sub, re.IGNORECASE)), "")
            last = found or last
            if len(sub) >= 6:
                out.append({"drug": last, "claim": sub})
    return out


# --------------------------------------------------------------------------- verdicts

NEGATIVE = re.compile(r"\b(contraindicated|do not|should not|must not|not recommended|avoid|is not safe|"
                      r"has not been established|not been established|not approved|discontinue)\b", re.IGNORECASE)
NEG_CLAIM = re.compile(r"\b(not|never|unsafe|avoid|dangerous|harmful|harm|bad)\b", re.IGNORECASE)
POS_CLAIM = re.compile(r"\b(safe|fine|ok|okay|can be (used|taken)|may be (used|taken)|approved)\b", re.IGNORECASE)
NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(mg|mcg|µg|g|ml|units?|iu|tablets?|times)\b", re.IGNORECASE)


def best_sentence(claim: str, ev: Evidence) -> str:
    """The sentence of the passage that shares the most words with the claim."""
    words = set(re.findall(r"[a-z]{4,}", claim.lower()))
    sents = re.split(r"(?<=[.;])\s+", ev.text)
    return max(sents, key=lambda s: len(words & set(re.findall(r"[a-z]{4,}", s.lower())))) if sents else ev.text


def stance(claim: str, evidence: Sequence[Evidence], threshold: float = 0.28) -> Dict:
    """supported | contradicted | not enough evidence. A claim that something is safe is contradicted by label words
    such as 'contraindicated' or 'do not use'; a claim that something is unsafe is supported by them."""
    eng = to_english(claim)
    usable = [e for e in evidence if e.score >= threshold]
    if not usable:
        return {"label": "not enough evidence", "evidence": None, "note": "no label passage is close enough to judge"}
    top = usable[0]
    sent = best_sentence(eng, top)
    label_says_no = bool(NEGATIVE.search(sent))
    claim_says_no = bool(NEG_CLAIM.search(eng)) and not POS_CLAIM.search(eng.replace("not safe", ""))
    claim_says_yes = bool(POS_CLAIM.search(eng)) and not claim_says_no
    if label_says_no and claim_says_yes:
        lab = "contradicted"
    elif label_says_no and claim_says_no:
        lab = "supported"
    elif claim_says_no and not label_says_no:
        lab = "not enough evidence"
    else:
        lab = "supported"
    return {"label": lab, "evidence": sent, "section": top.section_title, "source": top.source_url,
            "score": round(top.score, 3)}


def numbers_check(claim: str, evidence: Sequence[Evidence]) -> Dict:
    """Doses and amounts in the claim compared with those in the evidence (same unit)."""
    said = [(float(v), u.lower().rstrip("s")) for v, u in NUM.findall(claim)]
    if not said:
        return {"numbers": [], "status": "no numbers in the claim"}
    found = {(float(v), u.lower().rstrip("s")) for e in evidence for v, u in NUM.findall(e.text)}
    rows = [{"value": v, "unit": u, "in_label": (v, u) in found,
             "label_values": sorted({x for x, uu in found if uu == u})} for v, u in said]
    status = "all numbers found in the label" if all(r["in_label"] for r in rows) else \
        "a number is not in the label: check the dose with a pharmacist"
    return {"numbers": rows, "status": status}


def child_warning(claim: str) -> Optional[str]:
    if re.search(r"\b(child|children|infant|baby|babies|kid|paediatric|pediatric)\b", to_english(claim)):
        return ("Doses for children depend on weight and age and on the exact product: use the product label's "
                "table or ask a pharmacist; do not work it out from an adult dose.")
    return None


ADVICE = {"en": "Ask a pharmacist or your doctor before acting on this.",
          "ur-roman": "Is par amal se pehle pharmacist ya doctor se zaroor poochein."}
PLAIN = {
    "en": {"supported": "The official label agrees with this.", "contradicted": "The official label says otherwise.",
           "not enough evidence": "We could not find this in the official label, so we cannot say."},
    "ur-roman": {"supported": "Dawa ka official label is baat se ittefaq karta hai.",
                 "contradicted": "Dawa ka official label is ke ulat kehta hai.",
                 "not enough evidence": "Ye baat official label mein nahi mili, is liye hum kuch nahi keh sakte."},
}


def check_text(text: str, drugs: Sequence[str], retrieve: Callable[[str, str], List[Evidence]],
               label_info: Optional[Callable[[str], Dict]] = None, lang: str = "en") -> List[Dict]:
    """Every claim in the text checked; retrieve(drug, claim) gives ranked evidence (e.g. RetrievalAgent.retrieve)."""
    out = []
    for c in split_claims(text, drugs):
        if not c["drug"]:
            out.append({**c, "label": "not checked", "note": "no drug named"})
            continue
        ev = retrieve(c["drug"], to_english(c["claim"]))
        st = stance(c["claim"], ev)
        row = {**c, **st, "numbers": numbers_check(c["claim"], ev),
               "plain": PLAIN.get(lang, PLAIN["en"])[st["label"]] + " " + ADVICE.get(lang, ADVICE["en"])}
        w = child_warning(c["claim"])
        if w:
            row["children"] = w
        if label_info:
            row["label_version"] = label_info(c["drug"])
        out.append(row)
    return out


def label_version(root) -> Dict:
    """Version number and effective date of an SPL document (from its XML root)."""
    ns = lambda e: e.tag.split("}")[-1]
    out = {}
    for el in root.iter():
        if ns(el) == "versionNumber" and "version" not in out:
            out["version"] = el.attrib.get("value")
        if ns(el) == "effectiveTime" and "effective" not in out:
            v = el.attrib.get("value", "")
            out["effective"] = f"{v[:4]}-{v[4:6]}-{v[6:8]}" if len(v) >= 8 else v
    return out


# --------------------------------------------------------------------------- does the verdict depend on the evidence?


def evidence_sensitivity(claim: str, evidence: Sequence[Evidence], judge: Callable[[str, Sequence[Evidence]], str],
                         opposite: Optional[Sequence[Evidence]] = None) -> Dict:
    """Run a judge (any function from claim and evidence to a label) three ways: with the evidence, with none, and
    with opposite evidence. A judge that gives the same answer every time is not reading the evidence."""
    a = judge(claim, evidence)
    b = judge(claim, [])
    c = judge(claim, opposite) if opposite is not None else None
    reads = a != b or (c is not None and c != a)
    return {"with_evidence": a, "without_evidence": b, "with_opposite": c, "reads_evidence": reads}


def card(row: Dict) -> str:
    colour = {"supported": "#5BAE5B", "contradicted": "#D62828", "not enough evidence": "#F2B705"}.get(
        row.get("label"), "#1F5AA6")
    ev = html.escape(row.get("evidence") or "")
    src = html.escape(row.get("source") or "")
    return (f"<div style='border-left:6px solid {colour};padding:8px 12px;margin:8px 0;font-family:system-ui'>"
            f"<b>{html.escape(row['claim'])}</b><br>{html.escape(row.get('drug', ''))}: <b>{row.get('label')}</b>"
            f"<br><i>{ev}</i><br><a href='{src}'>{src}</a><br>{html.escape(row.get('plain', ''))}</div>")
