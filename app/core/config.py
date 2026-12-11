"""All configuration, loaded from environment / .env. Never hardcode these elsewhere."""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "DPR Review Assistant"
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # "mock": serve the synthetic demo package (safe to commit, used for UI work and tests).
    # "real": serve the output of the extraction/validation pipeline over DATA_DIR (confidential, never committed).
    DATA_MODE: str = "mock"
    DATA_DIR: Path = ROOT_DIR / "data" / "package"
    RUNTIME_DIR: Path = ROOT_DIR / "runtime"
    # Package library (real mode): every sub-folder of PACKAGES_DIR holding DPR files can be selected in the UI,
    # and uploaded zips are unpacked into PACKAGES_DIR/uploads/. ACTIVE_PACKAGE is set by that selection
    # ("" = the package in DATA_DIR above); each package keeps its analysis and evaluations apart.
    PACKAGES_DIR: Path = ROOT_DIR / "data"
    ACTIVE_PACKAGE: str = ""
    UPLOAD_MAX_MB: int = 2048

    # One line to switch to PostgreSQL in production, e.g. postgresql+psycopg://user:pass@host/db
    DATABASE_URL: str = f"sqlite:///{(ROOT_DIR / 'runtime' / 'dpr_review.db').as_posix()}"

    LLM_PROVIDER: str = "ollama"
    OLLAMA_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "qwen3:8b"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    LLM_TIMEOUT_S: float = 60.0
    # Consultant-request drafts from the LLM (wording only; checks never use it). Off = templates only.
    LLM_DRAFTS: bool = True

    # OCR for PDF pages without a text layer (Tesseract through PyMuPDF; open source, runs locally).
    # TESSERACT_CMD empty = find tesseract on PATH or in the default install folder.
    OCR_ENABLED: bool = True
    OCR_DPI: int = 300
    OCR_LANGUAGE: str = "eng"
    OCR_MIN_DIGIT_CONF: float = 0.0  # numbers Tesseract is less sure of are treated as unread (0 = off: measured not to help)
    TESSERACT_CMD: str = ""
    TESSDATA_DIR: str = ""  # only if the language data is not in Tesseract's default folder

    # Match gate (metres): same class + chainage within EXACT is the same asset; within TOLERANCE an officer decides.
    MATCH_EXACT_M: float = 1.0
    MATCH_TOLERANCE_M: float = 50.0  # culverts (closely spaced)
    MATCH_TOLERANCE_LARGE_M: float = 100.0  # bridges, underpasses, FOBs, flyovers
    SPAN_TOLERANCE_M: float = 0.05

    FRONTEND_DIR: Path = ROOT_DIR / "frontend"
    FIXTURES_DIR: Path = ROOT_DIR / "app" / "fixtures" / "mock"
    CRITERIA_FILE: Path = ROOT_DIR / "app" / "criteria" / "criteria_pack.yaml"

    @property
    def package_runtime(self) -> Path:
        """Where this package's analysis, evaluations and revisions live (runtime/ for the DATA_DIR package)."""
        return self.RUNTIME_DIR if not self.ACTIVE_PACKAGE else self.RUNTIME_DIR / "packages" / self.ACTIVE_PACKAGE

    @property
    def analysis_dir(self) -> Path:
        return self.package_runtime / "analysis"


settings = Settings()
