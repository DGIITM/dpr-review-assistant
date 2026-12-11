"""R-02 · Structure counts per class: Schedule B summary (§7.7) vs Schedule B's own lists vs the PATSC
deck's summary and its structure tables. Drawing and estimate counts are shown as context rows: they
can differ for reasons already reported one by one (unreadable callouts, extra estimate rows), so on
their own they never raise a count observation."""
from collections import Counter

from app.services.extract.base import Fact, Loc
from app.services.extract.normalise import CLASS_LABEL

RECORD = ("S_sum", "S_list", "P_sum", "P_list")


def counts(facts: list[Fact], s_summary: dict, p_summary: dict) -> dict[str, dict[str, tuple[int, Loc | None, str]]]:
    """class → {count kind → (n, locator, remark)} for every class Schedule B summarises."""
    lists = {src: Counter(f.cls for f in facts if f.source == src) for src in "SDPE"}
    first = {}
    for f in facts:
        first.setdefault((f.source, f.cls), f.loc)
    out = {}
    for cls, (n, loc) in s_summary.items():
        row = {"S_sum": (n, loc, "Schedule B §7.7 summary")}
        if lists["S"][cls]:
            row["S_list"] = (lists["S"][cls], first.get(("S", cls)), "rows in Schedule B's own structure tables")
        if cls in p_summary:
            pn, ploc, note = p_summary[cls]
            row["P_sum"] = (pn, ploc, "PATSC 'Proposed features' summary" + (f" ({note})" if note else ""))
        if lists["P"][cls]:
            row["P_list"] = (lists["P"][cls], first.get(("P", cls)), "rows in the PATSC structure tables")
        if lists["D"][cls]:
            row["D"] = (lists["D"][cls], first.get(("D", cls)), "distinct drawing callouts (context only)")
        if lists["E"][cls]:
            row["E"] = (lists["E"][cls], first.get(("E", cls)), "rows in the estimate (context only)")
        out[cls] = row
    return out


def disagrees(row: dict) -> bool:
    return len({row[k][0] for k in RECORD if k in row}) > 1


def label(cls: str) -> str:
    return CLASS_LABEL.get(cls, cls)
