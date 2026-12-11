"""Normalisers on synthetic strings (no package values)."""
from app.services.extract.normalise import fmt_ch, parse_chainage, parse_span, same_span, span_text, structure_class


def test_chainage_variants():
    assert parse_chainage("12+340") == 12.34
    assert parse_chainage("Ch. 12 + 340") == 12.34
    assert parse_chainage(12340) == 12.34  # workbook metres
    assert parse_chainage("no chainage here") is None
    assert fmt_ch(12.34) == "12+340"
    assert fmt_ch(9.9999) == "10+000"


def test_span_variants():
    assert parse_span("2X6m") == ((2, 6.0),)
    assert parse_span("2 x 6.00 m") == ((2, 6.0),)
    assert parse_span("3 Nos x 7.5") == ((3, 7.5),)
    assert parse_span("4 x 30.00 +  4 x 35.00") == ((4, 30.0), (4, 35.0))
    # a later "n x w" that is another column (deck width) is not part of the arrangement
    assert parse_span("2 x 7.0 Stream 2 x 11.1") == ((2, 7.0),)
    assert parse_span("-") is None
    assert span_text(((2, 6.0),)) == "2 × 6 m"


def test_same_span_is_strict_on_count_and_length():
    assert same_span(((2, 6.0),), ((2, 6.00),))
    assert not same_span(((2, 6.0),), ((2, 5.0),))
    assert not same_span(((1, 36.0),), ((3, 12.0),))  # same total length, different arrangement
    assert not same_span(None, ((1, 6.0),))
    # the same spans written in a different order or grouping are the same arrangement
    assert same_span(((4, 30.0), (4, 35.0), (4, 30.0)), ((4, 35.0), (8, 30.0)))
    assert not same_span(((4, 30.0), (4, 35.0)), ((4, 35.0), (8, 30.0)))


def test_structure_classes():
    assert structure_class("MNB") == "MNB"
    assert structure_class("Minor Bridge") == "MNB"
    assert structure_class("LVUP") == "LVUP"
    assert structure_class("VUP") == "VUP"
    assert structure_class("CANAL SHYPHONE") == "CSY"
    assert structure_class("BOX CULVE") == "BOX"  # callout clipped at a sheet edge
    assert structure_class("Flyover (only LHS)") == "FLY"
    assert structure_class("Viaducts") == "MJB"
    assert structure_class("Utility duct") is None
