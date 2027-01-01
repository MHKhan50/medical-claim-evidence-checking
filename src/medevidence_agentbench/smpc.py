"""UK labels: the Summary of Product Characteristics (SmPC) as evidence, from a PDF or text file you download from the
MHRA products site (products.mhra.gov.uk) or the electronic medicines compendium (medicines.org.uk).

The file is read on this computer and split into its numbered sections (4.1 Therapeutic indications, 4.2 Posology,
4.3 Contraindications, 4.4 Warnings, 4.5 Interactions, 4.6 Pregnancy, 4.8 Undesirable effects and so on); sentences
are ranked against the claim in the same way as the DailyMed labels, and cited as "SmPC <file>, section <n>". The
tool does not download from these sites: their terms decide how files may be fetched.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .core import Evidence

HEAD = re.compile(r"^\s*(\d{1,2}\.\d{1,2})\.?\s+([A-Z][^\n]{3,80})$", re.M)


def read_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        from pypdf import PdfReader

        return "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)
    return path.read_text(encoding="utf-8", errors="replace")


def sections(text: str) -> List[Tuple[str, str, str]]:
    """(number, title, body) for each numbered section."""
    marks = list(HEAD.finditer(text))
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        body = " ".join(text[m.end():end].split())
        if len(body) >= 30:
            out.append((m.group(1), m.group(2).strip(), body))
    return out


class SmPCRetriever:
    name = "uk_smpc_retrieval"

    def __init__(self, path: Path):
        self.path = Path(path)
        self.secs = sections(read_text(self.path))

    def retrieve(self, drug: str, claim: str) -> List[Evidence]:
        passages = []
        for num, title, body in self.secs:
            for s in re.split(r"(?<=[.!?])\s+", body):
                if len(s) >= 30:
                    passages.append((s[:1200], num, title))
        if not passages:
            return []
        m = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform([claim] + [p[0] for p in passages])
        scores = cosine_similarity(m[0:1], m[1:]).ravel()
        ranked = sorted(zip(scores, passages), key=lambda x: x[0], reverse=True)[:8]
        return [Evidence(text=p[0], source_title=f"SmPC {self.path.name}", score=float(sc),
                         source_url=f"smpc:{self.path.name}#section-{p[1]}", section_title=f"{p[1]} {p[2]}")
                for sc, p in ranked if sc > 0]
