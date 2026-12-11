"""OCR evaluation on image-only copies of the package's Schedule B (see app/services/ocr_eval_service.py).

    DATA_MODE=real DATA_DIR=data/<package> python scripts/run_ocr_eval.py   # about 2 min; → runtime/eval/ocr_eval.json"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import ocr_eval_service  # noqa: E402

if __name__ == "__main__":
    ev = ocr_eval_service.run()
    print(json.dumps(ev, indent=1))
