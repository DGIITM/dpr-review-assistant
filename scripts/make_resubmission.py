"""Make the labelled synthetic resubmission R2 and the R1 → R2 revision diff (Revisions screen).

    python scripts/make_resubmission.py

Needs the R1 analysis (run the app's "Run analysis" once). Writes runtime/revisions/R2/ (gitignored)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import revision_service  # noqa: E402

if __name__ == "__main__":
    revision_service.build(log=lambda m: print(m, flush=True))
