"""Match gate: decide which facts from different documents describe the same physical asset.

Identity uses structure class + chainage only; the attribute being compared (span) is never used.
  • exact design chainage (≤ EXACT_M) in the same class       → confirmed member of the asset
  • otherwise the nearest Schedule B asset within TOLERANCE_M   → uncertain: an officer decides
  • nothing                                                     → unmatched, reported per source
Uncertain links never produce queue items on their own; observations that depend on them are
released only after the officer's decision (show_when)."""
from dataclasses import dataclass, field

from app.core.config import settings
from app.services.extract.base import Fact

SOURCES_ORDER = ("D", "P", "E")
CULVERTS = {"BOX", "HPC"}
# classes one document may call by another's name; linked only as uncertain, for an officer to decide
COMPATIBLE = {frozenset({"BOX", "CSY"}), frozenset({"MJB", "MNB"}), frozenset({"VUP", "LVUP"}), frozenset({"LVUP", "SVUP"})}


def tolerance_km(cls: str) -> float:
    return (settings.MATCH_TOLERANCE_M if cls in CULVERTS else settings.MATCH_TOLERANCE_LARGE_M) / 1000


@dataclass
class Link:
    match_id: str
    facts: dict[str, Fact]  # source → fact, all at one chainage
    reason: str


@dataclass
class Asset:
    cls: str
    ch: float
    system: str  # chainage system of the anchor
    members: dict[str, Fact] = field(default_factory=dict)  # confirmed
    links: list[Link] = field(default_factory=list)  # uncertain, officer decides

    @property
    def anchored(self) -> bool:
        return "S" in self.members


def _exact(a: float, b: float) -> bool:
    return abs(a - b) * 1000 <= settings.MATCH_EXACT_M + 1e-6


def group(facts: list[Fact], next_match_id) -> tuple[list[Asset], list[Asset]]:
    """Returns (assets anchored on Schedule B, orphan assets found only in other sources)."""
    by_cls: dict[str, list[Fact]] = {}
    for f in facts:
        if f.ch is not None:
            by_cls.setdefault(f.cls, []).append(f)
    anchored: list[Asset] = []
    loose_all: list[Asset] = []
    # 1. exact identity within each class
    for cls, fs in sorted(by_cls.items()):
        assets = [Asset(cls=cls, ch=f.ch, system=f.system, members={"S": f}) for f in sorted((f for f in fs if f.source == "S"), key=lambda f: f.ch)]
        loose: list[Asset] = []
        for src in SOURCES_ORDER:
            for f in sorted((f for f in fs if f.source == src), key=lambda f: f.ch):
                pool = [a for a in assets if a.system == "design" and src not in a.members and _exact(a.ch, f.ch)]
                pool = pool or [a for a in loose if src not in a.members and _exact(a.ch, f.ch)]
                if pool:
                    min(pool, key=lambda a: abs(a.ch - f.ch)).members[src] = f
                else:
                    loose.append(Asset(cls=cls, ch=f.ch, system="design", members={src: f}))
        anchored.extend(assets)
        loose_all.extend(loose)
    # 2. link each loose group to the nearest Schedule B asset that lacks those sources (same class first,
    #    then a compatible class); the officer decides whether it is the same structure
    orphans: list[Asset] = []
    for lo in sorted(loose_all, key=lambda a: (a.cls, a.ch)):
        srcs = set(lo.members)
        free = [a for a in anchored if not srcs & (set(a.members) | {s for l in a.links for s in l.facts})]
        tol = tolerance_km(lo.cls)
        cands = [a for a in free if a.cls == lo.cls and abs(a.ch - lo.ch) <= tol + 1e-9]
        cands = cands or [a for a in free if frozenset({a.cls, lo.cls}) in COMPATIBLE and abs(a.ch - lo.ch) <= max(tol, tolerance_km(a.cls)) + 1e-9]
        if not cands:
            orphans.append(lo)
            continue
        a = min(cands, key=lambda a: abs(a.ch - lo.ch))
        d = round(abs(a.ch - lo.ch) * 1000)
        if a.system != "design":
            reason = "Schedule B gives this structure's chainage as existing chainage; the other document gives a design chainage"
        elif a.cls != lo.cls:
            names = ", ".join(sorted({f.attrs.get("type_printed") or lo.cls for f in lo.members.values()}))
            reason = f"structure class differs ({a.cls} in Schedule B, {names} in the other document)" + (f"; chainage differs by {d} m" if d else "; same chainage")
        else:
            reason = f"chainage differs by {d} m; nearest {a.cls} candidate within ±{tol * 1000:g} m"
        a.links.append(Link(match_id=next_match_id(a.cls, a.ch, "".join(sorted(srcs))), facts=dict(lo.members), reason=reason))
    return anchored, orphans
