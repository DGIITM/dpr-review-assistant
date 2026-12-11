"""Package inventory: every file in DATA_DIR with its type, size, text layer and content hash."""
import hashlib
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import pymupdf

from app.services.extract import textlayer
from pptx import Presentation

KINDS = {".pdf": "PDF", ".xlsx": "XLSX", ".xlsm": "XLSX", ".pptx": "PPTX", ".kmz": "KMZ", ".kml": "KML", ".docx": "DOCX"}


@dataclass
class FileInfo:
    path: Path
    rel: str
    name: str
    type: str
    units: int  # pages / sheets / slides
    unit_name: str
    text_layer: str  # Yes | Partial | No
    hash: str
    status: str  # read | partial | unreadable
    note: str = ""

    def as_package_file(self) -> dict:
        size = f"{self.units} {self.unit_name}" if self.units else "—"
        return {"name": self.name, "type": self.type, "size": size, "text_layer": self.text_layer, "hash": self.hash, "status": self.status, "note": self.note}


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:6]


def _pdf(path: Path) -> tuple[int, str, str]:
    doc = pymupdf.open(path)
    n = doc.page_count
    sample = sorted({0, 1, n // 2, n - 1} & set(range(n)))
    with_text = sum(1 for i in sample if len(doc[i].get_text().strip()) > 40)
    doc.close()
    layer = "Yes" if with_text == len(sample) else ("No" if with_text == 0 else "Partial")
    if layer != "Yes" and textlayer.ocr_available():
        return n, f"{layer} · OCR", ""  # image-only pages are read through OCR (textlayer), and listed on Coverage
    note = "" if layer == "Yes" else "Some sampled pages have no text layer (image only); those pages are not read (OCR is off)"
    return n, layer, note


def inventory(root: Path) -> list[FileInfo]:
    out = []
    for p in sorted(root.rglob("*")):
        if not p.is_file() or p.name.startswith(("~$", ".")):
            continue
        kind = KINDS.get(p.suffix.lower(), p.suffix.upper().lstrip(".") or "FILE")
        units, unit_name, layer, status, note = 0, "", "No", "read", ""
        try:
            if kind == "PDF":
                units, layer, note = _pdf(p)
                unit_name = "pp"
                status = "read" if layer == "Yes" or layer.endswith("OCR") else "partial"
            elif kind == "XLSX":
                wb = openpyxl.load_workbook(p, read_only=True)
                units, unit_name, layer = len(wb.sheetnames), "sheets", "Yes"
                wb.close()
            elif kind == "PPTX":
                units, unit_name, layer = len(Presentation(str(p)).slides), "slides", "Yes"
            else:
                status, note = "partial", "Inventoried only; this file type is not read by the checks"
        except Exception as exc:  # a file we cannot open is reported, never skipped silently
            status, note = "unreadable", f"Could not open: {type(exc).__name__}"
        out.append(FileInfo(path=p, rel=p.relative_to(root).as_posix(), name=p.name, type=kind, units=units, unit_name=unit_name,
                            text_layer=layer, hash=_sha(p), status=status, note=note))
    return out


def find(files: list[FileInfo], *needles: str, ext: str | None = None) -> FileInfo | None:
    """First file whose name contains all needles (case-insensitive)."""
    for f in files:
        n = f.name.lower()
        if all(x.lower() in n for x in needles) and (ext is None or f.path.suffix.lower() == ext):
            return f
    return None
