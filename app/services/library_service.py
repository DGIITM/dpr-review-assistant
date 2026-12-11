"""Package library: choose which DPR package the desk reviews, or upload a new one, without restarting.

Every sub-folder of PACKAGES_DIR (and of PACKAGES_DIR/uploads/) that holds DPR files is a package. Selecting one
points DATA_DIR at it; its analysis, evaluations and revisions live in their own runtime folder
(settings.package_runtime), so packages never mix. Officer decisions are keyed by package id already.
Uploads are zip files, unpacked with a size cap, without path escapes, keeping only DPR file types.
The selection survives a restart (runtime/active_package.json). Real mode only: mock mode serves the
synthetic demo package."""
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import BinaryIO

from app.core.config import settings
from app.schemas.package import PackageEntry
from app.services import evidence_service, package_service as pkg, run_service

DPR_EXT = {".pdf", ".xlsx", ".xlsm", ".xls", ".pptx", ".kmz", ".kml", ".docx", ".csv"}
_SKIP = {"eval", "uploads"}
_ENV_DATA_DIR = settings.DATA_DIR  # the package named in the environment keeps runtime/ as its folder


class LibraryError(Exception):
    """A request the library cannot honour (unknown package, run in progress, bad upload)."""


def _state_file() -> Path:
    return settings.RUNTIME_DIR / "active_package.json"


def _slug(path: Path) -> str:
    try:
        rel = path.resolve().relative_to(settings.PACKAGES_DIR.resolve()).as_posix()
    except ValueError:
        rel = path.name
    return re.sub(r"[^A-Za-z0-9]+", "-", rel).strip("-").lower()[:60] or "package"


def _files(d: Path) -> list[Path]:
    return [p for p in d.rglob("*") if p.is_file() and p.suffix.lower() in DPR_EXT]


def _candidates() -> list[tuple[Path, str]]:
    root = settings.PACKAGES_DIR
    out: list[tuple[Path, str]] = []
    if root.is_dir():
        out += [(d, "folder") for d in sorted(root.iterdir()) if d.is_dir() and d.name.lower() not in _SKIP and not d.name.startswith(".")]
        up = root / "uploads"
        if up.is_dir():
            out += [(d, "upload") for d in sorted(up.iterdir()) if d.is_dir()]
    env = _ENV_DATA_DIR
    if env.is_dir() and all(d.resolve() != env.resolve() for d, _ in out):
        out.insert(0, (env, "folder"))
    return out


def _is_active(d: Path) -> bool:
    return d.resolve() == settings.DATA_DIR.resolve()


def _analysed(d: Path) -> bool:
    if d.resolve() == _ENV_DATA_DIR.resolve():
        return (settings.RUNTIME_DIR / "analysis" / "analysis.json").exists()
    return (settings.RUNTIME_DIR / "packages" / _slug(d) / "analysis" / "analysis.json").exists()


def _entry(d: Path, source: str) -> PackageEntry | None:
    files = _files(d)
    if not files:
        return None
    try:
        label = d.resolve().relative_to(settings.PACKAGES_DIR.resolve().parent).as_posix()
    except ValueError:
        label = d.name
    return PackageEntry(id=_slug(d), name=d.name, location=label, source=source, files=len(files),
                        size_mb=round(sum(p.stat().st_size for p in files) / 2**20, 1), active=_is_active(d), analysed=_analysed(d))


def packages() -> list[PackageEntry]:
    if not pkg.is_real():
        return [PackageEntry(id="demo", name="Synthetic demo package", location="app/fixtures/mock", source="demo", files=len(pkg.files()),
                             size_mb=0.0, active=True, analysed=True)]
    return [e for d, s in _candidates() if (e := _entry(d, s))]


def _apply(d: Path) -> None:
    settings.DATA_DIR = d
    settings.ACTIVE_PACKAGE = "" if d.resolve() == _ENV_DATA_DIR.resolve() else _slug(d)
    pkg.reload()
    evidence_service.clear_cache()
    from app.services.extract import textlayer
    textlayer.reset()
    run_service.reset_session()


def select(package_id: str) -> list[PackageEntry]:
    if not pkg.is_real():
        raise LibraryError("The package library works in real mode (DATA_MODE=real); this server shows the synthetic demo package")
    if run_service.is_running():
        raise LibraryError("An analysis is running; switch packages when it has finished")
    match = next((d for d, _ in _candidates() if _slug(d) == package_id), None)
    if match is None:
        raise LibraryError(f"No package with id '{package_id}'")
    _apply(match)
    _state_file().parent.mkdir(parents=True, exist_ok=True)
    _state_file().write_text(json.dumps({"dir": str(match.resolve())}), encoding="utf-8")
    return packages()


def restore() -> None:
    """Re-select the package chosen before the last restart (real mode only; silently ignored if it is gone)."""
    if not pkg.is_real() or not _state_file().exists():
        return
    try:
        d = Path(json.loads(_state_file().read_text(encoding="utf-8"))["dir"])
    except (ValueError, KeyError):
        return
    if d.is_dir() and _files(d):
        _apply(d)


def upload(filename: str, stream: BinaryIO) -> PackageEntry:
    """Unpack an uploaded zip into PACKAGES_DIR/uploads/<name>/ and return it as a package (not yet selected)."""
    if not pkg.is_real():
        raise LibraryError("Uploads work in real mode (DATA_MODE=real)")
    if not filename.lower().endswith(".zip"):
        raise LibraryError("Upload the package as one .zip file")
    cap = settings.UPLOAD_MAX_MB * 2**20
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "upload.zip"
        size = 0
        with tmp.open("wb") as fh:
            while chunk := stream.read(2**20):
                size += len(chunk)
                if size > cap:
                    raise LibraryError(f"Upload larger than {settings.UPLOAD_MAX_MB} MB")
                fh.write(chunk)
        if not zipfile.is_zipfile(tmp):
            raise LibraryError("Not a valid zip file")
        base = re.sub(r"[^A-Za-z0-9 _.-]+", "", Path(filename).stem).strip(" .") or "package"
        dest = settings.PACKAGES_DIR / "uploads" / base
        n = 2
        while dest.exists():
            dest = settings.PACKAGES_DIR / "uploads" / f"{base}-{n}"
            n += 1
        kept, total = 0, 0
        try:
            with zipfile.ZipFile(tmp) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    parts = Path(info.filename.replace("\\", "/")).parts
                    if info.filename.startswith(("/", "\\")) or ".." in parts or (parts and ":" in parts[0]):
                        raise LibraryError(f"Unsafe path in zip: {info.filename[:80]}")
                    if Path(info.filename).suffix.lower() not in DPR_EXT:
                        continue
                    total += info.file_size
                    if total > cap * 4:
                        raise LibraryError("Unpacked size too large")
                    target = dest.joinpath(*parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, target.open("wb") as out:
                        shutil.copyfileobj(src, out)
                    kept += 1
        except (LibraryError, zipfile.BadZipFile):
            shutil.rmtree(dest, ignore_errors=True)
            raise
        if not kept:
            shutil.rmtree(dest, ignore_errors=True)
            raise LibraryError("The zip holds no DPR files (PDF, Excel, PowerPoint, KMZ)")
    return _entry(dest, "upload")
