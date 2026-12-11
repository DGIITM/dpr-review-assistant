"""R-06 · Presentation hygiene, reported in the Housekeeping tab, never in the engineering queue:
text naming another highway in the PATSC deck, and spreadsheet error values (#REF! etc.)."""
import re
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter
from pptx import Presentation

ERRORS = ("#REF!", "#VALUE!", "#DIV/0!", "#N/A", "#NAME?", "#NUM!", "#NULL!")
_NH = re.compile(r"\bNH[-\s]?(\d{1,4}[A-Z]?)\b")


def foreign_project_text(path: Path, project_nh: str | None) -> list[tuple[str, str]]:
    """(text, locator) for text boxes that name another highway and not the project's: typically a title
    carried over from another project's deck. A box that names both (e.g. a junction with another NH)
    is not reported."""
    if not project_nh:
        return []
    out = []
    for sno, slide in enumerate(Presentation(str(path)).slides, 1):
        for sh in slide.shapes:
            if not sh.has_text_frame:
                continue
            text = " ".join(sh.text_frame.text.split())
            found = {m.upper() for m in _NH.findall(text)}
            others = found - {project_nh.upper()}
            if others and project_nh.upper() not in found:
                out.append((f"Slide {sno} carries text naming NH-{', NH-'.join(sorted(others))}, not the project highway: “{text[:110]}…”",
                            f"PATSC deck · slide {sno}"))
    return out


def error_cells(path: Path) -> list[tuple[str, str]]:
    """One item summarising every cell whose cached value is a spreadsheet error (#REF! etc.)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    per_sheet: list[tuple[str, int, str]] = []
    for ws in wb.worksheets:
        hits = []
        for r, row in enumerate(ws.iter_rows(values_only=True), 1):
            for c, v in enumerate(row, 1):
                if isinstance(v, str) and v.strip() in ERRORS:
                    hits.append(f"{get_column_letter(c)}{r}")
        if hits:
            per_sheet.append((ws.title, len(hits), hits[0]))
    wb.close()
    if not per_sheet:
        return []
    per_sheet.sort(key=lambda x: -x[1])
    total = sum(n for _, n, _ in per_sheet)
    top = ", ".join(f"{name} ({n})" for name, n, _ in per_sheet[:5]) + (f" and {len(per_sheet) - 5} more" if len(per_sheet) > 5 else "")
    name, _, first = per_sheet[0]
    return [(f"The estimate shows formula error values (#REF! etc.) in {total} cells on {len(per_sheet)} sheets: {top}. "
             "Check whether any of them feed a submitted total.", f"{path.name} · {name}!{first}")]
