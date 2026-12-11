"""Review desk API. Routes only validate, call a service and return; logic lives in app/services."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.schemas.observation import HousekeepingItem, Observation, ObservationEvent
from app.schemas.package import (
    Corridor,
    Coverage,
    CriteriaPack,
    Deliverable,
    DeliverableEvent,
    MatchEvent,
    MatchPair,
    PackageFile,
    Project,
    RegisterRow,
    RevisionDiff,
    RevisionEvent,
    ScopeEvent,
)
from app.services import package_service as pkg
from app.services import project_service, review_service

router = APIRouter(prefix="/api")


@router.get("/project", response_model=Project)
def get_project(db: Session = Depends(get_db)):
    return project_service.get_project(db)


@router.post("/project/scope", response_model=Project)
def post_scope(ev: ScopeEvent, db: Session = Depends(get_db)):
    review_service.set_scope(db, ev.action, ev.reviewer)
    return project_service.get_project(db)


@router.get("/files", response_model=list[PackageFile])
def get_files():
    return pkg.files()


@router.get("/deliverables", response_model=list[Deliverable])
def get_deliverables(db: Session = Depends(get_db)):
    return review_service.list_deliverables(db)


@router.post("/deliverables/{deliverable_id}/events", response_model=Deliverable)
def post_deliverable_event(deliverable_id: str, ev: DeliverableEvent, db: Session = Depends(get_db)):
    return review_service.add_deliverable_event(db, deliverable_id, ev.action, ev.reviewer)


@router.get("/observations", response_model=list[Observation])
def get_observations(db: Session = Depends(get_db)):
    return review_service.list_observations(db)


@router.get("/observations/{obs_id}", response_model=Observation)
def get_observation(obs_id: str, db: Session = Depends(get_db)):
    return review_service.get_observation(db, obs_id)


@router.post("/observations/{obs_id}/events", response_model=Observation)
def post_observation_event(obs_id: str, ev: ObservationEvent, db: Session = Depends(get_db)):
    return review_service.add_observation_event(db, obs_id, ev)


@router.get("/housekeeping", response_model=list[HousekeepingItem])
def get_housekeeping():
    return pkg.housekeeping()


@router.get("/corridor", response_model=Corridor)
def get_corridor():
    return pkg.corridor()


@router.get("/matches", response_model=list[MatchPair])
def get_matches(db: Session = Depends(get_db)):
    return review_service.list_matches(db)


@router.post("/matches/{match_id}/events", response_model=MatchPair)
def post_match_event(match_id: str, ev: MatchEvent, db: Session = Depends(get_db)):
    return review_service.add_match_event(db, match_id, ev.decision, ev.reviewer)


@router.get("/coverage", response_model=Coverage)
def get_coverage():
    return pkg.coverage()


@router.get("/revisions", response_model=RevisionDiff)
def get_revisions(db: Session = Depends(get_db)):
    return review_service.revision_diff(db)


@router.post("/revisions/{item_id}/events", response_model=RevisionDiff)
def post_revision_event(item_id: str, ev: RevisionEvent, db: Session = Depends(get_db)):
    return review_service.add_revision_event(db, item_id, ev.action, ev.reviewer)


@router.get("/register", response_model=list[RegisterRow])
def get_register(db: Session = Depends(get_db)):
    return review_service.register(db)


@router.get("/criteria", response_model=CriteriaPack)
def get_criteria(db: Session = Depends(get_db)):
    return project_service.get_criteria(db)
