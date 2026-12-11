"""R-01 · Attribute agreement for one asset across the documents that describe it.

One observation per asset: every pairwise disagreement (span, crossing type, proposal) is grouped
into it, and counted in triggers_grouped. The check never says which document is right; it shows
each document's value and asks the consultant which one governs."""
from itertools import combinations

from app.core.config import settings
from app.services.extract.base import Fact
from app.services.extract.normalise import CLASS_LABEL, fmt_ch, same_span, span_text, span_total

SOURCE_NAME = {"S": "Schedule B", "D": "Drawing", "P": "PATSC deck", "E": "Estimate"}

# attributes compared, with the documents of record for each one
ATTRS = {
    "span": ("Span arrangement", "SDPE"),
    "crossing": ("Crossing type", "SP"),
    "proposal": ("Proposal type", "SP"),  # the estimate's proposal column is a costing class, not compared
    "chainage": ("Chainage", "SDPE"),  # differs only between documents linked by an officer decision
    "class": ("Structure type", "SDPE"),  # likewise: only across a compatible-class link
}


def _value(f: Fact, attr: str):
    if attr == "span":
        return f.span
    if attr == "class":
        return f.cls
    if attr == "chainage":
        return (f.system, f.ch) if f.ch is not None else None
    return f.attrs.get(attr)


def _equal(attr: str, a, b) -> bool:
    if attr == "span":
        return same_span(a, b, settings.SPAN_TOLERANCE_M)
    if attr == "chainage":
        return a[0] == b[0] and abs(a[1] - b[1]) * 1000 <= settings.MATCH_EXACT_M + 1e-6
    return str(a).strip().lower() == str(b).strip().lower()


def chainage_text(f: Fact) -> str:
    return fmt_ch(f.ch) + (" (existing)" if f.system == "existing" else "")


def disagreements(facts: dict[str, Fact]) -> dict[str, list[tuple[str, str]]]:
    """attr → list of disagreeing source pairs, over sources that state a value."""
    out: dict[str, list[tuple[str, str]]] = {}
    for attr, (_, srcs) in ATTRS.items():
        stated = [s for s in srcs if s in facts and _value(facts[s], attr)]
        pairs = [(a, b) for a, b in combinations(stated, 2) if not _equal(attr, _value(facts[a], attr), _value(facts[b], attr))]
        if pairs:
            out[attr] = pairs
    return out


def _groups(facts: dict[str, Fact], attr: str) -> list[list[str]]:
    groups: list[list[str]] = []
    for s in "SDPE":
        if s in facts and _value(facts[s], attr):
            g = next((g for g in groups if _equal(attr, _value(facts[g[0]], attr), _value(facts[s], attr))), None)
            g.append(s) if g else groups.append([s])
    return groups


def summary(facts: dict[str, Fact], attr: str) -> str:
    return " ≠ ".join(" = ".join(SOURCE_NAME[s] for s in g) for g in _groups(facts, attr))


def odd_ones(facts: dict[str, Fact], attr: str) -> set[str]:
    """Sources outside the largest agreeing group (a display highlight only; it decides nothing).
    With no unique largest group, every source that differs from Schedule B is highlighted."""
    groups = sorted(_groups(facts, attr), key=len, reverse=True)
    if len(groups) < 2:
        return set()
    if len(groups[0]) > len(groups[1]):
        return {s for g in groups[1:] for s in g}
    s_group = next((g for g in groups if "S" in g), [])
    return {s for g in groups if g is not s_group for s in g}


def title(attrs: list[str]) -> str:
    names = [ATTRS[a][0] for a in attrs]
    if len(names) == 1:
        return f"{names[0]} differs"
    return f"{', '.join(names[:-1])} and {names[-1].lower()} differ"


def severity(attrs: list[str]) -> tuple[str, str]:
    if "span" in attrs:
        return "major", "structure size differs between documents: affects scope and estimate"
    if attrs == ["chainage"]:
        return "minor", "same structure placed at different chainages; location reference to be corrected"
    return "minor", "descriptive attribute differs; no size or quantity impact shown"


def remark(f: Fact) -> str:
    bits = [f.attrs.get("crossing"), f.attrs.get("proposal")]
    if f.span and (len(f.span) > 1 or f.span[0][0] > 1):
        bits.insert(0, f"total {span_total(f.span):g} m")
    return " · ".join(b for b in bits if b)


def stated_line(rows: list[dict], names: dict[str, str]) -> str:
    """'Schedule B states 2 x 5 m; the P&P drawing and PATSC deck state 2 x 6 m' from the compare rows."""
    groups: dict[str, list[str]] = {}
    for r in rows:
        if "not found" not in r["value"]:
            groups.setdefault(r["value"], []).append(names.get(r["source"], r["source"]))
    parts = []
    for val, who in groups.items():
        who_txt = who[0] if len(who) == 1 else ", ".join(who[:-1]) + " and " + who[-1]
        parts.append(f"{who_txt} state{'s' if len(who) == 1 else ''} {val}")
    return "; ".join(parts)


def request_line(cls: str, ch: float, attrs: list[str], stated: str = "") -> str:
    what = " and ".join(ATTRS[a][0].lower() for a in attrs)
    lead = f"For the {CLASS_LABEL.get(cls, cls).lower()} at Ch {fmt_ch(ch)}, {stated}. " if stated else ""
    return (lead + f"Please confirm the governing {what} for the {CLASS_LABEL.get(cls, cls).lower()} at Ch {fmt_ch(ch)}, "
            "cite the approved drawing revision, and state which of Schedule B, the drawings, the PATSC deck and the "
            "estimate will be revised.")
