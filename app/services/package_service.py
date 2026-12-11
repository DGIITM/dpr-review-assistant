"""Source of the analysed package. In mock mode it reads the synthetic fixture; in real mode it reads the
analysis document the pipeline wrote for DATA_DIR (runtime/analysis/). Everything above this layer is
identical in both modes."""
import json
from functools import lru_cache
from typing import Any

from app.core.config import settings
from app.services.extract.normalise import fmt_ch
from app.schemas.observation import HousekeepingItem, Observation
from app.schemas.package import (
    ChainageAnchor,
    Claim,
    Corridor,
    CorridorAsset,
    CorridorCurve,
    Coverage,
    CriteriaPack,
    Deliverable,
    MatchPair,
    PackageFile,
    RevisionItem,
)

LANE_STATE = {"a": "agree", "c": "conflict", "u": "uncertain", "m": "missing"}
CLAIM_DEFAULT = {"agree": "Consistent with other sources", "uncertain": "Candidate within tolerance", "missing": "—", "conflict": "Differs"}
SOURCE_NAMES = {"S": "Schedule B", "D": "P&P drawing", "P": "PATSC deck", "E": "Cost estimate", "C": "Curve report", "M": "Main report"}


def is_real() -> bool:
    return settings.DATA_MODE == "real"


def _empty() -> dict[str, Any]:
    """Real mode before the first analysis run: an empty package, so every screen renders its empty state."""
    return {
        "project": {"package_id": "PACKAGE", "name": "No analysis yet: click Run analysis", "short_name": "Package", "mode": "—", "stage": "—",
                    "design_from": 0.0, "design_to": 0.0, "length_km": 0.0, "revision": "R?", "revisions": [],
                    "chainage_system": "Design chainage", "criteria_pack_version": "—", "synthetic": False},
        "run_facts": {"files": 0, "pages": 0, "sheets": 0, "slides": 0, "extractor_version": "—", "request_drafter": "—", "criteria_pack": "—"},
        "files": [], "deliverables": [], "observations": [], "housekeeping": [],
        "corridor": {"extent": [0.0, 1.0], "lanes": ["S", "D", "P", "E"], "asset_types": {}, "assets": [], "speed_sections": [], "curves": [], "anchors": []},
        "matches": [], "coverage": {"rows": [], "failures": [], "evaluation": None, "held_out_frozen_on": None},
        "revision_diff": {"from": "R?", "to": "R?", "items": []}, "criteria": {"version": "—", "review_status": "—", "rules": []},
    }


@lru_cache(maxsize=1)
def _raw() -> dict[str, Any]:
    if is_real():
        path = settings.analysis_dir / "analysis.json"
        if not path.exists():
            return _empty()
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    with open(settings.FIXTURES_DIR / "demo_package.json", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def _evidence_index() -> dict[str, dict]:
    path = settings.analysis_dir / "evidence.json"
    if not is_real() or not path.exists():
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def has_analysis() -> bool:
    return not is_real() or (settings.analysis_dir / "analysis.json").exists()


def reload() -> None:
    """Drop cached package data after a new analysis run."""
    _raw.cache_clear()
    _observations.cache_clear()
    _evidence_index.cache_clear()


def package_id() -> str:
    return _raw()["project"]["package_id"]


def _r2_diff() -> dict | None:
    if not is_real():
        return None
    from app.services.revision_service import diff_path
    path = diff_path()
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def project_raw() -> dict[str, Any]:
    p = dict(_raw()["project"])
    d = _r2_diff()
    if d:  # the labelled synthetic resubmission, made by scripts/make_resubmission.py
        p["revisions"] = [*p["revisions"], {"id": d["to"], "label": d["to_label"], "date": d["made_on"]}]
    return p


def run_facts_raw() -> dict[str, Any]:
    return dict(_raw()["run_facts"])


def files() -> list[PackageFile]:
    return [PackageFile(**f) for f in _raw()["files"]]


def deliverables() -> list[Deliverable]:
    return [Deliverable(**d) for d in _raw()["deliverables"]]


def _locator(obs_id: str, tag: str, value: Any) -> dict[str, Any]:
    if isinstance(value, str):
        value = {"text": value}
    return {**value, "evidence_id": value.get("evidence_id") or f"{obs_id}.{tag}"}


@lru_cache(maxsize=1)
def _observations() -> dict[str, tuple[Observation, dict | None]]:
    out: dict[str, tuple[Observation, dict | None]] = {}
    for raw in _raw()["observations"]:
        o = json.loads(json.dumps(raw))
        show_when = o.pop("show_when", None)
        ev_ids: list[str] = []
        for i, row in enumerate(o.get("rows", [])):
            row["locator"] = _locator(o["id"], f"r{i}", row["locator"])
            if "not found" not in row["value"] and "(searched)" not in row["locator"]["text"]:
                ev_ids.append(row["locator"]["evidence_id"])
        if o.get("speed"):
            sp = o["speed"]
            sp["schedule_ref"] = _locator(o["id"], "sd", sp["schedule_ref"])
            for i, cv in enumerate(sp["curves"]):
                cv["locator"] = _locator(o["id"], f"c{i}", cv["locator"])
            ev_ids = [cv["locator"]["evidence_id"] for cv in sp["curves"]]
            if o.get("rule_id") != "R-09":  # R-09's reference is the IRC table itself, not a page of the package
                ev_ids.append(sp["schedule_ref"]["evidence_id"])
        if o.get("chainage") is None and not o.get("chainage_text"):
            o["chainage_text"] = "—"
        if not o.get("match_items") and o["kind"] == "compare":
            o["match_items"] = [
                {"mark": "yes", "text": f"Same structure class ({o['asset_type']})"},
                {"mark": "yes", "text": "Same design chainage (exact)"},
                {"mark": "no", "text": f"{o.get('attribute') or 'Value'} NOT used for identity"},
            ]
        o["evidence_ids"] = ev_ids[:4]
        head = f"{o['asset']} @ {fmt_ch(o['chainage'])}" if o.get("chainage") is not None else o["asset"]
        if o.get("request_template"):
            pass  # the pipeline wrote a check-specific template
        elif o["kind"] == "gap":
            g = o["gap"]
            o["request_template"] = f"{g['item']} (referenced by {g['referenced_by']}). {g['action']}."
        else:
            o["request_template"] = (
                f"Please confirm the governing {(o.get('attribute') or 'value').lower()} for the {head.lower()}, "
                "cite the governing document and revision, and state which document will be revised."
            )
        out[o["id"]] = (Observation(**o), show_when)
    return out


def observations() -> list[tuple[Observation, dict | None]]:
    """All observations with their visibility condition (None = always visible)."""
    return [(o.model_copy(deep=True), sw) for o, sw in _observations().values()]


def housekeeping() -> list[HousekeepingItem]:
    return [HousekeepingItem(**h) for h in _raw()["housekeeping"]]


def corridor() -> Corridor:
    c = _raw()["corridor"]
    rows_by_obs = {o.id: {r.source: r for r in o.rows} for o, _ in _observations().values()}
    assets = [CorridorAsset(**a) for a in c["assets"] if isinstance(a, dict)]  # real mode: full records
    for aid, ch, typ, states, *rest in (a for a in c["assets"] if not isinstance(a, dict)):  # fixture: compact rows
        obs_id = rest[0] if rest else None
        claims = {}
        for lane, s in zip(c["lanes"], states):
            st = LANE_STATE[s]
            row = rows_by_obs.get(obs_id, {}).get(lane) if obs_id else None
            claims[lane] = Claim(state=st, value=row.value if row else CLAIM_DEFAULT[st], locator=row.locator.text if row else ("searched, not found" if st == "missing" else "—"))
        assets.append(CorridorAsset(id=aid, chainage=ch, asset_type=typ, claims=claims, obs_id=obs_id))

    def sched_speed(ch: float) -> int:
        for a, b, v in c["speed_sections"]:
            if a <= ch < b:
                return v
        return c["speed_sections"][-1][2]

    curves = [CorridorCurve(**cv) for cv in c["curves"] if isinstance(cv, dict)]
    for cid, ch, ctype, v, *rest in (cv for cv in c["curves"] if not isinstance(cv, dict)):
        sd = sched_speed(ch)
        curves.append(CorridorCurve(id=cid, chainage=ch, curve_type=ctype, v_tagged=v, schedule_d_speed=sd, flagged=v < sd, obs_id=rest[0] if rest else None))
    return Corridor(
        extent=tuple(c["extent"]),
        lanes=c["lanes"],
        asset_types=c["asset_types"],
        assets=assets,
        speed_sections=[tuple(s) for s in c["speed_sections"]],
        curves=curves,
        anchors=[ChainageAnchor(**a) for a in c["anchors"]],
    )


def matches() -> list[MatchPair]:
    out = []
    for m in _raw()["matches"]:
        m = json.loads(json.dumps(m))
        for side in ("a", "b"):
            m[side]["locator"] = _locator(m["id"], side, m[side]["locator"])
        out.append(MatchPair(**m))
    return out


def coverage() -> Coverage:
    cov = dict(_raw()["coverage"])
    if is_real():  # the seeded evaluation is run separately (scripts/run_seeded_eval.py) and survives re-analysis
        path = settings.package_runtime / "eval" / "evaluation.json"
        from app.services.eval_service import as_coverage, evidence_check_set, heldout_status, score_heldout
        if path.exists():
            cov["evaluation"] = as_coverage(json.loads(path.read_text(encoding="utf-8")))
        labelled = score_heldout()
        if labelled and cov.get("evaluation"):
            cov["evaluation"]["sets"].append(labelled)
        from app.services import ocr_eval_service
        if ocr_eval_service.result_path().exists() and cov.get("evaluation"):
            cov["evaluation"]["sets"].append(ocr_eval_service.as_set(json.loads(ocr_eval_service.result_path().read_text(encoding="utf-8"))))
        ev_check = evidence_check_set()
        if ev_check and cov.get("evaluation"):
            cov["evaluation"]["sets"].append(ev_check)
        from app.services import layout_eval_service
        if layout_eval_service.result_path().exists() and cov.get("evaluation"):
            cov["evaluation"]["sets"].append(layout_eval_service.as_set(json.loads(layout_eval_service.result_path().read_text(encoding="utf-8"))))
        held = heldout_status()
        if held:
            cov["held_out_frozen_on"] = held["frozen_on"]
            cov["held_out_labelled"] = {"n": held["labelled"], "d": held["rows"]}
    return Coverage(**cov)


def revision_items() -> tuple[str, str, list[RevisionItem]]:
    r = _r2_diff() or _raw()["revision_diff"]
    return r["from"], r["to"], [RevisionItem(**i) for i in r["items"]]


def criteria() -> CriteriaPack:
    return CriteriaPack(**_raw()["criteria"])


def evidence_source(evidence_id: str) -> dict[str, Any] | None:
    """Resolve an evidence id to {source, label, locator, discrepant} (real mode: plus where to render it from)."""
    if is_real():
        return _evidence_index().get(evidence_id)
    owner, _, tag = evidence_id.rpartition(".")
    if owner in _observations():
        o, _ = _observations()[owner]
        if tag.startswith("r") and tag[1:].isdigit() and int(tag[1:]) < len(o.rows):
            r = o.rows[int(tag[1:])]
            return {"source": r.source, "label": r.value, "locator": r.locator.text, "discrepant": r.discrepant}
        if o.speed and tag.startswith("c") and tag[1:].isdigit() and int(tag[1:]) < len(o.speed.curves):
            cv = o.speed.curves[int(tag[1:])]
            label = f"{cv.id} · K {cv.k_value:g}" if cv.k_value is not None else f"{cv.id} · R {cv.radius_m:g} m"
            return {"source": "C", "label": label + f" · V {cv.v_tagged}", "locator": cv.locator.text, "discrepant": True}
        if o.speed and tag == "sd":
            return {"source": "S", "source_name": "Schedule D", "label": f"{o.speed.required_speed} km/h", "locator": o.speed.schedule_ref.text, "discrepant": False}
    for m in matches():
        if m.id == owner and tag in ("a", "b"):
            side = m.a if tag == "a" else m.b
            return {"source": side.source, "label": f"{side.chainage_text} · {side.attrs}", "locator": side.locator.text, "discrepant": False}
    return None
