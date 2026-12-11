"""Officer actions. Every action is appended to review_events; current state is a fold over them."""
from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.review_event import ReviewEvent
from app.schemas.common import AuditEntry
from app.schemas.observation import Observation, ObservationEvent, ObservationState
from app.schemas.package import Deliverable, MatchPair, RegisterRow, RevisionDiff, Revision
from app.services import package_service as pkg

SEV_LABEL = {"critical": "Critical", "major": "Major", "minor": "Minor", "advisory": "Advisory"}


class NotFound(LookupError):
    pass


def _events(db: Session, subject_type: str, subject_id: str | None = None) -> list[ReviewEvent]:
    q = select(ReviewEvent).where(ReviewEvent.package_id == pkg.package_id(), ReviewEvent.subject_type == subject_type)
    if subject_id is not None:
        q = q.where(ReviewEvent.subject_id == subject_id)
    return list(db.scalars(q.order_by(ReviewEvent.id)))


def _add(db: Session, subject_type: str, subject_id: str, action: str, reviewer: str, payload: dict) -> None:
    db.add(ReviewEvent(package_id=pkg.package_id(), subject_type=subject_type, subject_id=subject_id, action=action, payload=payload, reviewer=reviewer.strip()))
    db.commit()


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


# ---- observations -----------------------------------------------------------
def _describe(e: ReviewEvent) -> str:
    p = e.payload or {}
    text = {
        "accept": "Accepted · added to register",
        "dismiss": f"Dismissed (“{p.get('reason', '')}”)",
        "need_evidence": "Marked “need evidence”",
        "reopen": "Reopened",
        "set_severity": f"Severity changed to {SEV_LABEL.get(p.get('value'), p.get('value'))}",
        "edit_request": "Request edited",
        "remark": "Remark",
    }.get(e.action, e.action)
    if p.get("remark"):
        text += f" · remark: {p['remark']}"
    return text


def fold_observation(events: list[ReviewEvent]) -> ObservationState:
    st = ObservationState()
    status_of = {"accept": "accepted", "dismiss": "dismissed", "need_evidence": "evidence", "reopen": "pending"}
    for e in events:
        if e.action in status_of:
            st.status = status_of[e.action]
        elif e.action == "set_severity":
            st.severity_override = e.payload.get("value")
        elif e.action == "edit_request":
            st.request_text = e.payload.get("value")
        st.audit.append(AuditEntry(at=_iso(e.created_at), reviewer=e.reviewer, text=_describe(e)))
    return st


def match_decisions(db: Session) -> dict[str, tuple[str | None, str]]:
    out: dict[str, tuple[str | None, str]] = {}
    for e in _events(db, "match"):
        d = e.payload.get("decision")
        out[e.subject_id] = (None if d == "clear" else d, e.reviewer)
    return out


def _visible(show_when: dict | None, decisions: dict[str, tuple[str | None, str]]) -> bool:
    if not show_when:
        return True
    return decisions.get(show_when["match"], (None, ""))[0] == show_when["decision"]


def list_observations(db: Session) -> list[Observation]:
    decisions = match_decisions(db)
    by_subject: dict[str, list[ReviewEvent]] = defaultdict(list)
    for e in _events(db, "obs"):
        by_subject[e.subject_id].append(e)
    out = []
    for o, sw in pkg.observations():
        if _visible(sw, decisions):
            o.state = fold_observation(by_subject.get(o.id, []))
            out.append(o)
    return out


def get_observation(db: Session, obs_id: str) -> Observation:
    for o in list_observations(db):
        if o.id == obs_id:
            return o
    raise NotFound(obs_id)


def add_observation_event(db: Session, obs_id: str, ev: ObservationEvent) -> Observation:
    get_observation(db, obs_id)  # 404 if hidden or unknown
    payload = ev.model_dump(exclude={"action", "reviewer"}, exclude_none=True)
    _add(db, "obs", obs_id, ev.action, ev.reviewer, payload)
    return get_observation(db, obs_id)


# ---- matches ------------------------------------------------------------------
def list_matches(db: Session) -> list[MatchPair]:
    decisions = match_decisions(db)
    out = []
    for m in pkg.matches():
        d, who = decisions.get(m.id, (None, ""))
        m.decision, m.decided_by = d, (who if d else None)
        out.append(m)
    return out


def add_match_event(db: Session, match_id: str, decision: str, reviewer: str) -> MatchPair:
    if match_id not in {m.id for m in pkg.matches()}:
        raise NotFound(match_id)
    _add(db, "match", match_id, "decide", reviewer, {"decision": decision})
    return next(m for m in list_matches(db) if m.id == match_id)


# ---- scope, deliverables, revisions -------------------------------------------
def scope_confirmed_by(db: Session) -> str | None:
    evs = _events(db, "scope")
    return evs[-1].reviewer if evs and evs[-1].action == "confirm" else None


def set_scope(db: Session, action: str, reviewer: str) -> None:
    _add(db, "scope", "scope", action, reviewer, {})


def list_deliverables(db: Session) -> list[Deliverable]:
    added: dict[str, bool] = {}
    for e in _events(db, "deliverable"):
        added[e.subject_id] = e.action == "add_to_register"
    accepted = {o.id for o in list_observations(db) if o.state.status == "accepted"}
    out = []
    for d in pkg.deliverables():
        d.in_register = added.get(d.id, False) or (d.obs_id in accepted if d.obs_id else False)
        out.append(d)
    return out


def add_deliverable_event(db: Session, deliverable_id: str, action: str, reviewer: str) -> Deliverable:
    if deliverable_id not in {d.id for d in pkg.deliverables()}:
        raise NotFound(deliverable_id)
    _add(db, "deliverable", deliverable_id, action, reviewer, {})
    return next(d for d in list_deliverables(db) if d.id == deliverable_id)


def revision_diff(db: Session) -> RevisionDiff:
    closed: dict[str, str | None] = {}
    for e in _events(db, "revision"):
        closed[e.subject_id] = e.reviewer if e.action == "close" else None
    frm, to, items = pkg.revision_items()
    revs = {r["id"]: Revision(**r) for r in pkg.project_raw()["revisions"]}
    states = {o.id: o.state for o in list_observations(db)} if pkg.is_real() else {}
    for i in items:
        i.closed_by = closed.get(i.id)
        st = states.get(i.id)
        if st is not None and i.earlier_decision == "—":
            last = next((a for a in reversed(st.audit) if a.text and st.status != "pending"), None)
            i.earlier_decision = (f"{st.status.capitalize()} on R1" + (f" · {last.reviewer}" if last else "")) if st.status != "pending"                 else "No decision on R1 yet"
    return RevisionDiff(from_rev=revs[frm], to_rev=revs[to], items=items)


def add_revision_event(db: Session, item_id: str, action: str, reviewer: str) -> RevisionDiff:
    _, _, items = pkg.revision_items()
    item = next((i for i in items if i.id == item_id), None)
    if item is None:
        raise NotFound(item_id)
    if item.kind != "resolved":
        raise ValueError("only items the machine marks as candidate-resolved can be closed")
    _add(db, "revision", item_id, action, reviewer, {})
    return revision_diff(db)


# ---- register -----------------------------------------------------------------
def head(o: Observation) -> str:
    return f"{o.asset} @ {pkg.fmt_ch(o.chainage)}" if o.chainage is not None else o.asset


def register(db: Session) -> list[RegisterRow]:
    rows = []
    for o in list_observations(db):
        if o.state.status != "accepted":
            continue
        if o.state.request_text:
            req, origin = o.state.request_text, "officer_edited"
        elif o.request_draft:
            req, origin = o.request_draft, "ai_draft"
        else:
            req, origin = o.request_template, "template"
        locs = [r.locator.text for r in o.rows] + ([o.gap.referenced_by] if o.gap else [])
        if o.speed:
            locs = [c.locator.text for c in o.speed.curves] + [o.speed.schedule_ref.text]
        rows.append(RegisterRow(id=o.id, chainage_text=o.chainage_text or pkg.fmt_ch(o.chainage), asset=head(o), request=req, request_origin=origin,
                                severity=o.state.severity_override or o.severity, locators=locs, status="Open", kind="observation"))
    for d in list_deliverables(db):
        if d.in_register and not (d.obs_id and any(r.id == d.obs_id for r in rows)):
            rows.append(RegisterRow(id=d.id, chainage_text="—", asset=d.name, request=f"{d.referenced_by}, but not found in the package. Please submit it or state why it is not required.",
                                    request_origin="template", severity="major" if d.status == "missing" else "minor", locators=[d.referenced_by], status="Open", kind="deliverable"))
    return rows
