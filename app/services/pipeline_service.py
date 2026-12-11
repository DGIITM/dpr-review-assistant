"""Real-mode analysis: package files → facts → matched assets → checks → one analysis document.

The document has exactly the shape of the synthetic fixture (app/fixtures/mock/demo_package.json),
so everything above package_service is identical in both modes. It is written to
runtime/analysis/ together with an evidence index (gitignored: it holds package values)."""
import json
import re
import time
from collections import Counter
from pathlib import Path
from typing import Callable

import yaml

from app.core.config import settings
from app.services import ingest_service, match_service, request_service
from app.services.checks import irc_sp84, r01_attributes as r01, r02_counts as r02, r03_speed as r03, r04_completeness as r04, r06_hygiene as r06
from app.services.extract import cost_estimate, curve_report, kmz_alignment, patsc_ppt, pp_drawings, sched_a, sched_b, sched_d, textlayer
from app.services.extract.base import Fact, Failure, Loc
from app.services.extract.normalise import CLASS_LABEL, fmt_ch, span_text

EXTRACTOR_VERSION = "0.2.0"
CLASS_ORDER = ["MJB", "MNB", "CSY", "FLY", "VUP", "LVUP", "SVUP", "PUP", "FOB", "ROB", "BOX", "HPC"]
SOURCE_NAME = {"S": "Schedule B", "D": "P&P drawing", "P": "PATSC deck", "E": "Cost estimate", "C": "Curve report", "M": "Main report"}
Progress = Callable[[str, str, int], None]  # (file name, state, pct)


# ---------------------------------------------------------------- stable ids
class IdMap:
    """Readable ids that stay the same across re-runs of the same package."""

    def __init__(self, path: Path):
        self.path = path
        self.d = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"obs": {}, "match": {}}

    def obs(self, key: str) -> str:
        return self.d["obs"].setdefault(key, f"OBS-{len(self.d['obs']) + 1:03d}")

    def match(self, key: str) -> str:
        return self.d["match"].setdefault(key, f"M-{len(self.d['match']) + 1:02d}")

    def save(self) -> None:
        self.path.write_text(json.dumps(self.d, indent=1), encoding="utf-8")


class EvidenceIndex:
    def __init__(self):
        self.items: dict[str, dict] = {}

    def add(self, eid: str, source: str, loc: Loc, label: str, discrepant: bool = False, source_name: str | None = None) -> dict:
        if loc.kind == "page" and textlayer.was_ocr(loc.file, loc.page) and not loc.text.endswith("· OCR"):
            loc.text = f"{loc.text} · OCR"  # the officer should check the image, not trust recognised text blindly
        self.items[eid] = {"source": source, "source_name": source_name or SOURCE_NAME[source], "label": label, "locator": loc.text,
                           "discrepant": discrepant, "kind": loc.kind, "file": loc.file, "page": loc.page, "rect": loc.rect,
                           "sheet": loc.sheet, "grid": loc.grid, "highlight": loc.highlight, "ocr": loc.text.endswith("· OCR")}
        return {"text": loc.text, "evidence_id": eid}


# ---------------------------------------------------------------- helpers
def _alignment(files, project: dict, failures: list[Failure]):
    """Alignment KMZ chainage markers: extent, continuity and length against the design extent (housekeeping),
    plus positions for the corridor assets. Returns ((Alignment, summary) | None, housekeeping items)."""
    fi = next((f for f in files if f.type in ("KMZ", "KML")), None)
    if not fi:
        return None, []
    try:
        al = kmz_alignment.extract(fi.path) if fi.type == "KMZ" else None
    except Exception as exc:  # noqa: BLE001
        failures.append(Failure(fi.rel, f"Alignment file could not be read: {type(exc).__name__}", fi.name))
        return None, []
    if not al:
        return None, []
    fi.status, fi.note = "read", ""
    d0, d1 = project["design_from"], project["design_to"]
    design_len = round((d1 - d0) * 1000, 1)
    hk = []
    where = f"{fi.name} · chainage markers"
    if abs(al.start - d0) * 1000 > 20 or abs(al.end - d1) * 1000 > 20:
        hk.append((f"The alignment KMZ's chainage markers run {fmt_ch(al.start)} to {fmt_ch(al.end)}; Schedule B's design extent is {fmt_ch(d0)} to {fmt_ch(d1)}.", where))
    for a, b in al.gaps:
        hk.append((f"The alignment KMZ has no chainage marker between {fmt_ch(a)} and {fmt_ch(b)} (markers are every {al.interval_m:g} m elsewhere).", where))
    covered = (al.end - al.start) * 1000
    if covered and abs(al.length_m - covered) / covered > 0.01:
        hk.append((f"Along its chainage markers the alignment KMZ measures {al.length_m / 1000:.3f} km for a chainage difference of {covered / 1000:.3f} km "
                   f"({(al.length_m - covered) / covered:+.1%}).", where))
    agrees = not hk
    note = (f"{len(al.markers)} markers every {al.interval_m:g} m, {fmt_ch(al.start)} to {fmt_ch(al.end)}; "
            + ("agrees with Schedule B's design extent and chainage length" if agrees else "see housekeeping"))
    summary = {"file": fi.name, "markers": len(al.markers), "interval_m": al.interval_m, "start": al.start, "end": al.end,
               "length_m": al.length_m, "design_length_m": design_len, "agrees": agrees, "note": note}
    return (al, summary), hk


def _ocr_fact(root: Path) -> str:
    if not textlayer.ocr_available():
        return "off (Tesseract not found): image-only pages are reported, not read"
    n = len(textlayer.ocr_pages())
    return f"{textlayer.engine_version()} (local, {settings.OCR_LANGUAGE}, {settings.OCR_DPI} dpi, table rules removed) · {n} page{'s' if n != 1 else ''} without a text layer read by OCR"


def _label(cls: str) -> str:
    return CLASS_LABEL.get(cls, cls)


def _fact_value(f: Fact) -> str:
    return span_text(f.span)


def _sheet_ranges(facts: list[Fact]) -> dict[int, tuple[float, float]]:
    """Chainage range each drawing sheet covers, from the callouts read on it."""
    r: dict[int, list[float]] = {}
    for f in facts:
        for loc in [f.loc] + f.extra_locs:
            if loc and loc.page is not None and f.ch is not None:
                r.setdefault(loc.page, []).append(f.ch)
    return {p: (min(v) - 0.3, max(v) + 0.3) for p, v in r.items()}


def _unreadable_near(cls: str, ch: float, failures: list[Failure], ranges: dict[int, tuple[float, float]]) -> str | None:
    for fl in failures:
        m = re.search(r"sheet (\d+)", fl.locator)
        if m and _label(cls).lower() in fl.reason.lower():
            lo, hi = ranges.get(int(m.group(1)) - 1, (None, None))
            if lo is not None and lo <= ch <= hi:
                return fl.locator
    return None


# ---------------------------------------------------------------- observations
def _compare_obs(oid_fn: Callable[[], str], a: match_service.Asset, facts: dict[str, Fact], ev: EvidenceIndex, *, missing: dict[str, str],
                 basis: str, link: match_service.Link | None = None) -> dict | None:
    dis = r01.disagreements(facts)
    if not dis:
        return None
    oid = oid_fn()  # ids are only taken by observations that exist, so numbering has no gaps
    attrs = [k for k in r01.ATTRS if k in dis]
    primary = attrs[0]
    odd = set().union(*(r01.odd_ones(facts, k) for k in attrs))
    s_ch = facts["S"].ch if "S" in facts else a.ch
    rows = []
    shown = [s for s in "SDPE" if s in facts and (primary in ("span", "chainage", "class") or facts[s].attrs.get(primary))]
    for i, src in enumerate(shown):
        f = facts[src]
        if primary == "class":
            val = _label(f.cls)
        elif primary in ("span", "chainage"):
            val = _fact_value(f)
        else:
            val = str(f.attrs.get(primary))
        loc = ev.add(f"{oid}.r{i}", src, f.loc, f"{_label(a.cls)} @ {r01.chainage_text(f)} · {val}", discrepant=src in odd)
        row = {"source": src, "value": val, "remark": r01.remark(f), "locator": loc, "discrepant": src in odd}
        if f.ch is not None and (abs(f.ch - s_ch) * 1000 > settings.MATCH_EXACT_M or f.system != "design"):
            row["chainage_text"] = r01.chainage_text(f)
        rows.append(row)
    for src, where in missing.items():
        rows.append({"source": src, "value": "not found at this chainage", "remark": "", "locator": {"text": f"(searched) {where}"}})
    sev, sev_basis = r01.severity(attrs)
    triggers = sum(len(p) for p in dis.values())
    exact_n = len(facts) if link is None else 1
    match_items = [{"mark": "yes", "text": f"Same structure class ({_label(a.cls)})"}]
    if link is None:
        match_items.append({"mark": "yes", "text": f"Same design chainage (exact) in {exact_n} documents"})
    else:
        match_items.append({"mark": "partial", "text": f"Chainage not identical: {link.reason}; officer confirmed same structure"})
    match_items.append({"mark": "no", "text": "Span arrangement NOT used for identity"})
    o = {
        "id": oid, "kind": "compare", "severity": sev, "severity_basis": sev_basis, "asset": _label(a.cls), "asset_type": a.cls,
        "chainage": s_ch, "title": r01.title(attrs), "family": "Cross-source", "sources": [r["source"] for r in rows],
        "summary": r01.summary(facts, primary), "triggers_grouped": triggers if triggers > 1 else None, "match_basis": basis,
        "attribute": r01.ATTRS[primary][0], "rule_id": "R-01", "rows": rows, "match_items": match_items,
        "requirement": "Cross-document consistency of the technical schedule (Schedule B) with the drawings, PATSC deck and estimate.",
        "requirement_source": "No code clause applies; none cited. Criteria pack R-01.",
        "request_template": r01.request_line(a.cls, s_ch, attrs, r01.stated_line(rows, SOURCE_NAME)),
    }
    if link:
        o.update(origin="officer_confirmed_match", related_match=link.match_id, show_when={"match": link.match_id, "decision": "same"})
    return o


COUNT_NAMES = {"S_sum": ("S", "Schedule B summary"), "S_list": ("S", "Schedule B lists"), "P_sum": ("P", "PATSC summary"),
               "P_list": ("P", "PATSC tables"), "D": ("D", "Drawings"), "E": ("E", "Estimate")}


def _count_obs(oid: str, cls: str, row: dict, ev: EvidenceIndex) -> dict:
    record = [k for k in r02.RECORD if k in row]
    groups: list[list[str]] = []
    for k in record:
        g = next((g for g in groups if row[g[0]][0] == row[k][0]), None)
        g.append(k) if g else groups.append([k])
    groups.sort(key=len, reverse=True)
    odd = {k for g in groups[1:] for k in g} if len(groups[0]) > len(groups[1]) else {k for g in groups if "S_sum" not in g for k in g}
    rows = []
    for i, k in enumerate(k for k in COUNT_NAMES if k in row):
        n, loc, remark = row[k]
        src, name = COUNT_NAMES[k]
        locator = ev.add(f"{oid}.r{i}", src, loc, f"{r02.label(cls)}: {n} ({name})", discrepant=k in odd) if loc else {"text": name}
        rows.append({"source": src, "value": f"{n}", "remark": remark,
                     "locator": locator, "discrepant": k in odd})
    summary = " ≠ ".join(" = ".join(f"{COUNT_NAMES[k][1]} {row[k][0]}" for k in g) for g in groups)
    plural = r02.label(cls).lower() + ("es" if r02.label(cls).endswith("s") else "s")
    vals = ", ".join(f"{COUNT_NAMES[k][1]} {row[k][0]}" for k in record)
    return {
        "id": oid, "kind": "compare", "severity": "major", "severity_basis": "number of structures differs between documents: affects scope and quantities",
        "asset": f"{r02.label(cls)}s count" if not r02.label(cls).endswith("s") else f"{r02.label(cls)}es count", "asset_type": cls,
        "chainage": None, "chainage_text": "Corridor", "title": f"Count of {plural} differs", "family": "Count",
        "sources": sorted({r["source"] for r in rows}, key="SDPE".index), "summary": summary, "triggers_grouped": None,
        "match_basis": "class totals as each document states or lists them; no per-asset matching", "attribute": "Count", "rule_id": "R-02",
        "rows": rows, "match_items": [{"mark": "yes", "text": f"Same structure class ({r02.label(cls)})"},
                                      {"mark": "na", "text": "Counts are compared as stated; drawing and estimate counts are context only"}],
        "requirement": "Structure counts agree between the Schedule B summary, its own lists and the PATSC deck.",
        "requirement_source": "No code clause applies; none cited. Criteria pack R-02.",
        "request_template": f"The documents state different numbers of {plural} ({vals}). Please provide the governing list of {plural} "
                            "with design chainages, and revise the summary or list that does not match it.",
    }


def _omission_obs(oid: str, a: match_service.Asset, srcs: list[str], ev: EvidenceIndex, *, searched: str, link: match_service.Link | None) -> dict:
    s = a.members["S"]
    names = " and ".join(SOURCE_NAME[x] for x in srcs)
    loc = ev.add(f"{oid}.r0", "S", s.loc, f"{_label(a.cls)} @ {r01.chainage_text(s)} · {_fact_value(s)}")
    rows = [{"source": "S", "value": _fact_value(s), "remark": r01.remark(s), "locator": loc}]
    for x in srcs:
        rows.append({"source": x, "value": "not found at this chainage", "remark": "", "locator": {"text": f"(searched) {searched}"}})
    o = {
        "id": oid, "kind": "gap", "severity": "major", "severity_basis": "structure listed in Schedule B is not shown in another document: scope to be confirmed",
        "asset": _label(a.cls), "asset_type": a.cls, "chainage": s.ch, "title": f"Not found in the {names.lower()}", "family": "Cross-source",
        "sources": ["S"] + srcs, "summary": f"Schedule B lists it; {names} {'does' if len(srcs) == 1 else 'do'} not show it at this chainage",
        "match_basis": "Schedule B row; no structure of this class at this chainage in the other document",
        "rule_id": "R-01", "rows": rows,
        "gap": {"gap_type": "candidate_omission", "item": f"{_label(a.cls)} at Ch {r01.chainage_text(s)}", "referenced_by": s.loc.text,
                "searched": searched, "action": f"Ask the consultant to show it in the {names.lower()} or confirm it is not required"},
        "requirement": "Every structure in Schedule B appears in the drawings, PATSC deck and estimate.",
        "requirement_source": "No code clause applies; none cited. Criteria pack R-01.",
    }
    if link:
        o.update(origin="officer_confirmed_match", related_match=link.match_id, show_when={"match": link.match_id, "decision": "different"})
    return o


def _extra_obs(oid: str, a: match_service.Asset, ev: EvidenceIndex) -> dict:
    src = next(s for s in "DPE" if s in a.members)
    f = a.members[src]
    rows = []
    for i, x in enumerate(s for s in "DPE" if s in a.members):
        g = a.members[x]
        rows.append({"source": x, "value": _fact_value(g), "remark": r01.remark(g),
                     "locator": ev.add(f"{oid}.r{i}", x, g.loc, f"{_label(a.cls)} @ {fmt_ch(g.ch)} · {_fact_value(g)}")})
    rows.insert(0, {"source": "S", "value": "not found at this chainage", "remark": "", "locator": {"text": "(searched) Schedule B structure tables §7"}})
    names = " and ".join(SOURCE_NAME[x] for x in a.members)
    return {
        "id": oid, "kind": "gap", "severity": "major", "severity_basis": "structure shown in other documents is absent from the Schedule B list: scope to be confirmed",
        "asset": _label(a.cls), "asset_type": a.cls, "chainage": f.ch, "title": "Not listed in Schedule B", "family": "Cross-source",
        "sources": ["S"] + list(a.members), "summary": f"{names} show{'' if len(a.members) > 1 else 's'} it; Schedule B does not list it",
        "match_basis": f"no Schedule B {_label(a.cls).lower()} within ±{settings.MATCH_TOLERANCE_M:g} m", "rule_id": "R-01", "rows": rows,
        "gap": {"gap_type": "candidate_omission", "item": f"{_label(a.cls)} at Ch {fmt_ch(f.ch)}", "referenced_by": f.loc.text,
                "searched": "Schedule B structure tables §7.2–7.6", "action": "Ask the consultant to add it to Schedule B or confirm it is not part of the scope"},
        "requirement": "Schedule B lists every structure the drawings and estimate provide for.",
        "requirement_source": "No code clause applies; none cited. Criteria pack R-01.",
        "request_template": f"The {names.replace(' and ', ' and the ')} show{'' if len(a.members) > 1 else 's'} a {_label(a.cls).lower()} at Ch {fmt_ch(f.ch)} "
                            f"({_fact_value(f)}), but Schedule B does not list one within ±{settings.MATCH_TOLERANCE_M:g} m. "
                            "Please add it to Schedule B, or confirm that it is not part of the scope and remove it from the other documents.",
    }


def _speed_obs(oid: str, g: list, sd: sched_d.SchedD, default: int, rmin: dict, ktab: dict, ev: EvidenceIndex,
               declared_loc: Loc | None) -> dict:
    f0 = g[0]
    horiz = f0.kind == "horizontal"
    title, where = r03.describe(g)
    chs = [f.curve.start if horiz else f.curve.pvi for f in g] + ([f.curve.end for f in g] if horiz else [])
    window = (round(min(chs) - 0.6, 3), round(max(chs) + 0.6, 3))
    curves = []
    for i, f in enumerate(g):
        c = f.curve
        loc = ev.add(f"{oid}.c{i}", "C", c.loc, (f"{c.id} · R {c.radius:g} m" if horiz else f"{c.id} · {c.kind} K {c.k:g}") + f" · V {c.v}",
                     discrepant=f.severity == "major")
        if horiz:
            curves.append({"id": c.id, "locator": loc, "v_tagged": c.v, "start": c.start, "end": c.end, "radius_m": c.radius,
                           "r_min_tagged_m": c.r_min or rmin.get(c.v), "r_min_required_m": rmin.get(f.required)})
        else:
            curves.append({"id": c.id, "locator": loc, "v_tagged": c.v, "pvi": c.pvi, "crest_sag": c.kind, "k_value": c.k,
                           "k_required": ktab.get(f.required, {}).get(c.kind)})
    ref_loc = sd.vertical_loc if (not horiz and "declares the vertical profile" in f0.basis and sd.vertical_loc) else sd.table_loc
    ref_label = (f"vertical profile ≥ {sd.vertical_min_speed} km/h" if ref_loc is sd.vertical_loc else
                 f"not inside any Annex II section → {f0.required} km/h")
    schedule_ref = ev.add(f"{oid}.sd", "S", ref_loc, ref_label, source_name="Schedule D") if ref_loc else {"text": "Schedule D Annex II"}
    n = len(g)
    kind_txt = "horizontal" if horiz else "vertical"
    if f0.severity == "major":
        req_txt = (f"The curve report designs {n} {kind_txt} curve{'s' if n > 1 else ''} at Ch {where} for {f0.curve.v} km/h, where {f0.required} km/h applies, "
                   f"and the geometry does not meet {f0.required} km/h. Please revise the geometry, or add these locations to Schedule D "
                   "Annex II with the justification for the lower design speed.")
    elif horiz:
        req_txt = (f"The curve report tags {n} horizontal curve{'s' if n > 1 else ''} at Ch {where} as {f0.curve.v} km/h, outside the Schedule D Annex II "
                   f"sections, where {f0.required} km/h applies. The radii also meet the {f0.required} km/h minimum. Please correct the "
                   "design-speed tagging in the curve report, or add the locations to Schedule D Annex II.")
    else:
        req_txt = (f"Vertical curves at Ch {where} are designed with K for {f0.curve.v} km/h, outside the Schedule D Annex II sections, "
                   f"where the horizontal design speed is {f0.required} km/h. Please confirm that the Schedule D deviation for the vertical "
                   f"profile is intended to apply at these locations, or revise the profile to meet K for {f0.required} km/h.")
    boundary = any(f.boundary for f in g)
    return {
        "id": oid, "kind": "speed", "severity": f0.severity, "severity_basis": f0.basis + ("; a curve straddles a section boundary" if boundary else ""),
        "asset": "Horizontal curves" if horiz else "Vertical curves", "asset_type": "HC" if horiz else "VC",
        "chainage": min(chs), "title": title, "family": "Design speed", "sources": ["C", "S"],
        "summary": f"{n} curve{'s' if n > 1 else ''} at {where} · tagged {f0.curve.v} km/h · Schedule D {f0.required} km/h",
        "match_basis": "curve chainage compared with the Schedule D Annex II sections", "attribute": "Design speed", "rule_id": "R-03", "rows": [],
        "speed": {"curve_type": kind_txt, "window": window, "sections": r03.sections_filled(sd, default, *window), "curves": curves,
                  "schedule_ref": schedule_ref, "required_speed": f0.required},
        "requirement": (f"Schedule B §2.2: design speed {default} km/h except where Schedule D Annex II restricts it"
                        + (f"; Schedule D deviation: vertical profile for at least {sd.vertical_min_speed} km/h" if not horiz and sd.vertical_min_speed else "")
                        + ("; minimum radius as the curve report applies it." if horiz else "; K from the curve report's own K table.")),
        "requirement_source": "The package's own declared criteria (Schedule B, Schedule D, curve report); no IRC clause cited. Criteria pack R-03.",
        "request_template": req_txt,
    }


# ---------------------------------------------------------------- IRC:SP:84-2019 observations
IRC_SRC = "IRC:SP:84-2019, checked against the published text (Public.Resource.Org copy)"


def _clearance_obs(oid: str, cls: str, flags: list, ev: EvidenceIndex) -> dict:
    label = _label(cls)
    f0 = flags[0]
    rows = []
    for i, fl in enumerate(flags):
        f = fl.fact
        val = f"clear span {fl.horizontal:g} m · vertical {fl.vertical:g} m" if fl.vertical is not None else f"clear span {fl.horizontal:g} m"
        loc = ev.add(f"{oid}.r{i}", "S", f.loc, f"{label} @ {fmt_ch(f.ch)} · {val}", discrepant=True)
        rows.append({"source": "S", "value": val, "remark": f"minimum {fl.h_min:g} m · {fl.v_min:g} m", "locator": loc, "discrepant": True,
                     "chainage_text": fmt_ch(f.ch)})
    short = sorted({k for fl in flags for k in fl.short})
    vals = sorted({(fl.vertical, fl.horizontal) for fl in flags}, key=str)
    stated = "; ".join(f"vertical {v:g} m" if "vertical" in short and v is not None else f"clear span {h:g} m" for v, h in vals)
    where = ", ".join(fmt_ch(fl.fact.ch) for fl in flags[:8]) + (" …" if len(flags) > 8 else "")
    pup = cls == "PUP"
    req = (f"Vertical and horizontal clearance at underpasses not less than: VUP 5.5 m / 20 m, LVUP 4 m / 12 m, SVUP 4 m / 7 m (§2.10.2). "
           f"A lower clearance is permitted where Schedule B specifies it (§2.13.1)."
           + (" The 2019 manual has no separate pedestrian/cattle underpass: pedestrian crossings are SVUP or FOB (§2.13.4 ii)." if pup else ""))
    return {
        "id": oid, "kind": "compare", "severity": "minor",
        "severity_basis": "below the §2.10.2 minimum, but Schedule B states it, which §2.13.1 permits: confirm intended",
        "asset": label + ("es" if label.endswith("s") else "s"), "asset_type": cls, "chainage": flags[0].fact.ch,
        "title": f"{label}{'es' if label.endswith('s') else 's'}: {' and '.join(short)} clearance below the IRC:SP:84 minimum",
        "family": "Standards (IRC)", "sources": ["S"],
        "summary": f"{len(flags)} in Schedule B · {stated} · minimum {f0.v_min:g} m vertical, {f0.h_min:g} m horizontal ({'SVUP' if pup else cls})",
        "match_basis": "Schedule B underpass tables (clear span, minimum vertical clearance) against the manual's minimum",
        "attribute": "Clearance", "rule_id": "R-07", "rows": rows,
        "requirement": req, "requirement_source": f"{IRC_SRC}: §2.10.2, §2.13.1" + (", §2.13.4 (ii)" if pup else "") + ". Criteria pack R-07.",
        "request_template": (f"Schedule B specifies {len(flags)} {label.lower()}{'es' if label.endswith('s') else 's'} (Ch {where}) with {stated}. "
                             f"IRC:SP:84-2019 §2.10.2 sets at least {f0.v_min:g} m vertical and {f0.h_min:g} m horizontal clearance"
                             + (" for SVUPs, the type §2.13.4 (ii) provides for pedestrian crossings" if pup else "")
                             + ", and §2.13.1 permits less only where Schedule B specifies it. Please confirm that the reduced clearance is intended "
                             "and state the reason (for example, the users the structure is meant for)."),
    }


def _pipe_obs(oid: str, below: list[Fact], ev: EvidenceIndex) -> dict:
    rows = []
    for i, f in enumerate(below):
        loc = ev.add(f"{oid}.r{i}", f.source, f.loc, f"Pipe culvert @ {fmt_ch(f.ch)} · {span_text(f.span)}", discrepant=True)
        rows.append({"source": f.source, "value": span_text(f.span), "remark": "minimum 1.2 m diameter", "locator": loc, "discrepant": True,
                     "chainage_text": fmt_ch(f.ch)})
    where = ", ".join(sorted({fmt_ch(f.ch) for f in below}))
    return {
        "id": oid, "kind": "compare", "severity": "major", "severity_basis": "pipe below the 1200 mm minimum diameter of §7.7 (ii)",
        "asset": "Pipe culverts", "asset_type": "HPC", "chainage": min(f.ch for f in below), "title": "Pipe culvert below the IRC:SP:84 minimum diameter",
        "family": "Standards (IRC)", "sources": sorted({f.source for f in below}), "summary": f"{len(below)} statement(s) below 1.2 m at {where}",
        "match_basis": "pipe diameter as stated in each document", "attribute": "Diameter", "rule_id": "R-08", "rows": rows,
        "requirement": "New pipe culverts at least 1200 mm diameter; existing pipes below 900 mm replaced by at least 1200 mm (§7.7 ii, iii).",
        "requirement_source": f"{IRC_SRC}: §7.7. Criteria pack R-08.",
        "request_template": f"Pipe culverts at Ch {where} are stated with a diameter below 1.2 m. IRC:SP:84-2019 §7.7 requires at least 1200 mm for new "
                            "pipe culverts. Please revise the diameter, or confirm that these are existing pipes of 900 mm or more being extended.",
    }


def _radius_obs(oid: str, g: list, sd: sched_d.SchedD, default: int, ev: EvidenceIndex) -> dict:
    f0 = g[0]
    chs = [x for f in g for x in (f.curve.start, f.curve.end)]
    window = (round(min(chs) - 0.6, 3), round(max(chs) + 0.6, 3))
    curves = []
    for i, f in enumerate(g):
        c = f.curve
        loc = ev.add(f"{oid}.c{i}", "C", c.loc, f"{c.id} · R {c.radius:g} m · V {c.v}", discrepant=f.severity == "major")
        curves.append({"id": c.id, "locator": loc, "v_tagged": c.v, "start": c.start, "end": c.end, "radius_m": c.radius,
                       "r_min_tagged_m": c.r_min, "r_min_required_m": f.limit})
    n = len(g)
    where = ", ".join(fmt_ch(f.curve.start) for f in g[:6]) + (" …" if n > 6 else "")
    radii = ", ".join(f"{f.curve.radius:g} m" for f in g[:6]) + (" …" if n > 6 else "")
    absolute = f0.limit == irc_sp84.R_ABSOLUTE
    own = sorted({f.curve.r_min for f in g if f.curve.r_min})
    own_txt = f" The curve report applies a minimum radius of {', '.join(f'{x:g} m' for x in own)}." if own else ""
    if absolute:
        req_txt = (f"{n} horizontal curve{'s' if n > 1 else ''} at Ch {where} have radii of {radii}, below the absolute minimum of 250 m in IRC:SP:84-2019 Table 2.6."
                   + (" They lie in Schedule D deviation sections: please confirm that the deviation is meant to cover the radius." if f0.in_deviation else
                      " Please revise the geometry, or record the locations as deviations in Schedule D with the justification."))
    else:
        req_txt = (f"{n} horizontal curve{'s' if n > 1 else ''} at Ch {where} have radii of {radii}, below the desirable minimum of 400 m in IRC:SP:84-2019 Table 2.6."
                   f"{own_txt} §2.9.4 allows this only for sections indicated in Schedule B, and Schedule B does not indicate them. "
                   "Please list these sections in Schedule B with the reason, or revise the radii.")
    return {
        "id": oid, "kind": "speed", "severity": f0.severity, "severity_basis": f0.basis,
        "asset": "Horizontal curves", "asset_type": "HC", "chainage": min(chs),
        "title": f"Horizontal curve{'s' if n > 1 else ''} below the IRC:SP:84 {'absolute' if absolute else 'desirable'} minimum radius",
        "family": "Standards (IRC)", "sources": ["C"],
        "summary": f"{n} curve{'s' if n > 1 else ''} at {where} · R {radii} · Table 2.6 {'absolute' if absolute else 'desirable'} minimum {f0.limit:g} m",
        "match_basis": "curve radius from the curve report compared with Table 2.6 (plain and rolling terrain)", "attribute": "Radius", "rule_id": "R-09", "rows": [],
        "speed": {"curve_type": "horizontal", "window": window, "sections": r03.sections_filled(sd, default, *window) if default else [],
                  "curves": curves, "schedule_ref": {"text": "IRC:SP:84-2019 Table 2.6"}, "required_speed": default or f0.curve.v},
        "requirement": "Radius not less than the desirable minimum (400 m, plain and rolling terrain) except for sections indicated in Schedule B, "
                       "where it is not less than the absolute minimum (250 m) (§2.9.4, Table 2.6). Superelevation at most 7 % (§2.9.3).",
        "requirement_source": f"{IRC_SRC}: §2.9.4 Table 2.6. Criteria pack R-09.",
        "request_template": req_txt,
    }


def _radius_groups(flags: list) -> list[list]:
    out: list[list] = []
    for f in sorted(flags, key=lambda f: (f.severity, f.limit, f.in_deviation, f.curve.start)):
        last = out[-1] if out else None
        if last and (last[-1].severity, last[-1].limit, last[-1].in_deviation) == (f.severity, f.limit, f.in_deviation) \
                and f.curve.start - last[-1].curve.end <= r03.GROUP_GAP_KM:
            last.append(f)
        else:
            out.append([f])
    return out


# ---------------------------------------------------------------- project
def _project(files: list[ingest_service.FileInfo], sched_b_file: ingest_service.FileInfo | None) -> dict:
    head = ""
    if sched_b_file:
        import pymupdf
        with pymupdf.open(sched_b_file.path) as doc:
            head = " ".join(textlayer.text(doc[min(1, doc.page_count - 1)]).split())[:600]
    nh = re.search(r"\bNH[-\s]?(\d{1,4}[A-Z]?)\b", head)
    chs = re.findall(r"Design\s+Ch\.?\s*(\d{1,3}\+\d{3})", head)
    sect = re.search(r"\bof\s+((?:(?!\bof\b).)+?)\s+Section", head)  # the last "of …" before "Section"
    from app.services.extract.normalise import parse_chainage
    a = parse_chainage(chs[0]) if chs else 0.0
    b = parse_chainage(chs[1]) if len(chs) > 1 else a
    main = next((f for f in files if re.search(r"main\s+report|draft\s+dpr", f.name, re.I)), None)
    rev = re.search(r"\bR(\d+)\b", main.name).group(0) if main and re.search(r"\bR(\d+)\b", main.name) else "R1"
    name = f"NH-{nh.group(1)}" if nh else "Package"
    return {
        "package_id": f"{name}-{rev}".replace(" ", ""), "name": f"{name} · {sect.group(1).strip()}" if sect else name, "short_name": name,
        "mode": "HAM" if re.search(r"hybrid\s+annuity", head, re.I) else ("EPC" if re.search(r"\bEPC\b", head) else "—"),
        "stage": "Draft DPR" if main and re.search(r"draft", main.name, re.I) else "DPR", "design_from": a, "design_to": b,
        "length_km": round(b - a, 3), "revision": rev, "revisions": [{"id": rev, "label": f"Rev {rev}", "date": "as submitted"}],
        "chainage_system": "Design chainage (existing mapped from anchors where available)", "criteria_pack_version": "", "synthetic": False,
    }


def _anchors(files: list, project: dict) -> list[dict]:
    """Design <-> existing pairs stated in the package: the project's ends (title, design chainage) and the
    ends of the existing site (Schedule A tables, existing chainage). Two anchors, so the Existing view is
    an interpolation and the UI labels it as one."""
    sa = ingest_service.find(files, "schedule a", ext=".pdf")
    ext = sched_a.existing_extent(sa.path) if sa else None
    if not ext or not project.get("design_to"):
        return []
    (e0, p0), (e1, p1) = ext
    return [{"design": project["design_from"], "existing": e0, "source": f"project start: title ↔ Sch A p.{p0 + 1} site table"},
            {"design": project["design_to"], "existing": e1, "source": f"project end: title ↔ Sch A p.{p1 + 1} site table"}]


# ---------------------------------------------------------------- run
def run(progress: Progress | None = None, stage: Callable[[int, str], None] | None = None,
        root: Path | None = None, out_dir: Path | None = None, drafts: bool = True) -> dict:
    """root/out_dir default to DATA_DIR and runtime/analysis; the seeded evaluation passes its own and drafts=False."""
    t0 = time.monotonic()
    progress = progress or (lambda *_: None)
    stage = stage or (lambda *_: None)
    root = root or settings.DATA_DIR
    out_dir = out_dir or settings.analysis_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    textlayer.reset()
    files = ingest_service.inventory(root)
    for f in files:
        progress(f.name, "queued", 0)
    failures: list[Failure] = []
    facts: list[Fact] = []
    summary_b: dict = {}
    summary_p: dict = {}
    pick = {
        "S": ingest_service.find(files, "schedule b", ext=".pdf"),
        "P": next((f for f in files if f.type == "PPTX"), None),
        "E": ingest_service.find(files, "estimate", ext=".xlsx"),
        "D": ingest_service.find(files, "plan", "profile", ext=".pdf"),
    }
    for src, fi in pick.items():
        if fi is None:
            failures.append(Failure(SOURCE_NAME[src], "Source document not found in the package", "file names"))
            continue
        progress(fi.name, "reading", 30)
        try:
            if src == "S":
                got, summary_b, fl = sched_b.extract(fi.path, fi.rel)
            elif src == "P":
                got, fl, _, summary_p = patsc_ppt.extract(fi.path, fi.rel)
            elif src == "E":
                got, fl, _ = cost_estimate.extract(fi.path, fi.rel)
            else:
                got, fl, _ = pp_drawings.extract(fi.path, fi.rel, progress=lambda x, n=fi.name: progress(n, "reading", 30 + int(60 * x)))
            facts += got
            failures += fl
            progress(fi.name, "read" if not fl else "partial", 100)
        except Exception as exc:  # report, keep going with the other documents
            failures.append(Failure(fi.rel, f"Extractor failed: {type(exc).__name__}: {exc}"[:200], fi.name))
            progress(fi.name, "failed", 100)
    sd_file = ingest_service.find(files, "schedule d", ext=".pdf")
    cr_file = ingest_service.find(files, "curve", ext=".xlsx")
    sd = sched_d.SchedD()
    hcs, vcs, ktab, rmin = [], [], {}, {}
    if sd_file:
        progress(sd_file.name, "reading", 50)
        sd = sched_d.extract(sd_file.path, sd_file.rel)
        progress(sd_file.name, "read", 100)
    if cr_file:
        progress(cr_file.name, "reading", 50)
        hcs, vcs, ktab, rmin, fl = curve_report.extract(cr_file.path, cr_file.rel)
        failures += fl
        progress(cr_file.name, "read" if not fl else "partial", 100)
    default_speed, declared_loc = sched_b.declared_speed(pick["S"].path, pick["S"].rel) if pick["S"] else (None, None)
    for f in files:
        if f not in pick.values() and f not in (sd_file, cr_file):
            progress(f.name, "read" if f.status == "read" else "partial", 100)

    project = _project(files, pick["S"])
    alignment, align_hk = _alignment(files, project, failures)
    ids = IdMap(out_dir / "id_map.json")
    ev = EvidenceIndex()
    stage(3, "")
    anchored, orphans = match_service.group(facts, lambda cls, ch, srcs: ids.match(f"{cls}|{ch:.3f}|{srcs}"))
    covers = {s: {f.cls for f in facts if f.source == s} for s in "DPE"}
    d_ranges = _sheet_ranges([f for f in facts if f.source == "D"])
    where = {"D": "all P&P sheet callouts", "P": "PATSC deck structure tables", "E": "estimate Bridge, Culvert and Grade Separator sheets"}

    observations: list[dict] = []
    matches: list[dict] = []
    corridor_assets: list[dict] = []
    cov: dict[str, Counter] = {}
    for a in sorted(anchored, key=lambda a: (CLASS_ORDER.index(a.cls) if a.cls in CLASS_ORDER else 99, a.ch)):
        c = cov.setdefault(a.cls, Counter())
        c["eligible"] += 1
        linked_srcs = {s for l in a.links for s in l.facts}
        missing, not_assessed = {}, False
        for s in "DPE":
            if a.cls in covers[s] and s not in a.members and s not in linked_srcs:
                fl = _unreadable_near(a.cls, a.ch, failures, d_ranges) if s == "D" else None
                if fl:
                    not_assessed = True
                else:
                    missing[s] = where[s]
        base = None
        if len(a.members) > 1:
            base = _compare_obs(lambda: ids.obs(f"R-01|{a.cls}|{a.ch:.3f}"), a, a.members, ev, missing=missing,
                                basis=f"matched on class + exact design chainage ({len(a.members)} documents)")
        if base:
            observations.append(base)
        elif missing and a.system == "design":
            base = _omission_obs(ids.obs(f"R-01-gap|{a.cls}|{a.ch:.3f}"), a, list(missing), ev, searched="; ".join(where[s] for s in missing), link=None)
            observations.append(base)
        for link in a.links:
            s = a.members["S"]
            other = next(iter(link.facts.values()))
            obs_same = _compare_obs(lambda: ids.obs(f"R-01-link|{link.match_id}"), a, {"S": s, **link.facts}, ev, missing={},
                                    basis=f"officer-confirmed match ({link.reason})", link=link)
            if obs_same:
                observations.append(obs_same)
            observations.append(_omission_obs(ids.obs(f"R-01-diff|{link.match_id}"), a, list(link.facts), ev,
                                              searched=f"{', '.join(where[x] for x in link.facts)}; nearest candidate at {fmt_ch(other.ch)} judged a different structure by the officer",
                                              link=link))
            srcs_txt = ", ".join(SOURCE_NAME[x] for x in link.facts if x != other.source)
            matches.append({
                "id": link.match_id, "asset_class": _label(a.cls), "reason": link.reason,
                "a": {"source": "S", "chainage_text": r01.chainage_text(s), "attrs": f"{_fact_value(s)}" + (f" · {r01.remark(s)}" if r01.remark(s) else ""),
                      "locator": ev.add(f"{link.match_id}.a", "S", s.loc, f"{_label(a.cls)} @ {r01.chainage_text(s)} · {_fact_value(s)}")},
                "b": {"source": other.source, "chainage_text": fmt_ch(other.ch),
                      "attrs": f"{_fact_value(other)}" + (f" · {_label(other.cls)}" if other.cls != a.cls else "") + (f" · same in {srcs_txt}" if srcs_txt else ""),
                      "locator": ev.add(f"{link.match_id}.b", other.source, other.loc, f"{_label(a.cls)} @ {fmt_ch(other.ch)} · {_fact_value(other)}")},
            })
        if base and base["kind"] == "compare":
            c["conflict"] += 1
        elif a.links:
            c["uncertain"] += 1
        elif not_assessed or (missing and a.system != "design"):
            c["not_assessed"] += 1
        elif missing:
            c["conflict"] += 1
        else:
            c["agree"] += 1
        claims = {}
        dis_srcs = set(r01.odd_ones(a.members, "span")) if base and base["kind"] == "compare" else set()
        for s in "SDPE":
            f = a.members.get(s)
            if f:
                claims[s] = {"state": "conflict" if s in dis_srcs else "agree", "value": _fact_value(f), "locator": f.loc.text}
            elif s in linked_srcs:
                lf = next(l.facts[s] for l in a.links if s in l.facts)
                claims[s] = {"state": "uncertain", "value": f"{_fact_value(lf)} @ {fmt_ch(lf.ch)}", "locator": lf.loc.text}
            else:
                claims[s] = {"state": "missing", "value": "—", "locator": "searched, not found" if s in missing or s == "S" else "—"}
        corridor_assets.append({"id": f"{a.cls}-{fmt_ch(a.ch)}", "chainage": a.ch, "asset_type": a.cls, "claims": claims,
                                "obs_id": base["id"] if base else None,
                                "position": alignment[0].position(a.ch) if alignment and a.system == "design" else None})
    s_classes = {f.cls for f in facts if f.source == "S"}
    for o in orphans:
        if o.cls not in s_classes:  # Schedule B's table for this class was not read: nothing can be said
            cov.setdefault(o.cls, Counter())["not_assessed"] += 1
            continue
        oid = ids.obs(f"R-01-extra|{o.cls}|{o.ch:.3f}")
        observations.append(_extra_obs(oid, o, ev))

    stage(4, "")
    for cls, row in r02.counts(facts, summary_b, summary_p).items():
        if r02.disagrees(row):
            observations.append(_count_obs(ids.obs(f"R-02|{cls}"), cls, row, ev))

    # R-03 design speed
    speed_curve_obs: dict[str, str] = {}
    if (hcs or vcs) and sd.sections and default_speed:
        fl = r03.flags(hcs, vcs, ktab, rmin, sd, default_speed)
        for g in r03.groups(fl):
            c0 = g[0].curve
            key = f"R-03|{g[0].kind}|{g[0].severity}|{(c0.start if g[0].kind == 'horizontal' else c0.pvi):.3f}"
            o = _speed_obs(ids.obs(key), g, sd, default_speed, rmin, ktab, ev, declared_loc)
            observations.append(o)
            for f in g:
                speed_curve_obs[f.curve.id] = o["id"]
    elif hcs or vcs:
        failures.append(Failure("Schedule D", "Design-speed sections or declared design speed not found: curves not assessed", "Schedule B §2.2 / Schedule D Annex II"))
    corridor_curves = []
    for c in hcs:
        v_sd, _ = sched_d.speed_at(sd, (c.start + c.end) / 2, default_speed or c.v)
        corridor_curves.append({"id": c.id, "chainage": round((c.start + c.end) / 2, 3), "curve_type": "horizontal", "v_tagged": c.v,
                                "schedule_d_speed": v_sd, "flagged": c.id in speed_curve_obs, "obs_id": speed_curve_obs.get(c.id)})
    for c in vcs:
        v_sd, _ = sched_d.speed_at(sd, c.pvi, default_speed or c.v)
        corridor_curves.append({"id": c.id, "chainage": c.pvi, "curve_type": "vertical", "v_tagged": c.v, "schedule_d_speed": v_sd,
                                "flagged": c.id in speed_curve_obs, "obs_id": speed_curve_obs.get(c.id)})
    cov_speed = {"horizontal": (len(hcs), {f.curve.id for f in r03.flags(hcs, [], ktab, rmin, sd, default_speed)} if default_speed else set()),
                 "vertical": (len(vcs), {f.curve.id for f in r03.flags([], vcs, ktab, rmin, sd, default_speed)} if default_speed else set())}

    # R-07..R-09: IRC:SP:84-2019 (the manual the package declares), thresholds verified against the published text
    irc_rows = []
    n_clear, clear_flags = irc_sp84.clearances(facts)
    for cls in sorted({fl.fact.cls for fl in clear_flags}):
        g = [fl for fl in clear_flags if fl.fact.cls == cls]
        observations.append(_clearance_obs(ids.obs(f"R-07|{cls}"), cls, g, ev))
    if n_clear:
        irc_rows.append({"asset_class": "Underpass clearances (IRC §2.10.2)", "eligible": n_clear, "agree": n_clear - len(clear_flags),
                         "conflict": len(clear_flags), "uncertain": 0, "not_assessed": 0})
    n_pipe, small = irc_sp84.pipes(facts)
    if small:
        observations.append(_pipe_obs(ids.obs("R-08|HPC"), small, ev))
    if n_pipe:
        irc_rows.append({"asset_class": "Pipe culvert diameters (IRC §7.7)", "eligible": n_pipe, "agree": n_pipe - len(small),
                         "conflict": len(small), "uncertain": 0, "not_assessed": 0})
    if hcs:
        n_r, r_flags = irc_sp84.radii(hcs, sd)
        for g in _radius_groups(r_flags):
            observations.append(_radius_obs(ids.obs(f"R-09|{g[0].severity}|{g[0].limit:g}|{g[0].curve.start:.3f}"), g, sd, default_speed, ev))
        irc_rows.append({"asset_class": "Curve radii (IRC Table 2.6)", "eligible": n_r, "agree": n_r - len(r_flags),
                         "conflict": len(r_flags), "uncertain": 0, "not_assessed": 0})

    # R-04 completeness: referenced as attached/enclosed → present in the package?
    deliverables: list[dict] = []
    ref_docs = [f for f in files if f.type == "PDF" and re.search(r"schedule\s*[a-d]\b|main\s+report", f.name, re.I)]
    drawing_docs = [f for f in files if f.type == "PDF" and re.search(r"plan|profile|furniture|drawing|\btcs\b", f.name, re.I)]
    for i, d in enumerate(r04.check(files, ref_docs, drawing_docs), 1):
        wheres = list(dict.fromkeys(r.where for r in d.refs))
        referenced_by = ", ".join(wheres[:3]) + (f" (+{len(wheres) - 3})" if len(wheres) > 3 else "")
        item = {"id": f"DL-{i:02d}", "name": d.name, "status": "present" if d.present else "missing", "referenced_by": referenced_by, "obs_id": None}
        if not d.present:
            oid = ids.obs(f"R-04|{d.name}")
            r0 = next((r for r in d.refs if r.rect), d.refs[0])
            plural = bool(re.search(r"(drawings|plans|reports)\b", d.name, re.I))
            src_name = "Schedule " + r0.where[4] if r0.where.startswith("Sch ") else "Main report"
            loc = ev.add(f"{oid}.r0", "S" if r0.where.startswith("Sch ") else "M",
                         Loc(text=f"{r0.where} · reference", file=r0.file, page=r0.page, rect=r0.rect), f"Referenced as enclosed: {d.name}", source_name=src_name)
            observations.append({
                "id": oid, "kind": "gap", "severity": "major", "severity_basis": "a document the schedules say is enclosed is not in the package",
                "asset": d.name, "asset_type": "DOC", "chainage": None, "chainage_text": "—", "title": "Referenced document not in the package",
                "family": "Completeness", "sources": ["S"], "summary": f"Referenced as attached/enclosed in {referenced_by}; not found in the package",
                "match_basis": "reference sentence in the schedules; no file name or drawing title matches", "rule_id": "R-04",
                "rows": [{"source": "S" if r0.where.startswith("Sch ") else "M", "value": "referenced as enclosed", "remark": "", "locator": loc}],
                "gap": {"gap_type": "source_missing", "item": d.name, "referenced_by": referenced_by,
                        "searched": f"{len(files)} file names; titles of every sheet in {len(drawing_docs)} drawing sets",
                        "action": f"Request the {d.name[:1].lower() + d.name[1:]}, or confirmation that it is not part of this submission"},
                "requirement": "Documents the schedules state are attached or enclosed form part of the submission.",
                "requirement_source": "Completeness of the submission; no code clause cited. Criteria pack R-04.",
                "request_template": f"{referenced_by} refer{'s' if len(wheres) == 1 else ''} to the {d.name[:1].lower() + d.name[1:]} as attached or enclosed, "
                                    f"but {'they are' if plural else 'it is'} not in the package received. "
                                    f"Please submit {'them' if plural else 'it'}, or confirm that {'they are' if plural else 'it is'} not part of this submission.",
            })
            item["obs_id"] = oid
        deliverables.append(item)

    # R-05 arithmetic and R-06 hygiene: housekeeping, never the engineering queue
    housekeeping: list[dict] = []
    if sd.stated_total is not None and sd.sections:
        total = sum(x.length_m for x in sd.sections)
        if total != sd.stated_total:
            housekeeping.append({"id": "HK-01", "text": f"Schedule D Annex II states a total length of {sd.stated_total:,} m; its {len(sd.sections)} rows add up to {total:,} m (difference {sd.stated_total - total:+,} m).",
                                 "locator": sd.total_loc.text if sd.total_loc else "Schedule D Annex II"})
        for x in sd.sections:
            if abs((x.b - x.a) * 1000 - x.length_m) > 1:
                housekeeping.append({"id": f"HK-{len(housekeeping) + 1:02d}", "text": f"Schedule D Annex II row {x.sr}: {fmt_ch(x.a)} to {fmt_ch(x.b)} is {round((x.b - x.a) * 1000):,} m, but the row states {x.length_m:,} m.",
                                     "locator": x.loc.text})
    for text, loc in align_hk:
        housekeeping.append({"id": f"HK-{len(housekeeping) + 1:02d}", "text": text, "locator": loc})
    if pick["P"]:
        project_nh = project["short_name"].removeprefix("NH-") if project["short_name"].startswith("NH-") else None
        for text, loc in r06.foreign_project_text(pick["P"].path, project_nh):
            housekeeping.append({"id": f"HK-{len(housekeeping) + 1:02d}", "text": text, "locator": loc})
    if pick["E"]:
        for text, loc in r06.error_cells(pick["E"].path):
            housekeeping.append({"id": f"HK-{len(housekeeping) + 1:02d}", "text": text, "locator": loc})

    if alignment:  # GIS-ready: every observation at a design chainage gets a map position
        for o in observations:
            if o.get("chainage") is not None and o.get("position") is None:
                o["position"] = alignment[0].position(o["chainage"])
    stage(5, "")
    t_checks = time.monotonic() - t0
    drafter = (request_service.draft_all(observations, SOURCE_NAME, progress=lambda i, n: stage(5, f"Drafting consultant requests {i}/{n} (local LLM)"))
               if drafts else "template (deterministic)")
    files_out = [f.as_package_file() for f in files]
    for f in files:
        if f.status != "read" and f.note:
            failures.append(Failure(f.rel, f.note, f.name))
    criteria = yaml.safe_load(settings.CRITERIA_FILE.read_text(encoding="utf-8"))
    project["criteria_pack_version"] = criteria["version"]
    units = Counter()
    for f in files:
        units[f.unit_name] += f.units
    doc = {
        "_note": "Generated by the analysis pipeline from DATA_DIR. Contains package values: never commit.",
        "project": project,
        "run_facts": {"files": len(files), "pages": units["pp"], "sheets": units["sheets"], "slides": units["slides"],
                      "extractor_version": EXTRACTOR_VERSION, "request_drafter": drafter,
                      "criteria_pack": f"{criteria['version']} ({criteria['review_status']})",
                      "ocr": _ocr_fact(root)},
        "files": files_out,
        "deliverables": deliverables,
        "observations": observations,
        "housekeeping": housekeeping,
        "corridor": {"extent": [project["design_from"], project["design_to"]], "lanes": ["S", "D", "P", "E"],
                     "asset_types": {k: _label(k) for k in CLASS_ORDER if any(x["asset_type"] == k for x in corridor_assets)},
                     "assets": corridor_assets,
                     "speed_sections": r03.sections_filled(sd, default_speed, project["design_from"], project["design_to"]) if default_speed else [],
                     "curves": corridor_curves, "anchors": _anchors(files, project),
                     "alignment": alignment[1] if alignment else None},
        "matches": matches,
        "coverage": {"rows": [{"asset_class": _label(k) + ("es" if _label(k).endswith("s") else "s"), **{x: c[x] for x in ("eligible", "agree", "conflict", "uncertain", "not_assessed")}}
                              for k, c in sorted(cov.items(), key=lambda kv: CLASS_ORDER.index(kv[0]) if kv[0] in CLASS_ORDER else 99)]
                     + [{"asset_class": f"{k.capitalize()} curves", "eligible": n, "agree": n - len(fl), "conflict": len(fl), "uncertain": 0, "not_assessed": 0}
                        for k, (n, fl) in cov_speed.items() if n] + irc_rows,
                     "failures": [{"file": Path(fl.file).name, "reason": fl.reason, "locator": fl.locator} for fl in failures],
                     "ocr_pages": [{"file": Path(f).name, "page": p + 1, "chars": n, "confidence": c} for f, p, n, c in textlayer.ocr_pages()],
                     "evaluation": None, "held_out_frozen_on": None},
        "revision_diff": {"from": project["revision"], "to": project["revision"], "items": []},
        "criteria": criteria,
        "_meta": {"elapsed_s": round(time.monotonic() - t0, 1), "analysis_s": round(t_checks, 1), "facts": len(facts), "summary_b": {k: v[0] for k, v in summary_b.items()}},
    }
    ids.save()
    (out_dir / "evidence.json").write_text(json.dumps(ev.items), encoding="utf-8")
    (out_dir / "analysis.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    return doc
