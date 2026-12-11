"""Binary outputs: evidence images, register exports, and analysis runs."""
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.schemas.package import Evidence, Run
from app.services import evidence_service, export_service, project_service, review_service, run_service

router = APIRouter(prefix="/api")

MEDIA = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "json": "application/json",
    "pdf": "application/pdf",
}


@router.get("/evidence/{evidence_id}.png")
def get_evidence_png(evidence_id: str):
    return Response(evidence_service.render_png(evidence_id), media_type="image/png", headers={"Cache-Control": "max-age=3600"})


@router.get("/evidence/{evidence_id}", response_model=Evidence)
def get_evidence(evidence_id: str):
    return evidence_service.get_evidence(evidence_id)


@router.get("/export/{fmt}")
def get_export(fmt: Literal["xlsx", "json", "pdf"], reviewer: str = Query("Reviewer", max_length=120), db: Session = Depends(get_db)):
    project = project_service.get_project(db)
    rows = review_service.register(db)
    if fmt == "xlsx":
        body = export_service.to_xlsx(project, rows, reviewer)
    elif fmt == "json":
        body = export_service.to_json(project, rows)
    else:
        body = export_service.to_pdf(project, rows, review_service.list_observations(db), reviewer)
    name = f"clarification_register_{project.package_id}_{project.revision}.{fmt}"
    return Response(body, media_type=MEDIA[fmt], headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/run", response_model=Run)
def get_run():
    return run_service.current()


@router.post("/run", response_model=Run)
def post_run(simulate: Literal["ok", "fail"] = "ok"):
    return run_service.start(simulate_failure=simulate == "fail")
