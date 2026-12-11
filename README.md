# DPR Review Assistant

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

## Real mode: analyse a DPR package

Put the package under `data/<name>/` (gitignored), then in `.env`:

```
DATA_MODE=real
DATA_DIR=data/<name>
```

Start `python run.py` and click **Run analysis**. The pipeline runs in a background thread with per-file progress, then the review desk fills with real observations. On a laptop a 15-file, 650-page package takes about 25 s.

| Stage | What happens |
|---|---|
| Inventory | file list, page/sheet/slide counts, text-layer check, content hash |
| Extraction | Schedule B structure tables and summary; P&P drawing callouts; PATSC deck tables and summary slides; estimate sheets; curve report (horizontal and vertical curves, K table); Schedule D speed sections and deviation clauses |
| Matching | same asset = same class + design chainage (within 1 m). The disputed value (span) is never used for identity. Near matches go to **Match review** for the officer, never into the queue |
| Checks | R-01 attribute agreement · R-02 summary vs list counts · R-03 design speed vs Schedule D · R-04 referenced documents missing · R-05/R-06 housekeeping. Wording and thresholds are in `app/criteria/criteria_pack.yaml` |
| Drafting | an optional local LLM rewords each consultant request (see below) |

The output goes to `runtime/analysis/` (gitignored, because it contains package values): `analysis.json` has the same shapes as the mock fixture, and `evidence.json` maps every value to its page region or cell range. Observation IDs stay stable across re-runs, so officer decisions carry over.

**LLM (wording only).** Extraction, matching and every check are deterministic code. The LLM (`qwen3:8b` on local Ollama by default) only rewords the consultant request. A draft replaces the template only if it passes a **grounding check**:
- every number in it must appear in the observation's facts;
- every stated value must be kept;
- it must name no standard or clause that the facts don't.

Drafts are cached, so only new or changed observations are re-drafted. If Ollama is not running, the deterministic templates are used and the run facts say so. Set `LLM_DRAFTS=false` for templates only. `LLM_PROVIDER=gemini` exists, but keep it off for confidential packages.

## Evaluation (no engineer available)

```bash
python scripts/run_seeded_eval.py      # seeded synthetic defects + a clean control (about 3 min)
python scripts/freeze_heldout.py       # freeze the team-labelled extraction set (once)
```

**Seeded tests.** These plant known defects in hard-linked copies of the package: span changes in the estimate and deck, deleted rows, a 30 m chainage shift, a near-duplicate structure 20 m away, and deck summary counts. Each copy is scored against a clean control. Results go to `runtime/eval/evaluation.json` and appear on the **Coverage** screen as counts with denominators: recall and precision per check family, false alerts at untouched assets, and locator accuracy.

**Held-out set.** `data/eval/heldout.csv` holds every third Schedule B bridge, culvert and underpass row. The team fills in the `label_*` columns. Once any row is labelled, Coverage shows a second set, "Team-labelled extraction". To label a row, open the source at `tool_locator` (or search it for `sch_b_chainage` when the tool found nothing), then fill in:
- `label_link_correct`: **Y** if the tool linked the same structure as the Schedule B row; for a `not found` row, **Y** if the source really does not show that structure. Otherwise **N**.
- `label_value_correct`: **Y** if `tool_value` is exactly what the source prints. Leave it blank for `not found` rows.
- `label_note`: optional; say what is wrong.

Nothing is shown as engineer-confirmed. That set reads "pending" until an engineer reviews the findings.

## Resubmission demo, sample outputs and the submission zip

```bash
python scripts/make_resubmission.py     # a labelled synthetic "Rev R2" in runtime/revisions/, for the Revisions screen
python scripts/export_sample_outputs.py # findings report (HTML + PDF), xlsx and json in runtime/sample_outputs/
python scripts/build_docs.py            # docs/*.md, and the slide deck, as PDFs in runtime/submission/docs/
python scripts/package_submission.py    # runtime/submission/DPR_Review_Assistant_Submission.zip (checked to be under 25 MB)
```

All four need real mode and an analysis, except `build_docs.py`. The deck's screenshots are read from `runtime/submission/deck_shots/`. `build_docs.py` and the findings PDF print through Google Chrome (set `CHROME=<path>` if it isn't in the default place). The zip's source folder holds exactly the files git would track, and the script refuses to package anything under `data/` or `runtime/`.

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
| `app/services/checks/` | rules R-01 to R-06 |
| `app/criteria/` | the criteria pack (rule wording, severity basis; engineer review pending) |
| `scripts/` | evaluation runners, synthetic resubmission, sample outputs, document and zip builders |
| `docs/` | concept note, technical documentation, deck, demo video script, API contract |
| `app/fixtures/mock/` | synthetic demo package |
| `frontend/index.html` | the whole UI (Vue 3 + Bootstrap 5, no build step) |

## Data confidentiality

The NHAI sample DPR package is provided solely for the hackathon. It lives under `data/`, which is gitignored together with `.env` and `runtime/`. It is never committed or sent to any external service. The LLM runs locally through Ollama.
