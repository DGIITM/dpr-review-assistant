"""Layout-robustness evaluation on rewritten copies of the package's files (see app/services/layout_eval_service.py).

    DATA_MODE=real DATA_DIR=data/<package> python scripts/run_layout_eval.py   # → runtime/eval/layout_eval.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import layout_eval_service  # noqa: E402

if __name__ == "__main__":
    ev = layout_eval_service.run()
    print(json.dumps(ev, indent=1))
