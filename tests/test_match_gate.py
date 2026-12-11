"""Match gate and R-01 on synthetic facts (no package values)."""
from app.services import match_service
from app.services.checks import r01_attributes as r01
from app.services.extract.base import Fact, Loc


def f(src, cls, ch, span=None, system="design", **attrs):
    return Fact(source=src, cls=cls, ch=ch, system=system, span=span, attrs=attrs, loc=Loc(text=f"{src} {ch}", file="x"))


def ids():
    n = iter(range(1, 999))
    return lambda *_: f"M-{next(n):02d}"


def test_exact_chainage_confirms_and_span_is_not_identity():
    facts = [f("S", "MNB", 10.5, ((2, 5.0),)), f("D", "MNB", 10.5, ((2, 6.0),)), f("P", "MNB", 10.5, ((2, 6.0),))]
    anchored, orphans = match_service.group(facts, ids())
    assert len(anchored) == 1 and not orphans
    a = anchored[0]
    assert set(a.members) == {"S", "D", "P"} and not a.links
    dis = r01.disagreements(a.members)
    assert set(dis) == {"span"} and len(dis["span"]) == 2  # S vs D, S vs P: grouped into one observation
    assert r01.odd_ones(a.members, "span") == {"S"}


def test_two_nearby_distinct_structures_never_merge():
    facts = [f("S", "BOX", 20.0, ((1, 3.0),)), f("S", "BOX", 20.03, ((1, 2.0),)),
             f("D", "BOX", 20.0, ((1, 3.0),)), f("D", "BOX", 20.03, ((1, 2.0),))]
    anchored, orphans = match_service.group(facts, ids())
    assert not orphans
    assert all(set(a.members) == {"S", "D"} and not a.links for a in anchored)
    assert all(not r01.disagreements(a.members) for a in anchored)


def test_near_chainage_is_uncertain_not_confirmed():
    facts = [f("S", "MNB", 30.1), f("P", "MNB", 30.11)]
    anchored, orphans = match_service.group(facts, ids())
    a = anchored[0]
    assert set(a.members) == {"S"}
    assert len(a.links) == 1 and set(a.links[0].facts) == {"P"}
    assert "10 m" in a.links[0].reason


def test_far_candidate_is_an_orphan():
    facts = [f("S", "BOX", 40.0), f("E", "BOX", 40.2)]  # 200 m apart: beyond culvert tolerance
    anchored, orphans = match_service.group(facts, ids())
    assert not anchored[0].links and len(orphans) == 1


def test_existing_chainage_row_is_never_confirmed_by_number():
    facts = [f("S", "MNB", 50.25, system="existing"), f("P", "MNB", 50.25)]
    anchored, _ = match_service.group(facts, ids())
    a = anchored[0]
    assert set(a.members) == {"S"} and len(a.links) == 1
    assert "existing chainage" in a.links[0].reason


def test_compatible_class_links_for_officer_decision():
    facts = [f("S", "CSY", 60.0, ((1, 2.0),)), f("E", "BOX", 60.0, ((1, 2.0),))]
    anchored, orphans = match_service.group(facts, ids())
    csy = next(a for a in anchored if a.cls == "CSY")
    assert not orphans and len(csy.links) == 1 and "class differs" in csy.links[0].reason
