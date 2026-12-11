# DPR Review Assistant: Concept note

*NHAI Hackathon 8.0 · AI-assisted review and validation of Detailed Project Reports. A working prototype, demonstrated on the hackathon sample package. Not an official NHAI product.*

> **In one line:** an officer's review desk that reads every schedule, drawing callout, estimate row, appraisal slide and alignment curve in a DPR package and reconciles them structure by structure. It raises each inconsistency with the exact page or cell as evidence and a draft request to the consultant, so the officer decides in minutes, not days.

---

## 1. The problem

**Deficient DPRs are a documented, recurring cost driver.**
- The Comptroller and Auditor General found that of Rs 856.80 crore of change of scope in 23 NHAI PPP projects, **Rs 662.53 crore (77%) arose from deficient DPRs or feasibility reports** [1].
- The Bharatmala Phase-I audit found that in **22 of its 66 sample projects, Rs 725.16 crore of change of scope was recommended**. It attributed this to improper review of existing site conditions by the DPR consultant/NHAI, which "necessitated additional structural provisions such as bridges/culverts/vehicular underpasses/pedestrian underpasses" [2, p. 128].
- In 35 sample projects, appraisal was carried out only after the tender notice had been floated [2, p. 118].

**The bottleneck is review capacity.**
- NHAI's Works Manual acknowledges that detailed in-house examination of every DPR may not be feasible [3].
- Since February 2024, a DPR is **deemed approved** if no comments are issued in time [4].
- A single package runs to thousands of pages. The hackathon sample alone has 15 files: 650 PDF pages, 84 workbook sheets and a 39-slide appraisal deck.
- Review is therefore sample-based. Inconsistencies between schedules, drawings and estimates surface later, during construction, as change of scope. These are the same structures the audit names.

## 2. The solution

The **DPR Review Assistant** runs on the reviewing officer's own computer. It needs no internet connection, and no package content leaves the machine.

1. **Read everything.** It inventories the package and extracts, with page and cell locators:
   - every structure from Schedule B, the plan & profile drawing callouts, the PATSC appraisal deck and the cost estimate;
   - structure counts;
   - Schedule D design-speed sections and deviation clauses;
   - every horizontal and vertical curve from the designer's curve report;
   - every document the schedules say is enclosed;
   - the alignment KMZ, which puts every structure on the map.

   Scanned pages are read by local OCR. Sheet, slide and column names come from an editable layout profile, so other consultants' layouts are a configuration change, not new code.
2. **Match by identity, never by the disputed value.** Statements are linked to the same physical structure by class and design chainage only.
   - Near matches (a few metres apart, or a compatible class) are not guessed. They go to **Match review** for the officer.
   - Statements in existing chainage are never matched by their number.
3. **Check consistency and completeness** with a short, published rule list (criteria pack):
   - attributes agree for each structure (span arrangement, crossing type, proposal);
   - summary counts agree with the lists;
   - design speed per curve agrees with Schedule D (radius, and K from the package's own K table, honouring declared deviations);
   - underpass clearances, pipe culvert diameters and curve radii meet IRC:SP:84-2019, the manual the package declares (each clause checked against the published text);
   - referenced documents are present;
   - arithmetic and hygiene items go to a separate housekeeping list.
4. **Raise observations an officer can act on.** One per asset and problem. Each carries:
   - the value from every document, with its locator;
   - the evidence (the page region boxed, or the cell row highlighted);
   - a suggested severity *with its basis*, and the requirement relied on;
   - a **draft request to the consultant**.
5. **The officer decides.** Accept, edit, dismiss (with a reason) or ask for evidence. Every action is logged. Accepted items become a **clarification register**, exported to Excel, PDF or JSON. When the consultant resubmits, the tool compares the revisions and proposes which items were resolved; **only an officer can close them**.

## 3. What it found on the sample package

In about **half a minute** on a laptop, the prototype placed 182 Schedule B structures (10 classes) and 230 curves, ran 609 checks, and raised **33 observations: 10 Major and 23 Minor**. Examples, all with evidence in the sample outputs report:

- **Span arrangement differs between documents.** Five bridges are stated with a different span in one document than in the other three. In four, the cost estimate differs, so the quantities priced are not those designed. In one, Schedule B differs from the drawing, deck and estimate.
- **Structure counts differ.** The box-culvert and pedestrian-underpass totals in the appraisal deck differ from Schedule B's own summary and lists.
- **A structure is priced but not scheduled.** A box culvert appears in the estimate with no Schedule B entry.
- **Descriptive attributes differ.** Crossing type and new-vs-reconstruction differ for several bridges.
- **Design-speed labelling.** Curves are tagged for a lower design speed outside the Schedule D sections. The tool shows whether the geometry still meets the Schedule D speed (a labelling issue) or whether a declared deviation covers it ("confirm intended").
- **Against the IRC manual.** Pedestrian underpasses are scheduled below the 4 m vertical clearance the manual sets for small-vehicle and pedestrian underpasses; Schedule B may specify this, so the officer is asked to confirm it is intended. 28 horizontal curves are below the 400 m desirable radius, 4 of them below the 250 m absolute minimum inside declared deviation sections. All 66 pipe culverts meet the 1200 mm minimum.
- **Missing enclosures.** The general arrangement drawings and the utility relocation plan are referenced as enclosed, but are not in the package.
- **Housekeeping.** A Schedule D total does not equal its rows; an appraisal slide carries another project's title; the estimate contains formula-error cells.

A further **27 near matches** await an officer's "same / different" decision, instead of being silently merged or dropped.

## 4. Methodology: why officers can trust it

| Principle | How it is built |
|---|---|
| **Evidence for every value** | Each value is read from a located page region or cell. The officer opens it with one click, and the locator goes into the register |
| **AI where it is safe, rules where it decides** | Reading, matching and checking are deterministic, tested code. The local LLM only *words* the consultant request, and a draft is used only if it passes a grounding check (no new numbers, every stated value kept, no uncited clauses); otherwise the template stays. Labels show which is which |
| **No false precision about standards** | A clause is cited only after it was read in the published text of the edition the package declares; the page is recorded in the criteria pack. Unverified codes are not cited |
| **Say what was not checked** | The Coverage screen shows, per class, what agreed, what conflicted, what is uncertain and what could not be assessed, plus every extraction failure |
| **Officer control and audit** | Severity is suggested with a basis, and the officer can change it. Every action is an append-only event |

The approach follows established practice abroad [5–10]:

| Precedent | What we adopted |
|---|---|
| UK Departures Approval System | Structured observation record |
| FHWA IHSDM | Per-element geometric policy check (design speed) |
| Singapore CORENET X | Completeness first |
| Shenzhen AI review | Machine screens 100%, human decides |
| Civil 3D / OpenRoads design criteria | Standards as editable criteria tables |

Research shows that LLMs alone interpret codes unreliably (about 80% on bridge-code rule extraction [12]) and often cite unsupported statements [13]. So the LLM here never decides.

## 5. Measured accuracy

| Evaluation | Result |
|---|---|
| **Seeded synthetic tests.** 35 known defects planted in 6 copies of the sample package (span changes, deleted rows, chainage shifts, near-duplicate structures, count changes), plus a clean control | **35/35 detected** at the right structure; **0 false alerts at 222** untouched structures; evidence locator on the edited row or slide **29/29** |
| **Independent source check (AI-assisted)** of 144 held-out rows (frozen before later work), re-read by a second reader with no shared parsing code (raw cells and slide rows, OCR of drawing callouts) | right structure and right value **144/144** |
| **Evidence behind the queue (AI-assisted)**: every value shown in the 33 observations re-read at its cited spot | **107/107** printed values confirmed (7 further tiles are tallies) |
| **OCR** on image-only copies of Schedule B | clean scan: **177/182** structures, 174/175 spans read exactly; degraded scan: 150/182, no summary count wrong |
| **Layout variants**: the package's files re-laid out (renamed sheets, reworded or misspelt headings, reordered columns, decimal-km chainages, renumbered sections) | every original value recovered in all **9** variants; unknown sheet names also pick up older-revision lists, which the run names |
| **Engineer-confirmed** | **Pending.** No engineer review was available. No finding is presented as engineer-confirmed |

These measure extraction, matching and checks against the package's own sources and synthetic edits. They do not measure engineering judgement. The technical documentation sets out the limits.

## 6. Technology stack

| Layer | Technology |
|---|---|
| Document reading | Python 3.14; PyMuPDF (PDF text and coordinates, page rendering), openpyxl, python-pptx; Tesseract 5 OCR (local, open source); an editable layout profile |
| Logic | Deterministic extractors, match gate and rule checks; a versioned criteria pack (YAML) |
| API and storage | FastAPI, Pydantic v2, SQLAlchemy 2.0 (SQLite locally; PostgreSQL with one setting) |
| LLM (optional) | Local Ollama, `qwen3:8b`, for request wording only; with a grounding check, cache and offline fallback |
| UI | A single HTML file (Vue 3 + Bootstrap 5, served locally); no build step, works offline |
| Exports | Excel, PDF and JSON clarification register; findings report |

It runs on a standard laptop. One command starts it (`python run.py`), or `docker compose up` with OCR and the local LLM included. Officers pick a package or upload one as a zip from the desk.

## 7. Intended application and roadmap

**Where it sits:**
- In the DPR appraisal workflow, before comments are issued. An officer runs the analysis on each submission, works through the queue, and issues the register as the consultant's clarification list.
- On resubmission, the revision comparison shows what was actually fixed.
- It complements NHAI's existing tools: it goes beyond single-schedule checks to cross-document reconciliation, and it does not duplicate code look-up chat.

**Pilot (3 months):**
1. With NHAI engineers, review the criteria pack and severities, and add the controlling criteria the extracted data already supports: lane and shoulder widths, and sight distance from the profile.
2. Run it on several live DPR submissions from different consultants. Measure engineer-confirmed precision and the reviewer time saved, adding each consultant's wording to the layout profile.

**Scale:**
- **Consultant self-check.** The same engine is offered to DPR consultants before submission, so errors are fixed before an officer sees them.
- **Structured deliverables.** Read machine-readable deliverables directly: XLSX schedules, LandXML alignments, and later IFC 4.3. The DPR RFP already calls for these [11].
- **Portfolio view.** Track recurring discrepancy types per consultant and revision turnaround across projects.
- **Deployment.** The pipeline is a pure function per package. It scales out with background workers and PostgreSQL without changing the API.

## Sources

1. CAG Report No. 36 of 2014, *PPP Projects in NHAI*. https://cag.gov.in/en/audit-report/details/1017
2. CAG Report No. 19 of 2023, *Performance Audit on Implementation of Phase-I of Bharatmala Pariyojana* (page numbers refer to the report PDF). https://cag.gov.in/en/audit-report/details/119177
3. NHAI Works Manual 2006, para 3.10.
4. MoRTH revised DPR RFP, deemed-approval provision (Feb 2024).
5. DMRB GG 101 (Rev 0, 2018); National Highways Departures Approval System.
6. FHWA, Revisions to the Controlling Criteria for Design (2016).
7. FHWA IHSDM Policy Review Module.
8. BCA Singapore, CORENET X Model Checker industry guide (2026).
9. Shenzhen AI drawing review, press report (2021).
10. Autodesk Civil 3D / Bentley OpenRoads design-criteria documentation.
11. MoRTH revised DPR RFP (09 Feb 2024), digital deliverables.
12. Yang, Jing & Liu (2025), *Automated Checking of Highway Bridge BIM Models Based on LLMs*, Buildings 15(19):3465.
13. Gao et al. (2023), *Enabling LLMs to Generate Text with Citations*, arXiv:2305.14627.
