from sqlalchemy.orm import Session

from app.schemas.package import CriteriaPack, Project, Revision
from app.services import package_service as pkg
from app.services import review_service as review


def get_project(db: Session) -> Project:
    raw = pkg.project_raw()
    raw["revisions"] = [Revision(**r) for r in raw["revisions"]]
    return Project(**raw, scope_confirmed_by=review.scope_confirmed_by(db))


def get_criteria(db: Session) -> CriteriaPack:
    pack = pkg.criteria()
    used: dict[str, list[str]] = {}
    for o in review.list_observations(db):
        if o.rule_id:
            used.setdefault(o.rule_id, []).append(o.id)
    for r in pack.rules:
        r.used_by = used.get(r.id, [])
    return pack
