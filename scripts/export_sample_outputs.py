"""Sample outputs for the submission: findings report (HTML + PDF), findings.xlsx, findings.json.

    python scripts/export_sample_outputs.py

Needs DATA_MODE=real and an analysis. Writes runtime/sample_outputs/ (gitignored: package values)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import report_service  # noqa: E402

if __name__ == "__main__":
    out = report_service.build()
    for f in sorted(out.iterdir()):
        print(f"{f.stat().st_size / 1e6:6.2f} MB  {f}")
