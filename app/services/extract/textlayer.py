"""Text access for PDF pages, with OCR for pages that have no text layer.

Every extractor and check reads PDF text through these functions instead of calling PyMuPDF directly.
A page with a usable text layer is read as printed. A page without one (a scan, or a sheet printed to
an image) is OCR'd with Tesseract (open source, run locally) and the recognised words come back in the
same page coordinates, so locators, evidence boxes and every rule work unchanged.

How a page is OCR'd:
1. render it in greyscale at OCR_DPI;
2. erase table ruling lines (long horizontal / vertical runs of dark pixels): schedules are ruled tables,
   and Tesseract otherwise reads the rules as "|", "[" and "1" and garbles the cells;
3. run Tesseract (page segmentation mode 6) and keep every word with its box and confidence;
4. repair the only OCR slips the checks are sensitive to, and only inside chainage-shaped tokens
   (O→0, l/I/|→1: "2l7+96O" → "217+960").
Results are cached on disk per file and page, so a re-run does not OCR again.

OCR is recorded: `ocr_pages()` lists every page read this way with its mean word confidence, the
pipeline reports it on the Coverage screen and in the run facts, and locators on those pages are marked
"OCR" so the officer checks the image. A value OCR cannot place in a region is never produced."""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pymupdf

from app.core.config import settings

_MIN_CHARS = 40  # fewer printed characters than this → treat the page as image-only
_RULE_PX = 80  # a dark run at least this long (at 300 dpi ≈ 7 mm) is a ruling line, not a character
_CHAINAGE_LIKE = re.compile(r"[^\w]*([\dOoIl|]{1,3}\+[\dOoIl|]{3})[^\w]*")
_PLUS_AS_4 = re.compile(r"(\d{2,3})4(\d{3})")  # "2314300": the "+" of 231+300 read as "4"
_SERIAL_SLIPS = {"l", "I", "i", "|", "]", "[", "}", "{", "!"}
_OCR_FIX = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "|": "1"})

_ocr: dict[tuple[str, int], list | None] = {}  # (file, page) → words in unrotated page space, or None
_ocr_log: dict[tuple[str, int], tuple[int, float]] = {}  # (file, page) → (characters, mean confidence)
_exe: str | None | bool = False  # False = not looked up yet


# ---------------------------------------------------------------- engine
def tesseract_cmd() -> str | None:
    """The tesseract executable: TESSERACT_CMD, PATH, or the default Windows install folders."""
    global _exe
    if _exe is not False:
        return _exe  # type: ignore[return-value]
    found = None
    for c in [settings.TESSERACT_CMD, shutil.which("tesseract") or "",
              r"C:\Program Files\Tesseract-OCR\tesseract.exe", str(Path.home() / r"AppData\Local\Programs\Tesseract-OCR\tesseract.exe")]:
        if c and Path(c).exists():
            found = c
            break
    _exe = found
    return found


def ocr_available() -> bool:
    return settings.OCR_ENABLED and tesseract_cmd() is not None


def engine_version() -> str:
    exe = tesseract_cmd()
    if not exe:
        return "not installed"
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20).stdout.split()
        return f"Tesseract {out[1].lstrip('v')}" if len(out) > 1 else "Tesseract"
    except Exception:  # noqa: BLE001
        return "Tesseract"


def reset() -> None:
    """Forget the in-memory OCR results and log (start of a pipeline run). The disk cache stays."""
    _ocr.clear()
    _ocr_log.clear()


def _despeckle(a: np.ndarray) -> np.ndarray:
    """3 x 3 median filter: removes scanner speckle, keeps 300-dpi strokes (several pixels wide)."""
    p = np.pad(a, 1, mode="edge")
    stack = np.stack([p[i:i + a.shape[0], j:j + a.shape[1]] for i in range(3) for j in range(3)])
    return np.median(stack, axis=0).astype(np.uint8)


def _erase_rules(a: np.ndarray) -> np.ndarray:
    """White out long horizontal and vertical runs of dark pixels (table rules), plus a 1 px halo."""
    dark = a < 160

    def runs(m: np.ndarray) -> np.ndarray:
        out = np.zeros_like(m)
        for i in np.where(m.sum(1) >= _RULE_PX)[0]:
            d = np.diff(np.concatenate(([0], m[i].astype(np.int8), [0])))
            for s, e in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
                if e - s >= _RULE_PX:
                    out[i, s:e] = True
        return out

    mask = runs(dark) | runs(dark.T.copy()).T
    halo = mask.copy()
    halo[1:] |= mask[:-1]
    halo[:-1] |= mask[1:]
    halo[:, 1:] |= mask[:, :-1]
    halo[:, :-1] |= mask[:, 1:]
    out = a.copy()
    out[halo] = 255
    return out


def _fix(token: str) -> str:
    m = _CHAINAGE_LIKE.fullmatch(token)
    if m:
        return m.group(1).translate(_OCR_FIX)  # also drops stray marks around it ("=234+680", "~—-241+770")
    return {"xX": "x", "Xx": "x", "×": "x"}.get(token, token)


def _fix_row(line: list[list]) -> None:
    """Repairs that need the row: a table row starts with a serial number, then a chainage."""
    if len(line) < 2:
        return
    for a, b in zip(line, line[1:]):  # "l x 20.0" / "| x 3.0": a lone 1 before the span "x"
        if a[4] in _SERIAL_SLIPS and b[4] in ("x", "X"):
            a[4] = "1"
    first, second = line[0], line[1]
    if first[4] in _SERIAL_SLIPS and (re.fullmatch(r"\d{1,3}\+\d{3}", second[4]) or _PLUS_AS_4.fullmatch(second[4])):
        first[4] = "1"
    if re.fullmatch(r"\d{1,3}\.?", first[4]):
        m = _PLUS_AS_4.fullmatch(second[4])
        if m:
            second[4] = f"{m.group(1)}+{m.group(2)}"


def ocr_image(gray: np.ndarray, dpi: int) -> list[list]:
    """Tesseract on a greyscale image → [x0, y0, x1, y1, text, block, line, word, conf] in points (72/inch)."""
    exe = tesseract_cmd()
    med = _despeckle(gray)
    noisy = float(np.mean(np.abs(gray.astype(np.int16) - med))) > 1.8  # clean scans lose detail if filtered
    img = _erase_rules(med if noisy else gray)
    with tempfile.TemporaryDirectory() as tmp:
        png = Path(tmp) / "page.png"
        pymupdf.Pixmap(pymupdf.csGRAY, img.shape[1], img.shape[0], img.tobytes(), 0).save(png)
        cmd = [exe, str(png), "stdout", "-l", settings.OCR_LANGUAGE, "--psm", "6", "--dpi", str(dpi)]
        if settings.TESSDATA_DIR:
            cmd += ["--tessdata-dir", settings.TESSDATA_DIR]
        tsv = subprocess.run(cmd + ["tsv"], capture_output=True, text=True, encoding="utf-8", timeout=180).stdout
    k = 72.0 / dpi
    words = []
    for line in tsv.splitlines()[1:]:
        c = line.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        left, top, w, h, conf = int(c[6]), int(c[7]), int(c[8]), int(c[9]), float(c[10])
        words.append([left * k, top * k, (left + w) * k, (top + h) * k, _fix(c[11].strip()),
                      int(c[2]), int(c[3]) * 1000 + int(c[4]), int(c[5]), conf])
    for line in _lines(words):
        _fix_row(line)
    return words


def _cache_file(page: pymupdf.Page) -> Path:
    p = Path(page.parent.name)
    st = p.stat() if p.exists() else None
    sig = f"{p.resolve() if p.exists() else p}|{st.st_size if st else 0}|{st.st_mtime_ns if st else 0}|{settings.OCR_DPI}|{settings.OCR_LANGUAGE}|v7"
    return settings.RUNTIME_DIR / "cache" / "ocr" / f"{hashlib.sha1(sig.encode()).hexdigest()[:16]}_{page.number}.json"


def _ocr_words(page: pymupdf.Page) -> list | None:
    """Words of an image-only page in unrotated page space (as PyMuPDF reports text), or None."""
    k = (page.parent.name, page.number)
    if k in _ocr:
        return _ocr[k]
    words = None
    if ocr_available() and len(page.get_text().strip()) < _MIN_CHARS:
        cache = _cache_file(page)
        try:
            if cache.exists():
                words = json.loads(cache.read_text(encoding="utf-8"))
            else:
                pix = page.get_pixmap(dpi=settings.OCR_DPI, colorspace=pymupdf.csGRAY)  # displayed (rotated) page
                gray = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.stride)[:, :pix.w]
                words = ocr_image(gray, settings.OCR_DPI)
                if page.rotation:
                    m = page.derotation_matrix
                    for w in words:
                        r = pymupdf.Rect(w[:4]) * m
                        w[:4] = [r.x0, r.y0, r.x1, r.y1]
                cache.parent.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(words), encoding="utf-8")
        except Exception:  # noqa: BLE001 - OCR failure must never stop a run; the page stays unread
            words = None
        if words:  # an uncertain number is left unread (no value), never trusted as a value
            words = [w[:4] + [f"?{w[4]}"] + w[5:] if w[8] < settings.OCR_MIN_DIGIT_CONF and any(ch.isdigit() for ch in w[4]) else w
                     for w in words]
        if words is not None and sum(len(w[4]) for w in words) < _MIN_CHARS:
            words = None  # blank or pure graphics: nothing worth reading
        if words:
            _ocr_log[k] = (sum(len(w[4]) + 1 for w in words), round(sum(w[8] for w in words) / len(words), 1))
    _ocr[k] = words
    return words


# ---------------------------------------------------------------- PyMuPDF-shaped accessors
def is_ocr(page: pymupdf.Page) -> bool:
    return _ocr_words(page) is not None


def _lines(words: list) -> list[list]:
    out: dict[tuple[int, int], list] = {}
    for w in words:
        out.setdefault((w[5], w[6]), []).append(w)
    return [sorted(ws, key=lambda w: w[7]) for ws in out.values()]


def text(page: pymupdf.Page) -> str:
    ws = _ocr_words(page)
    if ws is None:
        return page.get_text()
    return "\n".join(" ".join(w[4] for w in line) for line in _lines(ws)) + "\n"


def words(page: pymupdf.Page) -> list:
    ws = _ocr_words(page)
    if ws is None:
        return page.get_text("words")
    return [tuple(w[:8]) for w in ws]


def blocks(page: pymupdf.Page) -> dict:
    ws = _ocr_words(page)
    if ws is None:
        return page.get_text("dict")
    out: dict[int, list] = {}
    for line in _lines(ws):
        bbox = (min(w[0] for w in line), min(w[1] for w in line), max(w[2] for w in line), max(w[3] for w in line))
        out.setdefault(line[0][5], []).append({"bbox": bbox, "spans": [{"text": " ".join(w[4] for w in line), "bbox": bbox}]})
    return {"blocks": [{"type": 0, "lines": lines} for _, lines in sorted(out.items())]}


def enclosing_block(page: pymupdf.Page, rect) -> pymupdf.Rect:
    """The text block (paragraph or list item) around a search hit, so a highlight covers the whole statement
    rather than its first words. Falls back to the hit itself."""
    r = pymupdf.Rect(rect)
    for b in blocks(page).get("blocks", []):
        if b.get("type", 0) != 0 or not b.get("lines"):
            continue
        bb = pymupdf.Rect(b["lines"][0]["bbox"])
        for ln in b["lines"]:
            bb |= pymupdf.Rect(ln["bbox"])
        if bb.intersects(r) and bb.height < 0.4 * page.rect.height:
            return bb | r
    return r


def search(page: pymupdf.Page, needle: str) -> list[pymupdf.Rect]:
    """Case-insensitive, within one OCR line (as PyMuPDF's search_for, which callers re-check)."""
    ws = _ocr_words(page)
    if ws is None:
        return page.search_for(needle)
    hits = []
    n = needle.lower()
    for line in _lines(ws):
        s, spans = "", []
        for w in line:
            if s:
                s += " "
            spans.append((len(s), len(s) + len(w[4]), w))
            s += w[4]
        i = s.lower().find(n)
        while i >= 0:
            sel = [w for a, b, w in spans if a < i + len(n) and b > i]
            hits.append(pymupdf.Rect(min(w[0] for w in sel), min(w[1] for w in sel), max(w[2] for w in sel), max(w[3] for w in sel)))
            i = s.lower().find(n, i + 1)
    return hits


def textbox(page: pymupdf.Page, rect) -> str:
    ws = _ocr_words(page)
    if ws is None:
        return page.get_textbox(rect)
    r = pymupdf.Rect(rect)
    return " ".join(w[4] for line in _lines(ws) for w in line if r.contains(pymupdf.Point((w[0] + w[2]) / 2, (w[1] + w[3]) / 2)))


# ---------------------------------------------------------------- reporting
def was_ocr(rel: str, page: int | None) -> bool:
    """True when page `page` of the package file `rel` (path relative to the package root) was read by OCR."""
    if page is None:
        return False
    return any(p == page and Path(f).as_posix().endswith(rel) for (f, p) in _ocr_log)


def ocr_pages() -> list[tuple[str, int, int, float]]:
    """(file path, 0-based page, characters recognised, mean word confidence) for every page OCR'd since reset()."""
    return [(f, p, n, c) for (f, p), (n, c) in sorted(_ocr_log.items())]
