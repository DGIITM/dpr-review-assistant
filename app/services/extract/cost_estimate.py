"""Cost estimate workbook: structure rows on the structure sheets (Bridge, Culvert, Grade Separator, …).

Which sheets and which columns are read comes from the layout profile (app/criteria/layouts.yaml): sheets by
name, or, when no sheet name matches, by content (a header row with a chainage column and a structure type or
size column). Columns are found from each table's header row by synonym. Values are the cached cell values
(data_only); the locator is the exact row range on the sheet."""
import re
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

from app.services.extract import layout
from app.services.extract.base import Fact, Failure, Loc, cell_str
from app.services.extract.normalise import CLASS_LABEL, parse_chainage, parse_span, structure_class

_GRID_COLS = 12


def is_header(texts: list[str]) -> bool:
    """A table header row: at least three cells, one of them a chainage heading (by pattern, or a close spelling)."""
    if len([t for t in texts if t]) < 3:
        return False
    if any(re.search(layout.section("estimate", "header_needs"), t, re.I) for t in texts if t):
        return True
    ch = layout.section("estimate", "columns", "ch")
    return layout.find_col(texts, ch["patterns"], ch.get("avoid")) is not None


def columns(texts: list[str]) -> dict[str, int | None]:
    """Column indexes of a table header row (also used by the seeded evaluation to edit the same cells)."""
    spec = layout.section("estimate", "columns")
    return {k: layout.find_col(texts, v["patterns"], v.get("avoid")) for k, v in spec.items()}


def structure_sheets(wb) -> tuple[list[str], bool]:
    """(sheet names to read, found by content?). Names from the layout profile first; else content discovery."""
    pats = layout.section("estimate", "sheets")
    named = [n for n in wb.sheetnames if layout.matches(n.strip(), pats)]
    if named:
        return named, False
    found = []
    for n in wb.sheetnames:
        for row in wb[n].iter_rows(max_row=25, values_only=True):
            texts = [cell_str(v) for v in row]
            if is_header(texts):
                c = columns(texts)
                if c["ch"] is not None and (c["cls"] is not None or c["span"] is not None):
                    found.append(n)
                break
    return found, True


def _span(row: tuple, i: int | None):
    if i is None:
        return None
    v = row[i] if i < len(row) else None
    if isinstance(v, (int, float)) and i + 2 < len(row) and str(row[i + 1]).strip().lower() == "x" and isinstance(row[i + 2], (int, float)):
        return ((int(v), float(row[i + 2])),)
    return parse_span(v)


def _grid(rows: list[tuple], header_r: int, r: int, ncols: int) -> tuple[list[list[str]], tuple[int, int, int, int]]:
    """Sheet-style grid: column letters, the table's header row, then rows r-2..r+2."""
    width = min(ncols, _GRID_COLS)
    out = [[""] + [get_column_letter(c + 1) for c in range(width)]]
    window = [header_r] + [x for x in range(max(header_r + 1, r - 2), min(len(rows), r + 3))]
    hl = 0
    for x in window:
        vals = rows[x - 1] if x - 1 < len(rows) else ()
        out.append([str(x)] + [cell_str(vals[c] if c < len(vals) else None)[:24] for c in range(width)])
        if x == r:
            hl = len(out) - 1
    return out, (hl, 1, hl, width)


def extract(path: Path, rel: str) -> tuple[list[Fact], list[Failure], int]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    facts: list[Fact] = []
    failures: list[Failure] = []
    sheets, by_content = structure_sheets(wb)
    if not sheets:
        failures.append(Failure(rel, "No structure sheet found (by name or by a chainage + structure header)", rel))
    elif by_content:
        failures.append(Failure(rel, f"No sheet named as a structure sheet; read by content: {', '.join(sheets)[:150]}. "
                                      "If some are older revisions or cost-detail sheets, name the right ones in layouts.yaml (estimate.sheets)", rel))
    for name in sheets:
        rows = list(wb[name].iter_rows(values_only=True))
        cols, header_r, section_cls = None, None, None
        for r, row in enumerate(rows, 1):
            texts = [cell_str(v) for v in row]
            filled = [t for t in texts if t]
            if is_header(texts):
                cols = columns(texts)
                header_r = r
                continue
            if len(filled) == 1 and filled[0] == texts[0] and structure_class(filled[0]):
                section_cls = structure_class(filled[0])  # table label row, e.g. "Major Bridges"
                continue
            if not cols or cols["ch"] is None:
                continue
            ch = parse_chainage(row[cols["ch"]] if cols["ch"] < len(row) else None)
            if ch is None or ch < 1:
                continue
            cls = None
            for key in ("cls", "cls_fallback"):
                i = cols.get(key)
                if i is not None and i < len(row):
                    cls = cls or structure_class(cell_str(row[i]))
            cls = cls or section_cls
            if not cls:
                failures.append(Failure(rel, "Row class not recognised", f"{name}!{r}"))
                continue
            attrs = {}
            p = cols.get("proposal")
            if p is not None and p < len(row) and row[p]:
                attrs["proposal"] = "Reconstruction" if re.search(r"re-?construct", str(row[p]), re.I) else str(row[p]).strip().capitalize()
            first = get_column_letter(cols["ch"] + 1)
            last = get_column_letter(max(i for i in cols.values() if i is not None) + 1)
            grid, hl = _grid(rows, header_r, r, max(len(row), 1))
            facts.append(Fact(source="E", cls=cls, ch=ch, span=_span(row, cols["span"]), attrs=attrs, sr=cell_str(row[0]),
                              loc=Loc(text=f"{name}!{first}{r}:{last}{r}", file=rel, kind="cells", sheet=name, grid=grid, highlight=hl)))
    sheets = len(wb.sheetnames)
    wb.close()
    return facts, failures, sheets
