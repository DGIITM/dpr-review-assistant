"""Curve report workbook: horizontal curves (HCR Data), vertical curves (VCR DATA) and the K table.

Every value is read from the designer's own workbook, including the criteria: the minimum radius the
workbook applies at each design speed, and its K-value table by speed."""
import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

from app.services.extract import layout
from app.services.extract.base import Failure, Loc, cell_str
from app.services.extract.normalise import parse_chainage


@dataclass
class HCurve:
    id: str
    start: float
    end: float
    radius: float
    r_min: float | None
    v: int
    loc: Loc


@dataclass
class VCurve:
    id: str
    pvi: float
    kind: str  # crest | sag
    k: float
    v: int
    loc: Loc


def _num(v) -> float | None:
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d+(?:\.\d+)?", str(v).replace(",", ""))
    return float(m.group(0)) if m else None


def _speed(v) -> int | None:
    n = _num(v)
    return int(n) if n else None


def _header_row(rows: list[tuple], needs: list[str], scan: int = 10) -> int | None:
    """Index of the first row (within the top few) whose cells together match every required phrase."""
    for i, row in enumerate(rows[:scan]):
        cells = [cell_str(v) for v in row]
        if all(any(re.search(n, c, re.I) for c in cells if c) for n in needs):
            return i
    return None


def _table(wb, spec: dict, prefix: str) -> tuple[str | None, list[tuple], int, bool]:
    """(sheet, rows, header index, found by content) for a table. Sheets named like the table are tried first,
    then any other sheet; among candidates the one whose header row recognises the most columns wins
    (a workbook may hold a summary sheet with a similar name); on a tie, the sheet whose header is mostly
    those columns (a dedicated table rather than a wide sheet that repeats a few of them)."""
    keys = [k for k in layout.section("curve_report", "columns") if k.startswith(prefix)]
    by_name = [n for n in wb.sheetnames if layout.matches(n.strip(), spec["sheets"])]
    for by_content, names in ((False, by_name), (True, [n for n in wb.sheetnames if n not in by_name])):
        best = None
        for n in names:
            rows = list(wb[n].iter_rows(max_row=10, values_only=True))
            h = _header_row(rows, spec["header_needs"])
            if h is None:
                continue
            header = [cell_str(x) for x in rows[h]]
            hits = sum(v is not None for v in _cols(header, keys).values())
            score = (hits, hits / max(1, sum(1 for x in header if x)))  # ties: the table that is mostly these columns
            if best is None or score > best[0]:
                best = (score, n, h)
        if best:
            _, n, h = best
            return n, list(wb[n].iter_rows(values_only=True)), h, by_content
    return None, [], 0, False


def _cols(header: list[str], keys: list[str]) -> dict[str, int | None]:
    syn = layout.section("curve_report", "columns")
    used: list[int] = []
    out = {}
    for k in keys:
        out[k] = layout.find_col(header, syn[k], used=used)
        if out[k] is not None:
            used.append(out[k])
    return out


def _grid(rows: list[tuple], header: list[str], r: int, cols: list[int], h: int = 0) -> tuple[list[list[str]], tuple[int, int, int, int]]:
    out = [[""] + [get_column_letter(c + 1) for c in cols], [str(h + 1)] + [header[c][:18] for c in cols]]
    hl = 0
    for x in range(max(h + 2, r - 2), min(len(rows), r + 2) + 1):
        out.append([str(x)] + [cell_str(rows[x - 1][c])[:16] if c < len(rows[x - 1]) else "" for c in cols])
        if x == r:
            hl = len(out) - 1
    return out, (hl, 1, hl, len(cols))


def extract(path: Path, rel: str) -> tuple[list[HCurve], list[VCurve], dict[int, dict[str, float]], dict[int, float], list[Failure]]:
    """Returns (horizontal curves, vertical curves, K table {V: {crest, sag}}, R_min by speed, failures)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    spec = layout.section("curve_report")
    failures: list[Failure] = []
    hcs: list[HCurve] = []
    vcs: list[VCurve] = []
    ktab: dict[int, dict[str, float]] = {}
    rmin_by_v: dict[int, list[float]] = {}

    def _found_by_content(sheet: str, what: str):
        failures.append(Failure(rel, f"{what} read from sheet '{sheet.strip()}' (found by its column headings, not its name)", rel))

    sheet, rows, h, bc = _table(wb, spec["horizontal"], "h_")
    if sheet:
        if bc:
            _found_by_content(sheet, "Horizontal curves")
        header = [cell_str(x) for x in rows[h]]
        c = _cols(header, ["h_rmin", "h_radius", "h_no", "h_speed", "h_start", "h_end", "h_type"])
        cols = [i for i in (0, c["h_type"], c["h_radius"], c["h_rmin"], c["h_speed"], c["h_start"], c["h_end"]) if i is not None]
        cols = list(dict.fromkeys(cols))
        for r, row in enumerate(rows[h + 1:], h + 2):
            cell = lambda k: row[c[k]] if c[k] is not None and c[k] < len(row) else None
            radius = _num(cell("h_radius"))
            v = _speed(cell("h_speed"))
            a = parse_chainage(cell_str(cell("h_start")))
            b = parse_chainage(cell_str(cell("h_end")))
            if not radius or not v or a is None:
                continue
            rmin = _num(cell("h_rmin"))
            if rmin:
                rmin_by_v.setdefault(v, []).append(rmin)
            grid, hl = _grid(rows, header, r, cols, h)
            cid = f"H{cell_str(cell('h_no')) or r}"
            hcs.append(HCurve(cid, a, b or a, radius, rmin, v,
                              Loc(text=f"{sheet.strip()}!A{r}:{get_column_letter(max(cols) + 1)}{r}", file=rel, kind="cells", sheet=sheet.strip(), grid=grid, highlight=hl)))
    else:
        failures.append(Failure(rel, "No horizontal-curve sheet found (by name or by its column headings): horizontal curves not assessed", rel))

    sheet, rows, h, bc = _table(wb, spec["vertical"], "v_")
    if sheet:
        if bc:
            _found_by_content(sheet, "Vertical curves")
        header = [cell_str(x) for x in rows[h]]
        c = _cols(header, ["v_pvi", "v_type", "v_k", "v_speed"])
        cols = list(dict.fromkeys(i for i in (0, c["v_pvi"], c["v_type"], c["v_k"], c["v_speed"]) if i is not None))
        for r, row in enumerate(rows[h + 1:], h + 2):
            cell = lambda k: row[c[k]] if c[k] is not None and c[k] < len(row) else None
            k = _num(cell("v_k"))
            v = _speed(cell("v_speed"))
            kind = cell_str(cell("v_type")).lower()
            pvi = parse_chainage(cell_str(cell("v_pvi")))
            if not k or not v or pvi is None or kind not in ("crest", "sag"):
                continue
            grid, hl = _grid(rows, header, r, cols, h)
            vcs.append(VCurve(f"V{cell_str(row[0]) or r}", pvi, kind, k, v,
                              Loc(text=f"{sheet.strip()}!A{r}:{get_column_letter(max(cols) + 1)}{r}", file=rel, kind="cells", sheet=sheet.strip(), grid=grid, highlight=hl)))
    else:
        failures.append(Failure(rel, "No vertical-curve sheet found (by name or by its column headings): vertical curves not assessed", rel))

    sheet, rows, h, bc = _table(wb, spec["k_table"], "k_")
    if sheet:
        if bc:
            _found_by_content(sheet, "K-value table")
        header = [cell_str(x) for x in rows[h]]
        c = _cols(header, ["k_ssd", "k_hsd", "k_speed"])
        sp = 0 if c["k_speed"] is None else c["k_speed"]
        for row in rows[h + 1:]:
            v = _speed(row[sp]) if sp < len(row) else None
            ssd = _num(row[c["k_ssd"]]) if c["k_ssd"] is not None and c["k_ssd"] < len(row) else None
            hsd = _num(row[c["k_hsd"]]) if c["k_hsd"] is not None and c["k_hsd"] < len(row) else None
            if v and ssd and hsd:
                ktab[v] = {"crest": ssd, "sag": hsd}
    else:
        failures.append(Failure(rel, "No K-value table found (by name or by its column headings): K criteria not available", rel))
    wb.close()
    rmin = {v: max(set(xs), key=xs.count) for v, xs in rmin_by_v.items()}  # the value the workbook applies at that speed
    return hcs, vcs, ktab, rmin, failures
