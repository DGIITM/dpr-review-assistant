"""Schedule B: structure tables (§7.2 culverts, §7.3 bridges, §7.6 FOB) and the §7.7 structure summary.

Tables come out of the PDF one cell per text line, so rows are rebuilt from word positions
(base.page_rows). Only rows inside known structure sections are read; the class comes from the
section and the nearest table heading, never from guessing on the row itself."""
import re
from pathlib import Path

import pymupdf

from app.services.extract import textlayer
from app.services.extract.base import Fact, Failure, Loc, Row, page_rows, union
from app.services.extract.normalise import CLASS_LABEL, parse_chainage, parse_span, structure_class

# section number → (default class or None = take from heading, proposal)
SECTIONS = {
    "2.9.2": ("VUP", "New construction"),
    "2.9.3": ("LVUP", "New construction"),
    "2.9.4": ("SVUP", "New construction"),
    "2.9.5": ("PUP", "New construction"),
    "2.9.8": ("FLY", "New construction"),
    "7.2.2": ("HPC", "New construction"),
    "7.2.5": ("BOX", "New construction"),
    "7.2.8": ("BOX", "Reconstruction"),
    "7.3.1": (None, "Reconstruction"),
    "7.3.2": (None, "New construction"),
    "7.6": ("FOB", "New construction"),
}
_SECTION = re.compile(r"^(\d{1,2}\.\d{1,2}(?:\.\d{1,2})?)\s+\(?[A-Za-z]")
_DATA = re.compile(r"^(\d{1,3})\.?\s+(\d{1,3}\s*\+\s*\d{3})\b\s*(.*)$")
_SR_ONLY = re.compile(r"^(\d{1,3})\.?\s+(\d{1,2}\s*[xX×]\s*[\d.]+.*)$")
_SUMMARY = re.compile(r"^(\d{1,2})\.?\s+([A-Za-z][A-Za-z /.-]+?)\s+(\d{1,3}|-|Nil)\b")
_CROSSING = re.compile(r"\b(Stream|Balancing|Canal|Viaduct|Nala|Nallah|River|Road|Railway)\b", re.IGNORECASE)
_HEADING_CLASS = re.compile(r"(minor bridge|major bridge|canal syphon|box culvert|pipe culvert)", re.IGNORECASE)


# On OCR'd pages Tesseract often drops the lone "x" of the "Span (Nos. x m)" column ("1 2.0" for 1 x 2.0)
# and reads a lone "1" as "|". Only used for OCR'd rows whose span did not parse; the locator says OCR.
_OCR_SPAN = re.compile(r"^\s*(?:-|\d{1,2}\s*°|\S{1,3})?\s*([1-9]|1\d|\|)\s+(\d{1,2}\.\d{1,2})\s")


def _ocr_span(rest: str | None):
    m = _OCR_SPAN.match((rest or "") + " ")
    if not m:
        return None
    return ((1 if m.group(1) == "|" else int(m.group(1)), float(m.group(2))),)


def _is_header_noise(text: str) -> bool:
    return text.startswith(("National Highways Authority", "Upgradation of", "to Design Ch"))


def declared_speed(path: Path, rel: str) -> tuple[int | None, Loc | None]:
    """The project design speed Schedule B declares ('designed for a design speed of 100 kmph')."""
    with pymupdf.open(path) as doc:
        for pno in range(doc.page_count):
            page = doc[pno]
            text = " ".join(textlayer.text(page).split())
            m = re.search(r"designed\s+for\s+a\s+design\s+speed\s+of\s+(\d{2,3})\s*km", text, re.I)
            if m:
                hits = textlayer.search(page, "Design Speed")
                rect = tuple(hits[0] * page.rotation_matrix) if hits else None
                return int(m.group(1)), Loc(text=f"Sch B p.{pno + 1} · §2.2 design speed", file=rel, page=pno, rect=rect)
    return None, None


def extract(path: Path, rel: str) -> tuple[list[Fact], dict, list[Failure]]:
    """Returns (structure facts, summary {class: (count, Loc)}, failures)."""
    doc = pymupdf.open(path)
    facts: list[Fact] = []
    summary: dict[str, tuple[int, Loc]] = {}
    failures: list[Failure] = []
    section, heading_cls = None, None
    ocr_p: set[int] = set()
    for pno in range(doc.page_count):
        if textlayer.is_ocr(doc[pno]):
            ocr_p.add(pno)
        rows = [r for r in page_rows(doc[pno]) if not _is_header_noise(r.text)]
        for i, row in enumerate(rows):
            t = row.text.strip()
            m = _SECTION.match(t)
            if m and not _DATA.match(t):
                section, heading_cls = m.group(1), None
            if section is None:
                continue
            base = section if section in SECTIONS else ".".join(section.split(".")[:3])
            if not _DATA.match(t) and not _SR_ONLY.match(t):
                hm = _HEADING_CLASS.search(t)
                if hm and len(t) < 90:
                    heading_cls = structure_class(hm.group(1))
            if section == "7.7":
                sm = _SUMMARY.match(t)
                cls = structure_class(sm.group(2)) if sm else None
                if sm and cls and sm.group(3).isdigit():
                    summary[cls] = (int(sm.group(3)), Loc(text=f"Sch B §7.7 p.{pno + 1} · {sm.group(2).strip()}", file=rel, page=pno, rect=row.rect))
                continue
            if base not in SECTIONS:
                continue
            default_cls, proposal = SECTIONS[base]
            cls = default_cls or heading_cls
            dm = _DATA.match(t)
            system, rest, sr, rect = "design", None, None, row.rect
            if dm:
                sr, ch, rest = dm.group(1), parse_chainage(dm.group(2)), dm.group(3)
                if re.search(r"existing", rows[i - 1].text, re.I) if i else False:
                    system = "existing"
                # cell text set a few points off the row's baseline (e.g. a vertically centred "Stream")
                frags = [r for r in (rows[i - 1] if i else None, rows[i + 1] if i + 1 < len(rows) else None)
                         if r and abs(r.y - row.y) < 6 and not _DATA.match(r.text) and not _SR_ONLY.match(r.text)]
                if frags:
                    rest = " ".join([rest] + [r.text for r in frags])
                    rect = union([row.rect] + [r.rect for r in frags])
            else:
                so = _SR_ONLY.match(t)
                if not so:
                    continue
                # "Existing Ch" / "7 2 x 20 …" / "31+250" spread over three visual rows
                near = [r for r in rows[max(0, i - 2): i + 3] if r is not row and abs(r.y - row.y) < 14]
                ch_row = next((r for r in near if re.fullmatch(r"\d{1,3}\s*\+\s*\d{3}", r.text.strip())), None)
                if not ch_row:
                    failures.append(Failure(rel, "Table row without a readable chainage", f"p.{pno + 1} · row {so.group(1)}"))
                    continue
                sr, ch, rest = so.group(1), parse_chainage(ch_row.text), so.group(2)
                system = "existing" if any(re.search(r"existing", r.text, re.I) for r in near) else "design"
                rect = union([row.rect, ch_row.rect] + [r.rect for r in near if re.search(r"existing", r.text, re.I)])
            row_cls = structure_class(rest) if base == "7.2.2" else None
            cls = row_cls or cls
            if not cls:
                failures.append(Failure(rel, "Structure row outside a recognised table heading", f"p.{pno + 1} · row {sr}"))
                continue
            span = parse_span(rest)
            if span is None and textlayer.is_ocr(doc[pno]):
                span = _ocr_span(rest)
            cross = _CROSSING.search(rest or "")
            attrs = {"proposal": proposal}
            if base.startswith("2.9"):  # underpass tables: "*Clear Span Arrangement" then "Minimum Vertical Clearance (m)"
                vc = re.search(r"\d{1,2}\s*[xX×]\s*\d{1,3}(?:\.\d+)?\s*m?\s+(\d{1,2}(?:\.\d{1,2})?)\b", rest or "")
                if vc and 1.5 <= float(vc.group(1)) <= 9:
                    attrs["vertical_clearance_m"] = float(vc.group(1))
            if cross:
                attrs["crossing"] = cross.group(1).title()
            label = CLASS_LABEL.get(cls, cls)
            facts.append(Fact(source="S", cls=cls, ch=ch, system=system, span=span, attrs=attrs, sr=sr,
                              loc=Loc(text=f"Sch B p.{pno + 1} · {label} #{sr}", file=rel, page=pno, rect=rect)))
    doc.close()
    facts = _ocr_sequence_guard(facts, failures, rel, ocr_p)
    return facts, summary, failures


def _ocr_sequence_guard(facts: list[Fact], failures: list[Failure], rel: str, ocr_p: set[int]) -> list[Fact]:
    """Schedule B tables list structures in ascending chainage. On OCR'd pages a chainage that breaks the order
    of both neighbours in its table is a likely misread: it is set aside (reported), never used as a value."""
    out = []
    for i, f in enumerate(facts):
        if f.loc and f.loc.page in ocr_p:
            prev = next((x for x in reversed(facts[:i]) if x.cls == f.cls and x.system == f.system and x.attrs.get("proposal") == f.attrs.get("proposal")), None)
            nxt = next((x for x in facts[i + 1:] if x.cls == f.cls and x.system == f.system and x.attrs.get("proposal") == f.attrs.get("proposal")), None)
            if prev and nxt and prev.ch <= nxt.ch and not (prev.ch <= f.ch <= nxt.ch):
                failures.append(Failure(rel, f"OCR chainage out of sequence in its table ({f.ch:.3f} km between {prev.ch:.3f} and {nxt.ch:.3f}); not used",
                                        f.loc.text if f.loc else ""))
                continue
        out.append(f)
    return out
