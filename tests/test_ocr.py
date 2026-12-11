"""OCR text layer: repairs (always) and an end-to-end scan of a synthetic ruled table (needs Tesseract)."""
import pymupdf
import pytest

from app.services.extract import textlayer
from app.services.extract.base import page_rows
from app.services.extract.normalise import parse_chainage, parse_span


def test_chainage_token_repairs():
    assert textlayer._fix("2l7+96O") == "217+960"
    assert textlayer._fix("=234+680") == "234+680"
    assert textlayer._fix("~—-241+770") == "241+770"
    assert textlayer._fix("Balancing") == "Balancing"  # ordinary words untouched
    assert textlayer._fix("Ol") == "Ol"  # only chainage-shaped tokens are repaired


def _line(*tokens):
    return [[0, 0, 1, 1, t, 0, 0, i, 90.0] for i, t in enumerate(tokens)]


def test_row_repairs_need_row_context():
    row = _line("2", "2314300", "22.50")
    textlayer._fix_row(row)
    assert row[1][4] == "231+300"  # "+" read as "4", after a serial number
    row = _line("l", "221+325", "-", "l", "x", "20.0")
    textlayer._fix_row(row)
    assert [w[4] for w in row] == ["1", "221+325", "-", "1", "x", "20.0"]
    row = _line("Total", "2314300")  # not a serial-number row: left alone
    textlayer._fix_row(row)
    assert row[1][4] == "2314300"


def _scanned_table(tmp_path) -> pymupdf.Document:
    rows = [("1", "217+960", "1 x 3.0", "Balancing"), ("2", "221+950", "2 x 2.0", "Stream"), ("3", "224+540", "1 x 6.0", "Balancing")]
    src = pymupdf.open()
    page = src.new_page(width=595, height=842)
    xs, y = [60, 110, 220, 330, 460], 120
    for r in rows:
        for x0, x1, t in zip(xs, xs[1:], r):
            page.draw_rect(pymupdf.Rect(x0, y, x1, y + 26), color=(0, 0, 0), width=0.8)
            page.insert_text((x0 + 6, y + 18), t, fontsize=12, fontname="tiro")
        y += 26
    pix = page.get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
    scan = pymupdf.open()
    new = scan.new_page(width=595, height=842)
    new.insert_image(new.rect, pixmap=pix)
    path = tmp_path / "scan.pdf"
    scan.save(path)
    return pymupdf.open(path)


@pytest.mark.skipif(not textlayer.ocr_available(), reason="Tesseract not installed")
def test_scanned_ruled_table_reads_back(tmp_path, monkeypatch):
    monkeypatch.setattr(textlayer.settings, "RUNTIME_DIR", tmp_path)  # OCR cache in the test folder
    textlayer.reset()
    doc = _scanned_table(tmp_path)
    page = doc[0]
    assert page.get_text().strip() == ""  # really image-only
    assert textlayer.is_ocr(page)
    rows = [r.text for r in page_rows(page)]
    got = {parse_chainage(r.split()[1]): parse_span(r) for r in rows if len(r.split()) > 2}
    assert got == {217.96: ((1, 3.0),), 221.95: ((2, 2.0),), 224.54: ((1, 6.0),)}
    hit = textlayer.search(page, "221+950")
    assert hit and 140 < hit[0].y0 < 180  # located where it is printed
    assert textlayer.ocr_pages() and textlayer.ocr_pages()[0][1] == 0
