"""Curve report workbook: horizontal curves (HCR Data), vertical curves (VCR DATA) and the K table.

Every value is read from the designer's own workbook, including the criteria: the minimum radius the
workbook applies at each design speed, and its K-value table by speed."""
import re
from dataclasses import dataclass
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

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


def _find(header: list[str], pat: str) -> int | None:
    return next((i for i, h in enumerate(header) if re.search(pat, h or "", re.I)), None)


def _grid(rows: list[tuple], header: list[str], r: int, cols: list[int]) -> tuple[list[list[str]], tuple[int, int, int, int]]:
    out = [[""] + [get_column_letter(c + 1) for c in cols], ["1"] + [header[c][:18] for c in cols]]
    hl = 0
    for x in range(max(2, r - 2), min(len(rows), r + 2) + 1):
        out.append([str(x)] + [cell_str(rows[x - 1][c])[:16] if c < len(rows[x - 1]) else "" for c in cols])
        if x == r:
            hl = len(out) - 1
    return out, (hl, 1, hl, len(cols))


def extract(path: Path, rel: str) -> tuple[list[HCurve], list[VCurve], dict[int, dict[str, float]], dict[int, float], list[Failure]]:
    """Returns (horizontal curves, vertical curves, K table {V: {crest, sag}}, R_min by speed, failures)."""
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    names = {n.strip().lower(): n for n in wb.sheetnames}
    failures: list[Failure] = []
    hcs: list[HCurve] = []
    vcs: list[VCurve] = []
    ktab: dict[int, dict[str, float]] = {}
    rmin_by_v: dict[int, list[float]] = {}

    if "hcr data" in names:
        sheet = names["hcr data"]
        rows = list(wb[sheet].iter_rows(values_only=True))
        header = [cell_str(h) for h in rows[0]]
        c = {k: _find(header, p) for k, p in {"no": r"^number$", "r": r"^radius$", "rmin": r"^minimum radius$", "v": r"design\s+speed",
                                               "a": r"start\s+station", "b": r"end\s+station", "type": r"^type$"}.items()}
        cols = [i for i in (0, c["type"], c["r"], c["rmin"], c["v"], c["a"], c["b"]) if i is not None]
        for r, row in enumerate(rows[1:], 2):
            radius = _num(row[c["r"]]) if c["r"] is not None else None
            v = _speed(row[c["v"]]) if c["v"] is not None else None
            a = parse_chainage(cell_str(row[c["a"]])) if c["a"] is not None else None
            b = parse_chainage(cell_str(row[c["b"]])) if c["b"] is not None else None
            if not radius or not v or a is None:
                continue
            rmin = _num(row[c["rmin"]]) if c["rmin"] is not None else None
            if rmin:
                rmin_by_v.setdefault(v, []).append(rmin)
            grid, hl = _grid(rows, header, r, cols)
            cid = f"H{cell_str(row[c['no']]) or r}"
            hcs.append(HCurve(cid, a, b or a, radius, rmin, v,
                              Loc(text=f"{sheet.strip()}!A{r}:{get_column_letter(max(cols) + 1)}{r}", file=rel, kind="cells", sheet=sheet.strip(), grid=grid, highlight=hl)))
    else:
        failures.append(Failure(rel, "Sheet 'HCR Data' not found: horizontal curves not assessed", rel))

    if "vcr data" in names:
        sheet = names["vcr data"]
        rows = list(wb[sheet].iter_rows(values_only=True))
        header = [cell_str(h) for h in rows[0]]
        c = {k: _find(header, p) for k, p in {"pvi": r"pvi\s+station", "type": r"profile\s+curve\s+type", "k": r"^k\s*value", "v": r"design\s+speed"}.items()}
        cols = [i for i in (0, c["pvi"], c["type"], c["k"], c["v"]) if i is not None]
        for r, row in enumerate(rows[1:], 2):
            k = _num(row[c["k"]]) if c["k"] is not None else None
            v = _speed(row[c["v"]]) if c["v"] is not None else None
            kind = cell_str(row[c["type"]]).lower() if c["type"] is not None else ""
            pvi = parse_chainage(cell_str(row[c["pvi"]])) if c["pvi"] is not None else None
            if not k or not v or pvi is None or kind not in ("crest", "sag"):
                continue
            grid, hl = _grid(rows, header, r, cols)
            vcs.append(VCurve(f"V{cell_str(row[0]) or r}", pvi, kind, k, v,
                              Loc(text=f"{sheet.strip()}!A{r}:{get_column_letter(max(cols) + 1)}{r}", file=rel, kind="cells", sheet=sheet.strip(), grid=grid, highlight=hl)))
    else:
        failures.append(Failure(rel, "Sheet 'VCR DATA' not found: vertical curves not assessed", rel))

    if "k values" in names:
        rows = list(wb[names["k values"]].iter_rows(values_only=True))
        header = [cell_str(h) for h in rows[0]]
        ssd, hsd = _find(header, r"summit.*stopping"), _find(header, r"valley.*headlight")
        for row in rows[1:]:
            v = _speed(row[0])
            if v and ssd is not None and hsd is not None and _num(row[ssd]) and _num(row[hsd]):
                ktab[v] = {"crest": _num(row[ssd]), "sag": _num(row[hsd])}
    else:
        failures.append(Failure(rel, "Sheet 'K Values' not found: K criteria not available", rel))
    wb.close()
    rmin = {v: max(set(xs), key=xs.count) for v, xs in rmin_by_v.items()}  # the value the workbook applies at that speed
    return hcs, vcs, ktab, rmin, failures
