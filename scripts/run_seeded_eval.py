"""Seeded-defect evaluation over the real package (DATA_MODE=real, DATA_DIR set).

    python scripts/run_seeded_eval.py [copies] [seed]

Needs a baseline analysis (run the app's "Run analysis" once). Writes runtime/eval/evaluation.json, which
the Coverage screen shows as "Synthetic tests". Takes about half a minute per copy."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import eval_service  # noqa: E402

if __name__ == "__main__":
    copies = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
    eval_service.run(copies=copies, seed=seed, log=lambda m: print(m, flush=True))
