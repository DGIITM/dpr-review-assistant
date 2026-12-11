# NHAI Hackathon 8.0: Project Log

Running record of what we did, what we decided and why, and what is open. Newest entries go at the bottom of each day.
**Deadline:** 14 Dec 2026, 11:00 AM (target submission: 14 Dec, 9:00 AM).

> Confidentiality: this file is tracked in git, so it holds **no values from the NHAI sample data**. Data-specific findings live in `research/00_data_inventory.md`, which is gitignored.

---

## Quick status

| Area | Status |
|---|---|
| Problem understanding | ✅ Done |
| Global research (4 streams) | ✅ Done; files 01–04 in `research/` |
| Sample data inventory | ✅ Done; 19 candidate defects logged |
| Claim verification | 🟡 Partly; see `research/verification_log.md` |
| Synthesis (transfer matrix, decision, benchmarking) | ✅ Done early (9 Dec evening); files 05–07 |
| Stack confirmation (stack checklist) | ✅ Confirmed 9 Dec |
| Engineer verification of top 4 findings | ⏳ Waiting on team |
| Frontend + API contract (mock mode) | ✅ Done 10 Dec |
| Backend real mode (extractors, checks, evidence, LLM drafts, seeded evaluation) | ✅ Done 10 Dec night; anchors + synthetic R2 done 11 Dec |
| Docs (concept note, technical doc, deck, video script), sample outputs, submission zip | ✅ Done 11 Dec (early) |
| Held-out labelling, demo video recording | ⏳ Team |
| Submission | ⏳ 14 Dec by 9 AM |

---

## 8 Dec 2026 (Day 0): Understanding the challenge

**Actions**
- Analysed `Hackathon Notice extended.pdf`:
  - Problem statement: AI-assisted DPR review.
  - Deliverables: concept note, working demo of schedule validation plus cross-document checks, sample outputs, technical documentation with accuracy, source code.
  - Scoring: Innovation 30, Feasibility 30, Scalability 20, Presentation 20.
- First web research pass. Found that NHAI already runs an in-house **Technical Schedule Analyzer** (Schedules B/C) and the **Margsarthi** chatbot, so our solution must go beyond them.

**Decisions**
- Do not build a chatbot. Build evidence-linked, severity-graded observations with an officer in the loop, as the notice demands.
- Core concept: a fact store indexed by chainage, plus a deterministic rule engine. The LLM only extracts values and drafts wording.

---

## 9 Dec 2026 (Day 1): Research sprint

**Decisions (made by the team)**
- Spend 2 days on research into how highway authorities worldwide review DPRs and designs, then replicate proven ideas for NHAI.
- Scope: the DPR/design-review lifecycle only. Method: parallel research agents. Output: markdown in `research/`.
- Guardrail: research hard stop at **10 Dec, 2 PM**, to protect build time.

**Setup**
- Created a separate git repo for this folder. The Desktop parent repo has a GitHub Pages commit, so the risk of publishing data was real.
- `.gitignore` now covers `data/`, the raw download folder, zips and `research/00_data_inventory.md`.
- Created the Python venv `.venv` with PyMuPDF, openpyxl and python-pptx.
- Environment found: Python 3.14, Ollama (`qwen3:8b`, `qwen3:4b`, `nomic-embed-text`), Tesseract, GPU NVIDIA T400 4 GB.

**Research agents (all completed)**

| File | Topic | Headline takeaway |
|---|---|---|
| `research/01_problem_evidence.md` | Indian audits and NHAI context | CAG 2014 (verified): 77% of change-of-scope cost in PPP projects came from deficient DPRs. DPR "deemed approval" since Feb 2024. 20+ public competitor repos. |
| `research/02_agency_case_studies.md` | 15 agencies worldwide | UK DMRB Departures register, FHWA 10 controlling criteria, CORENET X completeness-first, Shenzhen AI review (press-reported) |
| `research/03_commercial_landscape.md` | Products and tooling | No product does IRC/MoRTH DPR review. Recommended local stack. UI patterns to copy. |
| `research/04_academic_sota.md` | Papers | The LLM extracts and code decides. Literal-evidence check. Seeded-defect evaluation protocol. |

**Sample data**
- User downloaded the sample (one project, 5 zips) into a local download folder. Extracted it to `data/<package>/`.
- Inventory: all born-digital, including the CAD drawing sets. Design data is in Excel (curve reports, cost estimate).
- A 2-hour skim found **19 candidate defects** in NHAI's own documents (cross-document counts, dimensions, chainages, design speed vs Schedule D, arithmetic, template leftovers). Costs reconcile at top level. Details are in `research/00_data_inventory.md`.

**Verification**
- Spot-checked headline claims and logged them in `research/verification_log.md`.
- One paper cited by Agent D turned out to be biomedical, so it can be cited only with that caveat.

**Key insights**
- The registration form on hackathon.nhai.org is also the submission form: a proposal `.zip/.rar` of at most 25 MB (no special characters in the filename) plus a proposal link.
- Competitors already have evidence links, severity, officer review and seeded tests, so these are the baseline. Our differentiators:
  - real, engineer-verified defects from NHAI's own sample
  - cross-checks against the drawings and the designer's Excel data
  - design-speed and code checks on actual geometry
  - measured accuracy plus global benchmarking

**Open items**
- [ ] Team: engineer to verify the top 4 candidate findings (see the inventory, items 1, 6, 7, 9).
- [ ] Re-open the CAG 2023 PDF to confirm the Rs 725.16 cr and 35/46 figures before citing them.
- [ ] Synthesis files 05–07 plus `sources.md`.

---

### 9 Dec, evening: synthesis pulled forward (ahead of plan)

**Actions**
- Drawing feasibility probe: parsed structure callouts (chainage / type / span) from all 83 plan & profile sheets in about 9 s. Minor/major bridges, flyovers and FOBs match Schedule B. Box culverts, pipe culverts, PUP, LVUP and VUP counts differ between Schedule B, the PPT and the drawings. Details are in `00_data_inventory.md` §2b.
- Completeness finding added (#20): GADs and the utility relocation plan are referenced in Schedules A/B but absent from the package.
- Confirmed that Python 3.14 wheels exist for the whole planned stack (FastAPI, SQLAlchemy 2.1, Pydantic 2.14, PyYAML, rapidfuzz). PyMuPDF `find_tables` is available.
- Wrote:
  - `research/05_nhai_transfer_matrix.md`: 25 ideas scored → 12 BUILD, 6 LITE, 5 ROADMAP, 3 DROP
  - `research/06_decision.md`: positioning, rule families F1–F7 (~30–35 rules), observation schema, architecture, build plan, risks
  - `research/07_concept_note_benchmarking.md`: draft concept-note section for the NHAI panel, with [VERIFY] markers
  - `research/sources.md`

**Decisions (proposed, pending team confirmation)**
- Build the **must-haves**:
  - F1 identity & completeness
  - F2 structure reconciliation across documents and drawings
  - F3 summary ↔ detail counts
  - F4 geometric compliance on curve data vs IRC + Schedule D
  - F5 arithmetic & integrity
- F6 key-parameter consistency is **lite**. F7 BOQ duplicates, the map view and rupee exposure are **stretch**.
- Do **not** build: a chatbot, LLM-decided compliance, VLM symbol counting, Docling/torch parsing.
- Differentiators to lead the demo:
  - real engineer-verified NHAI findings
  - drawing reconciliation
  - design-speed/K checks
  - chainage strip view
  - measured accuracy (seeded defects + clean controls)

**Stack confirmed by the team (stack checklist):** no auth (reviewer-name field), no Celery (FastAPI BackgroundTasks), no RAG (clause text in the YAML criteria pack), Ollama (qwen3, local) + SQLite. The Gemini switch stays off for confidentiality.

**Open items**
- [x] Team to confirm the stack checklist.
- [ ] Engineer verification of findings #1, #6, #7, #9.
- [ ] Re-open CAG 2023 PDF; resolve the [VERIFY] markers in 07.

---

## 10 Dec 2026 (Day 2): Verification → build

**Decisions**
- Team lead finished the UI design in a design-tool prototype. Its screens, layout and look are approved as the reference. **Claude now owns both FE and BE**, starting with the frontend.
- Vue 3.5.47 and Bootstrap 5.3.9 are kept as **local copies** in `frontend/vendor/` so the demo runs offline. This is a deliberate, confirmed deviation from the CDN line in the project constitution.
- Mock data in git is **synthetic** ("Demo corridor NH-000"). Real values appear only when the backend reads `data/` at runtime.
- The prototype folder holds real sample values, so it is now gitignored and kept as a visual reference only.

**Actions (FE phase complete)**
- Ported the prototype (10 screens + detail variants) to a single `frontend/index.html`: Vue 3 Options API, hash routing, and no build step.
- Defined the API contract as Pydantic schemas (`app/schemas/`) plus `docs/api_contract.md`. The real pipeline must produce these same shapes; the frontend will not change.
- Built a FastAPI skeleton with a mock data mode:
  - Officer actions go into an append-only `review_events` table, which doubles as the audit trail. State is the fold of those events.
  - Evidence comes as rendered page images with a bbox, or as cell grids.
  - Exports: Excel, JSON and PDF.
  - Run progress is simulated, and the machine facts are read from the host.
- Fixed honesty issues in the prototype:
  - The evaluation panel stays empty until a real evaluation exists.
  - Existing chainage is interpolated between anchors only, instead of a single fixed offset.
  - Uncertain matches stay out of the queue until an officer decides.
  - The design-speed view handles both horizontal and vertical curves.
  - Evidence gaps carry a typed `gap_type`.
- Tests: 21 API tests (pytest) and a 22-step headless-Chrome click-through, which also checks for no console errors and no external requests. All pass.

**Next (11 Dec): BE real mode**
- Extractors for Schedule B, drawing callouts, PPT and estimate sheets, producing the same schemas.
- Match gate, then the rule checks.
- Real evidence rendering from package pages.
- `llm_service.py` (Ollama default, Gemini switch).

**Open items**
- [ ] Engineer verification of findings #1, #6, #7, #9.
- [ ] Revise `06_decision.md` and `07` (remove the overclaim, confirm the CAG 2023 pages).
- [ ] Freeze the held-out evaluation set before running the real checks.

---

## 10 Dec 2026 (Day 2, evening): BE real mode, ahead of plan

**Decisions**
- No engineer is available. Accuracy will come from seeded synthetic tests and a team-labelled *extraction* set. Engineering judgement stays "engineer review pending" in the UI and is never shown as engineer-confirmed.
- The LLM drafts **consultant-request wording only**. Extraction, matching and every check are deterministic code.
- Model: `qwen3:8b` on local Ollama. It was measured on this machine's 4 GB GPU: about 5 s warm for a short request, about 13 s in the pipeline. `qwen3:4b` was rejected because it ignores the "no thinking" switch and writes its reasoning into the answer.
- Each LLM draft must pass a **grounding check** before it replaces the template:
  - no number that is not in the observation's facts;
  - every stated value of the comparison kept;
  - no standard or clause the facts do not name.
  - The check is re-run on cached drafts every run. In the first full pass it rejected 2 drafts (one dropped a value, one invented a chainage).

**Actions**
- `DATA_MODE=real` runs a pipeline (ingest → extractors → match gate → checks R-01…R-06 → assemble). It writes the same document shape as the mock fixture into `runtime/analysis/` (gitignored). The frontend needed no structural change.
- Extractors cover Schedule B (structure tables plus the summary), P&P drawing callouts, PATSC deck tables and summary slides, estimate sheets, the curve report (H/V curves and the K table) and Schedule D (speed sections and deviation clauses).
- Match gate:
  - identity is class + chainage only, never the disputed span;
  - near matches and compatible classes become officer decisions in Match review, never queue items.
- Checks:
  - R-01 attribute agreement, one observation per asset;
  - R-02 summary vs list counts;
  - R-03 design speed vs Schedule D, horizontal and vertical, using the package's own K table and deviation clauses;
  - R-04 referenced-but-missing deliverables;
  - R-05/R-06 housekeeping only.
- Real evidence: page renders (drawing sheets are clipped around the value) and cell grids for slides and sheets. Every value opens its source.
- A full run takes about 25 s on this laptop, plus about 3–6 min of one-off LLM drafting (cached afterwards).
- UI fixes from real data:
  - the Overview coverage card now lists every class;
  - every comparison row's locator is clickable (not just the first four);
  - the Schedule A/B reference highlight lands on the reference itself.
- Tests: 41 pass. These include unit tests for normalisers, the match gate and the grounding check (synthetic strings only), plus a **real-mode contract test**. It is skipped without the package and asserts shapes and invariants only, never package values. Every evidence locator in the real run renders.

**Evaluation (Step 8), same evening**
- **Seeded synthetic tests** (`scripts/run_seeded_eval.py`):
  - Known defects are planted in hard-linked copies of the package, one of each type per copy, at assets at least 1 km apart: span change in the estimate and the deck, deleted estimate row, 30 m chainage shift, near-duplicate structure 20 m away, deck summary count.
  - Every copy is compared against a clean control that goes through the same re-save round-trip.
  - Result: **35/35 detected at the right asset, 0 false alerts at 222 untouched assets, 29/29 locators on the edited row or slide, control round-trip identical to the baseline.** One defect could not be planted by the harness; it is reported as such, not scored.
  - Honest limit: these are defect types the checks were built for, in the same package used for development. They measure the checks, not engineering judgement, and the UI says so.
- **Held-out extraction set** frozen into `data/eval/heldout.csv` (gitignored): every third Schedule B bridge, culvert and underpass row, with what the tool linked in each source. It holds 144 rows, and only sources that list the class are included. The team fills in the `label_*` columns. Coverage then shows a second set, "Team-labelled extraction", scored automatically.
  - It was frozen after the extractors were developed on this same package, so it measures correctness on this package, not generalisation. The CSV header says so.
- The Coverage panel shows the synthetic set next to an explicit **"Engineer-confirmed · pending"** card. Nothing is presented as engineer-confirmed.
- Tests: 43 pass (including held-out scoring on a synthetic CSV). The mock e2e click-through still passes: no console errors, no external requests.
- Confidentiality sweep: real chainages removed from three code docstrings and comments. No package value remains in code, tests, docs or the frontend.

**Team action needed**
- Label `data/eval/heldout.csv` (144 rows, Y/N per row; instructions in README › Evaluation). Split it across team members. Each row takes about 30 s with the locator.
- Decide whether `research/05_nhai_transfer_matrix.md` and `research/06_decision.md` may be committed. They quote a few package values (counts, chainages) from the sample.

**Next**
- Corridor existing-chainage anchors from explicit design↔existing pairs.
- Docs: README real-mode section, `docs/api_contract.md`, `.env.example` (done), and the confidential inventory corrections (kept out of git).
- Stretch: synthetic R2 resubmission and revision diff.

---

## 11 Dec 2026 (Day 3, early hours): everything end to end

**Backend**
- Existing-chainage anchors now come from Schedule A's site tables (each checked: length = To − From), paired with the design start and end. The Existing view of the Chainage explorer is on.
- **Synthetic resubmission** (`scripts/make_resubmission.py`): a labelled "Rev R2 · synthetic" built by rule-chosen edits to the estimate and deck copies. The rerun is diffed by observation ID: 3 resolved, 21 persist, 1 new. The Revisions screen proposes closures; only an officer closes them.
- Wording fixes in observation text ("Cost estimate does not show it"); R-04 picks the reference nearest the "attached" wording.

**Submission material** (all in `runtime/submission/`, gitignored)
- `docs/concept_note.md`: CAG 2014 and 2023 figures verified against the report PDFs (page numbers cited). Examples are described without package values.
- `docs/technical_documentation.md` (13 sections): coverage numbers corrected from the actual run, limitations, roadmap.
- `docs/deck.md`: 11 slides, 16:9. Screenshots are taken from the running app into `runtime/` and never committed.
- `docs/demo_video_script.md`: 12 scenes, about 6 minutes.
- `scripts/export_sample_outputs.py`: findings report (PDF with evidence crops, page/sheet/slide locators), xlsx, json.
- `scripts/build_docs.py` renders all of the above to PDF through headless Chrome.
- `scripts/package_submission.py` builds `DPR_Review_Assistant_Submission.zip` (2.7 MB): documents, sample outputs, and the source as exactly the files git would track. It refuses anything under `data/` or `runtime/`.

**Checks**
- Tests: 44 pass with the package. From the extracted zip on its own: 39 pass, 5 skip (they need the package).
- The mock e2e click-through passes 22/22 with no console errors and no external requests.
- Confidentiality sweep of every trackable file: a real chainage used as a format example in the technical doc was replaced by a made-up one. The notice PDF is now gitignored.

**Team action needed**
- Label `data/eval/heldout.csv` (unchanged from 10 Dec).
- Record the demo video from `docs/demo_video_script.md`.
- Decide where the source link points (private or public repo). The sample outputs stay in the zip only.


---

## 11 Dec 2026 (Day 3): the four limits, and what else could decide acceptance

**Decided with the team lead:** no engineer is available, so validation is done independently by the AI tooling and labelled "AI-assisted, not engineer-reviewed"; free open-source OCR; GitHub repo under the team lead's name only, pushed in segments with gaps.

**1. Scanned pages (OCR).** Tesseract 5 (local) reads pages without a text layer: 300 dpi render, despeckle when noisy, table rules erased, repairs only on chainage-shaped tokens and serial numbers, results cached per page. Values read this way say "· OCR" in their locator. Evaluated on image-only copies of Schedule B (clean and degraded scans) against its own text layer.

**2. Clauses.** The package declares IRC:SP:84-2019. Clauses were read in the published text and their pages recorded (criteria pack v0.5, `research/verification_log.md`). New rules: R-07 underpass clearances, R-08 pipe culvert diameter, R-09 curve radius. IRC:SP:23 and IRC:73 were not verified, so they are not cited.

**3. Other layouts.** `app/criteria/layouts.yaml` holds section phrases, sheet and slide patterns, and column synonyms (close-spelling fallback); tables are found by content when no name matches, and the run says so. Readers were refactored with an exact parity check against their earlier output. `scripts/run_layout_eval.py` scores nine re-laid-out copies; two loose synonyms found by it were tightened. Discovery by content also picks up older-revision lists in a workbook: reported, and named in the run.

**4. Validation without an engineer.** `scripts/check_heldout.py` labels the frozen held-out set by a second reader with no shared parsing code (raw cells, raw slide rows, OCR of drawing callouts); five unreadable crops were checked visually and noted. `scripts/check_evidence.py` re-reads every evidence tile behind the visible queue. It found two statement highlights that covered only the first words; they now cover the whole paragraph or list item.

**Other limits addressed**
- Alignment KMZ read (extent, continuity, map positions); drawing callouts cut at a sheet edge joined to their neighbour.
- Package library: pick a package folder or upload a zip from the header; each package keeps its own analysis and evaluations.
- Dockerfile and docker-compose (app + Tesseract, Ollama, optional PostgreSQL). Written; not built here (Docker engine not running on this machine).
- Fixes found on the way: run facts did not show the OCR line; the seeded scorer mistook an IRC observation at the same asset for a merged duplicate.

**Confidentiality**
- A sweep found real chainages used as examples in OCR code, tests and a comment, and the sample project's name in a few research notes and `.gitignore`. All were replaced with synthetic values or generic wording, and the local (never pushed) history was rewritten to match. The raw-download folder is excluded through `.git/info/exclude`.

**Checks**
- Tests: 59 pass, with and without the package. The mock click-through passes 22/22 (no console errors, no external requests).
- Seeded evaluation, held-out check, evidence check, OCR and layout evaluations re-run on the final code; docs, deck and sample outputs rebuilt from them.

**Team action needed**
- Run `gh auth login` so the repo can be created under the team lead's account.
- Record the demo video from `docs/demo_video_script.md`.
