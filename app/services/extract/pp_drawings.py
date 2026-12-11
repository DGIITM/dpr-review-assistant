"""Plan & profile drawings: structure callouts printed as stacked lines in one text block,
    TYPE: MNB / CHAINAGE: 31+240 / SPAN: 2X8m
A block can hold several callouts; each TYPE line starts a new one. Sheets overlap, so the same
callout can appear on two sheets: those are merged into one fact with every sheet kept.

A callout cut off at the sheet edge ("CHAINAGE: 121+", "TYPE: BO") is matched to the complete callout on
a neighbouring (overlapping) sheet when exactly one complete callout there is consistent with every
printed fragment; otherwise it is reported as an extraction failure, never guessed."""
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


def _compact(v: str | None) -> str:
    return (v or "").upper().replace(" ", "")


def _resolve_clipped(pno: int, c: dict, cls: str | None, facts: list[Fact], failures: list[Failure], rel: str) -> None:
    where = f"P&P sheet {pno + 1}"
    t, ch_txt, sp = _compact(c["type"]), _compact(c.get("chainage")), _compact(c.get("span"))
    cands = [f for f in facts
             if any(l.page in (pno - 1, pno + 1) for l in [f.loc] + f.extra_locs if l)
             and (f.cls == cls if cls else _compact(f.attrs.get("type_printed")).startswith(t))
             and fmt_ch(f.ch).startswith(ch_txt) and getattr(f, "printed_span", "").startswith(sp)]
    if len(cands) == 1:
        f = cands[0]
        f.extra_locs.append(Loc(text=f"{where} · {c['type'].strip()} (cut at sheet edge; complete on the next sheet)", file=rel, page=pno, rect=union(c["rects"])))
        return
    what = CLASS_LABEL[cls] + " callout" if cls else f"Callout type '{c['type'][:30]}'"
    why = "no complete callout on the neighbouring sheets matches it" if not cands else f"{len(cands)} complete callouts on the neighbouring sheets could match it"
    failures.append(Failure(rel, f"{what} cut off at the sheet edge; {why}", where))


def extract(path: Path, rel: str, progress=None) -> tuple[list[Fact], list[Failure], int]:
    doc = pymupdf.open(path)
    facts: list[Fact] = []
    failures: list[Failure] = []
    partial: list[tuple[int, dict, str | None]] = []  # clipped callouts, resolved after every sheet is read
    for pno in range(doc.page_count):
        for c in _callouts(doc[pno]):
            cls = structure_class(c["type"])
            ch = parse_chainage(c.get("chainage"))
            if not cls or ch is None:
                partial.append((pno, c, cls))
                continue
            where = f"P&P sheet {pno + 1}"
            loc = Loc(text=f"{where} · {c['type'].strip()} @ {fmt_ch(ch)}", file=rel, page=pno, rect=union(c["rects"]))
            span = parse_span(c.get("span"))
            dup = next((f for f in facts if f.cls == cls and f.ch == ch and (same_span(f.span, span) or not (f.span or span))), None)
            if dup:
                dup.extra_locs.append(loc)
                continue
            facts.append(Fact(source="D", cls=cls, ch=ch, span=span, attrs={"type_printed": c["type"].strip()}, loc=loc))
            facts[-1].printed_span = _compact(c.get("span"))  # type: ignore[attr-defined]
        if progress:
            progress((pno + 1) / doc.page_count)
    for pno, c, cls in partial:
        _resolve_clipped(pno, c, cls, facts, failures, rel)
    n = doc.page_count
    doc.close()
    return facts, failures, n
