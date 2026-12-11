"""Package library: list, select and upload DPR packages (real mode)."""
import zipfile

from fastapi import APIRouter, File, UploadFile

from app.schemas.package import PackageEntry, PackageSelect
from app.services import library_service

router = APIRouter(prefix="/api")


@router.get("/packages", response_model=list[PackageEntry])
def get_packages():
    return library_service.packages()


@router.post("/packages/select", response_model=list[PackageEntry])
def post_select(body: PackageSelect):
    return library_service.select(body.id)


@router.post("/packages/upload", response_model=PackageEntry)
def post_upload(file: UploadFile = File(...)):
    try:
        return library_service.upload(file.filename or "", file.file)
    except zipfile.BadZipFile as exc:
        raise library_service.LibraryError(f"Not a valid zip file: {exc}") from exc
