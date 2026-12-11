"""Layout robustness: does extraction still hold when a consultant lays the same content out differently?

The package's own files are rewritten into variants that another consultant could plausibly have produced:
sheets renamed or given names the profile does not know, headings reworded or misspelt, columns reordered,
blank rows and columns added, chainages written as decimal kilometres, deck slide titles and headings
reworded, deck table columns reordered, Schedule B sections renumbered. Each reader runs on each variant
through the normal code path (app/services/extract/*, app/criteria/layouts.yaml), and its facts are compared
with the same reader's facts on the original file, as multisets of values (class, chainage, span, attributes;
locators are expected to move and are not compared).

- recovered: facts identical to an original fact;
- missed: original facts not recovered;
- extra: facts that exist only in the variant (a wrong read, or a table picked up that should not be).

P&P drawings are not varied (their callouts are not a table layout). The deck's "Proposed features" count
slides are reworded but their columns are not reordered: that reader still expects the description in the
second column, and the result says so.

Variants are written to runtime/eval/layout/ (they contain package values; never committed). Results go to
runtime/eval/layout_eval.json and appear on the Coverage screen as their own evaluation set."""
import json
import re
import time
from collections import Counter
from datetime import date
from pathlib import Path

import openpyxl
import pymupdf
from pptx import Presentation

from app.core.config import settings
from app.services import ingest_service
from app.services.extract import cost_estimate, curve_report, layout, patsc_ppt, sched_b
from app.services.extract.base import cell_str
from app.services.extract.normalise import parse_chainage


def result_path() -> Path:
    return settings.package_runtime / "eval" / "layout_eval.json"


def _dir() -> Path:
    d = settings.package_runtime / "eval" / "layout"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ---------- comparison ----------

def _key_fact(f) -> tuple:
    return (f.cls, round(f.ch, 3), getattr(f, "system", "design"), str(f.span), json.dumps(f.attrs, sort_keys=True))


def _compare(base: list, got: list) -> dict:
    b, g = Counter(base), Counter(got)
    hit = sum((b & g).values())
    return {"in_original": sum(b.values()), "found": sum(g.values()), "recovered": hit,
            "missed": sum(b.values()) - hit, "extra": sum(g.values()) - hit}


def _counts_cmp(base: dict, got: dict) -> dict:
    ok = sum(1 for k, v in got.items() if base.get(k) == v)
    return {"in_original": len(base), "found": len(got), "recovered": ok, "missed": len(base) - ok, "extra": len(got) - ok}


# ---------- workbook variants ----------

def _sheet_rows(ws) -> list[list]:
    return [list(r) for r in ws.iter_rows(values_only=True)]


def _write_book(sheets: list[tuple[str, list[list]]], out: Path) -> Path:
    wb = openpyxl.Workbook(write_only=True)
    for name, rows in sheets:
        ws = wb.create_sheet(title=name[:31])
        for r in rows:
            ws.append(r)
    wb.save(out)
    return out


def _sub_header(rows: list[list], is_header, subs: list[tuple[str, str]]) -> list[list]:
    out = []
    for r in rows:
        texts = [cell_str(v) for v in r]
        if is_header(texts):
            r = [_apply(cell_str(v), subs) if isinstance(v, str) else v for v in r]
        out.append(r)
    return out


def _apply(text: str, subs: list[tuple[str, str]]) -> str:
    for pat, rep in subs:
        if re.fullmatch(pat, text.strip(), re.I):
            return rep
    return text


def _rotate(rows: list[list], k: int, blank_rows: int = 2, blank_cols: int = 1) -> list[list]:
    """Columns rotated left by k (so a block of right-hand columns moves to the front), with blank rows above
    and a blank column on the left."""
    width = max((len(r) for r in rows), default=0)
    out = [[None] * (width + blank_cols) for _ in range(blank_rows)]
    for r in rows:
        r = list(r) + [None] * (width - len(r))
        out.append([None] * blank_cols + r[k:] + r[:k])
    return out


def _safe_cut(header: list[str], span_col: int | None, width: int) -> int:
    """A rotation point that does not separate a split span ("2", "x", "6") across the cut."""
    k = width // 2
    while span_col is not None and span_col < k <= span_col + 2:
        k += 1
    return k


def _estimate_variants(src: Path) -> list[tuple[str, str, Path]]:
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    named, _ = cost_estimate.structure_sheets(wb)
    allrows = [(n, _sheet_rows(wb[n])) for n in wb.sheetnames]
    wb.close()
    d = _dir()
    out = []

    rename = {"culvert": "Culverts", "bridge": "Bridges", "grade separator": "Grade Separated Structures"}
    subs = [(r"design\s+chainage", "Design Ch. (km)"), (r"chainage", "Chainge"), (r"structure", "Type of Structure"),
            (r"size", "Span Arrangement"), (r"proposal", "Proposed Treatment"),
            (r"proposed\s+type\s+of\s+structure", "Proposed Structure Type"),
            (r"proposed\s+structure\s*\(no\.\s*x\s*span\)\s*\(m\)", "Proposed Structure Size (Nos x Span)")]
    v = [(rename.get(n.strip().lower(), n), _sub_header(rows, cost_estimate.is_header, subs) if n in named else rows) for n, rows in allrows]
    out.append(("E", "Estimate · sheets renamed, headings reworded (one misspelt)", _write_book(v, d / "estimate_reworded.xlsx")))

    v = []
    for n, rows in allrows:
        if n in named:
            hdr = next(([cell_str(x) for x in r] for r in rows if cost_estimate.is_header([cell_str(x) for x in r])), [])
            sc = cost_estimate.columns(hdr).get("span") if hdr else None
            rows = _rotate(rows, _safe_cut(hdr, sc, max(len(r) for r in rows)))
        v.append((n, rows))
    out.append(("E", "Estimate · columns reordered, blank rows and a blank column added", _write_book(v, d / "estimate_reordered.xlsx")))

    v = []
    for n, rows in allrows:
        if n in named:
            new, cols = [], None
            for i, r in enumerate(rows):
                texts = [cell_str(x) for x in r]
                if cost_estimate.is_header(texts):
                    cols = cost_estimate.columns(texts)
                elif cols and cols["ch"] is not None and cols["ch"] < len(r):
                    ch = parse_chainage(r[cols["ch"]])
                    if ch is not None and ch >= 1:
                        r = list(r)
                        r[cols["ch"]] = f"Km {ch:.3f}" if i % 2 else ch  # half as text, half as numbers
                new.append(r)
            rows = new
        v.append((n, rows))
    out.append(("E", "Estimate · chainages written as decimal km", _write_book(v, d / "estimate_decimal_km.xlsx")))

    v = [((f"Annex {i}" if n in named else n), rows) for i, (n, rows) in enumerate(allrows, 1)]
    out.append(("E", "Estimate · structure sheets under names the profile does not know", _write_book(v, d / "estimate_unknown_names.xlsx")))
    return out


def _curve_variants(src: Path) -> list[tuple[str, str, Path]]:
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    allrows = [(n, _sheet_rows(wb[n])) for n in wb.sheetnames]
    wb.close()
    d = _dir()
    rename = {"hcr": "Horizontal Curves (summary)", "hcr data": "Horizontal Curve Details", "vcr": "Vertical Curves (summary)",
              "vcr data": "Vertical Curve Details", "k values": "K Table"}
    subs = [(r"number", "Curve No."), (r"radius", "Radius (m)"), (r"minimum radius", "Min. Radius"),
            (r"start station", "Start Chainage"), (r"end station", "End Chainage"), (r"design speed(\s*\(km/h\))?", "Speed (km/h)"),
            (r"pvi station", "PVI Chainage"), (r"profile curve type", "Curve Type"), (r"k value", "K"),
            (r"summit curve:\s*stopping sight distance", "Crest - SSD"), (r"valley curve:\s*headlight sight distance", "Sag - HSD")]
    v = []  # headings are reworded wherever they appear in a sheet's top ten rows
    for n, rows in allrows:
        rows = [([_apply(cell_str(x), subs) if isinstance(x, str) else x for x in r] if i < 10 else r) for i, r in enumerate(rows)]
        v.append((rename.get(n.strip().lower(), n), rows))
    out = [("C", "Curve report · sheets renamed, headings reworded", _write_book(v, d / "curves_reworded.xlsx"))]
    v = [(f"Sheet{i}", _rotate(rows, max(1, max((len(r) for r in rows), default=2) // 3))) for i, (n, rows) in enumerate(allrows, 1)]
    out.append(("C", "Curve report · no recognisable sheet names, columns reordered, blank rows above", _write_book(v, d / "curves_unknown_names.xlsx")))
    return out


# ---------- deck variants ----------

def _set_par(par, new: str):
    runs = par.runs
    if not runs:
        return
    runs[0].text = new
    for r in runs[1:]:
        r.text = ""


def _deck_variants(src: Path) -> list[tuple[str, str, Path]]:
    d = _dir()
    titles = [(r"proposed\s+structures", "List of Structures"), (r"proposed\s+features", "Salient Features")]
    heads = [(r"design\s+chainage\s*\((km)\)", "Location (km)"), (r"proposed\s+span\s+arrangement.*", "Opening (Nos x m)"),
             (r"type\s+of\s+crossing", "Crossing"), (r"type\s+of\s+cross\s+road", "Crossing Road"), (r"structure\s+type", "Type"),
             (r"remarks", "Proposal")]
    prs = Presentation(str(src))
    for slide in prs.slides:
        for sh in slide.shapes:
            if sh.has_text_frame:
                for par in sh.text_frame.paragraphs:
                    t = "".join(r.text for r in par.runs)
                    new = t
                    for pat, rep in titles:
                        new = re.sub(pat, rep, new, flags=re.I)
                    if new != t:
                        _set_par(par, new)
            if sh.has_table:
                for cell in sh.table.rows[0].cells:
                    t = " ".join(cell.text.split())
                    new = _apply(t, heads)
                    if new != t:
                        _set_par(cell.text_frame.paragraphs[0], new)
                        for p in cell.text_frame.paragraphs[1:]:
                            _set_par(p, "")
    out = [("P", "Deck · slide titles and table headings reworded", d / "deck_reworded.pptx")]
    prs.save(str(out[0][2]))

    prs = Presentation(str(src))
    for slide in prs.slides:
        title = " ".join(sh.text_frame.text for sh in slide.shapes if sh.has_text_frame)
        if not layout.matches(title, layout.section("deck", "structures_slide")):
            continue
        for sh in slide.shapes:
            if not sh.has_table:
                continue
            for row in sh.table.rows:
                cells = list(row.cells)
                texts = [c.text for c in cells]
                k = 2 if len(texts) > 3 else 1
                rot = texts[:1] + texts[1:][k:] + texts[1:][:k]  # keep Sr. No. first; rotate the rest
                for c, t in zip(cells, rot):
                    c.text = t
    out.append(("P", "Deck · structure-table columns reordered", d / "deck_reordered.pptx"))
    prs.save(str(out[1][2]))
    return out


# ---------- Schedule B variant ----------

_SEC = re.compile(r"^7\.(\d{1,2}(?:\.\d{1,2})?)$")


def _schedb_renumbered(src: Path) -> Path:
    """Section numbers 7.x that start a heading line become 9.x (the text is redacted and re-typed in place)."""
    out = _dir() / "schedule_b_renumbered.pdf"
    with pymupdf.open(src) as doc:
        for page in doc:
            lines: dict[tuple, list] = {}
            for w in page.get_text("words"):
                lines.setdefault((w[5], w[6]), []).append(w)  # block, line
            hits = []
            for ws in lines.values():
                ws.sort(key=lambda w: w[7])
                # a heading: the number, then a word (not a value such as "7.0" leading a table row)
                if _SEC.match(ws[0][4]) and len(ws) > 1 and re.match(r"[A-Za-z(]", ws[1][4]):
                    hits.append(ws[0])
            if not hits:
                continue
            for w in hits:
                page.add_redact_annot(pymupdf.Rect(w[:4]))
            page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
            for w in hits:
                h = w[3] - w[1]
                page.insert_text((w[0], w[3] - 0.22 * h), "9." + _SEC.match(w[4]).group(1), fontsize=max(6, 0.82 * h), fontname="helv")
        doc.save(out, deflate=True)
    return out


# ---------- run ----------

def _readers():
    def est(p, rel):
        f, fail, _ = cost_estimate.extract(p, rel)
        return [_key_fact(x) for x in f], {}, fail

    def curves(p, rel):
        h, v, k, r, fail = curve_report.extract(p, rel)
        facts = [("H", x.start, x.end, x.radius, x.r_min, x.v) for x in h] + [("V", x.pvi, x.kind, x.k, x.v) for x in v]
        counts = {f"K@{a}": json.dumps(b, sort_keys=True) for a, b in k.items()} | {f"Rmin@{a}": b for a, b in r.items()}
        return facts, counts, fail

    def deck(p, rel):
        f, fail, _, c = patsc_ppt.extract(p, rel)
        return [_key_fact(x) for x in f], {k: v[0] for k, v in c.items()}, fail

    def sb(p, rel):
        f, s, fail = sched_b.extract(p, rel)
        return [_key_fact(x) for x in f], {k: v[0] for k, v in s.items()}, fail

    return {"E": ("estimate", "estimate", est), "C": ("curve report", "curve", curves),
            "P": ("patsc", "deck", deck), "S": ("schedule b", "schedule", sb)}


_EXT = {"E": ".xlsx", "C": ".xlsx", "P": ".pptx", "S": ".pdf"}


def run(progress=print) -> dict:
    files = ingest_service.inventory(settings.DATA_DIR)
    readers = _readers()
    srcs = {}
    for k, (name, _, _) in readers.items():
        fi = ingest_service.find(files, name, ext=_EXT[k])
        if fi:
            srcs[k] = fi
    out = {"run_on": date.today().isoformat(), "variants": [], "not_varied": ["P&P drawings (callouts on drawing sheets, not a table layout)"]}
    base = {}
    for k, fi in srcs.items():
        base[k] = readers[k][2](fi.path, fi.rel)
    variants = []
    if "E" in srcs:
        variants += _estimate_variants(srcs["E"].path)
    if "C" in srcs:
        variants += _curve_variants(srcs["C"].path)
    if "P" in srcs:
        variants += _deck_variants(srcs["P"].path)
    if "S" in srcs:
        variants.append(("S", "Schedule B · sections renumbered (7.x → 9.x)", _schedb_renumbered(srcs["S"].path)))
    for k, label, path in variants:
        t0 = time.monotonic()
        facts, counts, fail = readers[k][2](path, srcs[k].rel)
        bf, bc, bfail = base[k]
        res = {"source": k, "label": label, "seconds": round(time.monotonic() - t0, 1),
               "facts": _compare(bf, facts), "counts": _counts_cmp(bc, counts) if bc else None,
               "failures_reported": len(fail) - len(bfail),
               "failure_examples": sorted({f.reason for f in fail} - {f.reason for f in bfail})[:4]}
        out["variants"].append(res)
        fc = res["facts"]
        progress(f"{label}: {fc['recovered']}/{fc['in_original']} recovered, {fc['extra']} extra"
                 + (f"; counts {res['counts']['recovered']}/{res['counts']['in_original']}" if res["counts"] else ""))
    result_path().parent.mkdir(parents=True, exist_ok=True)
    result_path().write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def as_set(ev: dict) -> dict:
    """The Coverage panel's evaluation-set shape: one row per variant, scored against the original file."""
    rows, extra, found = [], 0, 0
    for v in ev["variants"]:
        f = v["facts"]
        rows.append({"family": v["label"], "precision": {"n": f["recovered"], "d": f["found"]}, "recall": {"n": f["recovered"], "d": f["in_original"]}})
        if v.get("counts"):
            c = v["counts"]
            rows.append({"family": f"{v['label']} · summary counts / criteria", "precision": {"n": c["recovered"], "d": c["found"]},
                         "recall": {"n": c["recovered"], "d": c["in_original"]}})
        extra += f["extra"]
        found += f["found"]
    reported = sum(1 for v in ev["variants"] if v["facts"]["missed"] == 0 or v["failures_reported"] > 0)
    return {"name": "Layout variants",
            "description": "The package's own estimate, curve report, deck and Schedule B rewritten as another consultant might lay them out "
                           "(renamed sheets, reworded or misspelt headings, reordered columns, decimal-km chainages, renumbered sections); "
                           "each reader scored against its own output on the original. P&P drawings not varied.",
            "rows": rows, "false_alerts": {"n": extra, "d": found}, "locator_hits": {"n": reported, "d": len(ev["variants"])},
            "false_alerts_label": "Values read that are not in the original",
            "locator_label": "Variants either fully read or with the loss reported"}
