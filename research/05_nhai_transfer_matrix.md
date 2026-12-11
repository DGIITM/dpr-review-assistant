# 05 · NHAI transfer matrix: which ideas to replicate, and how

**Inputs:** research files 01–04, the data inventory (00, including the drawing probe), and `verification_log.md`. Written 9 Dec 2026.

**Scoring (1 = poor, 5 = excellent)**
- **PDF fit:** works on NHAI's real DPR form (born-digital PDFs plus XLSX/PPTX, no BIM).
- **Beyond NHAI:** goes beyond the Technical Schedule Analyzer (Schedules B/C vs codes), Margsarthi (chat) and the 20+ public competitor repos.
- **Buildable:** can be done well between 10 Dec PM and 12 Dec, on our machine (CPU, 4 GB GPU).
- **Sample proof:** the sample package contains real cases that demonstrate it.
- **Lifts:** which judging criterion it mainly helps: **I**nnovation 30, **F**easibility 30, **S**calability 20, **P**resentation 20.

**Verdicts**
- **BUILD:** core of the prototype.
- **LITE:** a minimal version only.
- **ROADMAP:** goes in the docs, not the code.
- **DROP:** not doing it.

## A. Matrix

| # | Idea (what we would replicate) | Proven where (research ref) | PS area | PDF fit | Beyond NHAI | Buildable | Sample proof | Lifts | Total /20 | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **Chainage-keyed fact store + cross-document structure reconciliation** (Sch A existing ↔ Sch B proposed ↔ P&P drawing callouts ↔ PATSC PPT ↔ cost-estimate structure sheets) | Gu et al. 2026 key-based drawing ↔ calc matching (04); InspectMind callout graph (03); Works Manual item (u) "Drawings, BOQ, Specs compatible" (01) | iii, iv | 5 | 5 | 4 | 5 (several count and span mismatches in the sample; details in the confidential inventory) | I, F | **19** | **BUILD** |
| 2 | **Summary ↔ detail count reconciliation** inside each document | CAG "omitted structures" failure mode (01) | iv | 5 | 4 | 5 | 5 (Sch A 20 vs 21 minor bridges) | F | **19** | **BUILD** |
| 3 | **Geometric compliance on the designer's own design data** (HCR/VCR curve reports vs IRC limits, design-speed sections vs Sch D) | FHWA IHSDM Policy Review Module; Civil 3D / OpenRoads design criteria (03, 04); FHWA 10 controlling criteria (02) | ii, iii | 5 | 5 | 4 | 5 (3 VCs below 100 km/h K outside the Sch D sections) | I, F | **19** | **BUILD** |
| 4 | **Versioned "criteria pack"** (IRC/MoRTH limits as YAML data: clause, value, edition, effective date, wording shall/should) | Civil 3D criteria file, OpenRoads standards (03); Korea machine-readable codes (02, agency-reported) | ii, v | 5 | 4 | 5 | 4 | S | **18** | **BUILD** |
| 5 | **Grounding gate:** every value must appear literally on its cited page/cell, or it is dropped / marked unverified | ALCE (Gao 2023), Liu 2023 (51.5% supported) (04) | v | 5 | 3 (peers do quote checks) | 5 | 5 | F | **18** | **BUILD** |
| 6 | **Departure-register observation schema** (clause, chainage, required vs provided, evidence, justification, mitigation, status) | UK DMRB GG 101 / DAS; FHWA design exceptions; QLD TMR (02) | v | 5 | 4 | 5 | 5 | I, P | **19** | **BUILD** |
| 7 | **Explainable severity:** Critical/Major/Minor/Advisory derived by rule from clause wording (shall/should/may), controlling-criterion membership and deviation size; officer can override | DMRB verbs; FDOT "Response Required" vs "FYI"; Solibri deviation-based severity (02, 03) | v | 5 | 4 | 5 | 5 | F, P | **19** | **BUILD** |
| 8 | **Four-state fail-closed verdicts:** Does not meet / Missing info / Uncertain / Meets (+ N/A); never infer "compliant" from silence | IHSDM categories; Mushkani 2026 [figure to verify] (04) | v | 5 | 4 | 5 | 4 | F | **18** | **BUILD** |
| 9 | **Evidence viewer:** page image with highlight box + cropped evidence snippet on every observation | Buildcheck, Nomic, Civil Tools (03) | v | 5 | 3 (peers link pages) | 4 | 5 (P&P callouts have bboxes) | P | **17** | **BUILD** |
| 10 | **Chainage strip view:** one horizontal lane per source document; structures plotted by chainage; mismatches in red | Linear referencing practice; UpCodes/Civil Tools chainage navigation (03) | iii, v | 5 | 5 (no peer found with it) | 4 | 5 | I, P | **19** | **BUILD** |
| 11 | **Arithmetic & table integrity:** from–to = length, row sums = stated totals, cost recap labels vs computation, `#REF!` / broken formulas, numbering gaps, out-of-order chainages | CAG BOQ/estimate errors (01); peer "Excel formula integrity" suite (03) | iv | 5 | 3 | 5 | 5 (Sch D total, financing-cost base, `#REF!`) | F | **18** | **BUILD** |
| 12 | **Project identity & completeness:** NH number / section / chainage range / length consistent in every file; foreign-project text detection; referenced annexes/drawings present | CORENET X completeness-first (02); MoRTH 8-stage checklist is presence-only (01) | iv | 5 | 4 | 5 | 5 (PPT slide 1 other project; GADs missing) | F, P | **19** | **BUILD** |
| 13 | **Key-parameter consistency across reports** (design length, design speed, lane config, ROW, MSA/CBR between traffic, pavement and main report) | CAG "wrong CBR → Rs 42 cr" failure mode (01) | iii, iv | 4 | 4 | 3 | 4 (lane config, length) | F | **15** | **LITE** (length, speed, lane config; MSA/CBR if time) |
| 14 | **Seeded-defect evaluation + clean controls**, per-family recall/precision with intervals, **plus engineer-confirmed real defects** | Evaluation protocol (04); vendors publish none (03); peers self-plant (01) | all | 5 | 4 (real-defect validation is rare) | 4 | 5 | F, P | **18** | **BUILD** (13 Dec) |
| 15 | **LLM writes the observation text** from the structured finding (local Ollama qwen3), with a template fallback; never decides | Archiboost "not to guess", Trunk Tools split (03); Logic-LM (04) | v | 5 | 2 | 4 | 4 | P | **15** | **LITE** |
| 16 | **BOQ duplicate items + unit-rate outliers** | Babarytskyi 2026, Deza 2022 (04); CAG (01) | iv | 5 | 4 | 3 | 3 (to probe Mes-* sheets) | F | **15** | **LITE** (duplicates only; rates → roadmap) |
| 17 | **Resubmission re-check:** diff two runs, mark observations resolved / persisting / new; close-out loop with consultant response | FDOT ERC; Hubei "closed with a trace"; Solibri (02, 03) | v | 5 | 4 | 3 | 2 (single revision only, so demo by editing one value) | I, S | **14** | **LITE** (status + accept/reject now; diff if time) |
| 18 | **Rupee exposure per observation:** link the finding to the affected cost-estimate line (e.g. minor bridge item amount), not an invented estimate | MoRTH KPI on CoS % (01); CAG precedents | v | 4 | 5 | 2 | 3 | I | **14** | **ROADMAP** (stretch if Day 3 has slack) |
| 19 | **VLM reading of drawing crops** (Qwen3-VL) for scanned GADs / title blocks | EC3 2026, Khan 2025/26 (04); AECV-Bench caution on counting (03, 04) | i | 3 | 4 | 2 (4 GB GPU) | 1 (sample drawings have a text layer) | I | **10** | **ROADMAP** (pluggable fallback) |
| 20 | **Consultant pre-submission self-check** using the same rule pack | CORENET X, Honolulu CivCheck, LA eCheck, Rijkswaterstaat (02) | all | 5 | 5 | 5 (same engine) | 3 | S | **18** | **ROADMAP** (pitch; same code) |
| 21 | **Machine-readable submission roadmap:** XLSX schedules/BOQ, LandXML alignment, IFC 4.3, already required by the MoRTH DPR RFP | MoRTH RFP deliverables (01); Inframodel, IFC-SG, UDOT (02) | i | n/a | 4 | n/a | 3 (KMZ + curve XLSX present) | S | — | **ROADMAP** |
| 22 | **Alignment map view** from KMZ (Leaflet) linked to the chainage strip | GIS practice | v | 4 | 3 | 3 | 4 | P | **14** | **LITE / stretch** |
| 23 | Code Q&A chatbot / RAG over IRC texts | Margsarthi already exists (01); notice says "not a chatbot" | — | — | 1 | — | — | — | — | **DROP** |
| 24 | LLM interpreting code clauses at run time | Yang 2025: 79.5% rule extraction (verified) (04) | ii | — | — | — | — | — | — | **DROP** (hand-coded rules instead) |
| 25 | Heavy ML parsers on every page (Docling/torch) | Docling ≈3 s/page CPU (03); Python 3.14 wheel risk | i | — | — | 2 | 1 (text layer suffices) | — | — | **DROP for prototype** (pluggable later) |

## B. What the matrix tells us

1. **The core is clear and backed by evidence.** Items 1, 2, 3, 6, 7, 10, 11 and 12 score 18–19, and each one has real cases in NHAI's own sample. That covers deliverable #2 (schedule validation + cross-document consistency) directly.
2. **Our edge over the 20+ peer repos:**
   - (a) reconciliation against the drawings plus the designer's Excel data, not just the PDF text
   - (b) design-speed / K-value compliance that produced a real, safety-relevant candidate finding
   - (c) the chainage strip view
   - (d) validation against real defects confirmed by an engineer, not only self-planted ones
3. **Global benchmarks to cite for each design choice:**

   | Benchmark | Design choice it supports |
   |---|---|
   | UK DAS | Observation schema |
   | FHWA IHSDM and controlling criteria | Geometric rules and Critical tier |
   | Singapore CORENET X | Completeness first |
   | Shenzhen (press-reported) | AI first pass on 100% of submissions, humans decide |
   | Civil 3D / OpenRoads | Criteria pack |

4. **Explicitly not doing:** a chatbot, LLM-decided compliance, VLM geometry or counting, and heavy ML parsing. Each "no" has a citation, which strengthens Feasibility.
