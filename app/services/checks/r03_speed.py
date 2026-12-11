"""R-03 · Design speed of each curve vs the design speed Schedule D sets for its chainage.

The design speed at a chainage is the Schedule D Annex II section speed inside a section, else the
project speed Schedule B §2.2 declares. Geometry is judged with the workbook's own criteria: the
minimum radius it applies at each speed, and its K table (stopping sight distance for crests,
headlight sight distance for sags). A curve tagged below the Schedule D speed is:
  • Minor, when its geometry still meets the Schedule D speed (a labelling inconsistency), or when a
    general deviation in Schedule D covers it (vertical profile "at least N km/h"): confirm intended;
  • Major, when its geometry does not meet the speed that applies to it."""
from dataclasses import dataclass

from app.services.extract.curve_report import HCurve, VCurve
from app.services.extract.normalise import fmt_ch
from app.services.extract.sched_d import SchedD, speed_at

GROUP_GAP_KM = 3.0


@dataclass
class Flag:
    curve: HCurve | VCurve
    kind: str  # horizontal | vertical
    required: int  # Schedule D speed at the curve
    meets_required: bool
    severity: str
    basis: str
    boundary: bool = False


def sections_filled(sd: SchedD, default: int, a: float, b: float) -> list[list]:
    """Speed sections covering [a, b]: Annex II sections, gaps filled with the declared speed."""
    out, cur = [], a
    for s in sorted(sd.sections, key=lambda s: s.a):
        if s.b < a or s.a > b:
            continue
        if s.a > cur:
            out.append([round(cur, 3), round(s.a, 3), default])
        out.append([round(max(s.a, a), 3), round(min(s.b, b), 3), s.speed])
        cur = min(s.b, b)
    if cur < b:
        out.append([round(cur, 3), round(b, 3), default])
    return out


def flags(hcs: list[HCurve], vcs: list[VCurve], ktab: dict, rmin: dict, sd: SchedD, default: int) -> list[Flag]:
    out = []
    for c in hcs:
        v_a, _ = speed_at(sd, c.start, default)
        v_b, _ = speed_at(sd, c.end, default)
        req = max(v_a, v_b)
        if c.v >= req:
            continue
        r_req = rmin.get(req)
        meets = r_req is not None and c.radius >= r_req
        sev, basis = ("minor", "label only: the radius also meets the minimum for the Schedule D speed") if meets else \
                     ("major", "the radius is below the minimum the workbook applies at the Schedule D speed")
        out.append(Flag(c, "horizontal", req, meets, sev, basis, boundary=v_a != v_b))
    for c in vcs:
        req, _ = speed_at(sd, c.pvi, default)
        if c.v >= req:
            continue
        k_req = ktab.get(req, {}).get(c.kind)
        meets = k_req is not None and c.k >= k_req
        k_own = ktab.get(c.v, {}).get(c.kind)
        meets_own = k_own is None or c.k >= k_own
        if meets:
            sev, basis = "minor", "label only: K also meets the Schedule D speed"
        elif sd.vertical_min_speed and c.v >= sd.vertical_min_speed and meets_own:
            sev, basis = "minor", (f"Schedule D declares the vertical profile for at least {sd.vertical_min_speed} km/h; K meets "
                                   f"{c.v} km/h but not the {req} km/h that applies to the horizontal design here: confirm intended")
        else:
            sev, basis = "major", "K is below the workbook's K table at the speed that applies here"
        out.append(Flag(c, "vertical", req, meets, sev, basis))
    return out


def groups(fl: list[Flag]) -> list[list[Flag]]:
    """Flags of one curve type and severity, split where curves are more than GROUP_GAP_KM apart."""
    out: list[list[Flag]] = []
    key = lambda f: (f.kind, f.severity, f.curve.start if f.kind == "horizontal" else f.curve.pvi)
    for f in sorted(fl, key=key):
        ch = f.curve.start if f.kind == "horizontal" else f.curve.pvi
        last = out[-1] if out else None
        if last and last[-1].kind == f.kind and last[-1].severity == f.severity and \
                ch - (last[-1].curve.end if f.kind == "horizontal" else last[-1].curve.pvi) <= GROUP_GAP_KM:
            last.append(f)
        else:
            out.append([f])
    return out


def describe(g: list[Flag]) -> tuple[str, str]:
    f0 = g[0]
    n = len(g)
    what = "Horizontal curve" if f0.kind == "horizontal" else ("Crest/sag curve" if n == 1 else "Vertical curves")
    if f0.kind == "horizontal" and n > 1:
        what = "Horizontal curves"
    title = f"{what} designed for {f0.curve.v} km/h where Schedule D sets {f0.required} km/h"
    where = ", ".join(fmt_ch(f.curve.start if f.kind == "horizontal" else f.curve.pvi) for f in g[:6]) + (" …" if n > 6 else "")
    return title, where
