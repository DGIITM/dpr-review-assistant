"""A labelled synthetic resubmission (R2) and the R1 → R2 revision diff.

The sample package has one revision, so the "did the consultant fix it?" screen needs a second one. R2
is a hard-linked copy of the package with a few edits to the estimate and the PATSC deck. The edits are
chosen by rule from R1's own observations, so no package value is written in code:

* resolve: R-01 span findings where only the estimate differs get the agreed span in the estimate (up to 2);
  an R-02 count finding that is off by one in the deck summary gets the Schedule B count
* partly correct: an R-02 count finding off by 2 or more moves one step closer, but still differs
* new: one structure where every document agreed gets a different span in the estimate

The PDFs are unchanged ("not resubmitted"), so findings that live there persist. R2 is analysed with a
copy of R1's ID map, so the same finding keeps its ID and the diff is a plain comparison of IDs.
Closing a resolved item still needs an officer.
"""
import json
import re
import shutil
from datetime import date
from pathlib import Path

import openpyxl
from pptx import Presentation

from app.core.config import settings
from app.services import eval_service, ingest_service, pipeline_service
from app.services.extract.normalise import fmt_ch, parse_span, span_text

SRC = {"S": "SCH", "D": "DWG", "P": "PPT", "E": "EST", "C": "CRV", "M": "MAIN"}


def r2_dir() -> Path:
    return settings.package_runtime / "revisions" / "R2"


def diff_path() -> Path:
    return r2_dir() / "diff.json"


def _visible(doc: dict) -> dict[str, dict]:
    return {o["id"]: o for o in doc["observations"] if not o.get("show_when")}


def _values(o: dict) -> str:
    if not o.get("rows"):
        return o.get("summary", "")
    return " · ".join(f"{SRC.get(r['source'], r['source'])} {r['value']}" + (" ✗" if r.get("discrepant") else "") for r in o["rows"])


def _locator(o: dict, rev: str) -> str:
    rows = o.get("rows") or []
    r = next((r for r in rows if r.get("discrepant")), rows[0] if rows else None)
    if r:
        return f"{rev} {r['locator']['text']}"
    if o.get("speed"):
        return f"{rev} {o['speed']['curves'][0]['locator']['text']}"
    return f"{rev} {o.get('gap', {}).get('referenced_by', '—')}"


def _head(o: dict) -> str:
    return f"{o['asset']} @ {fmt_ch(o['chainage'])}" if o.get("chainage") is not None and o["kind"] != "speed" else o["asset"]


def _plan(r1: dict) -> list[dict]:
    vis = list(_visible(r1).values())
    edits: list[dict] = []
    span_only_e = [o for o in vis if o["rule_id"] == "R-01" and o["kind"] == "compare" and o.get("attribute") == "Span arrangement"
                   and {r["source"] for r in o["rows"] if r.get("discrepant")} == {"E"}]
    for o in sorted(span_only_e, key=lambda o: o["chainage"])[:2]:
        agreed = next(r["value"] for r in o["rows"] if not r.get("discrepant") and "not found" not in r["value"])
        e = next(r for r in o["rows"] if r["source"] == "E")
        edits.append({"kind": "resolve", "obs": o["id"], "file": "E", "locator": e["locator"]["text"], "span": agreed,
                      "text": f"Estimate {e['locator']['text']} changed {e['value']} → {agreed}"})
    for o in (o for o in vis if o["rule_id"] == "R-02"):
        s = next((r for r in o["rows"] if r["source"] == "S" and not r.get("discrepant")), None)
        p = next((r for r in o["rows"] if r["source"] == "P" and r.get("discrepant")), None)
        if not (s and p):
            continue
        n_s, n_p = int(s["value"]), int(p["value"])
        new = n_s if abs(n_p - n_s) == 1 else n_p + (1 if n_s > n_p else -1)
        edits.append({"kind": "resolve" if new == n_s else "partial", "obs": o["id"], "file": "P", "cls": o["asset_type"],
                      "locator": p["locator"]["text"], "old": n_p, "new": new,
                      "text": f"PATSC summary {p['locator']['text']} changed {n_p} → {new}"})
    clean = [a for a in r1["corridor"]["assets"] if a["claims"] and not a.get("obs_id") and "E" in a["claims"]
             and all(c["state"] == "agree" for c in a["claims"].values())
             and all(abs(a["chainage"] - x["chainage"]) > 1.0 for x in vis if x.get("chainage") is not None)]
    if clean:
        a = sorted(clean, key=lambda a: a["chainage"])[len(clean) // 2]
        old = parse_span(a["claims"]["E"]["value"])
        new = eval_service._bump_span(old)
        edits.append({"kind": "new", "obs": None, "file": "E", "locator": a["claims"]["E"]["locator"], "span": span_text(new),
                      "cls": a["asset_type"], "ch": a["chainage"],
                      "text": f"Estimate {a['claims']['E']['locator']} changed {span_text(old)} → {span_text(new)}"})
    return edits


def _apply(root: Path, dest: Path, edits: list[dict]) -> None:
    files = ingest_service.inventory(root)
    est = ingest_service.find(files, "estimate", ext=".xlsx")
    deck = ingest_service.find(files, "patsc", ext=".pptx")
    eval_service._copy(root, dest, {est.rel, deck.rel})
    wb = openpyxl.load_workbook(est.path, data_only=True)
    for e in (e for e in edits if e["file"] == "E"):
        sheet, row = eval_service._locator_parts(e["locator"])
        eval_service.edit_estimate_span(wb[sheet], row, parse_span(e["span"]))
    wb.save(dest / est.rel)
    prs = Presentation(str(deck.path))
    slides = list(prs.slides)
    for e in (e for e in edits if e["file"] == "P"):
        slide = slides[int(re.match(r"Slide (\d+)", e["locator"]).group(1)) - 1]
        e["applied"] = eval_service.edit_count(slide, e["cls"], e["old"], e["new"])
    prs.save(str(dest / deck.rel))


def build(log=print) -> dict:
    """Make R2, analyse it, and write the R1 → R2 diff. About 30 s."""
    r1_dir = settings.analysis_dir
    r1 = json.loads((r1_dir / "analysis.json").read_text(encoding="utf-8"))
    edits = _plan(r1)
    pkg_dir, out = r2_dir() / "package", r2_dir() / "analysis"
    log("R2 edits:\n  " + "\n  ".join(e["text"] for e in edits))
    _apply(settings.DATA_DIR, pkg_dir, edits)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy2(r1_dir / "id_map.json", out / "id_map.json")  # same finding → same ID in both revisions
    r2 = pipeline_service.run(root=pkg_dir, out_dir=out, drafts=False)
    diff = compare(r1, r2, edits)
    diff_path().write_text(json.dumps(diff, indent=1, ensure_ascii=False), encoding="utf-8")
    log(f"diff: " + ", ".join(f"{k} {sum(1 for i in diff['items'] if i['kind'] == k)}" for k in ("resolved", "persists", "new")))
    return diff


def compare(r1: dict, r2: dict, edits: list[dict]) -> dict:
    v1, v2 = _visible(r1), _visible(r2)
    by_obs = {e["obs"]: e for e in edits if e["obs"]}
    assets2 = {(a["asset_type"], round(a["chainage"], 3)): a for a in r2["corridor"]["assets"]}
    items = []
    for oid, o in v1.items():
        edit = by_obs.get(oid)
        if oid not in v2:
            a = assets2.get((o["asset_type"], round(o["chainage"], 3))) if o.get("chainage") is not None else None
            after = (" · ".join(f"{SRC[s]} {c['value']}" for s, c in a["claims"].items() if c["state"] != "missing") + " — all agree") if a \
                else (f"{edit['text'].split(' changed ')[0]} now {edit['new']} — counts agree" if edit and "new" in edit else "no longer raised")
            items.append({"id": oid, "kind": "resolved", "asset": _head(o), "attribute": o.get("attribute") or o["title"],
                          "before": _values(o), "before_locator": _locator(o, "R1"), "after": after,
                          "after_locator": f"R2 {edit['locator']}" if edit else "R2 (re-analysed)", "earlier_decision": "—",
                          "note": (f"Synthetic R2 edit: {edit['text']}. " if edit else "") + "Machine proposes resolved; an officer closes it."})
            continue
        n = v2[oid]
        before, after = _values(o), _values(n)
        note = "Not changed in R2." if before == after else "Changed in R2 but the documents still differ."
        if edit:
            note = f"Partly corrected (synthetic R2 edit: {edit['text']}); the documents still differ."
        if o["rule_id"] == "R-01" and before == after and "S" in {r["source"] for r in o.get("rows", []) if r.get("discrepant")}:
            note += " Schedule B (PDF) was not resubmitted."
        items.append({"id": oid, "kind": "persists", "asset": _head(o), "attribute": o.get("attribute") or o["title"], "before": before,
                      "before_locator": _locator(o, "R1"), "after": after, "after_locator": _locator(n, "R2"), "earlier_decision": "—", "note": note})
    for oid, n in v2.items():
        if oid in v1:
            continue
        edit = next((e for e in edits if e["kind"] == "new" and n.get("chainage") is not None and abs(n["chainage"] - e["ch"]) < 0.0011), None)
        a1 = next((a for a in r1["corridor"]["assets"] if n.get("chainage") is not None and a["asset_type"] == n["asset_type"]
                   and abs(a["chainage"] - n["chainage"]) < 0.0011), None)
        before = (" · ".join(f"{SRC[s]} {c['value']}" for s, c in a1["claims"].items() if c["state"] != "missing") + " — all agreed") if a1 else "not raised in R1"
        items.append({"id": oid, "kind": "new", "asset": _head(n), "attribute": n.get("attribute") or n["title"], "before": before,
                      "before_locator": "R1 " + (a1["claims"]["E"]["locator"] if a1 and "E" in a1["claims"] else "—"),
                      "after": _values(n), "after_locator": _locator(n, "R2"), "earlier_decision": "—",
                      "note": ("Introduced in R2 (synthetic edit: " + edit["text"] + ")." if edit else "Raised for the first time in R2.")})
    order = {"new": 0, "resolved": 1, "persists": 2}
    items.sort(key=lambda i: (order[i["kind"]], i["id"]))
    return {"from": "R1", "to": "R2", "to_label": "Rev R2 · synthetic", "made_on": date.today().isoformat(),
            "edits": edits, "items": items}
