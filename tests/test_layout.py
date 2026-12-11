"""Layout profile: readers find sheets, columns and sections by synonym and by content, not by one layout.
Synthetic workbooks only (no package values)."""
import openpyxl

from app.services.extract import cost_estimate, curve_report, layout
from app.services.extract.normalise import parse_chainage


def test_find_col_priority_and_close_spelling():
    header = ["Sl. No.", "Existing Chainage", "Chainge", "Type of Structure", "Remarks"]
    ch = layout.section("estimate", "columns", "ch")
    assert layout.find_col(header, ch["patterns"], ch.get("avoid")) == 2  # misspelt design column, existing one avoided
    assert layout.find_col(["A", "B"], ["^chainage"]) is None


def test_decimal_km_chainages():
    assert parse_chainage("Km 31.240") == 31.24
    assert parse_chainage("31.240 km") == 31.24
    assert parse_chainage("12.5") is None  # not a chainage: needs metres to three decimals
    assert parse_chainage("Total 31.240 m") is None


def test_schedule_b_rules_by_heading_not_number():
    assert layout.schedule_b_rule("9.3 Minor bridges to be reconstructed", "9.3") == (None, "Reconstruction")  # class from the table heading
    assert layout.schedule_b_rule("9.2.1 Light Vehicular Underpasses", "9.2.1") == ("LVUP", "New construction")
    assert layout.schedule_b_rule("4.1 Summary of structures", "4.1") == "summary"
    assert layout.schedule_b_rule("4.2 Something unrelated", "4.2") is None


def _book(tmp_path, sheets):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for name, rows in sheets:
        ws = wb.create_sheet(name)
        for r in rows:
            ws.append(r)
    p = tmp_path / "book.xlsx"
    wb.save(p)
    return p


def test_estimate_reordered_columns_and_unknown_sheet_name(tmp_path):
    rows = [[], ["Proposal", "Proposed Structure Size (Nos x Span)", "Sl. No.", "Design Ch. (km)", "Type of Structure"],
            ["New", "2 x 6", 1, "Km 10.250", "Minor Bridge"],
            ["Reconstruction", "1 x 1.2", 2, 10.9, "Pipe Culvert"]]
    p = _book(tmp_path, [("Notes", [["Read me"]]), ("Annex 4", rows)])
    facts, failures, _ = cost_estimate.extract(p, "e")
    got = sorted((f.cls, f.ch, f.span, f.attrs.get("proposal")) for f in facts)
    assert got == [("HPC", 10.9, ((1, 1.2),), "Reconstruction"), ("MNB", 10.25, ((2, 6.0),), "New")]
    assert any("read by content" in f.reason for f in failures)  # the run says how the sheet was found


def test_curve_report_found_by_content_and_best_sheet(tmp_path):
    h_summary = [["Sr. No.", "Radius", "Start Station", "End Station", "Design Speed"]]
    h_detail = [["Curve No.", "Radius (m)", "Min. Radius", "Minimum Radius Table", "Speed (km/h)", "Start Chainage", "End Chainage", "Type"],
                [1, 500, 360, 73, "100 km/h", "10+100", "10+300", "Curve"]]
    v = [["No.", "PVI Chainage", "Curve Type", "K", "Speed"], [1, "10+500", "Crest", 80, 100]]
    k = [["Speed", "Crest - SSD", "Sag - HSD"], [100, 74, 42]]
    p = _book(tmp_path, [("Sheet1", h_summary), ("Sheet2", h_detail), ("Sheet3", v), ("Sheet4", k)])
    hcs, vcs, ktab, rmin, failures = curve_report.extract(p, "c")
    assert [(c.start, c.end, c.radius, c.r_min, c.v) for c in hcs] == [(10.1, 10.3, 500.0, 360.0, 100)]
    assert [(c.pvi, c.kind, c.k) for c in vcs] == [(10.5, "crest", 80.0)]
    assert ktab == {100: {"crest": 74.0, "sag": 42.0}} and rmin == {100: 360.0}
    assert sum("found by its column headings" in f.reason for f in failures) == 3
