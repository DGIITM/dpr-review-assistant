"""PATSC deck: structure tables ("Proposed Structures on Project Highway") read from the table cells.

Each table's class comes from the text label placed above it ("Minor Bridges", "Viaducts"), or from
a per-row "Structure Type" column. Evidence is the table itself (cells kind), since a slide has no
page image without an office suite."""
import re
from pathlib import Path

from pptx import Presentation

from app.services.extract.base import Fact, Failure, Loc
from app.services.extract.normalise import CLASS_LABEL, parse_chainage, parse_span, structure_class

_COLS = {
    "ch": re.compile(r"chainage", re.I),
    "type": re.compile(r"structure\s*type|type\s+of\s+structure", re.I),
    "span": re.compile(r"span", re.I),
    "crossing": re.compile(r"type\s+of\s+cross", re.I),
    "remarks": re.compile(r"remark", re.I),
}
_GRID_COLS = 7


def _text(cell) -> str:
    return re.sub(r"\s+", " ", cell.text.replace(" ", " ")).strip()


def _columns(header: list[str]) -> dict[str, int]:
    cols: dict[str, int] = {}
    for key, pat in _COLS.items():
        for i, h in enumerate(header):
            if pat.search(h) and i not in cols.values() and not (key == "span" and "type" in cols and cols["type"] == i):
                cols.setdefault(key, i)
                break
    return cols


def _grid(table: list[list[str]], r: int) -> tuple[list[list[str]], tuple[int, int, int, int]]:
    """Header row plus up to two rows either side of row r; highlight row r."""
    lo, hi = max(1, r - 2), min(len(table), r + 3)
    rows = [table[0]] + table[lo:hi]
    rows = [[c[:28] for c in row[:_GRID_COLS]] for row in rows]
    hr = 1 + (r - lo)
    return rows, (hr, 1, hr, len(rows[0]) - 1)


_COUNT = re.compile(r"(?:total\s*[=:]\s*|[-–—=:]\s*|^\s*|\b)(\d{1,3})\s*nos?\b\.?", re.I)


def summary_counts(prs) -> dict[str, tuple[int, Loc, str]]:
    """Structure counts stated on the 'Proposed features' slides: class → (count, locator, note).
    A class stated on two rows (e.g. major bridges and viaducts) is summed, and the note says so."""
    out: dict[str, list] = {}
    for sno, slide in enumerate(prs.slides, 1):
        title = " ".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
        if not re.search(r"proposed\s+features", title, re.I):
            continue
        for tno, sh in enumerate(s for s in slide.shapes if s.has_table):
            table = [[_text(c) for c in row.cells] for row in sh.table.rows]
            raw = [[c.text for c in row.cells] for row in sh.table.rows]
            for r, row in enumerate(raw[1:], 1):
                desc = table[r][1] if len(table[r]) > 1 else ""
                default = structure_class(desc)
                seen: set[str] = set()
                for cell in row[2:]:
                    cur = None
                    for line in cell.replace(" ", " ").split("\n"):
                        cur = structure_class(line) or cur
                        m = _COUNT.search(line)
                        key = cur or default
                        if m and key and key not in seen:
                            seen.add(key)
                            grid, hl = _grid(table, r)
                            loc = Loc(text=f"Slide {sno} · Proposed features #{table[r][0]}", file="", kind="cells",
                                      sheet=f"Slide {sno} · Proposed features", grid=grid, highlight=hl)
                            out.setdefault(key, []).append((int(m.group(1)), loc, desc))
    res = {}
    for cls, items in out.items():
        total = sum(n for n, _, _ in items)
        note = " + ".join(f"{d} {n}" for n, _, d in items) if len(items) > 1 else ""
        res[cls] = (total, items[0][1], note)
    return res


def extract(path: Path, rel: str) -> tuple[list[Fact], list[Failure], int, dict]:
    """Returns (structure rows, failures, slide count, summary counts per class)."""
    prs = Presentation(str(path))
    facts: list[Fact] = []
    failures: list[Failure] = []
    for sno, slide in enumerate(prs.slides, 1):
        title = " ".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
        if not re.search(r"proposed\s+structures", title, re.I):
            continue
        labels = [(sh.top, sh.text_frame.text.strip()) for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
        tables = [sh for sh in slide.shapes if sh.has_table]
        for tno, sh in enumerate(sorted(tables, key=lambda s: s.top), 1):
            above = [t for top, t in sorted(labels) if top < sh.top]
            label_cls = next((structure_class(t) for t in reversed(above) if structure_class(t)), None)
            label = next((t for t in reversed(above) if structure_class(t) or re.search(r"grade\s+separated", t, re.I)), "")
            table = [[_text(c) for c in row.cells] for row in sh.table.rows]
            cols = _columns(table[0])
            if "ch" not in cols:
                failures.append(Failure(rel, "Structure table without a chainage column", f"Slide {sno} · table {tno}"))
                continue
            for r, row in enumerate(table[1:], 1):
                ch = parse_chainage(row[cols["ch"]])
                if ch is None:
                    continue
                cls = structure_class(row[cols["type"]]) if "type" in cols else None
                cls = cls or label_cls
                if not cls:
                    failures.append(Failure(rel, "Row class not recognised", f"Slide {sno} · row {row[0]}"))
                    continue
                attrs = {}
                if "crossing" in cols and row[cols["crossing"]] not in ("", "-"):
                    attrs["crossing"] = row[cols["crossing"]].title()
                if "remarks" in cols and re.search(r"construct", row[cols["remarks"]], re.I):
                    attrs["proposal"] = "Reconstruction" if re.search(r"re-?construct", row[cols["remarks"]], re.I) else "New construction"
                grid, hl = _grid(table, r)
                sr = row[0]
                facts.append(Fact(
                    source="P", cls=cls, ch=ch, span=parse_span(row[cols["span"]]) if "span" in cols else None, attrs=attrs, sr=sr,
                    loc=Loc(text=f"Slide {sno} · {label or CLASS_LABEL.get(cls, cls)} #{sr}", file=rel, kind="cells",
                            sheet=f"Slide {sno} · {label or 'table'}", grid=grid, highlight=hl)))
    counts = summary_counts(prs)
    for _, loc, _ in counts.values():
        loc.file = rel
    return facts, failures, len(prs.slides), counts
