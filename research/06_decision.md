# 06 · Decision: what we build, what we drop, how we spend the remaining days

*Written 9 Dec 2026, ahead of the 10 Dec 2 PM hard stop. Based on 05_nhai_transfer_matrix.md.*

## 1. Positioning (one sentence)

> **"[Working name: DPR-Sahayak]: an officer's assistant that checks 100% of a DPR across every document (reports, Schedules A–D, plan & profile drawings, design spreadsheets, cost estimate and PATSC deck) by chainage, against a versioned IRC/MoRTH criteria pack. It raises departure-style observations with evidence, severity and a suggested action, and has found real inconsistencies in NHAI's own sample package."**

This follows the shape of global practice:

| Element of our approach | Global precedent |
|---|---|
| Completeness first | Singapore CORENET X |
| Observation record format | UK Departures Approval System |
| Geometric policy checks | FHWA IHSDM |
| AI first pass, human decision | Shenzhen |

It deliberately goes beyond NHAI's Technical Schedule Analyzer (B/C only) and Margsarthi (chat).

## 2. Prototype scope: rule families

| Family | What it checks | Sources joined | Real cases in sample (00_data_inventory) | Target rules |
|---|---|---|---|---|
| **F1 Project identity & completeness** | NH no. / section / chainage range / length are consistent everywhere; foreign-project text; referenced annexes/drawings are present; required schedule sections are non-empty | All files; Sch A Annex III; Sch B §7.3.2 | #12 PPT slide 1, #18 length labels, #20 GADs missing | 5–6 |
| **F2 Structure reconciliation (cross-doc)** | Every structure matched by type + chainage (±tolerance; existing↔design offset) across Sch B lists, P&P callouts, PPT tables, cost-estimate structure sheets and Sch A (existing). Flags missing / extra / span / type / chainage mismatches | Sch A, Sch B, P&P PDF, PPT, cost XLSX | #6–#11 + drawing probe | 6–8 |
| **F3 Summary ↔ detail counts** | Summary tables vs their own detailed lists | Sch A §10, Sch B §7.7, PPT slides 15–16 | #4 | 2–3 |
| **F4 Geometric compliance** | Radius ≥ min radius for the design speed; K-values (crest SSD / sag headlight); design-speed sections in the curve report ⊂ Sch D Annex II deviation list; gradients/e% if time | Curve Reports XLSX, Sch D, criteria pack | #1, #2 | 5–6 |
| **F5 Arithmetic & integrity** | from–to = length; Σrows = stated total; recap Σ sub-estimates = total; label base vs computed base; `#REF!`/error cells; numbering gaps; chainage order | Sch A/D tables, cost XLSX | #3, #13–#17 | 6–8 |
| **F6 Key-parameter consistency (lite)** | Design length, design speed, lane configuration, ROW values agree across main report / schedules / PPT | Main report, Sch A/B, PPT | #5, #18 | 3–4 |
| *F7 BOQ duplicates (stretch)* | Same item description + same chainage repeated across Mes-* sheets | cost XLSX | to probe | 1–2 |

**Total: about 30–35 rules**, each with an ID, the clause or source of its requirement, a default severity and a test.

## 3. How an observation looks (departure-register schema)

`OBS-ID · rule_id · family · severity (Critical/Major/Minor/Advisory) · verdict (Does not meet / Missing info / Uncertain / Meets / N.A.) · title · chainage (from–to) · structure/element · value found (doc, page|sheet!cell, bbox) · value expected or conflicting value (doc, page, bbox) · requirement (IRC/MoRTH clause + edition, or "cross-document consistency") · evidence crops · confidence (evidence-based: text-layer vs OCR, grounding pass, number of agreeing sources) · suggested compliance action · status (Pending officer review → Accepted / Rejected / Modified → Closed) · officer remark · audit trail`

**Severity defaults (rule-based; the officer can override):**

| Severity | When |
|---|---|
| **Critical** | A "shall" breach on an FHWA-style controlling criterion (design speed, radius, sight distance/K, lane or shoulder width, vertical clearance, grade) |
| **Major** | Other "shall" breaches; scope/quantity mismatches (structure count, span, missing structure); missing referenced drawings |
| **Minor** | Chainage offsets within tolerance bands, labelling and arithmetic differences without scope impact |
| **Advisory** | Formatting, numbering, stale rows, presentation hygiene |

## 4. Architecture (follows the project constitution)

```
data/ (gitignored)  →  ingest (PyMuPDF text+bbox+find_tables · openpyxl cells · python-pptx tables)
                    →  extractors per doc type  →  FACT STORE (SQLite via SQLAlchemy; every fact = value+unit+chainage+doc/page/bbox or sheet!cell+method+confidence)
                    →  RULE ENGINE (Python rules + YAML criteria pack: clause, value, edition, effective date, wording)
                    →  grounding gate → severity → OBSERVATIONS
                    →  llm_service (Ollama qwen3, wording only; template fallback)
                    →  FastAPI routes  →  frontend/index.html (Vue 3 + Bootstrap 5 CDN): dashboard · observation list/filters · evidence viewer (page PNG + highlight) · chainage strip · accept/reject/edit · Excel export
```

- **Folder layout:** exactly as in the project constitution (`app/core|models|schemas|routes|services`, `frontend/index.html`, `run.py`, `tests/`).
- **Key services:**
  - `ingest_service`
  - `extract/` (sched_a, sched_b, sched_d, pp_drawings, curve_report, cost_estimate, patsc_ppt, main_report)
  - `rules/` (one module per family)
  - `criteria/irc_*.yaml`
  - `observation_service`
  - `evidence_service` (page render + crop)
  - `llm_service`
  - `eval_service` (seeded defects)
- **Verified feasible:** Python 3.14 wheels exist for every dependency. P&P parsing takes about 9 s for 83 sheets.

## 5. What we explicitly drop (and say so in the docs, with reasons)

| Dropped | Why |
|---|---|
| Chatbot / RAG Q&A | Margsarthi exists, and the notice says "not a chatbot" |
| LLM deciding compliance or reading code clauses at run time | Yang 2025: 79.5% rule-extraction accuracy is not enough for approval decisions |
| VLM geometry or symbol counting | AECV-Bench: counting accuracy 0.40–0.55 |
| Docling / torch parsers | The sample has a text layer; CPU cost; Python 3.14 risk. Kept as a pluggable fallback for scanned DPRs |
| Unit-rate outlier ML | Needs historical rates we don't have. Roadmap |

## 6. Build plan

| Slot | Deliverable | Done when |
|---|---|---|
| **10 Dec AM** (finish research) | Engineer verifies findings #1, #6, #7, #9. Re-open CAG 2023 PDF. Confirm the stack checklist (below) | Verdicts recorded in 00 / verification_log |
| **10 Dec PM** | Scaffold per the project constitution; models (Document, Page, Fact, Rule, Observation, Evidence, ReviewAction); ingest + extractors for Sch A/B/D, P&P, curve report, PPT, cost RECAP | `python run.py` ingests the sample package folder; the fact store holds structures + curves + summaries with provenance |
| **11 Dec** | Criteria pack YAML; rule families F1–F6; grounding gate; severity; observation builder; first full run; tune false positives | ≥25 rules run end-to-end; all 20 inventory candidates either raised or consciously suppressed with a reason |
| **12 Dec** | UI: dashboard, filters, evidence viewer with highlight, chainage strip, accept/reject/edit, Excel export; LLM wording; seeded-defect harness (40–60 mutations + clean controls) | A demo flow works in under 5 minutes; the eval script prints per-family recall/precision |
| **13 Dec** | Eval run + real-defect table; concept note; technical documentation (architecture, validation logic, accuracy, limitations, roadmap); 5–7 min demo video; packaging (zip ≤ 25 MB, **no sample data inside**) | All 5 deliverables ready |
| **14 Dec ≤ 9 AM** | Submit via hackathon.nhai.org (registration = submission) | Confirmation received |

## 7. Risks & mitigations

| Risk | Mitigation |
|---|---|
| Existing ↔ design chainage mapping (Sch A Appendix A-IV is an image) | Derive the offset from known anchor pairs (the project start and end stated in both systems; details in the confidential inventory), and report matches as "approximate" |
| False positives make the tool look noisy | Tolerances, dedup across sheet overlaps, and a "reconciled" panel showing what *matched* |
| Slow LLM on a 4 GB GPU | qwen3:4b for wording; deterministic templates as default; LLM optional |
| Time overrun | Hard scope: F1–F5 are must-have; F6 lite; F7, map and rupee exposure are stretch only |
| Data confidentiality | Gitignored data; local LLM; submission link access-restricted; no data in the public repo |
| Competitors look similar | Lead the demo with the **real NHAI findings + drawing reconciliation + chainage strip + measured accuracy** |

## 8. Stack checklist: ✅ confirmed by the team, 9 Dec 2026
All four recommendations accepted: **no auth** (reviewer-name field), **no Celery** (FastAPI BackgroundTasks), **no RAG** (clause text in the criteria pack), **Ollama + SQLite** (Gemini switch present but off; Postgres documented for production).

| Question | Recommendation |
|---|---|
| Auth needed? | **No.** A reviewer-name field for the audit trail is enough for the prototype |
| Background jobs? | **No Celery/Redis.** FastAPI BackgroundTasks for the analysis run |
| RAG? | **No ChromaDB.** Clause texts live in the criteria pack |
| Which LLM? | **Ollama** (`qwen3:4b`/`8b`, local, for confidentiality). The Gemini switch exists in `llm_service` but is off |
| Local or cloud? | **Local SQLite.** Postgres via one config line is documented as the production path |
