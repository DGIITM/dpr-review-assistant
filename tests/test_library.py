"""Package library: list, upload (safely) and switch packages; each package keeps its own analysis folder."""
import io
import zipfile

import pytest

from app.core.config import settings
from app.services import library_service as lib


@pytest.fixture
def real_lib(tmp_path, monkeypatch):
    root = tmp_path / "data"
    (root / "pkg_a").mkdir(parents=True)
    (root / "pkg_a" / "Schedule B.pdf").write_bytes(b"%PDF-1.4 synthetic")
    (root / "eval").mkdir()
    (root / "eval" / "heldout.csv").write_text("x")
    monkeypatch.setattr(settings, "DATA_MODE", "real")
    monkeypatch.setattr(settings, "PACKAGES_DIR", root)
    monkeypatch.setattr(settings, "RUNTIME_DIR", tmp_path / "runtime")
    monkeypatch.setattr(settings, "DATA_DIR", root / "pkg_a")
    monkeypatch.setattr(settings, "ACTIVE_PACKAGE", "")
    monkeypatch.setattr(lib, "_ENV_DATA_DIR", root / "pkg_a")
    yield root
    lib.pkg.reload()


def _zip(members: dict[str, bytes]) -> io.BytesIO:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in members.items():
            zf.writestr(name, data)
    buf.seek(0)
    return buf


def test_upload_select_and_isolation(real_lib):
    assert [p.id for p in lib.packages()] == ["pkg-a"]  # eval/ is not a package
    e = lib.upload("Other DPR (R1).zip", _zip({"Schedules/Schedule B.pdf": b"%PDF", "notes.exe": b"MZ"}))
    assert e.source == "upload" and e.files == 1 and not (real_lib / "uploads" / e.name / "notes.exe").exists()
    listed = lib.select(e.id)
    assert next(p for p in listed if p.id == e.id).active
    assert settings.ACTIVE_PACKAGE == e.id and settings.analysis_dir == settings.RUNTIME_DIR / "packages" / e.id / "analysis"
    lib.select("pkg-a")
    assert settings.ACTIVE_PACKAGE == "" and settings.analysis_dir == settings.RUNTIME_DIR / "analysis"


def test_upload_rejects_unsafe_and_empty(real_lib):
    with pytest.raises(lib.LibraryError):
        lib.upload("bad.zip", _zip({"../escape.pdf": b"%PDF"}))
    with pytest.raises(lib.LibraryError):
        lib.upload("empty.zip", _zip({"readme.txt": b"hi"}))
    with pytest.raises(lib.LibraryError):
        lib.upload("notzip.zip", io.BytesIO(b"not a zip"))
    assert not (real_lib / "uploads").exists() or not any((real_lib / "uploads").iterdir())
    with pytest.raises(lib.LibraryError):
        lib.select("nope")
