"""Schedule D: the declared design speed and Annex II, the sections where a lower design speed applies.

Also returns what the arithmetic check needs: each row's from/to/length and the stated total."""
import re
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from app.services.extract import textlayer
from app.services.extract.base import Loc, page_rows, union
from app.services.extract.normalise import find_chainages

_ROW = re.compile(r"^(\d{1,2})\s+(\d{1,3}\+\d{3})\s+(\d{1,3}\+\d{3})\s+([\d,]+)\s+(\d{2,3})\s*km", re.I)
_TOTAL = re.compile(r"^total\s+length.*?([\d,]{3,})\s*$", re.I)


@dataclass
class Section:
    sr: str
    a: float
    b: float
    length_m: int
    speed: int
    loc: Loc


@dataclass
class SchedD:
    default_speed: int | None = None  # filled from Schedule B §2.2 by the pipeline
    default_loc: Loc | None = None
    vertical_min_speed: int | None = None  # a general deviation for the vertical profile, if declared
    vertical_loc: Loc | None = None
    sections: list[Section] = field(default_factory=list)
    stated_total: int | None = None
    total_loc: Loc | None = None
    table_loc: Loc | None = None


def extract(path: Path, rel: str) -> SchedD:
    out = SchedD()
    doc = pymupdf.open(path)
    for pno in range(doc.page_count):
        page = doc[pno]
        if out.vertical_min_speed is None:
            text = " ".join(textlayer.text(page).split())
            m = re.search(r"vertical\s+profile\s+has\s+been\s+designed\s+for\s+(?:a\s+)?design\s+speed\s+of\s+at\s+least\s+(\d{2,3})\s*km", text, re.I)
            if m:
                out.vertical_min_speed = int(m.group(1))
                hits = textlayer.search(page, "Vertical profile has been designed")
                rect = tuple(textlayer.enclosing_block(page, hits[0]) * page.rotation_matrix) if hits else None
                out.vertical_loc = Loc(text=f"Sch D p.{pno + 1} · deviations from the Manual", file=rel, page=pno, rect=rect)
        rows = page_rows(page)
        for row in rows:
            t = row.text.strip()
            m = _ROW.match(t)
            if m and len(find_chainages(t)) >= 2:
                a, b = find_chainages(t)[:2]
                out.sections.append(Section(m.group(1), a, b, int(m.group(4).replace(",", "")), int(m.group(5)),
                                            Loc(text=f"Sch D Annex II p.{pno + 1} · row {m.group(1)}", file=rel, page=pno, rect=row.rect)))
                continue
            m = _TOTAL.match(t)
            if m and out.sections:
                out.stated_total = int(m.group(1).replace(",", ""))
                out.total_loc = Loc(text=f"Sch D Annex II p.{pno + 1} · total", file=rel, page=pno, rect=row.rect)
        if out.sections and out.table_loc is None:
            here = [s.loc.rect for s in out.sections if s.loc.page == pno]
            if here:
                out.table_loc = Loc(text=f"Sch D Annex II p.{pno + 1} · deviation sections", file=rel, page=pno, rect=union(here))
    doc.close()
    return out


def speed_at(sd: SchedD, ch: float, default: int) -> tuple[int, Section | None]:
    for s in sd.sections:
        if s.a <= ch <= s.b:
            return s.speed, s
    return default, None
