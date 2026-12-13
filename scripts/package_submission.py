"""Build the hackathon submission zip.

    python scripts/build_docs.py              # docs and deck PDFs
    python scripts/export_sample_outputs.py   # findings report, xlsx, json (real mode)
    python scripts/package_submission.py      # → runtime/submission/DPR_Review_Assistant_Submission.zip

The zip holds the documents, the sample outputs and the source code. The source is exactly the files git
would track (so .gitignore keeps out data/, runtime/, .env, the raw package and the design prototype),
checked again here against a deny-list. The sample outputs contain values from the hackathon sample package:
they go into this zip, which goes only to the hackathon portal, and never into git."""
import re
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUB = ROOT / "runtime" / "submission"
NAME = "DPR_Review_Assistant_Submission.zip"
LIMIT_MB = 25

DOCS = [  # (built file, name in the zip)
    ("docs/concept_note.pdf", "1_Concept_Note.pdf"),
    ("docs/technical_documentation.pdf", "2_Technical_Documentation.pdf"),
    ("docs/deck.pdf", "3_Presentation.pdf"),
    ("docs/demo_video_script.pdf", "4_Demo_Video_Script.pdf"),
    ("docs/api_contract.pdf", "5_API_Contract.pdf"),
]
SAMPLES = ["findings_report.pdf", "findings.xlsx", "findings.json"]
DENY = re.compile(r"(^|/)(data|runtime|\.venv|venv|__pycache__)/|(^|/)\.env$|\.(db|zip|rar|dwg|dxf)$|DPR Review Assistant prototype|NH\d+[A-Z]? ", re.I)

INDEX = """DPR Review Assistant: submission for NHAI Hackathon 8.0
AI-assisted review and validation of Detailed Project Reports. Not an official NHAI product.
Built {today}.

>> DEMO VIDEO (3 min 20 s): https://drive.google.com/file/d/13nitysGypnUNu4XW5GRoVjor0HUniNBX/view?usp=sharing
>> SOURCE CODE (GitHub):   https://github.com/DGIITM/dpr-review-assistant

1_Concept_Note.pdf            solution, methodology, technology stack, intended application
2_Technical_Documentation.pdf architecture, validation logic, performance and accuracy, limitations, roadmap
3_Presentation.pdf            short slide deck with screenshots of the working prototype
4_Demo_Video_Script.pdf       the scene list followed by the demonstration video
5_API_Contract.pdf            the API the user interface is built on

sample_outputs/
  findings_report.pdf  every observation with its evidence (page region boxed or cells highlighted),
                       the document, page / sheet / slide and table it came from, match review items,
                       completeness, housekeeping, coverage and the measured evaluation
  findings.xlsx        the same findings as a spreadsheet
  findings.json        the same findings as structured data

source_code/           the full application; see source_code/README.md
  python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
  python run.py                        demo mode (synthetic package), http://127.0.0.1:8000
  DATA_MODE=real DATA_DIR=<package folder> python run.py      the real pipeline

The sample outputs contain values from the hackathon sample package. They are provided only for the
evaluation of this hackathon submission, as the sample data terms require.
"""


def source_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                         cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
    files = sorted(f for f in out.split("\0") if f)
    bad = [f for f in files if DENY.search(f)]
    if bad:
        sys.exit(f"refusing to package files that must stay local: {bad[:5]}")
    return files


def main() -> None:
    missing = [p for p, _ in DOCS if not (SUB / p).exists()] + \
              [s for s in SAMPLES if not (ROOT / "runtime" / "sample_outputs" / s).exists()]
    if missing:
        sys.exit(f"missing {missing}: run scripts/build_docs.py and scripts/export_sample_outputs.py first")
    if not re.fullmatch(r"[A-Za-z0-9_]+\.zip", NAME):
        sys.exit("zip name must have no special characters")

    zpath = SUB / NAME
    files = source_files()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("00_READ_ME_FIRST.txt", INDEX.format(today=date.today().isoformat()))
        for src, dst in DOCS:
            z.write(SUB / src, dst)
        for s in SAMPLES:
            z.write(ROOT / "runtime" / "sample_outputs" / s, f"sample_outputs/{s}")
        for f in files:
            z.write(ROOT / f, f"source_code/{f}")

    mb = zpath.stat().st_size / 1e6
    print(f"{zpath}\n  {len(files)} source files + {len(DOCS)} documents + {len(SAMPLES)} sample outputs · {mb:.1f} MB")
    if mb > LIMIT_MB:
        sys.exit(f"over the {LIMIT_MB} MB limit")


if __name__ == "__main__":
    main()
