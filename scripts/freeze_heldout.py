"""Freeze the team-labelled extraction set into data/eval/heldout.csv (gitignored). Run once.

    python scripts/freeze_heldout.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import eval_service  # noqa: E402

if __name__ == "__main__":
    print(eval_service.freeze_heldout())
    print(eval_service.heldout_status())
