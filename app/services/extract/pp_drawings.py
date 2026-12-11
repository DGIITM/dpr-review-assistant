"""Plan & profile drawings: structure callouts printed as stacked lines in one text block,
    TYPE: MNB / CHAINAGE: 31+240 / SPAN: 2X8m
A block can hold several callouts; each TYPE line starts a new one. Sheets overlap, so the same
callout can appear on two sheets: those are merged into one fact with every sheet kept."""
import re
from pathlib import Path

import pymupdf

from app.services.extract import textlayer
from app.services.extract.base import Fact, Failure, Loc, union
from app.services.extract.normalise import CLASS_LABEL, fmt_ch, parse_chainage, parse_span, same_span, structure_class

_FIELD = re.compile(r"^\s*(TYPE|CHAINAGE|SPAN)\s*[:\-]?\s*(.*)$", re.I)


def _callouts(page: pymupdf.Page) -> list[dict]:
    mat = page.rotation_matrix
    out = []
    for b in textlayer.blocks(page)["blocks"]:
        cur = None
        for line in b.get("lines", []):
            text = "".join(s["text"] for s in line["spans"]).strip()
            m = _FIELD.match(text)
            if not m:
                continue
            key, val = m.group(1).upper(), m.group(2).strip()
            r = pymupdf.Rect(line["bbox"]) * mat
            if key == "TYPE":
                cur = {"type": val, "rects": [tuple(r)]}
                out.append(cur)
            elif cur is not None and key.lower() not in cur:
                cur[key.lower()] = val
                cur["rects"].append(tuple(r))
    return [c for c in out if c["type"]]


def extract(path: Path, rel: str, progress=None) -> tuple[list[Fact], list[Failure], int]:
    doc = pymupdf.open(path)
    facts: list[Fact] = []
    failures: list[Failure] = []
    for pno in range(doc.page_count):
        for c in _callouts(doc[pno]):
            cls = structure_class(c["type"])
            ch = parse_chainage(c.get("chainage"))
            where = f"P&P sheet {pno + 1}"
            if not cls:
                failures.append(Failure(rel, f"Callout type '{c['type'][:30]}' not recognised", where))
                continue
            if ch is None:
                failures.append(Failure(rel, f"{CLASS_LABEL[cls]} callout without a readable chainage (clipped at sheet edge?)", where))
                continue
            loc = Loc(text=f"{where} · {c['type'].strip()} @ {fmt_ch(ch)}", file=rel, page=pno, rect=union(c["rects"]))
            span = parse_span(c.get("span"))
            dup = next((f for f in facts if f.cls == cls and f.ch == ch and (same_span(f.span, span) or not (f.span or span))), None)
            if dup:
                dup.extra_locs.append(loc)
                continue
            facts.append(Fact(source="D", cls=cls, ch=ch, span=span, attrs={"type_printed": c["type"].strip()}, loc=loc))
        if progress:
            progress((pno + 1) / doc.page_count)
    n = doc.page_count
    doc.close()
    return facts, failures, n
