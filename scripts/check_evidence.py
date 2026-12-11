"""Independent source check of every evidence tile behind the visible observations.

Each tile's label states what the source says ("Minor bridge @ 31+240 · 2 × 6 m", "H40 · R 1000 m · V 80",
"Box culvert: 92 (Schedule B summary)"). A second reader re-reads the cited spot without the extractors'
code: PDF regions by Tesseract OCR of the rendered region, worksheet rows raw with openpyxl, slide table
rows raw with python-pptx. The tile is:
- confirmed: every number in the label's value (and its chainage, within 20 m) and any text value is found;
- contradicted: the spot was read but a stated number or word is not there;
- unreadable: OCR returned nothing usable;
- derived: the label is a count the tool tallied (e.g. rows listed in Schedule B), not a printed value.
Contradicted and unreadable tiles keep their crops (runtime/eval/evidence_crops/) for a visual check.
Labels that are derived rather than printed ("not inside any Annex II section → 100 km/h") are checked for
the printed numbers only. AI-assisted independent check, not engineer review.

    DATA_MODE=real DATA_DIR=data/<package> python scripts/check_evidence.py [OBS-017.r0="note" ...]   # real-mode server running
Output: runtime/eval/evidence_check.json (package values; never committed)."""
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import openpyxl  # noqa: E402
import pymupdf  # noqa: E402
from pptx import Presentation  # noqa: E402

from app.core.config import settings  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_heldout import CH, chainages, ocr  # noqa: E402

OUT = settings.package_runtime / "eval" / "evidence_check.json"
API = "http://127.0.0.1:8000"
CROPS = settings.package_runtime / "eval" / "evidence_crops"
NUM = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)")
WORDS = ("viaduct", "valley", "stream", "balancing", "canal", "nala", "river", "road", "railway", "reconstruction", "new")


def numbers(text: str) -> list[float]:
    return [float(x) for x in NUM.findall((text or "").replace(",", ""))]


def claim(label: str, source: str = "") -> tuple[float | None, list[str], list[str]]:
    """(chainage, numbers, words) a tile's label asserts about its source."""
    ch = None
    m = CH.search(label)
    if m:
        ch = int(m.group(1)) + int(m.group(2)) / 1000
        label = label[:m.start()] + label[m.end():]
    value = label.split("·", 1)[1] if "·" in label else label.split(":", 1)[1] if ":" in label else label
    value = re.sub(r"\((schedule b|patsc)[^)]*\)", "", value, flags=re.I)
    value = re.sub(r"\bH(\d+)\b|\bV(\d+)\b", lambda x: x.group(0)[1:], value)  # curve ids are printed as plain numbers
    value = re.sub(r"→.*", "", value)  # derived conclusion, not printed
    words = [w for w in WORDS if re.search(rf"\b{w}\b", value, re.I)]
    if source == "S":  # Schedule B proposals come from the section heading, not the row
        words = [w for w in words if w not in ("new", "reconstruction")]
    return ch, NUM.findall(value.replace(",", "")), words


def _near(n: str, got: list[float]) -> bool:
    """A label number is found if a read number rounds to it (labels may show fewer decimals)."""
    tol = 0.5 * 10 ** -(len(n.split(".")[1]) if "." in n else 0) + 1e-9
    return any(abs(float(n) - g) <= tol for g in got)


def read_page(doc, page: int, rect, eid: str) -> str:
    r = pymupdf.Rect(rect)
    clip = pymupdf.Rect(r.x0 - 6, r.y0 - 4, r.x1 + 6, r.y1 + 4) & doc[page].rect
    pix = doc[page].get_pixmap(dpi=400, clip=clip, colorspace=pymupdf.csGRAY)
    CROPS.mkdir(parents=True, exist_ok=True)
    p = CROPS / f"{eid}.png"
    pix.save(p)
    text = ocr(p, "6") + "\n" + ocr(p)  # uniform block (keeps lone digits in table rows) + sparse text
    if not CH.search(text) and not numbers(text) and not text.strip():
        for rot in (90, 270):
            pix = doc[page].get_pixmap(matrix=pymupdf.Matrix(400 / 72, 400 / 72).prerotate(rot), clip=clip, colorspace=pymupdf.csGRAY)
            pix.save(p)
            text = ocr(p)
            if numbers(text):
                break
    return text


def read_cells(ev: dict, books: dict, decks: dict) -> str:
    path = settings.DATA_DIR / ev["file"]
    if path.suffix.lower() == ".pptx":
        prs = decks.setdefault(path, Presentation(str(path)))
        m = re.match(r"Slide (\d+) .*#(\S+)", ev["locator"])
        slide = prs.slides[int(m.group(1)) - 1]
        rows = [" ".join(c.text for c in row.cells) for sh in slide.shapes if sh.has_table for row in sh.table.rows
                if row.cells[0].text.strip().rstrip(".") == m.group(2)]
        return " || ".join(rows)
    wb = books.setdefault(path, openpyxl.load_workbook(path, data_only=True))
    m = re.match(r"(.+)!([A-Z]+)(\d+)", ev["locator"])
    ws = next(wb[n] for n in wb.sheetnames if n.strip() == m.group(1).strip())
    return " ".join("" if c.value is None else str(c.value) for c in ws[int(m.group(3))])


def verdict(label: str, text: str, source: str, cells: bool) -> tuple[str, str]:
    if re.match(r"[^@·]+:\s*\d+\s*\((?![^)]*summary)[^)]*\)\s*$", label):  # "Box culvert: 92 (Drawings)": a tally, shown at its first row
        return "derived", "a count the tool tallied from listed rows, not a printed value"
    ch, nums, words = claim(label, source)
    if not text.strip():
        return "unreadable", "no text read"
    got = numbers(text)
    missing = [n for n in nums if not _near(n, got)]
    chs = chainages(text, got if cells else ())
    ch_ok = ch is None or any(abs(c - ch) <= 0.020 + 1e-9 for c in chs)
    w_missing = [w for w in words if not re.search(rf"\b{w}", text, re.I)]
    if not missing and ch_ok and not w_missing:
        return "confirmed", ""
    why = (f"numbers not found {missing} " if missing else "") + ("" if ch_ok else "chainage not found ") + (f"words not found {w_missing}" if w_missing else "")
    return ("contradicted" if (got or chs) else "unreadable"), why.strip()


def main(visual: dict[str, str]):
    with urllib.request.urlopen(f"{API}/api/observations") as r:  # the queue as the officer sees it (local server)
        visible = {o["id"] for o in json.load(r)}
    evidence = json.loads((settings.analysis_dir / "evidence.json").read_text(encoding="utf-8"))
    docs, books, decks, out = {}, {}, {}, []
    for eid, ev in evidence.items():
        if eid.split(".")[0] not in visible:
            continue
        if ev["kind"] == "page":
            if not ev.get("rect"):
                out.append({"id": eid, "status": "not a printed value", "why": "search record (where the tool looked)"})
                continue
            path = settings.DATA_DIR / ev["file"]
            doc = docs.setdefault(path, pymupdf.open(path))
            text = read_page(doc, ev["page"], ev["rect"], eid.replace("/", "_"))
        else:
            text = read_cells(ev, books, decks)
        status, why = verdict(ev["label"], text, ev["source"], ev["kind"] == "cells")
        if eid in visual and status != "confirmed":
            status, why = "confirmed", f"visual check of the saved crop (AI-assisted): {visual[eid]}; OCR said: {why}"
        out.append({"id": eid, "source": ev["source"], "locator": ev["locator"], "label": ev["label"], "status": status, "why": why,
                    "read": text[:300]})
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    from collections import Counter
    print(Counter(x["status"] for x in out))
    for x in out:
        if x["status"] in ("contradicted", "unreadable"):
            print(x["id"], x["status"], "|", x.get("why"))


if __name__ == "__main__":
    # visual confirmations after looking at the saved crops: OBS-017.r0="note" ...
    main(dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a))
