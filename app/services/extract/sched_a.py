"""Schedule A: where the existing road starts and ends, in existing chainage.

The Site tables (land use, carriageway) list From / To / Length rows in existing chainage. A row is kept
only if its stated length equals To - From (within 2 m), so a misread number cannot become an anchor.
The first From and the last To are the ends of the existing site. Paired with the design chainage of
the project's ends (from the title), they give two explicit design <-> existing anchors."""
import re
from pathlib import Path

import pymupdf

from app.services.extract import textlayer
from app.services.extract.normalise import parse_chainage

_ROW = re.compile(r"(?:^|\s)\d{1,3}\.?\s+(\d{2,3}\+\d{3})\s+(\d{2,3}\+\d{3})\s+(\d{2,6}(?:\.\d+)?)\s")


def existing_extent(path: Path) -> tuple[tuple[float, int], tuple[float, int]] | None:
    """((start km, page), (end km, page)) of the existing site, or None if no self-consistent row is found."""
    rows: list[tuple[float, float, int]] = []
    with pymupdf.open(path) as doc:
        for pno in range(doc.page_count):
            text = " ".join(textlayer.text(doc[pno]).split())
            for m in _ROW.finditer(text):
                a, b, length = parse_chainage(m.group(1)), parse_chainage(m.group(2)), float(m.group(3))
                if a is not None and b is not None and b > a and abs((b - a) * 1000 - length) <= 2:
                    rows.append((a, b, pno))
    if not rows:
        return None
    start = min(rows, key=lambda r: r[0])
    end = max(rows, key=lambda r: r[1])
    return (start[0], start[2]), (end[1], end[2])
