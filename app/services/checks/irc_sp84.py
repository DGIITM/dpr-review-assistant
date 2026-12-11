"""IRC:SP:84-2019 checks (Manual of Specifications & Standards for Four Laning of Highways), the manual the
package itself declares. Every threshold below was read from the published text of the 2019 edition
(Public.Resource.Org copy); the clause and the PDF page are recorded in the criteria pack.

R-07 · Underpass clearances, §2.10.2: minimum vertical / horizontal clearance
        VUP 5.5 m / 20 m · LVUP 4 m / 12 m · SVUP 4 m / 7 m.
        The 2019 manual has no separate pedestrian/cattle underpass: pedestrian crossings are SVUP or FOB
        (§2.13.4 ii), so a PUP is compared with the SVUP minimum and the observation says so.
        §2.13.1 allows a clearance below the minimum when Schedule B specifies it, so a structure Schedule B
        lists below the minimum is "confirm intended" (Minor), not a violation.
R-08 · Pipe culverts, §7.7 (ii)/(iii): new pipe culverts at least 1200 mm diameter; existing pipes below 900 mm
        are replaced. Any document stating a pipe culvert below 1.2 m is Major.
R-09 · Horizontal curve radius, §2.9.4 Table 2.6 (plain and rolling terrain): desirable minimum 400 m,
        absolute minimum 250 m; below the desirable minimum only for sections indicated in Schedule B.
        Below 250 m: Major, unless a Schedule D deviation section covers the curve (then confirm intended).
        250–400 m: Minor, unless Schedule B indicates the section."""
from dataclasses import dataclass

from app.services.extract.base import Fact
from app.services.extract.curve_report import HCurve
from app.services.extract.sched_d import SchedD

SOURCE = "IRC:SP:84-2019"
CLEARANCE = {"VUP": (5.5, 20.0, "§2.10.2 (i)"), "LVUP": (4.0, 12.0, "§2.10.2 (ii)"), "SVUP": (4.0, 7.0, "§2.10.2 (iii)"),
             "PUP": (4.0, 7.0, "§2.10.2 (iii) via §2.13.4 (ii): pedestrian crossings are SVUP/FOB")}
PIPE_MIN_M = 1.2
R_DESIRABLE, R_ABSOLUTE = 400.0, 250.0


@dataclass
class ClearanceFlag:
    fact: Fact
    vertical: float | None
    horizontal: float | None
    v_min: float
    h_min: float
    clause: str
    short: list[str]  # "vertical" / "horizontal"


def clearances(facts: list[Fact]) -> tuple[int, list[ClearanceFlag]]:
    """Schedule B underpasses vs §2.10.2. Returns (structures checked, flags)."""
    checked, out = 0, []
    for f in facts:
        if f.source != "S" or f.cls not in CLEARANCE or f.system != "design":
            continue
        v_min, h_min, clause = CLEARANCE[f.cls]
        v = f.attrs.get("vertical_clearance_m")
        h = max((length for _, length in f.span), default=None) if f.span else None
        if v is None and h is None:
            continue
        checked += 1
        short = [k for k, val, lim in (("vertical", v, v_min), ("horizontal", h, h_min)) if val is not None and val + 1e-6 < lim]
        if short:
            out.append(ClearanceFlag(f, v, h, v_min, h_min, clause, short))
    return checked, out


def pipes(facts: list[Fact]) -> tuple[int, list[Fact]]:
    """Every pipe culvert any document states, vs the 1200 mm minimum of §7.7. Returns (checked, below)."""
    checked, out = 0, []
    for f in facts:
        if f.cls != "HPC" or not f.span:
            continue
        checked += 1
        if min(length for _, length in f.span) + 1e-6 < PIPE_MIN_M:
            out.append(f)
    return checked, out


@dataclass
class RadiusFlag:
    curve: HCurve
    severity: str
    limit: float
    basis: str
    in_deviation: bool


def radii(hcs: list[HCurve], sd: SchedD) -> tuple[int, list[RadiusFlag]]:
    """Horizontal curves vs Table 2.6 (plain and rolling). Schedule B is not read for listed sections (none found
    in the sample); a curve inside a Schedule D Annex II section is treated as a declared deviation."""
    out = []
    for c in hcs:
        if not c.radius or c.radius >= R_DESIRABLE:
            continue
        dev = any(s.a <= c.end and c.start <= s.b for s in sd.sections)  # overlaps a declared deviation section
        if c.radius < R_ABSOLUTE:
            sev = "minor" if dev else "major"
            basis = (f"below the absolute minimum radius of {R_ABSOLUTE:g} m (Table 2.6); inside a Schedule D deviation section: confirm the deviation covers the radius"
                     if dev else f"below the absolute minimum radius of {R_ABSOLUTE:g} m (Table 2.6) and not inside any Schedule D deviation section")
            out.append(RadiusFlag(c, sev, R_ABSOLUTE, basis, dev))
        else:
            out.append(RadiusFlag(c, "minor", R_DESIRABLE,
                                  f"below the desirable minimum radius of {R_DESIRABLE:g} m (Table 2.6), which §2.9.4 allows only for sections indicated in Schedule B"
                                  + ("; inside a Schedule D deviation section" if dev else ""), dev))
    return len([c for c in hcs if c.radius]), out
