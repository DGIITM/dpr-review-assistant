from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import init_db
from app.routes import files, packages, review
from app.services import library_service
from app.services.evidence_service import EvidenceNotFound
from app.services.review_service import NotFound


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    library_service.restore()
    yield


app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)
app.include_router(review.router)
app.include_router(files.router)
app.include_router(packages.router)


@app.exception_handler(NotFound)
@app.exception_handler(EvidenceNotFound)
async def _not_found(_: Request, exc: LookupError):
    return JSONResponse({"detail": f"Not found: {exc}"}, status_code=404)


@app.exception_handler(library_service.LibraryError)
async def _library(_: Request, exc: Exception):
    return JSONResponse({"detail": str(exc)}, status_code=409)


@app.exception_handler(ValueError)
async def _conflict(_: Request, exc: ValueError):
    return JSONResponse({"detail": str(exc)}, status_code=409)


app.mount("/vendor", StaticFiles(directory=settings.FRONTEND_DIR / "vendor"), name="vendor")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(settings.FRONTEND_DIR / "index.html", headers={"Cache-Control": "no-cache"})
