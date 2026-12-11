"""Fact model shared by all extractors, plus PDF row reconstruction.

A Fact is one value one document prints about one asset, with a locator precise enough to
re-open the source: a page and a rectangle (in displayed page coordinates), or sheet cells."""
from dataclasses import dataclass, field
from typing import Any

import pymupdf

from app.services.extract import textlayer


@dataclass
class Loc:
    text: str  # what the officer reads: "Sch B p.40 · Minor bridge #9"
    file: str  # path relative to DATA_DIR
    kind: str = "page"  # page | cells
    page: int | None = None  # 0-based
    rect: tuple[float, float, float, float] | None = None  # x0, y0, x1, y1 in displayed page space
    sheet: str | None = None  # cells: sheet or "Slide 19 · table 1"
    grid: list[list[str]] | None = None  # cells: header row/col included
    highlight: tuple[int, int, int, int] | None = None


@dataclass
class Fact:
    source: str  # S D P E C M
    cls: str  # canonical class code (see normalise.CLASS_LABEL)
    ch: float | None  # km
    system: str = "design"  # design | existing
    span: tuple[int, float] | None = None
    attrs: dict[str, Any] = field(default_factory=dict)
    loc: Loc | None = None
    sr: str = ""  # serial number as printed
    extra_locs: list[Loc] = field(default_factory=list)  # same fact repeated (e.g. overlapping sheets)


@dataclass
class Failure:
    file: str
    reason: str
    locator: str


@dataclass
class Row:
    y: float
    text: str
    rect: tuple[float, float, float, float]  # displayed page space


def page_rows(page: pymupdf.Page, tol: float = 3.0) -> list[Row]:
    """Group the page's words into visual rows (same baseline), left to right.
    OCR boxes sit less exactly on the baseline than printed text, so OCR'd pages get a little more tolerance."""
    if textlayer.is_ocr(page):
        tol = max(tol, 5.0)
    words = textlayer.words(page)
    mat = page.rotation_matrix
    rows: list[list] = []
    for w in sorted(words, key=lambda w: (round(w[3]), w[0])):
        if rows and abs(rows[-1][0] - w[3]) < tol:
            rows[-1][1].append(w)
        else:
            rows.append([w[3], [w]])
    out = []
    for y, ws in rows:
        ws.sort(key=lambda w: w[0])
        r = pymupdf.Rect(min(w[0] for w in ws), min(w[1] for w in ws), max(w[2] for w in ws), max(w[3] for w in ws)) * mat
        out.append(Row(y=y, text=" ".join(w[4] for w in ws), rect=(r.x0, r.y0, r.x1, r.y1)))
    return out


def union(rects: list[tuple[float, float, float, float]]) -> tuple[float, float, float, float]:
    return (min(r[0] for r in rects), min(r[1] for r in rects), max(r[2] for r in rects), max(r[3] for r in rects))


def cell_str(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:,.2f}".rstrip("0").rstrip(".") if abs(v) >= 1000 else f"{v:g}"
    return str(v).replace("\n", " ").strip()
