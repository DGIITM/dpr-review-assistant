"""Evidence for the review screens: page images with a highlight box, or a grid of spreadsheet cells.

Real mode renders the actual source page: a schedule or report page whole, a large drawing sheet as a
region around the callout, so the image stays legible. The highlight is returned as a box in % of the
image; the image itself is never drawn on. Spreadsheet and slide-table evidence is a cell grid.
Mock mode draws a synthetic page so the same path is exercised without package data."""
import re
from functools import lru_cache

import pymupdf

from app.core.config import settings
from app.schemas.package import Evidence
from app.services import package_service as pkg

PAGE_KINDS = {"S": "schedule", "M": "schedule", "D": "drawing", "P": "slide"}
SIZES = {"schedule": (595, 842), "drawing": (1191, 842), "slide": (960, 540)}
VALUE_RECT = {"schedule": (60, 300, 535, 326), "drawing": (420, 330, 760, 420), "slide": (80, 250, 880, 282)}
GREY = (0.82, 0.82, 0.86)


class EvidenceNotFound(LookupError):
    pass


def _bbox_pct(rect: tuple[float, float, float, float], size: tuple[float, float]) -> tuple[float, float, float, float]:
    x0, y0, x1, y1 = rect
    w, h = size
    return (round(y0 / h * 100, 2), round(x0 / w * 100, 2), round((x1 - x0) / w * 100, 2), round((y1 - y0) / h * 100, 2))


# ---------------------------------------------------------------- real mode
A4_AREA = 595 * 842
MAX_PX = 1800
CLIP_MARGIN = (300, 190)  # points either side of the highlighted text on large sheets


@lru_cache(maxsize=8)
def _open(rel: str) -> pymupdf.Document:
    return pymupdf.open(settings.DATA_DIR / rel)


def _region(src: dict) -> tuple[pymupdf.Page, pymupdf.Rect]:
    page = _open(src["file"])[src["page"]]
    full = page.rect
    if full.width * full.height <= 1.5 * A4_AREA or not src.get("rect"):
        return page, full
    r = pymupdf.Rect(src["rect"])
    mx, my = CLIP_MARGIN
    clip = pymupdf.Rect(r.x0 - mx, r.y0 - my, r.x1 + mx, r.y1 + my) & full
    return page, clip


def _real_evidence(evidence_id: str, src: dict, base: dict) -> Evidence:
    if src["kind"] == "cells":
        return Evidence(**base, kind="cells", sheet=src["sheet"], grid=src["grid"], highlight=tuple(src["highlight"]))
    _, clip = _region(src)
    bbox = None
    if src.get("rect"):
        x0, y0, x1, y1 = src["rect"]
        pad = 2.5
        bbox = _bbox_pct((x0 - pad - clip.x0, y0 - pad - clip.y0, x1 + pad - clip.x0, y1 + pad - clip.y0), (clip.width, clip.height))
    return Evidence(**base, kind="page", image_url=f"/api/evidence/{evidence_id}.png", page_size=(round(clip.width), round(clip.height)), bbox=bbox)


def _real_png(src: dict) -> bytes:
    page, clip = _region(src)
    dpi = min(150, int(MAX_PX / max(clip.width, clip.height) * 72))
    return page.get_pixmap(clip=clip, dpi=dpi).tobytes("png")


def clear_cache() -> None:
    render_png.cache_clear()
    _open.cache_clear()


# ---------------------------------------------------------------- both modes
def get_evidence(evidence_id: str) -> Evidence:
    src = pkg.evidence_source(evidence_id)
    if src is None:
        raise EvidenceNotFound(evidence_id)
    base = dict(id=evidence_id, source=src["source"], source_name=src.get("source_name") or pkg.SOURCE_NAMES[src["source"]], label=src["label"], locator=src["locator"], discrepant=src["discrepant"])
    if pkg.is_real():
        return _real_evidence(evidence_id, src, base)
    kind = PAGE_KINDS.get(src["source"])
    if kind:
        size = SIZES[kind]
        return Evidence(**base, kind="page", image_url=f"/api/evidence/{evidence_id}.png", page_size=size, bbox=_bbox_pct(VALUE_RECT[kind], size))
    sheet, grid, hl = _cells(src["locator"], src["label"])
    return Evidence(**base, kind="cells", sheet=sheet, grid=grid, highlight=hl)


def _cells(locator: str, label: str) -> tuple[str, list[list[str]], tuple[int, int, int, int]]:
    m = re.match(r"([^!]+)!([A-Z]+)(\d+)", locator)
    sheet = m.group(1) if m else "Sheet"
    row0 = int(m.group(3)) if m else 10
    cols = ["", "B", "C", "D", "E", "F", "G"]
    grid = [cols]
    for r in range(row0 - 2, row0 + 3):
        if r == row0:
            grid.append([str(r), "item", "…", "…", label, "…", "…"])
        else:
            grid.append([str(r)] + ["·"] * 6)
    return sheet, grid, (3, 1, 3, 6)


@lru_cache(maxsize=256)
def render_png(evidence_id: str) -> bytes:
    src = pkg.evidence_source(evidence_id)
    if src and pkg.is_real():
        if src["kind"] != "page":
            raise EvidenceNotFound(evidence_id)
        return _real_png(src)
    kind = PAGE_KINDS.get(src["source"]) if src else None
    if not kind:
        raise EvidenceNotFound(evidence_id)
    w, h = SIZES[kind]
    doc = pymupdf.open()
    page = doc.new_page(width=w, height=h)
    shape = page.new_shape()
    if kind == "schedule":
        for y in range(120, 800, 26):
            shape.draw_line((60, y), (535, y))
        for x in (60, 140, 300, 420, 535):
            shape.draw_line((x, 120), (x, 794))
    elif kind == "drawing":
        for x in range(0, w, 40):
            shape.draw_line((x, 0), (x, h))
        for y in range(0, h, 40):
            shape.draw_line((0, y), (w, y))
        shape.draw_rect(pymupdf.Rect(20, 20, w - 20, h - 20))
    else:
        shape.draw_rect(pymupdf.Rect(0, 0, w, 70))
        shape.finish(color=None, fill=(0, 0.4, 0.8))
        for y in range(120, 520, 32):
            shape.draw_line((80, y), (880, y))
    shape.finish(color=GREY, width=0.8)
    shape.commit()
    title = {"schedule": "SCHEDULE / REPORT PAGE", "drawing": "PLAN & PROFILE SHEET", "slide": "PATSC SLIDE"}[kind]
    page.insert_text((70 if kind != "slide" else 90, 50 if kind != "slide" else 45), f"{title} · synthetic demo page", fontsize=14, color=(0.3, 0.3, 0.35) if kind != "slide" else (1, 1, 1))
    page.insert_text((70, h - 30), src["locator"], fontsize=11, color=(0.45, 0.45, 0.5))
    x0, y0, x1, y1 = VALUE_RECT[kind]
    page.insert_text((x0 + 8, y1 - 8), src["label"], fontsize=13 if kind != "drawing" else 18, color=(0.1, 0.1, 0.12))
    png = page.get_pixmap(dpi=110).tobytes("png")
    doc.close()
    return png
