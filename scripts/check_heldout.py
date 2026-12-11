"""Independent source check of the frozen held-out extraction set (data/eval/heldout.csv).

No engineer is available to label the set, so each row is re-read from the source by a second reader that
shares no parsing code with the extractors:

- Cost estimate: the whole worksheet row at the tool's locator, read raw with openpyxl (formula values);
- PATSC deck: every table row on the slide with the tool's serial number, read raw with python-pptx;
- P&P drawing: the callout region rendered to an image and read by Tesseract OCR (not the PDF text layer),
  at 0°, 90° and 270°; each crop is saved for a visual check.

Its own patterns find chainages, span arrangements and class words in that text. A row is labelled:
- label_link_correct = Y when the re-read item is the same class within 20 m of the Schedule B chainage;
- label_value_correct = Y when every "n × length" in the tool's value is in the re-read text;
- N when the re-read text clearly contradicts; left blank (undecided) when the re-read text is unreadable.
Undecided rows are listed for a visual check of the saved crops; labels from that check are entered with
--manual and noted as such. Labels are an AI-assisted independent source check, not engineer review.

    DATA_MODE=real DATA_DIR=data/<package> python scripts/check_heldout.py [--write] [--manual H012=Y/Y:"note" ...]
Output: runtime/eval/heldout_check.json, crops in runtime/eval/heldout_crops/ (both hold package values)."""
import csv
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import openpyxl  # noqa: E402
import pymupdf  # noqa: E402
from pptx import Presentation  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.services import eval_service, ingest_service  # noqa: E402
from app.services.extract import pp_drawings, textlayer  # noqa: E402

TOL_KM = 0.020
OUT = settings.package_runtime / "eval" / "heldout_check.json"
CROPS = settings.package_runtime / "eval" / "heldout_crops"

# ---- the second reader's own patterns (deliberately not app/services/extract/normalise.py)
CH = re.compile(r"(?<![\d.])(\d{2,3})\s*[+＋]\s*(\d{3})(?!\d)")
CH_KM = re.compile(r"(?<![\d.])(\d{2,3})\.(\d{3})(?![\d])")
PAIR = re.compile(r"(?<![\d.])(\d{1,2})\s*(?:no\.?s?\.?|nos)?\s*[x×X*]\s*(\d{1,3}(?:\.\d{1,3})?)")
CLASS_WORDS = {
    "Major bridge": r"major|mjb|viaduct|bridge|rob",
    "Minor bridge": r"minor|mnb|bridge",
    "Box culvert": r"box|culvert|\bbc\b|slab",
    "Pipe culvert": r"pipe|hpc|culvert|\bnp",
    "Light vehicular underpass": r"lvup|light|under\s*pass|vup",
    "Pedestrian underpass": r"pup|pedestrian|cattle|under\s*pass|svup",
    "Vehicular underpass": r"vup|vehic|under\s*pass",
}


def km(s: str) -> float | None:
    m = CH.search(s or "")
    return int(m.group(1)) + int(m.group(2)) / 1000 if m else None


def chainages(text: str, numbers=()) -> list[float]:
    out = [int(a) + int(b) / 1000 for a, b in CH.findall(text)] + [int(a) + int(b) / 1000 for a, b in CH_KM.findall(text)]
    for v in numbers:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out += [v / 1000] if v >= 1000 else [float(v)]
    return out


def pairs(text: str) -> set[tuple[int, float]]:
    return {(int(n), round(float(m), 2)) for n, m in PAIR.findall((text or "").replace(",", ""))}


def ocr(png: Path, psm: str = "11") -> str:
    r = subprocess.run([textlayer.tesseract_cmd(), str(png), "stdout", "--psm", psm], capture_output=True, text=True, timeout=60)
    return r.stdout


def read_drawing(doc, page: int, rect, rid: str) -> tuple[str, str]:
    """OCR of the callout region at 0°, 90° and 270°; the crop with the most chainage + span hits is kept."""
    r = pymupdf.Rect(rect)
    clip = pymupdf.Rect(r.x0 - 25, r.y0 - 25, r.x1 + 25, r.y1 + 25) & doc[page].rect
    best = ("", 0, None)
    CROPS.mkdir(parents=True, exist_ok=True)
    for rot in (0, 90, 270):
        pix = doc[page].get_pixmap(matrix=pymupdf.Matrix(400 / 72, 400 / 72).prerotate(rot), clip=clip, colorspace=pymupdf.csGRAY)
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "c.png"
            pix.save(p)
            text = ocr(p)
        score = len(chainages(text)) + len(pairs(text))
        if score > best[1] or best[2] is None:
            best = (text, score, pix)
    best[2].save(CROPS / f"{rid}.png")
    return best[0], f"OCR of the rendered callout ({clip.width:.0f}×{clip.height:.0f} pt)"


def read_estimate(wb, locator: str) -> tuple[str, list, str]:
    m = re.match(r"(.+)!([A-Z]+)(\d+)", locator)
    sheet, row = m.group(1), int(m.group(3))
    ws = wb[sheet]
    vals = [c.value for c in ws[row]]
    text = " ".join("" if v is None else str(v) for v in vals)
    return text, vals, f"worksheet row {sheet}!{row}, all columns"


def read_deck(prs, locator: str) -> list[tuple[str, str]]:
    m = re.match(r"Slide (\d+) .*#(\S+)", locator)
    slide = prs.slides[int(m.group(1)) - 1]
    sr = m.group(2)
    slide_text = " ".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
    out = []
    for sh in slide.shapes:
        if sh.has_table:
            for row in sh.table.rows:
                cells = [c.text.strip() for c in row.cells]
                if cells and cells[0].rstrip(".") == sr:
                    out.append((" ".join(cells), slide_text))
    return out


def judge(row: dict, text: str, numbers=(), class_text: str = "") -> tuple[str, str, str]:
    """(link Y/N/'', value Y/N/'', note)."""
    target = km(row["sch_b_chainage"])
    chs = chainages(text, numbers)
    near = [c for c in chs if abs(c - target) <= TOL_KM + 1e-9]
    cls_ok = re.search(CLASS_WORDS[row["asset_class"]], (text + " " + class_text), re.I) is not None
    want = pairs(row["tool_value"])
    got = pairs(text)
    if near and cls_ok:
        link = "Y"
    elif chs and not near:
        link = "N"
    else:
        link = ""
    if not want:
        value = ""
    elif want <= got:
        value = "Y"
    elif got and link == "Y":
        value = "N"
    else:
        value = ""
    note = f"re-read chainage {'±' + str(round(min(abs(c - target) for c in near) * 1000)) + ' m' if near else 'not found'}; spans {sorted(got) or 'none'}"
    return link, value, note


def main(write: bool, manual: dict[str, tuple[str, str, str]]):
    files = ingest_service.inventory(settings.DATA_DIR)
    path = eval_service.heldout_path()
    with path.open(encoding="utf-8-sig") as fh:
        first = fh.readline()
        rows = list(csv.DictReader(fh))
    est = ingest_service.find(files, "cost estimate", ext=".xlsx")
    deck = ingest_service.find(files, "patsc", ext=".pptx")
    pp = ingest_service.find(files, "plan & profile", ext=".pdf")
    wb = openpyxl.load_workbook(est.path, data_only=True)
    prs = Presentation(str(deck.path))
    facts, _, _ = pp_drawings.extract(pp.path, pp.rel)
    by_loc = {}
    for f in facts:
        for loc in [f.loc] + list(getattr(f, "extra_locs", [])):
            by_loc[loc.text] = loc
    doc = pymupdf.open(pp.path)
    results = []
    for r in rows:
        src = r["source"]
        if r["row_id"] in manual:
            link, value, note = manual[r["row_id"]]
            method = "visual check of the source (AI-assisted)"
        elif src == "Cost estimate":
            text, vals, method = read_estimate(wb, r["tool_locator"])
            link, value, note = judge(r, text, vals)
        elif src == "PATSC deck":
            cands = read_deck(prs, r["tool_locator"])
            method = "slide table rows with that serial number"
            best = ("", "", "no table row with that serial number")
            for text, slide_text in cands:
                j = judge(r, text, class_text=slide_text)
                if j[0] == "Y":
                    best = j
                    break
                best = j if not best[0] else best
            link, value, note = best
        else:
            loc = by_loc.get(r["tool_locator"])
            if not loc:
                link, value, note, method = "", "", "locator not produced by this run", "—"
            else:
                text, method = read_drawing(doc, loc.page, loc.rect, r["row_id"])
                link, value, note = judge(r, text)
        results.append({"row_id": r["row_id"], "source": src, "class": r["asset_class"], "link": link, "value": value,
                        "method": method, "note": note})
        if write and link:
            r["label_link_correct"], r["label_value_correct"] = link, value
            r["label_note"] = f"Independent source check (AI-assisted), not engineer-reviewed: {method}; {note}"
    doc.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, indent=1), encoding="utf-8")
    if write:
        with path.open("w", newline="", encoding="utf-8-sig") as fh:
            fh.write(first)
            w = csv.DictWriter(fh, fieldnames=eval_service.HELDOUT_COLS)
            w.writeheader()
            w.writerows(rows)
    from collections import Counter
    print(Counter((x["source"], x["link"] or "?", x["value"] or "?") for x in results))
    print("undecided:", [x["row_id"] for x in results if not x["link"] or not x["value"]])


if __name__ == "__main__":
    args = sys.argv[1:]
    manual = {}
    for a in args:
        m = re.match(r"(H\d{3})=([YN]?)/([YN]?)(?::(.*))?$", a)
        if m:
            manual[m.group(1)] = (m.group(2), m.group(3), m.group(4) or "")
    main("--write" in args, manual)
