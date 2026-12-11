# DPR Review Assistant: Technical documentation

*NHAI Hackathon 8.0 · Problem statement: AI-assisted review and validation of Detailed Project Reports. This is a prototype; it is not an official NHAI product.*

This document covers deliverable 4 of the hackathon notice: the solution architecture, the validation logic, the performance and accuracy assessment, the limitations, and the potential for further development. The source code (deliverable 5) is in the accompanying repository; `README.md` explains how to install and run it.

---

## 1. What the system does

A reviewing officer opens a DPR package and clicks **Run analysis**. In about 25 seconds on a laptop, the system:

1. inventories every file and checks that each has a readable text layer;
2. reads the structures, counts, design speeds and curves that each document states;
3. works out which statements refer to the same physical structure, using class and design chainage only;
4. checks that the documents agree, and that the package contains what its own schedules say it contains;
5. raises **observations**: one per asset and problem, each with the value from every document, the exact page region or cell it came from, a suggested severity with its basis, the requirement relied on, and a draft request to the consultant.

The officer accepts, edits or dismisses each observation, and every decision is logged. Accepted observations become a **clarification register** that can be exported to Excel, PDF or JSON. When the consultant resubmits, the system compares the revisions and proposes which items were resolved. Only an officer can close an item.

The system does **not** approve anything, does not decide severity, and does not cite an IRC/MoRTH clause it has not verified. The machine proposes; the officer decides.

### Sample package analysed

The hackathon sample package was analysed as received: 15 files, 650 PDF pages, 84 workbook sheets and 39 slides. The tool:
- placed 182 Schedule B structures across 10 classes, plus 230 alignment curves;
- raised **24 observations** (10 Major, 14 Minor) and **27 uncertain identities** for an officer to resolve;
- recorded 3 housekeeping items and 21 extraction failures, each listed rather than hidden.

The sample outputs report (`sample_outputs/findings_report.pdf`) shows every observation with its evidence.

---

## 2. Architecture

```
 DPR package (PDF · XLSX · PPTX · KMZ)
        │
        ▼
 ┌──────────────┐   ┌──────────────────────┐   ┌──────────────┐   ┌───────────────┐   ┌────────────────┐
 │ 1 Inventory  │──▶│ 2 Extraction          │──▶│ 3 Match gate │──▶│ 4 Checks      │──▶│ 5 Observations │
 │ files, pages,│   │ one extractor per     │   │ class +      │   │ R-01 … R-06   │   │ + evidence     │
 │ text layer,  │   │ document type → Facts │   │ design ch    │   │ (criteria     │   │ + request      │
 │ hash         │   │ (value + locator)     │   │ only         │   │  pack v0.4)   │   │   drafts       │
 └──────────────┘   └──────────────────────┘   └──────────────┘   └───────────────┘   └────────┬───────┘
                                                                                                │
             runtime/analysis/analysis.json  +  evidence.json  (same shape as the API contract) ◀┘
                                                     │
                                                     ▼
 ┌──────────────────────────────────────────────────────────────────────────────────────────────┐
 │ FastAPI (routes are thin) → services → SQLite/PostgreSQL: append-only review_events (audit)   │
 └──────────────────────────────────────────────────────────────────────────────────────────────┘
                                                     │
                                                     ▼
                     Officer UI: one HTML file (Vue 3 + Bootstrap 5, vendored, offline)
```

| Layer | Technology | Notes |
|---|---|---|
| Document reading | PyMuPDF (PDF text with coordinates, page rendering), openpyxl (cells), python-pptx (slide tables) | Deterministic. No OCR in the prototype |
| Pipeline and checks | Python 3.14, plain functions under `app/services/` | Each check is a small module under `checks/` |
| API | FastAPI + Pydantic v2 | The schemas in `app/schemas/` are the contract; the UI never changes between mock and real data |
| Storage | SQLAlchemy 2.0: SQLite locally, PostgreSQL by changing one setting (`DATABASE_URL`) | Officer actions are append-only events; state is a fold of those events |
| LLM | Local Ollama (`qwen3:8b`) through `llm_service.py` | **Wording of requests only.** Optional; the system works fully without it |
| UI | Single `frontend/index.html`, Vue 3 and Bootstrap 5 served locally | No build step; no internet needed |

**Two modes, one contract.** `DATA_MODE=mock` serves a synthetic demo package (all fictional values). `DATA_MODE=real` serves the pipeline's analysis of the package in `DATA_DIR`. Both produce the same document shape, so the UI, review workflow and exports are identical.

---

## 3. Extraction

Every extractor returns **facts**. A fact holds a source, an asset class, a chainage (design or existing, kept apart), attributes (span arrangement, crossing, proposal), and a **locator**: the file plus page and rectangle, or sheet and cell range, or slide and table row. When an extractor cannot read something, it returns an **extraction failure** instead of skipping silently.

| Source | What is read | How |
|---|---|---|
| Schedule B | Structure tables (§2.9 grade separators, §7.2–7.6 culverts, bridges, FOBs); the §7.7 summary counts; the declared design speed (§2.2) | Rows rebuilt from word coordinates; section headings give the class; fragments printed slightly off the row baseline are absorbed |
| Plan & profile drawings | Structure callouts (TYPE / CHAINAGE / SPAN text blocks) on every sheet | Callouts duplicated on overlapping sheets are merged, keeping every sheet as a locator; callouts clipped at a sheet edge become failures |
| PATSC deck | Structure tables; "Proposed features" summary counts | The class comes from the label above each table or from a structure-type column |
| Cost estimate | Bridge, Culvert and Grade Separator sheets | Columns are found by header text, so layout changes between sheets are tolerated |
| Curve report | Horizontal curves (radius, minimum radius, tagged design speed), vertical curves (PVI, crest/sag, K) and the K-value table | The designer's own VCR data and K table are used |
| Schedule D | Design-speed sections (Annex II), deviation clauses, stated totals | Used as the governing design speed per chainage |
| Schedule A | Site-table extents in existing chainage | Gives the design↔existing anchors; each row is self-checked (length = To − From) |
| Schedules A–D, main report | Sentences saying a document is attached, enclosed or annexed | Used for the completeness check |

Shared normalisers handle chainage variants (`12+345`, `12.345`, `12345`), span notation (`2X6m`, `2 × 6.00 m`, `2 Nos x 6.0`, multi-group spans compared as multisets), and class aliases. They have unit tests on synthetic strings.

---

## 4. Match gate: deciding which statements describe the same structure

Most cross-document errors are found or missed at this step, so it is deliberately conservative.

- **Identity is structure class + design chainage only.** The disputed value, usually the span, is **never** used to decide identity. Otherwise a wrong span would quietly match a different bridge.
- **Within 1 m: confirmed.** The facts are compared directly.
- **Within tolerance (50 m for culverts, 100 m for larger structures), or a compatible class** (box culvert vs canal syphon, major vs minor bridge, underpass variants): **uncertain**. The pair goes to **Match review**, where the officer decides "same structure", "different" or "not sure".
  - An uncertain pair never enters the review queue by itself.
  - "Same" releases the comparison observation.
  - "Different" releases a "not found in that document" gap.
- **A row stated in existing chainage is never matched by its number.** It goes to Match review.
- **Nothing within tolerance: an orphan.** The finding becomes "present in the estimate/drawings but not listed in Schedule B", or "listed in Schedule B but not found in document X". The second is raised only when that document demonstrably covers the class and chainage. When the drawing sheet covering that chainage could not be read, it is reported as *not assessed* instead.

A regression test asserts that two distinct structures close together are never merged.

---

## 5. Validation logic

Rules live in a **criteria pack** (`app/criteria/criteria_pack.yaml`, v0.4). For each rule it holds the wording, the requirement source, its edition, and whether it is a *shall* or *should*.

**No IRC/MoRTH clause is cited until it has been verified against the governing edition.** Until then, each requirement is stated as cross-document consistency or as the package's own declared criteria (Schedule D, the designer's K table). The pack is marked "Prepared by the team; engineer review pending".

| Rule | Check | Output | Suggested severity, with stated basis |
|---|---|---|---|
| **R-01** | Attribute agreement for each confirmed structure: span arrangement, crossing type, proposal (new or reconstruction), class, chainage. **One observation per asset**; all differing attributes and source pairs are grouped into it | Comparison table, one row per document | **Major** if the size differs (scope and estimate impact); **Minor** for descriptive attributes |
| **R-02** | Counts per class: the Schedule B summary vs Schedule B's own lists vs the PATSC summary and tables. Drawing and estimate counts are shown as context | Comparison table | **Major** (scope and quantities) |
| **R-03** | Design speed per curve vs the speed Schedule D sets at that chainage. Horizontal: radius vs the minimum radius at the Schedule D speed. Vertical: K vs required K, **from the package's own K table**. Declared deviations are honoured | Speed strip, plus per-curve values | **Minor** if only the label is inconsistent, or a declared deviation covers it ("confirm intended"); **Major** if the geometry fails the required speed |
| **R-04** | Every document the schedules call attached, enclosed or annexed is in the package (file name, then drawing titles) | Gap: what is missing, where it is referenced, where we looked | **Major** |
| **R-05** | Stated totals = sum of rows (for example, the Schedule D Annex II length) | Housekeeping, with the arithmetic shown | Not in the engineering queue |
| **R-06** | Hygiene: text naming another project; formula errors (`#REF!` and similar) | Housekeeping (one summary item for formula errors) | Not in the engineering queue |

**How a discrepancy is presented.**
- The sources outside the largest agreeing group are highlighted as "differing" (for example, Schedule B = Drawing = Deck ≠ Estimate). This is a display aid only: it does **not** decide which document is right.
- Every observation states its *basis for severity*.
- The officer can change the severity; the change is logged.

**Why only six rules?** Most of the effort went into reading the documents reliably and matching structures across them, not into the number of rules. A short rule list with high-confidence matching produces findings an officer can act on. A long list over unreliable extraction produces noise.

---

## 6. Evidence model

Every value shown in an observation opens its source:

- **Page evidence:** the PDF page is rendered and the value's rectangle is boxed (red where the value differs). Large drawing sheets are clipped around the callout, so 300 MB drawing sets stay fast.
- **Cell evidence:** a window of the sheet or slide table, with the header row and the value's row highlighted.

The locator text (for example, "Sch B p.40 · Minor bridge #9", "P&P sheet 25 · MNB @ …", "Bridge!B14:H14", "Slide 19 · Minor Bridges #14") is printed beside each value and carried into the exported register.

A contract test renders every evidence locator of a real run and fails if any does not resolve.

---

## 7. Where AI is used, and where it is not

| Step | Method | Why |
|---|---|---|
| Reading values | Deterministic parsers on the text layer and cells | Reproducible; each value is tied to a page region or cell |
| Matching structures | Deterministic rules (class + chainage) | Auditable; tested against merging distinct structures |
| Deciding a discrepancy | Deterministic checks (criteria pack) | Published LLM code-checking accuracy (about 80%) is not sufficient for approval decisions |
| **Wording the request to the consultant** | **Local LLM** (Ollama, `qwen3:8b`), optional | Clear, specific wording is useful; any error is visible and editable |

A draft from the LLM replaces the deterministic template only if it passes a **grounding check**:
- it contains no number that is not in the observation's facts;
- it keeps every stated value of the comparison;
- it names no standard or clause that the facts do not name;
- it uses no letter formatting.

The check is re-run on cached drafts on every run.
- On the sample, 23 of 24 drafts passed. The one rejected draft had introduced a chainage that was not in the facts.
- Drafts are cached by a hash of their facts, so only new or changed observations are re-drafted.
- If the LLM is unavailable, the templates are used and the run facts say so.
- The UI labels each request "AI-drafted · edit before issuing" or "Template".
- The register records whether the issued text was AI-drafted, template or officer-edited.

The LLM runs **on the reviewer's machine**. No package content is sent to any external service. A cloud provider switch exists in `llm_service.py`, but it is off.

---

## 8. Officer workflow and audit trail

| Screen | Purpose |
|---|---|
| Overview | Counts by severity, top issues, coverage, where the problems sit on the corridor |
| Submission | File inventory with text-layer status; expected deliverables (present or missing); scope confirmation |
| Observations | The review queue, then each observation: comparison, evidence, requirement, request; Accept, Edit request, Dismiss (with reason) or Need evidence |
| Chainage explorer | Every structure on a corridor strip per document, Schedule D speed sections and curve speeds; an existing-chainage view interpolated between explicit anchors and labelled "≈" |
| Match review | Uncertain identities; the officer's decision releases or suppresses observations, and is reused for the next revision |
| Coverage | What was and was **not** checked, per class; extraction failures; measured evaluation |
| Revisions | R1 → R2 comparison: resolved, persists, new. Closing a resolved item needs an officer |
| Register & export | Accepted observations as a clarification register (Excel, PDF, JSON) with locators and the origin of each request |
| Criteria pack | The rules, their wording and their review status |

Every officer action is an append-only event: who, when, what, and the reason for a dismissal. The audit trail on each observation is the fold of those events.

---

## 9. Performance and accuracy

### 9.1 Speed (measured on the sample package, laptop: Windows 11, 24 logical CPUs, 32 GB RAM, 4 GB GPU)

| Step | Time |
|---|---|
| Full analysis (15 files, 650 pages, 84 sheets, 39 slides) | **about 25 s** |
| LLM request drafting, first run (23 requests) | 3–6 min, then cached (0 s on re-runs) |
| Seeded evaluation (6 mutated copies + control) | about 3 min |

### 9.2 Coverage on the sample

412 assets were eligible: 182 Schedule B structures in 10 classes, plus 230 curves.

| Result | Assets |
|---|---|
| All documents agree | 360 |
| Conflict raised (10 structures, 19 curves) | 29, grouped into the R-01 and R-03 observations |
| Uncertain identity, sent to the officer | 22 (27 candidate pairs in Match review) |
| Not assessed (the drawing sheet at that chainage was unreadable) | 1 |

All 21 extraction failures are listed on the Coverage screen.

### 9.3 Seeded synthetic tests (measures the checks, not engineering judgement)

Known defects were planted in six hard-linked copies of the sample package. Each copy carried one defect of every type, at structures at least 1 km apart where all documents agreed. Each copy was compared against a clean control that went through the same file round-trip.

| Defect family | Precision | Recall |
|---|---|---|
| Attribute agreement (span changed in the estimate or the deck) | 11 / 11 | 11 / 11 |
| Missing from a document (estimate row deleted) | 6 / 6 | 6 / 6 |
| Match gate: uncertain identity (estimate chainage shifted 30 m) | 6 / 6 | 6 / 6 |
| Match gate: distinct nearby structures (near-duplicate added 20 m away) | 6 / 6 | 6 / 6 |
| Summary vs list counts (deck summary count changed) | 6 / 6 | 6 / 6 |

- **False alerts on clean controls: 0 / 222** untouched agreeing structures.
- **Evidence locator lands on the edited row or slide: 29 / 29.**
- The control round-trip changed nothing. One planned defect could not be applied by the harness; it is reported and not scored.

**What these numbers do not show.** The defects are of the types these checks were built for, planted in the same package the extractors were developed on. They measure the reliability of the checks and the match gate, not general extraction accuracy on unseen DPRs, and not whether an engineer would agree with a finding.

### 9.4 Team-labelled extraction set

Every third Schedule B bridge, culvert and underpass row was frozen into a held-out file (144 rows across the drawing, deck and estimate). The team labels each row: was the right structure linked, and was its value read correctly? The Coverage screen scores this set automatically as labels arrive. It is labelled "not engineer-reviewed".

### 9.5 Engineer-confirmed accuracy

**Pending.** No engineer review was available during the hackathon. No finding is presented as engineer-confirmed, and severities remain suggestions.

---

## 10. Limitations

- **Text layer required.** Image-only pages are inventoried and reported, but not read; there is no OCR in the prototype. In the sample, five files have some image-only pages, and the Schedule A design↔existing chainage appendix is image-only.
- **Drawings are read through their text callouts, not their geometry.** Callouts clipped at a sheet edge are recorded as failures. GADs were not in the package.
- **Six rules.** There are no IRC/MoRTH clause checks with cited clauses yet (deliberately, until each clause is verified), no BOQ quantity recomputation, and no cross-section checks.
- **Design speed** is checked for curves against Schedule D. Sight distance is not computed from the profile.
- **Existing chainage** is linear interpolation between two explicit anchors (the project ends). It is labelled "≈", and every finding uses design chainage.
- **Templates are tuned to this package family** (Schedule B section numbering, PATSC slide titles, estimate sheet names). Other consultants' layouts will need additional parsing rules. The column-by-header approach limits this, but does not remove it.
- **Evaluation** is synthetic and team-labelled; engineer confirmation is pending (section 9).
- **Revision comparison** was demonstrated on a labelled **synthetic** R2: estimate and deck edits chosen by rule, with the PDFs unchanged. The sample package has only one revision.

---

## 11. Security and confidentiality

- Everything runs locally. The UI libraries are vendored, the LLM runs locally, and the app makes no outbound requests. The headless-browser click-through (`tests/e2e/clickthrough.mjs`) checks this.
- The package (`data/`), analysis outputs (`runtime/`) and the evaluation set are gitignored. The repository contains only synthetic values; tests assert shapes and invariants, never package values.
- Officer actions are append-only. Nothing is overwritten.

---

## 12. Scalability and further development

**Scaling as built:**
- Switching from SQLite to PostgreSQL is one setting.
- The pipeline is a pure function from a package folder to an analysis document, so packages can be analysed in parallel by background workers (for example Celery + Redis, per file or per package) without changing the API.
- Analysis takes about 25 s per package on a laptop. Observation IDs are stable across re-runs, so officer decisions carry over between revisions.

**Next steps, in order of value:**
1. **Verified criteria pack.** With an NHAI engineer, attach verified IRC/MoRTH clauses (clause, edition, effective date) to the rules, and add the controlling criteria that the extracted data already supports: lane and shoulder widths from Schedule B and the cross-sections, vertical clearance at grade separators, and stopping sight distance from the profile.
2. **OCR for image-only pages**, with the same "value must be located" discipline: a value without a page region is discarded.
3. **More documents**, through the same extractor interface: GADs, BOQ quantity recomputation from the estimate, Schedule C facilities vs drawings.
4. **Consultant self-check.** The same engine run by DPR consultants before submission, as Singapore's CORENET X and several US agencies offer. Errors are then fixed before an officer sees them.
5. **Structured deliverables.** The DPR RFP already calls for machine-readable tables and drawings. Reading LandXML alignments and XLSX schedules directly removes most extraction risk, and IFC 4.3 is the longer-term route.
6. **Portfolio view.** Across packages, track recurring discrepancy types per consultant, revision turnaround, and the share of findings resolved in the first resubmission.

---

## 13. Running, testing and repository layout

- **Install and run:** see `README.md`.
  - `python run.py` starts the app; open `http://127.0.0.1:8000`.
  - For real mode, set `DATA_MODE=real` and `DATA_DIR=<package folder>` in `.env`.
- **API contract:** `docs/api_contract.md`.
- **Tests:**
  - `python -m pytest -q` runs 44 tests: API, match gate, normalisers, grounding check, held-out scoring, and the real-mode contract (which runs only where the package is present).
  - `node tests/e2e/clickthrough.mjs <folder>` runs a 22-step headless-Chrome click-through of the demo path in mock mode. It also checks for no console errors and no external requests.
- **Evaluation and outputs:**

| Script | Produces |
|---|---|
| `scripts/run_seeded_eval.py` | Seeded synthetic tests |
| `scripts/freeze_heldout.py` | The team-labelled extraction set |
| `scripts/make_resubmission.py` | The synthetic R2 and the revision diff |
| `scripts/export_sample_outputs.py` | The findings report (PDF, HTML), workbook and JSON |
| `scripts/build_docs.py`, `scripts/package_submission.py` | Document and deck PDFs; the submission zip (source = the git-tracked files only) |
