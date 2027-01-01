"""Papers from MUAVİN's deep research as extra reading.

`muavin deepresearch "question" --out folder` writes papers.json. Give that folder here: papers whose title or
abstract share the most words with the question are listed with year, venue and DOI link. They are background
reading found by a literature search, kept apart from the primary evidence, and never change a verdict.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List

STOP = set("the a an of and or in on for to with by is are was be this that from at as it its not no".split())


def words(t: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z0-9-]{2,}", (t or "").lower()) if w not in STOP}


def load(folder: Path) -> List[Dict]:
    path = Path(folder) / "papers.json" if Path(folder).is_dir() else Path(folder)
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("papers", data) if isinstance(data, dict) else data


def related(papers: List[Dict], query: str, n: int = 5, must: str = "") -> List[Dict]:
    q = words(query)
    scored = []
    for p in papers:
        text = f"{p.get('title', '')} {p.get('abstract', '')}"
        if must and must.lower() not in text.lower():
            continue
        s = len(q & words(text))
        if s:
            scored.append((s, p.get("citations") or 0, p))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return [p for _, _, p in scored[:n]]


def markdown(papers: List[Dict], heading: str = "Research papers to read (from MUAVİN's literature search)") -> str:
    if not papers:
        return ""
    lines = ["", f"## {heading}", "", "Background reading, kept apart from the primary evidence above.", ""]
    for p in papers:
        link = f"https://doi.org/{p['doi']}" if p.get("doi") else (p.get("url") or "")
        venue = f", {p['venue']}" if p.get("venue") else ""
        lines.append(f"- {p.get('title', '').strip()} ({p.get('year') or 'n.d.'}{venue}) {link}".rstrip())
    return "\n".join(lines) + "\n"
