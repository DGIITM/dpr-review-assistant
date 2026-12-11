"""OCR evaluation: how much of a scanned schedule the pipeline recovers.

The package's own Schedule B has a text layer, which gives a free ground truth. Each page is turned into a
greyscale image (as a scanner would produce: no text layer at all), optionally degraded, and the normal
Schedule B extractor runs on that image-only copy through OCR (extract/textlayer.py). Its output is scored
against the extractor's output on the original:

- structures: same class + same design chainage found (precision = found that really exist / found;
  recall = found / in the original);
- spans: span arrangement identical (a misread value counts against precision; a value not read only
  against recall, because "not stated" raises no false finding);
- summary counts (§7.7): identical per class;
- locator: the OCR fact points at the same page and row band as the original.

Results go to runtime/eval/ocr_eval.json and appear on the Coverage screen as their own evaluation set."""
import json
import time
from datetime import date
from pathlib import Path

import numpy as np
import pymupdf

from app.core.config import settings
from app.services import ingest_service
from app.services.extract import sched_b, textlayer

SCANS = [  # (label, dpi, noise sigma in grey levels)
    ("clean scan, 200 dpi", 200, 0),
    ("degraded scan, 150 dpi + noise", 150, 18),
]


def result_path() -> Path:
    return settings.package_runtime / "eval" / "ocr_eval.json"


def make_scan(src: Path, out: Path, dpi: int, noise: float, seed: int = 2026) -> Path:
    """An image-only copy of `src`: every page rendered to greyscale at `dpi`, with optional Gaussian noise."""
    if out.exists():
        return out
    rng = np.random.default_rng(seed)
    out.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(src) as doc, pymupdf.open() as scan:
        for page in doc:
            pix = page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY)
            if noise:
                a = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.stride)[:, :pix.w].astype(np.float32)
                a = np.clip(a + rng.normal(0, noise, a.shape), 0, 255).astype(np.uint8)
                pix = pymupdf.Pixmap(pymupdf.csGRAY, pix.w, pix.h, a.tobytes(), 0)
            new = scan.new_page(width=page.rect.width, height=page.rect.height)
            new.insert_image(new.rect, pixmap=pix)
        scan.save(out, deflate=True)
    return out


def _score(base, base_sum, got, got_sum) -> dict:
    key = lambda f: (f.cls, round(f.ch, 3))  # noqa: E731
    b, g = {key(f): f for f in base}, {key(f): f for f in got}
    both = set(b) & set(g)
    spans_read = [k for k in both if g[k].span]
    spans_ok = [k for k in spans_read if g[k].span == b[k].span]
    loc_ok = [k for k in both if g[k].loc.page == b[k].loc.page and g[k].loc.rect and b[k].loc.rect
              and min(g[k].loc.rect[3], b[k].loc.rect[3]) > max(g[k].loc.rect[1], b[k].loc.rect[1])]
    bs, gs = {k: v[0] for k, v in base_sum.items()}, {k: v[0] for k, v in got_sum.items()}
    return {
        "structures": {"found": len(g), "correct": len(both), "in_original": len(b)},
        "spans": {"read": len(spans_read), "exact": len(spans_ok), "in_original": sum(1 for k in b if b[k].span)},
        "summary": {"read": len(gs), "exact": sum(1 for k in gs if bs.get(k) == gs[k]), "in_original": len(bs)},
        "locator": {"same_place": len(loc_ok), "of": len(both)},
    }


def run(progress=print) -> dict:
    files = ingest_service.inventory(settings.DATA_DIR)
    fi = ingest_service.find(files, "schedule b", ext=".pdf")
    if not fi:
        raise FileNotFoundError("Schedule B PDF not found in DATA_DIR")
    if not textlayer.ocr_available():
        raise RuntimeError("Tesseract not found: install it or set TESSERACT_CMD")
    base, base_sum, _ = sched_b.extract(fi.path, fi.rel)
    out = {"run_on": date.today().isoformat(), "engine": textlayer.engine_version(), "document": "Schedule B",
           "pages": None, "scans": []}
    for label, dpi, noise in SCANS:
        scan = make_scan(fi.path, settings.package_runtime / "eval" / "ocr" / f"schedule_b_{dpi}dpi_n{noise}.pdf", dpi, noise)
        textlayer.reset()
        t0 = time.monotonic()
        got, got_sum, _ = sched_b.extract(scan, fi.rel)
        pages = textlayer.ocr_pages()
        res = {"label": label, "dpi": dpi, "noise": noise, "seconds": round(time.monotonic() - t0, 1),
               "ocr_pages": len(pages), "mean_confidence": round(sum(p[3] for p in pages) / max(1, len(pages)), 1),
               **_score(base, base_sum, got, got_sum)}
        out["pages"] = len(pages)
        out["scans"].append(res)
        progress(f"{label}: {res['structures']['correct']}/{res['structures']['in_original']} structures, "
                 f"{res['spans']['exact']}/{res['spans']['read']} spans exact, {res['seconds']} s")
    textlayer.reset()
    result_path().parent.mkdir(parents=True, exist_ok=True)
    result_path().write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def as_set(ev: dict) -> dict:
    """The Coverage panel's evaluation-set shape."""
    rows, wrong, read, loc, of = [], 0, 0, 0, 0
    for s in ev["scans"]:
        st, sp, su = s["structures"], s["spans"], s["summary"]
        rows += [
            {"family": f"Structures · {s['label']}", "precision": {"n": st["correct"], "d": st["found"]}, "recall": {"n": st["correct"], "d": st["in_original"]}},
            {"family": f"Span values · {s['label']}", "precision": {"n": sp["exact"], "d": sp["read"]}, "recall": {"n": sp["exact"], "d": sp["in_original"]}},
            {"family": f"Summary counts · {s['label']}", "precision": {"n": su["exact"], "d": su["read"]}, "recall": {"n": su["exact"], "d": su["in_original"]}},
        ]
        wrong += sp["read"] - sp["exact"]
        read += sp["read"]
        loc += s["locator"]["same_place"]
        of += s["locator"]["of"]
    return {"name": "OCR on scanned copies",
            "description": f"Every page of the package's {ev['document']} ({ev['pages']} pages) turned into an image with no text layer, "
                           f"then read by {ev['engine']} through the normal extractor; scored against the same extractor on the original",
            "rows": rows, "false_alerts": {"n": wrong, "d": read}, "locator_hits": {"n": loc, "d": of},
            "false_alerts_label": "Values misread (wrong, not just missing)", "locator_label": "Locator on the same page and row"}
