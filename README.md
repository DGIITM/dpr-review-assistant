# DPR Review Assistant

> ## ▶ [Watch the 3-minute demo video](https://drive.google.com/file/d/13nitysGypnUNu4XW5GRoVjor0HUniNBX/view?usp=sharing)
> The working prototype on the NHAI Hackathon 8.0 sample DPR package: real screens from a real run, with every finding opened at its source page or cells.

[![Watch the 3-minute demo of the DPR Review Assistant](docs/media/demo-thumbnail.png)](https://drive.google.com/file/d/13nitysGypnUNu4XW5GRoVjor0HUniNBX/view?usp=sharing)

### At a glance

- **Every structure, across every document.** Each structure in Schedule B is cross-checked against the plan and profile drawings, the PATSC deck, the cost estimate and the curve report. On the sample package (650 pages, 84 sheets, 39 slides) one run raises 33 observations for review, each with its evidence.
- **Every value traced.** Every value in a finding opens its source, with the cited value highlighted: the page region, or the cells and their sheet.
- **Machine proposes, officer decides.** The officer accepts, edits or dismisses each finding, and every action is logged. A local language model drafts only the wording of the request to the consultant, and a draft that adds or drops a number is replaced by the template.
- **Accuracy measured, not claimed.** 35 of 35 planted defects caught with 0 false alerts out of 222 clean checks; 144 of 144 held-out values confirmed by an independent re-read; 107 of 107 evidence values confirmed at their source. These checks are AI-assisted; engineer review is pending.
- **Offline, on a laptop.** Free, open-source OCR reads scanned pages. IRC:SP:84 clauses are cited only where they were checked against the published text. Nothing leaves the machine.

---

An officer's review desk for highway Detailed Project Reports (DPRs). It cross-checks the technical schedules against the drawings, the PATSC deck, the cost estimate and the curve reports. Every finding comes with its evidence, its basis and a suggested request to the consultant. The officer accepts, edits or dismisses each finding; the machine only proposes.

Built for NHAI Hackathon 8.0. Not an official NHAI product.

## Run

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows (source .venv/bin/activate elsewhere)
python -m pip install -r requirements.txt
copy .env.example .env            # then edit if needed
python run.py                     # http://127.0.0.1:8000
```

The default is `DATA_MODE=mock`, which serves a **synthetic** demo package: every name and value in it is fictional. Everything runs locally. The UI libraries are vendored in `frontend/vendor/` (Vue 3.5.47, Bootstrap 5.3.9), so the app works with no internet connection.

**OCR (for scanned pages).** Install Tesseract 5 (free, open source): on Windows the UB Mannheim installer, on Linux `apt install tesseract-ocr`. The app finds it on `PATH` or in the default Windows folders; otherwise set `TESSERACT_CMD`. Without it, image-only pages are listed as not read and everything else works.

## Real mode: analyse a DPR package

Put packages under `data/<name>/` (gitignored), then in `.env`:

```
DATA_MODE=real
DATA_DIR=data/<name>          # the package shown at start-up
```

Start `python run.py`. The **DPR package** menu in the header lists every package folder under `data/`; **＋ Upload .zip** adds a new one (unpacked into `data/uploads/`, DPR file types only, size-capped). Pick a package and click **Run analysis**. Each package keeps its own analysis, evaluations and officer decisions. The pipeline runs in a background thread with per-file progress, then the review desk fills with real observations. On a laptop a 15-file, 650-page package takes about 25 s.

| Stage | What happens |
|---|---|
| Inventory | file list, page/sheet/slide counts, text-layer check, content hash |
| Extraction | Schedule B structure tables and summary; P&P drawing callouts (including callouts cut at a sheet edge); PATSC deck tables and summary slides; estimate sheets; curve report (horizontal and vertical curves, K table); Schedule D speed sections and deviation clauses; the alignment KMZ (extent, continuity, map positions). Pages without a text layer are read by OCR |
| Matching | same asset = same class + design chainage (within 1 m). The disputed value (span) is never used for identity. Near matches go to **Match review** for the officer, never into the queue |
| Checks | R-01 attribute agreement · R-02 summary vs list counts · R-03 design speed vs Schedule D · R-04 referenced documents missing · R-05/R-06 housekeeping · R-07 underpass clearances, R-08 pipe culvert diameter, R-09 curve radius against IRC:SP:84-2019 (clauses verified against the published text). Wording and thresholds are in `app/criteria/criteria_pack.yaml` |
| Drafting | an optional local LLM rewords each consultant request (see below) |

**Other consultants' layouts.** Section headings, sheet names, slide titles and column headings are recognised from `app/criteria/layouts.yaml` (synonyms, with a close-spelling fallback), and tables are found by their content when no name matches; the run says when it had to do that. A new layout is usually a line in that file, not a code change.

The output goes to `runtime/analysis/` (gitignored, because it contains package values): `analysis.json` has the same shapes as the mock fixture, and `evidence.json` maps every value to its page region or cell range. Observation IDs stay stable across re-runs, so officer decisions carry over.

**LLM (wording only).** Extraction, matching and every check are deterministic code. The LLM (`qwen3:8b` on local Ollama by default) only rewords the consultant request. A draft replaces the template only if it passes a **grounding check**:
- every number in it must appear in the observation's facts;
- every stated value must be kept;
- it must name no standard or clause that the facts don't.

Drafts are cached, so only new or changed observations are re-drafted. If Ollama is not running, the deterministic templates are used and the run facts say so. Set `LLM_DRAFTS=false` for templates only. `LLM_PROVIDER=gemini` exists, but keep it off for confidential packages.

## Evaluation (no engineer available)

```bash
python scripts/run_seeded_eval.py      # seeded synthetic defects + a clean control (about 4 min)
python scripts/freeze_heldout.py       # freeze the held-out extraction set (once)
python scripts/check_heldout.py --write  # label it by an independent re-read of each source (see below)
python scripts/check_evidence.py       # re-read every evidence tile behind the visible queue (server running)
python scripts/run_ocr_eval.py         # OCR on image-only copies of Schedule B, scored against the text layer
python scripts/run_layout_eval.py      # nine re-laid-out copies of the package's files, scored against the originals
```

**Seeded tests.** These plant known defects in hard-linked copies of the package: span changes in the estimate and deck, deleted rows, a 30 m chainage shift, a near-duplicate structure 20 m away, and deck summary counts. Each copy is scored against a clean control. Results go to `runtime/eval/evaluation.json` and appear on the **Coverage** screen as counts with denominators: recall and precision per check family, false alerts at untouched assets, and locator accuracy.

**Held-out set.** `data/eval/heldout.csv` holds every third Schedule B bridge, culvert and underpass row. With no engineer available, `check_heldout.py` labels it with a second reader that shares no parsing code with the extractors: raw worksheet rows, raw slide table rows, and OCR of each drawing callout rendered as an image. Rows the OCR cannot settle are listed, their crops are saved, and a visual check is entered with `H012=Y/Y:"note"`; the note says so. `check_evidence.py` does the same for every evidence tile behind the officer's queue. Both appear on Coverage as "AI-assisted" sets. A person can still label rows by hand (`label_link_correct`, `label_value_correct`: Y or N).

Nothing is shown as engineer-confirmed. That line reads "pending" until an engineer reviews the findings.

## Resubmission demo, sample outputs and the submission zip

```bash
python scripts/make_resubmission.py     # a labelled synthetic "Rev R2" in runtime/revisions/, for the Revisions screen
python scripts/export_sample_outputs.py # findings report (HTML + PDF), xlsx and json in runtime/sample_outputs/
python scripts/build_docs.py            # docs/*.md, and the slide deck, as PDFs in runtime/submission/docs/
python scripts/package_submission.py    # runtime/submission/DPR_Review_Assistant_Submission.zip (checked to be under 25 MB)
```

All four need real mode and an analysis, except `build_docs.py`. The deck's screenshots are read from `runtime/submission/deck_shots/`. `build_docs.py` and the findings PDF print through Google Chrome (set `CHROME=<path>` if it isn't in the default place). The zip's source folder holds exactly the files git would track, and the script refuses to package anything under `data/` or `runtime/`.

## Docker

```bash
docker compose up --build          # app + Tesseract, and Ollama as a second service; http://localhost:8000
docker compose exec ollama ollama pull qwen3:8b   # once, for request wording
```

`./data` and `./runtime` are mounted, never copied into the image. Set `PACKAGE=<folder>` for the start-up package, or pick one in the desk. PostgreSQL is a commented service in `docker-compose.yml`.

## Test

```bash
python -m pytest -q
node tests/e2e/clickthrough.mjs <out-folder>   # 22-step UI click-through; needs the app running in mock mode on a fresh database
```

The real-mode contract test (`tests/test_real_contract.py`) runs only on a machine with the package and an analysis. It asserts shapes and invariants only, never package values, and renders every evidence locator.

## Layout

| Path | What it holds |
|---|---|
| `app/core/` | config (`.env`), database (SQLite; set `DATABASE_URL` for PostgreSQL) |
| `app/models/` | `review_events`: the append-only log of officer actions (the audit trail) |
| `app/schemas/` | the API contract as Pydantic models; see `docs/api_contract.md` |
| `app/routes/` | thin HTTP layer |
| `app/services/` | package data, officer actions, evidence rendering, exports, runs, pipeline, matching, LLM drafts, evaluation |
| `app/services/extract/` | one extractor per source document |
| `app/services/checks/` | rules R-01 to R-09 (R-07 to R-09: IRC:SP:84-2019) |
| `app/criteria/` | the criteria pack (rule wording, severity basis, verified clause pages) and the layout profile `layouts.yaml` |
| `scripts/` | evaluation runners, synthetic resubmission, sample outputs, document and zip builders |
| `docs/` | concept note, technical documentation, deck, demo video script, API contract |
| `app/fixtures/mock/` | synthetic demo package |
| `frontend/index.html` | the whole UI (Vue 3 + Bootstrap 5, no build step) |

## Data confidentiality

The NHAI sample DPR package is provided solely for the hackathon. It lives under `data/`, which is gitignored together with `.env` and `runtime/`. It is never committed or sent to any external service. The LLM runs locally through Ollama.
