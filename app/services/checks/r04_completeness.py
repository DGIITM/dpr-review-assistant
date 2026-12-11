"""R-04 · Completeness: documents the schedules and main report say are attached or enclosed must be
in the package.

A catalogue of deliverable types states how a reference to each is recognised (only in a sentence
that says it is attached / enclosed / annexed) and how its presence is recognised (file name, or a
drawing title in the package's drawing sets). The catalogue is the method: every row is visible."""
import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf

from app.services.extract import textlayer
from app.services.ingest_service import FileInfo

_ATTACHED = re.compile(r"attach|enclos|append|annex(?:ed|ure)|drawings?\s+(?:folder|volume)|part\s+of\s+the\s+contract", re.I)

CATALOGUE = [
    # name, reference pattern, file-name pattern, drawing-title pattern
    ("General arrangement drawings (GADs) of structures", r"\bGADs?\b|general\s+arrangement\s+drawing", r"\bGAD\b|general\s+arrangement", r"GENERAL\s+ARRANGEMENT"),
    ("Utility relocation plan", r"utility\s+(?:relocation|shifting)\s+plan", r"utility|relocation", r"UTILITY\s+(?:RELOCATION|SHIFTING)"),
    ("Traffic signage plan", r"(?:traffic\s+)?signage\s+plan", r"signage|furniture", r"SIGN(?:AGE|BOARD)"),
    ("Plan and profile drawings", r"plan\s*(?:&|and)\s*profile", r"plan.*profile", None),
    ("Typical cross sections", r"typical\s+cross[-\s]sections?", r"\bTCS\b|cross\s+section", None),
    ("Strip plan / land acquisition plan", r"strip\s+plan|land\s+acquisition\s+plan|LA\s+plan", r"strip|land\s+acq|\bLA\b", r"STRIP\s+PLAN|LAND\s+ACQUISITION\s+PLAN"),
    ("Drainage plan", r"drainage\s+(?:plan|layout|drawings?)", r"drainage", r"DRAINAGE\s+(?:PLAN|LAYOUT)"),
    ("Junction layout drawings", r"junction\s+(?:layout|drawings?|details)", r"junction", r"JUNCTION\s+(?:LAYOUT|DETAIL)"),
    ("Geotechnical / soil investigation report", r"geotechnical\s+(?:report|investigation)|soil\s+investigation", r"geotech|soil", None),
    ("Hydrological report", r"hydrolog\w*\s+(?:report|study|calculation)", r"hydrolog", None),
]


@dataclass
class Reference:
    name: str
    file: str
    page: int
    rect: tuple | None
    where: str  # "Sch B p.41"
    sentence: str


@dataclass
class Deliverable:
    name: str
    present: bool
    found_in: str
    refs: list[Reference]


def _short(fi: FileInfo) -> str:
    m = re.search(r"schedule\s*([A-D])\b", fi.name, re.I)
    return f"Sch {m.group(1).upper()}" if m else ("Main report" if re.search(r"main\s+report", fi.name, re.I) else fi.name)


def _locate(page, ref_text: str, attached_text: str):
    """The occurrence of the reference that sits closest to its 'attached/enclosed' word, widened to its
    paragraph or list item, in displayed coordinates. search_for is case-insensitive and matches inside words, so the hit text is re-checked."""
    hits = [h for h in textlayer.search(page, ref_text)
            if ref_text in " ".join(textlayer.textbox(page, h + (-1, -1, 1, 1)).split())] or textlayer.search(page, ref_text)
    if not hits:
        return None
    anchors = textlayer.search(page, attached_text)
    best = min(hits, key=lambda h: min((abs(h.y0 - a.y0) * 4 + abs(h.x0 - a.x0) for a in anchors), default=0))
    return tuple(textlayer.enclosing_block(page, best) * page.rotation_matrix)


def references(docs: list[FileInfo]) -> dict[str, list[Reference]]:
    out: dict[str, list[Reference]] = {}
    for fi in docs:
        with pymupdf.open(fi.path) as doc:
            for pno in range(doc.page_count):
                page = doc[pno]
                text = " ".join(textlayer.text(page).split())
                for sent in re.split(r"(?<=[.;:])\s+", text):
                    if not _ATTACHED.search(sent):
                        continue
                    for name, ref_pat, _, _ in CATALOGUE:
                        m = re.search(ref_pat, sent, re.I)
                        if m:
                            rect = _locate(page, m.group(0), _ATTACHED.search(sent).group(0))
                            out.setdefault(name, []).append(Reference(name, fi.rel, pno, rect, f"{_short(fi)} p.{pno + 1}", sent[:220]))
    return out


def check(files: list[FileInfo], ref_docs: list[FileInfo], drawing_docs: list[FileInfo]) -> list[Deliverable]:
    refs = references(ref_docs)
    titles: dict[str, str] | None = None

    def drawing_titles() -> dict[str, str]:  # read only when a file-name search fails
        nonlocal titles
        if titles is None:
            titles = {}
            for fi in drawing_docs:
                with pymupdf.open(fi.path) as doc:
                    for pno in range(doc.page_count):
                        titles[f"{fi.name} sheet {pno + 1}"] = " ".join(textlayer.text(doc[pno]).split()).upper()
        return titles

    out = []
    for name, _, file_pat, title_pat in CATALOGUE:
        if name not in refs:
            continue
        found = next((f.name for f in files if re.search(file_pat, f.name, re.I)), None)
        if not found and title_pat:
            found = next((k for k, t in drawing_titles().items() if re.search(title_pat, t)), None)
        out.append(Deliverable(name, bool(found), found or "", refs[name]))
    return out
