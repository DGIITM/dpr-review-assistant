"""Alignment KMZ markers and clipped drawing callouts (synthetic data only)."""
import zipfile

from app.services.extract import kmz_alignment, pp_drawings
from app.services.extract.base import Fact, Loc


def _kmz(tmp_path, names_coords):
    marks = "".join(f"<Placemark><name>{n}</name><Point><coordinates>{lon},{lat},0</coordinates></Point></Placemark>" for n, lon, lat in names_coords)
    path = tmp_path / "align.kmz"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("doc.kml", f"<kml><Document>{marks}</Document></kml>")
    return path


def test_alignment_markers_extent_gaps_and_position(tmp_path):
    # 100 m ≈ 0.000899 degrees of latitude; one marker (10+300) missing
    pts = [(f"10+{m:03d}", 73.0, 21.0 + m / 1000 * 0.008993) for m in (0, 100, 200, 400, 500)]
    al = kmz_alignment.extract(_kmz(tmp_path, pts))
    assert (al.start, al.end, al.interval_m) == (10.0, 10.5, 100.0)
    assert al.gaps == [(10.2, 10.4)]
    assert abs(al.length_m - 500) < 2
    lat, lon = al.position(10.05)
    assert lon == 73.0 and abs(lat - (21.0 + 0.05 * 0.008993)) < 1e-6
    assert al.position(11.0) is None


def _fact(cls, ch, page, printed_type, printed_span):
    f = Fact(source="D", cls=cls, ch=ch, loc=Loc(text="x", file="pp.pdf", page=page, rect=(0, 0, 1, 1)), attrs={"type_printed": printed_type})
    f.printed_span = printed_span
    return f


def test_clipped_callout_resolves_only_when_unique():
    facts = [_fact("PUP", 21.08, 6, "PUP", "1X7M"), _fact("BOX", 21.4, 6, "BOX", "1X3.0")]
    fails = []
    pp_drawings._resolve_clipped(5, {"type": "PUP", "chainage": "21+", "span": "1X7", "rects": [(0, 0, 1, 1)]}, "PUP", facts, fails, "pp.pdf")
    assert not fails and "cut at sheet edge" in facts[0].extra_locs[0].text
    # a truncated type with two consistent candidates is reported, never guessed
    facts.append(_fact("BOX", 21.6, 6, "BOX", "1X3.0"))
    pp_drawings._resolve_clipped(5, {"type": "BO", "chainage": None, "span": "1X", "rects": [(0, 0, 1, 1)]}, None, facts, fails, "pp.pdf")
    assert len(fails) == 1 and "2 complete callouts" in fails[0].reason
    # a candidate two sheets away is not a neighbour
    pp_drawings._resolve_clipped(9, {"type": "PUP", "chainage": "21+", "span": "", "rects": [(0, 0, 1, 1)]}, "PUP", facts, fails, "pp.pdf")
    assert len(fails) == 2
