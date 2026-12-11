# DPR Review Assistant: API contract

Audience: developers wiring the review desk (frontend) to the analysis pipeline (backend).

The frontend (`frontend/index.html`) talks to this API only. The executable contract is the Pydantic response models in `app/schemas/`; FastAPI also serves it live at `/docs` and `/openapi.json`. This page explains the parts the schema alone doesn't make obvious.

`DATA_MODE=mock` serves the synthetic package in `app/fixtures/mock/demo_package.json`. `DATA_MODE=real` serves the pipeline output for `DATA_DIR` (`runtime/analysis/analysis.json` and `evidence.json`), with the same shapes. The frontend never changes between the two modes.

## Endpoints

| Method | Path | Returns | Used by |
|---|---|---|---|
| GET | `/api/project` | `Project` (incl. `scope_confirmed_by`) | top bar, scope card |
| POST | `/api/project/scope` | `Project` · body `{action: confirm\|unconfirm, reviewer}` | Submission |
| GET | `/api/run` | `Run` (status, per-file progress, real machine facts) | run chip, running/failed states, Coverage |
| POST | `/api/run?simulate=ok\|fail` | `Run` | "Run analysis" |
| GET | `/api/packages` | `PackageEntry[]` (`id, name, location, source: folder\|upload\|demo, files, size_mb, active, analysed`) | header package menu |
| POST | `/api/packages/select` | `PackageEntry[]` · `{id}`; 409 while a run is in progress or in mock mode | header package menu |
| POST | `/api/packages/upload` | `PackageEntry` · multipart `file` (.zip; DPR file types kept, size-capped, no path escapes); 409 if rejected | header "Upload .zip" |
| GET | `/api/files` | `PackageFile[]` | Submission |
| GET | `/api/deliverables` | `Deliverable[]` (incl. `in_register`) | Submission |
| POST | `/api/deliverables/{id}/events` | `Deliverable` · `{action: add_to_register\|remove_from_register, reviewer}` | Submission |
| GET | `/api/observations` | `Observation[]`, each with folded `state` | Overview, queue, detail |
| GET | `/api/observations/{id}` | `Observation` | detail (deep link) |
| POST | `/api/observations/{id}/events` | `Observation` · see "Officer actions" below | detail, queue shortcut |
| GET | `/api/housekeeping` | `HousekeepingItem[]` | Housekeeping tab |
| GET | `/api/corridor` | `Corridor` | Chainage explorer, Overview strip |
| GET | `/api/matches` | `MatchPair[]` (incl. `decision`) | Match review |
| POST | `/api/matches/{id}/events` | `MatchPair` · `{decision: same\|different\|unsure\|clear, reviewer}` | Match review |
| GET | `/api/coverage` | `Coverage` (`evaluation` is `null` until measured) | Coverage |
| GET | `/api/revisions` | `RevisionDiff` (incl. `closed_by`) | Revisions |
| POST | `/api/revisions/{id}/events` | `RevisionDiff` · `{action: close\|reopen, reviewer}`; only `resolved` items (else 409) | Revisions |
| GET | `/api/register` | `RegisterRow[]` | Register |
| GET | `/api/export/{xlsx\|json\|pdf}?reviewer=` | file download | Register |
| GET | `/api/criteria` | `CriteriaPack` (with `used_by` per rule) | Criteria pack |
| GET | `/api/evidence/{id}` | `Evidence` | evidence tiles, lightbox |
| GET | `/api/evidence/{id}.png` | page image | evidence tiles, lightbox |

## Officer actions are events

Every POST appends a row to `review_events` (append-only). Current state is derived by replaying those rows:

- **Status:** the last of accept / dismiss / need_evidence / reopen.
- **Severity override:** the last `set_severity`.
- **Request text:** the last `edit_request`.
- **Audit trail:** every event, in order.

The audit trail and the state can't disagree, because both come from the same rows.

`ObservationEvent`: `{action, reviewer, reason?, value?, remark?}`

- `dismiss` requires `reason`; without it the API returns **422**.
- `set_severity` requires `value` ∈ critical / major / minor / advisory.
- `edit_request` requires non-empty `value`.

## Shapes the real pipeline must produce

**Observation `kind`:**
- `compare`: needs `rows` (one per source; `discrepant: true` marks the differing value).
- `speed`: needs `speed`.
- `gap`: needs `gap`. It may also carry `rows` when two sources agree and one is missing.

**Evidence gaps.** `gap.gap_type` is one of:
- `source_missing`
- `not_assessed`
- `identity_uncertain`
- `candidate_omission`

**Locators.** Every value has a `Locator` `{text, evidence_id}`. `text` is what the officer reads (`Sch B p.22 · row 7`, `Bridge!B11:H11`). `evidence_id` resolves through `/api/evidence/{id}` to one of two kinds:
- **Page:** `{kind: "page", image_url, page_size: [w,h], bbox: [top%, left%, width%, height%]}`. The frontend draws the highlight from `bbox`, so the image stays clean.
- **Cells:** `{kind: "cells", sheet, grid: [[...]], highlight: [r0,c0,r1,c1]}`. Row 0 and column 0 of `grid` are headers.

**Design speed.** `speed`: `{curve_type, window: [from_km, to_km], sections: [[from,to,V]...], required_speed, schedule_ref, curves}`. What each curve carries depends on `curve_type`:
- **Horizontal curves:** `start`, `end`, `radius_m`, `r_min_tagged_m`, `r_min_required_m`.
- **Vertical curves:** `pvi`, `crest_sag`, `k_value`, `k_required`.

The UI shows "meets the Schedule D speed: yes/no" from these values. That is how an officer sees why a label-only mismatch is rated Minor and a real geometric shortfall Major.

**Uncertain identity.** Uncertain matches go to `/api/matches` only, never into the observation queue. An observation that depends on an officer decision is released only after that decision:

| Officer decision | Result |
|---|---|
| `same` | the compare observation is raised |
| `different` | a `candidate_omission` gap is raised |

These observations carry `origin: "officer_confirmed_match"` and `related_match`.

**Chainage anchors.** `corridor.anchors: [{design, existing, source}]`. The UI interpolates existing chainage only between anchors and shows "—" outside them. With fewer than two anchors the "Existing" view is disabled. There is never a single global offset.

**Evaluation.** `coverage.evaluation` stays `null` until something is measured. Its `sets` are kept separate and never merged: "Synthetic tests" (seeded defects), "Independent source check (AI-assisted)" (the held-out set), "Evidence behind the queue (AI-assisted)", "OCR on scanned copies" and "Layout variants". Engineer confirmation is always shown as pending. All numbers are `{n, d}` ratios, never bare percentages. Each set may override the wording of its two footer lines (`false_alerts_label`, `locator_label`). `held_out_frozen_on` and `held_out_labelled` (`{n, d}`) report the state of the frozen held-out set.

**OCR and positions.** `run.facts.ocr` names the OCR engine and how many pages it read; `coverage.ocr_pages` lists them (`file, page, chars, confidence`). Locators of values read by OCR end in "· OCR". `corridor.alignment` summarises the alignment KMZ when present, and assets and observations with a chainage carry `position: [lat, lon]`.

**Criteria.** Each rule may carry `verified`: where its clause was checked in the published text.

**Request drafts.** An observation may carry `request_draft`: LLM wording that passed the grounding check. The UI labels it "AI-drafted · edit before issuing", and the register records the origin of the request that was issued (`ai_draft`, `template` or `officer_edited`).

**Run facts.** `run.facts.machine` is read from the host at runtime. Elapsed time is the measured duration of a real run, or `null` (shown as "not timed") for the synthetic package.
