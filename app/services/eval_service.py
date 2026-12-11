"""Evaluation without an engineer: seeded synthetic defects with clean controls.

Defects are planted in copies of the package where all documents agree (the baseline analysis says so).
Unchanged files are hard-linked, and only the estimate workbook and the PATSC deck are rewritten. Each
copy carries one defect of every type at assets at least 1 km apart, so every new alert can be attributed.

* Control: the same round-trip (workbook re-saved as values, deck re-saved) with no defect. Any alert that
  differs from the baseline is a false alert caused by the harness, and is counted.
* Recall per defect type: planted defects that raised the expected outcome at the right asset.
* Precision per type: alerts attributable to a planted defect, out of all new alerts near those assets.
* False alerts: new alerts at untouched assets, out of the untouched agreeing assets checked.
* Locator hits: detected defects whose evidence locator points at the edited row, slide or cell.

Results are written to runtime/eval/evaluation.json, which package_service attaches to Coverage. They are
measured on synthetic edits, not engineer-confirmed findings, and the UI says so.
"""
import json
import os
import random
import re
import shutil
import time
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

import openpyxl
from pptx import Presentation

from app.core.config import settings
from app.services import ingest_service, pipeline_service
from app.services.extract import cost_estimate, patsc_ppt
from app.services.extract.base import cell_str
from app.services.extract.normalise import CLASS_LABEL, fmt_ch, parse_chainage, parse_span, span_text, structure_class

TYPES = {
    "E_SPAN": "Span changed in the estimate",
    "P_SPAN": "Span changed in the PATSC deck",
    "E_DELETE": "Structure deleted from the estimate",
    "E_SHIFT": "Estimate chainage shifted 30 m",
    "NEAR_DUP": "Near-duplicate structure 20 m away",
    "P_COUNT": "Deck summary count changed",
}
FAMILY = {"E_SPAN": "Attribute agreement (R-01)", "P_SPAN": "Attribute agreement (R-01)", "E_DELETE": "Missing from a document (R-01)",
          "E_SHIFT": "Match gate: uncertain identity", "NEAR_DUP": "Match gate: distinct nearby structures",
          "P_COUNT": "Summary vs list counts (R-02)"}
NEAR_KM = 0.1


@dataclass
class Mutation:
    type: str
    cls: str
    ch: float
    detail: str = ""
    sheet: str | None = None
    row: int | None = None
    slide: int | None = None
    new_ch: float | None = None
    outcome: str = ""
    detected: bool = False
    locator_hit: bool | None = None


@dataclass
class CopyResult:
    name: str
    mutations: list[Mutation] = field(default_factory=list)
    new_alerts: list[str] = field(default_factory=list)
    lost_alerts: list[str] = field(default_factory=list)
    elapsed_s: float = 0.0


# ---------------------------------------------------------------- alert keys
def _alerts(doc: dict) -> dict[str, tuple[str, float | None]]:
    """Visible observations and match pairs as comparable keys → (class, chainage) for attribution."""
    out = {}
    for o in doc["observations"]:
        if o.get("show_when"):
            continue
        ch = round(o["chainage"], 3) if o.get("chainage") is not None else None
        out[f"{o['rule_id']}|{o['asset_type']}|{ch}|{o['kind']}|{o['title']}"] = (o["asset_type"], ch)
    label_to_cls = {v: k for k, v in CLASS_LABEL.items()}
    for m in doc["matches"]:
        ch = parse_chainage(m["a"]["chainage_text"].split()[0])
        out[f"M|{m['asset_class']}|{m['a']['chainage_text']}|{m['b']['source']}@{m['b']['chainage_text']}"] = (label_to_cls.get(m["asset_class"]), ch)
    return out


# ---------------------------------------------------------------- package copy
def _copy(root: Path, dest: Path, rewrite: set[str]) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    for f in root.rglob("*"):
        if not f.is_file():
            continue
        t = dest / f.relative_to(root)
        t.parent.mkdir(parents=True, exist_ok=True)
        if f.relative_to(root).as_posix() in rewrite:
            continue  # written by the mutation step
        try:
            os.link(f, t)
        except OSError:
            shutil.copy2(f, t)


def _locator_parts(text: str) -> tuple[str, int]:
    m = re.match(r"(.+)!([A-Z]+)(\d+):", text)
    return m.group(1), int(m.group(3))


def _e_cols(ws, row: int) -> dict:
    for r in range(row - 1, 0, -1):
        texts = [cell_str(c.value) for c in ws[r]]
        if cost_estimate.is_header(texts):
            return cost_estimate.columns(texts)
    raise ValueError("no header row above")


def _bump_span(span) -> tuple:
    (n, length), *rest = span
    return ((n, length + 2.0), *rest)


def _set_e_span(ws, row: int, cols: dict, span) -> None:
    i = cols["span"]
    cells = list(ws[row])
    v = cells[i].value
    if isinstance(v, (int, float)) and i + 2 < len(cells) and str(cells[i + 1].value).strip().lower() == "x":
        cells[i].value, cells[i + 2].value = span[0][0], span[0][1]
    else:
        cells[i].value = " + ".join(f"{n}x{length:g}" for n, length in span)


def _mutate_workbook(src: Path, dst: Path, muts: list[Mutation]) -> None:
    wb = openpyxl.load_workbook(src, data_only=True)  # formulas become their cached values: the copy is values-only
    dups = []
    for m in muts:
        ws = wb[m.sheet]
        cols = _e_cols(ws, m.row)
        cells = list(ws[m.row])
        span = cost_estimate._span(tuple(c.value for c in cells), cols["span"])
        if m.type == "E_SPAN":
            new = _bump_span(span)
            _set_e_span(ws, m.row, cols, new)
            m.detail = f"{span_text(span)} → {span_text(new)}"
        elif m.type == "E_DELETE":
            for c in cells:
                c.value = None
            m.detail = "row cleared"
        elif m.type == "E_SHIFT":
            m.new_ch = round(m.ch + 0.030, 3)
            cells[cols["ch"]].value = fmt_ch(m.new_ch)
            m.detail = f"{fmt_ch(m.ch)} → {fmt_ch(m.new_ch)}"
        elif m.type == "NEAR_DUP":
            dups.append((m, cols, span))
    for m, cols, span in sorted(dups, key=lambda d: -d[0].row):  # inserting shifts rows below; go bottom-up
        ws = wb[m.sheet]
        ws.insert_rows(m.row + 1)
        for c_src, c_dst in zip(ws[m.row], ws[m.row + 1]):
            c_dst.value = c_src.value
        m.new_ch = round(m.ch + 0.020, 3)
        ws.cell(m.row + 1, cols["ch"] + 1).value = fmt_ch(m.new_ch)
        new = _bump_span(span)
        _set_e_span(ws, m.row + 1, cols, new)
        m.detail = f"added {span_text(new)} at {fmt_ch(m.new_ch)} next to {span_text(span)} at {fmt_ch(m.ch)}"
        for other in muts:  # rows below the insertion move down by one
            if other is not m and other.sheet == m.sheet and other.row > m.row:
                other.row += 1
        m.row += 1  # the alert should point at the inserted row
    wb.save(dst)


def _replace_in_paragraph(para, pattern: str, repl) -> bool:
    """Substitute inside one run if possible (keeps formatting); else rewrite this paragraph only."""
    for run in para.runs:
        new = re.sub(pattern, repl, run.text, count=1, flags=re.I)
        if new != run.text:
            run.text = new
            return True
    text = "".join(r.text for r in para.runs)
    new = re.sub(pattern, repl, text, count=1, flags=re.I)
    if new == text or not para.runs:
        return False
    para.runs[0].text = new
    for r in para.runs[1:]:
        r.text = ""
    return True


def _mutate_deck(src: Path, dst: Path, muts: list[Mutation]) -> None:
    prs = Presentation(str(src))
    slides = list(prs.slides)
    for m in muts:
        slide = slides[m.slide - 1]
        tables = [s.table for s in slide.shapes if s.has_table]
        if m.type == "P_SPAN":
            for table in tables:
                rows = list(table.rows)
                cols = patsc_ppt._columns([patsc_ppt._text(c) for c in rows[0].cells])
                if "ch" not in cols or "span" not in cols:
                    continue
                for row in rows[1:]:
                    cells = list(row.cells)
                    ch = parse_chainage(patsc_ppt._text(cells[cols["ch"]]))
                    if ch is None or abs(ch - m.ch) >= 0.001:
                        continue
                    cell = cells[cols["span"]]
                    old = parse_span(patsc_ppt._text(cell))
                    (n, length), *_ = old
                    pat = rf"(\b{n}\s*(?:nos?\.?)?\s*[x×]\s*){length:g}(?:\.0+)?\b"
                    if any(_replace_in_paragraph(par, pat, lambda x: f"{x.group(1)}{length + 2:.2f}") for par in cell.text_frame.paragraphs):
                        m.detail = f"{span_text(old)} → {span_text(_bump_span(old))}"
        elif m.type == "P_COUNT":
            n = int(m.detail)
            if edit_count(slide, m.cls, n, n + 1):
                m.detail = f"{n} → {n + 1}"
    prs.save(str(dst))


def edit_count(slide, cls: str, old: int, new: int) -> bool:
    """Change one class count on a 'Proposed features' slide, line by line as summary_counts reads it."""
    for table in (s.table for s in slide.shapes if s.has_table):
        for row in list(table.rows)[1:]:
            cells = list(row.cells)
            default = structure_class(patsc_ppt._text(cells[1])) if len(cells) > 1 else None
            for cell in cells[2:]:
                cur = None
                for par in cell.text_frame.paragraphs:
                    line = "".join(r.text for r in par.runs)
                    cur = structure_class(line) or cur
                    if (cur or default) == cls and patsc_ppt._COUNT.search(line) and \
                            _replace_in_paragraph(par, rf"\b0*{old}(\s*nos?\b)", lambda x: f"{new:02d}{x.group(1)}"):
                        return True
    return False


def edit_estimate_span(ws, row: int, span) -> None:
    """Set the span cells of one estimate row (three-cell 'n x len' or a text cell)."""
    _set_e_span(ws, row, _e_cols(ws, row), span)


# ---------------------------------------------------------------- planning
def _plan(baseline: dict, summary_p_classes: dict, copies: int, rng: random.Random) -> list[list[Mutation]]:
    assets = baseline["corridor"]["assets"]
    clean = [a for a in assets if a["claims"] and not a.get("obs_id") and all(c["state"] == "agree" for c in a["claims"].values())]
    with_e = [a for a in clean if "E" in a["claims"]]
    with_pe = [a for a in with_e if "P" in a["claims"]]
    r02_classes = {o["asset_type"] for o in baseline["observations"] if o["rule_id"] == "R-02"}
    count_classes = [c for c, (_, _, note) in summary_p_classes.items() if c not in r02_classes and not note]  # summed rows: no single cell to edit
    used: set[str] = set()
    plans = []
    for k in range(copies):
        chosen: list[Mutation] = []

        def pick(pool, typ):
            cands = [a for a in pool if a["id"] not in used and all(abs(a["chainage"] - m.ch) >= 1.0 for m in chosen)]
            if not cands:
                return
            a = rng.choice(cands)
            used.add(a["id"])
            m = Mutation(typ, a["asset_type"], a["chainage"])
            if typ == "P_SPAN":
                m.slide = int(re.match(r"Slide (\d+)", a["claims"]["P"]["locator"]).group(1))
            else:
                m.sheet, m.row = _locator_parts(a["claims"]["E"]["locator"])
            chosen.append(m)

        pick(with_pe, "P_SPAN")
        for typ in ("E_SPAN", "E_DELETE", "E_SHIFT", "NEAR_DUP"):
            pick(with_e, typ)
        if count_classes:
            cls = count_classes[k % len(count_classes)]
            n, loc, _ = summary_p_classes[cls]
            chosen.append(Mutation("P_COUNT", cls, -1.0, detail=str(n), slide=int(re.match(r"Slide (\d+)", loc).group(1))))
        plans.append(chosen)
    return plans


# ---------------------------------------------------------------- scoring
def _score(m: Mutation, new: dict[str, tuple], doc: dict) -> None:
    near = lambda ch: ch is not None and abs(ch - m.ch) <= NEAR_KM  # noqa: E731
    visible = [o for o in doc["observations"] if not o.get("show_when")]
    at = [o for o in visible if o.get("chainage") is not None and abs(o["chainage"] - m.ch) < 0.0011 and o["asset_type"] == m.cls]
    if m.type in ("E_SPAN", "P_SPAN"):
        src = m.type[0]
        hit = next((o for o in at if o["kind"] == "compare" and any(r["source"] == src and r.get("discrepant") for r in o["rows"])), None)
        m.detected = hit is not None
        m.outcome = f"{hit['id']}: {hit['title']}" if hit else "no span observation at the asset"
        if hit:
            loc = next(r["locator"]["text"] for r in hit["rows"] if r["source"] == src)
            m.locator_hit = loc.startswith(f"Slide {m.slide} ") if src == "P" else loc.startswith(f"{m.sheet}!") and f"{m.row}:" in loc
    elif m.type == "E_DELETE":
        hit = next((o for o in at if any(r["source"] == "E" and "not found" in r["value"] for r in o["rows"])), None)
        m.detected = hit is not None
        m.outcome = f"{hit['id']}: {hit['title']}" if hit else "no 'not found in the estimate' gap"
        m.locator_hit = None
    elif m.type in ("E_SHIFT", "NEAR_DUP"):
        pair = next((mp for mp in doc["matches"] if mp["b"]["source"] == "E" and abs((parse_chainage(mp["b"]["chainage_text"]) or 0) - m.new_ch) < 0.0011), None)
        orphan = next((o for o in visible if o.get("chainage") is not None and abs(o["chainage"] - m.new_ch) < 0.0011 and o["title"].startswith("Not listed")), None)
        # the defect must not be reported as an attribute change of the original (R-01); other rules anchored at the
        # same asset (e.g. an R-07 clearance group) exist in the control too and say nothing about the match
        merged = next((o for o in at if o["kind"] == "compare" and o.get("rule_id") == "R-01"), None)
        m.detected = (pair is not None or (m.type == "NEAR_DUP" and orphan is not None)) and merged is None
        if m.type == "E_SHIFT" and orphan is not None and pair is None:
            m.outcome = f"{orphan['id']}: reported as an extra structure instead of an uncertain match"
        else:
            m.outcome = (f"{pair['id']} in Match review" if pair else f"{orphan['id']}: {orphan['title']}" if orphan else "not surfaced") + \
                        (f"; but merged into {merged['id']}" if merged else "")
        loc = pair["b"]["locator"]["text"] if pair else (next((r["locator"]["text"] for r in orphan["rows"] if r["source"] == "E"), "") if orphan else "")
        m.locator_hit = (loc.startswith(f"{m.sheet}!") and f"{m.row}:" in loc) if m.detected else None
    elif m.type == "P_COUNT":
        hit = next((o for o in visible if o["rule_id"] == "R-02" and o["asset_type"] == m.cls), None)
        m.detected = hit is not None and any(r["source"] == "P" and r.get("discrepant") for r in hit["rows"])
        m.outcome = f"{hit['id']}: {hit['title']}" if hit else "no count observation"
        if hit:
            m.locator_hit = any(r["locator"]["text"].startswith(f"Slide {m.slide} ") for r in hit["rows"] if r["source"] == "P")


def _owner(key_meta: tuple, muts: list[Mutation]) -> Mutation | None:
    """The planted defect a new alert sits next to, if any."""
    cls, ch = key_meta
    for m in muts:
        if m.type == "P_COUNT":
            if cls == m.cls and ch is None:
                return m
        elif ch is not None and min(abs(ch - m.ch), abs(ch - (m.new_ch or m.ch))) <= NEAR_KM:
            return m
    return None


# ---------------------------------------------------------------- run
def run(copies: int = 6, seed: int = 2026, log=print) -> dict:
    root = settings.DATA_DIR
    base_dir = settings.analysis_dir
    baseline = json.loads((base_dir / "analysis.json").read_text(encoding="utf-8"))
    files = ingest_service.inventory(root)
    est = ingest_service.find(files, "estimate", ext=".xlsx")
    deck = ingest_service.find(files, "patsc", ext=".pptx")
    _, _, _, summary_p = patsc_ppt.extract(deck.path, deck.rel)
    summary_p_classes = {cls: (n, loc.text, note) for cls, (n, loc, note) in summary_p.items()}
    work = settings.package_runtime / "seeded"
    rng = random.Random(seed)
    plans = _plan(baseline, summary_p_classes, copies, rng)

    def analyse(name: str, muts: list[Mutation]) -> tuple[dict, float]:
        pkg_dir, out = work / name / "package", work / name / "analysis"
        _copy(root, pkg_dir, {est.rel, deck.rel})
        _mutate_workbook(est.path, pkg_dir / est.rel, [m for m in muts if m.type.startswith("E_") or m.type == "NEAR_DUP"])
        _mutate_deck(deck.path, pkg_dir / deck.rel, [m for m in muts if m.type.startswith("P_")])
        t = time.monotonic()
        doc = pipeline_service.run(root=pkg_dir, out_dir=out, drafts=False)
        return doc, time.monotonic() - t

    log("control: round-trip with no defect")
    control, secs = analyse("control", [])
    base_alerts, ctrl_alerts = _alerts(baseline), _alerts(control)
    control_res = CopyResult("control", [], sorted(set(ctrl_alerts) - set(base_alerts)), sorted(set(base_alerts) - set(ctrl_alerts)), round(secs, 1))
    clean_ids = {a["id"] for a in baseline["corridor"]["assets"]
                 if a["claims"] and not a.get("obs_id") and all(c["state"] == "agree" for c in a["claims"].values())}
    results = [control_res]
    for k, muts in enumerate(plans, 1):
        log(f"copy {k}: " + ", ".join(f"{m.type}@{fmt_ch(m.ch) if m.ch >= 0 else m.cls}" for m in muts))
        doc, secs = analyse(f"copy{k}", muts)
        alerts = _alerts(doc)
        for m in muts:
            if "→" in m.detail or m.type in ("E_DELETE", "NEAR_DUP") and m.detail:
                _score(m, alerts, doc)
            else:
                m.outcome = "not applied: the harness could not edit this cell, so it is excluded from the scores"
        new_keys = sorted(set(alerts) - set(ctrl_alerts))
        labelled = []
        for key in new_keys:
            m = _owner(alerts[key], muts)
            labelled.append(f"{m.type} · {key}" if m else f"FALSE ALERT · {key}")
        results.append(CopyResult(f"copy{k}", muts, labelled, sorted(set(ctrl_alerts) - set(alerts)), round(secs, 1)))

    summary = _summarise(results, len(clean_ids))
    out = {"run_on": date.today().isoformat(), "seed": seed, "copies": copies, "summary": summary,
           "results": [asdict(r) for r in results]}
    path = settings.package_runtime / "eval" / "evaluation.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    log(json.dumps(summary, indent=1))
    return out


def _summarise(results: list[CopyResult], n_clean: int) -> dict:
    fam: dict[str, dict[str, int]] = {}
    false_n = len(results[0].new_alerts) + len(results[0].lost_alerts)  # anything the harness alone changed
    untouched_d = n_clean
    loc_n = loc_d = not_applied = 0
    for res in results[1:]:
        untouched_d += n_clean - len([m for m in res.mutations if m.ch >= 0])
        false_n += len([a for a in res.new_alerts if a.startswith("FALSE")])
        for m in res.mutations:
            if m.outcome.startswith("not applied"):
                not_applied += 1
                continue
            f = fam.setdefault(FAMILY[m.type], {"planted": 0, "detected": 0, "alerts": 0})
            f["planted"] += 1
            f["detected"] += m.detected
            if m.locator_hit is not None:
                loc_d += 1
                loc_n += m.locator_hit
        for a in res.new_alerts:
            if not a.startswith("FALSE"):
                fam[FAMILY[a.split(" · ")[0]]]["alerts"] += 1
    return {"families": fam, "false_alerts": {"n": false_n, "d": untouched_d}, "locator_hits": {"n": loc_n, "d": loc_d},
            "control_differences": len(results[0].new_alerts) + len(results[0].lost_alerts), "not_applied": not_applied}


def as_coverage(ev: dict) -> dict:
    """The Coverage panel's shape: precision = detected / alerts raised near planted defects; recall = detected / planted."""
    s = ev["summary"]
    rows = [{"family": f, "precision": {"n": v["detected"], "d": max(v["alerts"], v["detected"])},
             "recall": {"n": v["detected"], "d": v["planted"]}} for f, v in s["families"].items()]
    planted = sum(v["planted"] for v in s["families"].values())
    return {"run_on": ev["run_on"], "sets": [
        {"name": "Synthetic tests", "description": f"{planted} defects of the types these checks target, seeded into {ev['copies']} copies of this "
                                                    f"package + 1 clean control" + (f" ({s['not_applied']} could not be planted, not scored)" if s.get("not_applied") else "")
                                                    + "; measures the checks, not engineering judgement",
         "rows": rows, "false_alerts": s["false_alerts"], "locator_hits": s["locator_hits"]}]}


# ---------------------------------------------------------------- held-out extraction set (labelled by scripts/check_heldout.py)
HELDOUT_CLASSES = ("MJB", "MNB", "BOX", "HPC", "VUP", "LVUP", "PUP")
HELDOUT_COLS = ["row_id", "asset_class", "sch_b_chainage", "sch_b_value", "sch_b_locator", "source", "tool_value", "tool_locator",
                "label_link_correct", "label_value_correct", "label_note"]


def heldout_path() -> Path:
    if settings.ACTIVE_PACKAGE:
        return settings.package_runtime / "eval" / "heldout.csv"
    return settings.DATA_DIR.parent / "eval" / "heldout.csv"


def freeze_heldout() -> Path:
    """Every third Schedule B row per class, with what the tool linked in each other source. The team fills the
    label_* columns (Y / N; for a 'not found' row, Y means the source really has no such structure). Never
    overwritten once written: the set is frozen."""
    import csv
    path = heldout_path()
    if path.exists():
        raise FileExistsError(f"{path} is frozen; delete it deliberately to re-freeze")
    doc = json.loads((settings.analysis_dir / "analysis.json").read_text(encoding="utf-8"))
    rows = []
    for cls in HELDOUT_CLASSES:
        assets = sorted((a for a in doc["corridor"]["assets"] if a["asset_type"] == cls and "S" in a["claims"]), key=lambda a: a["chainage"])
        for i, a in enumerate(assets):
            if i % 3:
                continue
            s = a["claims"]["S"]
            for src in "DPE":
                if not any(src in x["claims"] and x["claims"][src]["state"] != "missing" for x in assets):
                    continue  # this source never lists the class: nothing to label
                c = a["claims"].get(src)
                c = c if c and c["state"] != "missing" else None
                rows.append({"row_id": f"H{len(rows) + 1:03d}", "asset_class": CLASS_LABEL.get(cls, cls), "sch_b_chainage": fmt_ch(a["chainage"]),
                             "sch_b_value": s["value"], "sch_b_locator": s["locator"], "source": {"D": "P&P drawing", "P": "PATSC deck", "E": "Cost estimate"}[src],
                             "tool_value": c["value"] if c else "not found", "tool_locator": c["locator"] if c else "",
                             "label_link_correct": "", "label_value_correct": "", "label_note": ""})
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        fh.write(f"# frozen {date.today().isoformat()}; extraction rules were developed on this same package, so this measures "
                 "correctness on this package, not generalisation. Team-labelled, not engineer-reviewed.\n")
        w = csv.DictWriter(fh, fieldnames=HELDOUT_COLS)
        w.writeheader()
        w.writerows(rows)
    return path


def heldout_status() -> dict | None:
    """{frozen_on, rows, labelled} from the CSV, or None when not frozen."""
    import csv
    path = heldout_path()
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig") as fh:
        first = fh.readline()
        data = list(csv.DictReader(fh))
    m = re.search(r"frozen (\d{4}-\d{2}-\d{2})", first)
    labelled = sum(1 for r in data if r["label_link_correct"].strip())
    return {"frozen_on": m.group(1) if m else None, "rows": len(data), "labelled": labelled}


def score_heldout() -> dict | None:
    """The held-out extraction set as an evaluation set, once any row is labelled (scripts/check_heldout.py, or by hand).
    Per source: precision = linked rows whose value is right / linked rows labelled;
    recall = correct links / rows where the structure really is in the source."""
    import csv
    held = heldout_status()
    if not held or not held["labelled"]:
        return None
    with heldout_path().open(encoding="utf-8-sig") as fh:
        fh.readline()
        data = [r for r in csv.DictReader(fh) if r["label_link_correct"].strip()]
    yes = lambda v: v.strip().upper().startswith("Y")  # noqa: E731
    rows, wrong, linked_all, loc_ok = [], 0, 0, 0
    for src in ("P&P drawing", "PATSC deck", "Cost estimate"):
        rs = [r for r in data if r["source"] == src]
        if not rs:
            continue
        linked = [r for r in rs if r["tool_value"] != "not found"]
        good_link = [r for r in linked if yes(r["label_link_correct"])]
        missed = [r for r in rs if r["tool_value"] == "not found" and not yes(r["label_link_correct"])]
        value_ok = [r for r in good_link if yes(r["label_value_correct"])]
        rows.append({"family": f"{src} values", "precision": {"n": len(value_ok), "d": len(linked)},
                     "recall": {"n": len(good_link), "d": len(good_link) + len(missed)}})
        wrong += len(linked) - len(good_link)
        linked_all += len(linked)
        loc_ok += len(good_link)
    visual = sum(1 for r in data if "visual check" in r.get("label_note", ""))
    return {"name": "Independent source check (AI-assisted)",
            "description": f"{held['labelled']} of {held['rows']} frozen rows (frozen {held['frozen_on']}) re-read from the source by a second reader "
                           "that shares no parsing code with the extractors: raw worksheet rows, raw slide tables, OCR of each drawing callout"
                           + (f" ({visual} unreadable crops checked visually)" if visual else "")
                           + ". Every frozen row was one the tool had linked, so this measures link and value correctness, not misses. "
                             "Not engineer-reviewed.",
            "rows": rows, "false_alerts": {"n": wrong, "d": linked_all}, "locator_hits": {"n": loc_ok, "d": linked_all},
            "false_alerts_label": "Linked to the wrong structure", "locator_label": "Locator opens the right row"}


# ---------------------------------------------------------------- evidence behind the visible observations (scripts/check_evidence.py)
def evidence_check_set() -> dict | None:
    """Every evidence tile behind the officer's queue, re-read from its source by a second reader."""
    path = settings.package_runtime / "eval" / "evidence_check.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    printed = [x for x in data if x["status"] in ("confirmed", "contradicted", "unreadable")]
    names = {"S": "Schedules (A, B, D)", "D": "P&P drawings", "P": "PATSC deck", "E": "Cost estimate", "C": "Curve report"}
    rows = []
    for src, name in names.items():
        rs = [x for x in printed if x.get("source") == src]
        if rs:
            ok = sum(x["status"] == "confirmed" for x in rs)
            rows.append({"family": f"{name} values shown as evidence", "precision": {"n": ok, "d": len(rs)}, "recall": {"n": ok, "d": len(rs)}})
    visual = sum("visual check" in x.get("why", "") for x in printed)
    derived = sum(x["status"] == "derived" for x in data)
    wrong = sum(x["status"] == "contradicted" for x in printed)
    return {"name": "Evidence behind the queue (AI-assisted)",
            "description": f"All {len(data)} evidence tiles of the visible observations re-read from the cited spot by a second reader "
                           f"(OCR of the page region, raw cells, raw slide rows){f'; {visual} OCR misreads settled by looking at the crop' if visual else ''}; "
                           f"{derived} tiles are tallies the tool counted, not printed values. Not engineer-reviewed.",
            "rows": rows, "false_alerts": {"n": wrong, "d": len(printed)}, "locator_hits": {"n": len(printed) - wrong, "d": len(printed)},
            "false_alerts_label": "Shown value not found at the cited spot", "locator_label": "Cited spot shows the stated value"}
