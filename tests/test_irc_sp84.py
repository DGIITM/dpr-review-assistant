"""IRC:SP:84-2019 checks on synthetic facts (thresholds as verified in the criteria pack)."""
from app.services.checks import irc_sp84
from app.services.extract.base import Fact, Loc
from app.services.extract.curve_report import HCurve
from app.services.extract.sched_d import SchedD, Section


def _f(cls, span, vc=None, source="S"):
    return Fact(source=source, cls=cls, ch=10.0, span=span, attrs={"vertical_clearance_m": vc} if vc is not None else {}, loc=Loc(text="x", file="f"))


def test_underpass_clearances_section_2_10_2():
    facts = [_f("VUP", ((1, 20.0),), 5.5), _f("LVUP", ((1, 12.0),), 4.0), _f("LVUP", ((1, 10.0),), 4.0), _f("PUP", ((1, 7.0),), 3.0), _f("BOX", ((1, 3.0),))]
    n, flags = irc_sp84.clearances(facts)
    assert n == 4  # culverts are not underpasses
    got = {(fl.fact.cls, tuple(fl.short)) for fl in flags}
    assert got == {("LVUP", ("horizontal",)), ("PUP", ("vertical",))}  # VUP at exactly 5.5 m / 20 m meets it


def test_pipe_culvert_minimum_diameter_section_7_7():
    n, small = irc_sp84.pipes([_f("HPC", ((1, 1.2),)), _f("HPC", ((2, 0.9),), source="E"), _f("BOX", ((1, 0.9),))])
    assert n == 2 and [f.source for f in small] == ["E"]


def _c(cid, r, a):
    return HCurve(id=cid, start=a, end=a + 0.2, radius=r, r_min=360.0, v=100, loc=Loc(text=cid, file="c"))


def test_curve_radius_table_2_6():
    sd = SchedD()
    sd.sections = [Section(sr="1", a=20.0, b=21.0, speed=80, length_m=1000, loc=Loc(text="s", file="d"))]
    n, flags = irc_sp84.radii([_c("H1", 500, 1.0), _c("H2", 360, 5.0), _c("H3", 230, 9.0), _c("H4", 230, 20.3)], sd)
    by = {f.curve.id: (f.severity, f.limit, f.in_deviation) for f in flags}
    assert n == 4
    assert by == {"H2": ("minor", 400.0, False), "H3": ("major", 250.0, False), "H4": ("minor", 250.0, True)}
