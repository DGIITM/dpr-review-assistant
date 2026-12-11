<!-- Slide deck. Built by scripts/build_docs.py into runtime/submission/docs/deck.pdf (16:9).
     Slides are separated by the slide marker below. Screenshots are read from runtime/submission/deck_shots/
     (taken from the running app; they show package values, so they are never committed). -->

<div class="title" markdown="1">

# DPR Review Assistant

## AI-assisted review and validation of Detailed Project Reports

NHAI Hackathon 8.0 · working prototype, demonstrated on the hackathon sample package

<p class="foot">Machine-generated findings are proposals for officer review, not decisions. Not an official NHAI product.</p>

</div>

<!-- slide -->

# The problem: review capacity, not diligence

<div class="cols" markdown="1">
<div markdown="1">

- **Rs 662.53 cr of Rs 856.80 cr** (77%) of change of scope in 23 NHAI PPP projects arose from deficient DPRs (CAG, 2014)
- Bharatmala Phase-I: **Rs 725.16 cr** of change of scope in 22 of 66 sample projects, traced to improper review of site conditions, *"bridges / culverts / vehicular underpasses / pedestrian underpasses"* (CAG, 2023)
- Since Feb 2024 a DPR is **deemed approved** if no comments are issued in time

</div>
<div markdown="1">

**One sample package:** 15 files · 650 PDF pages · 84 workbook sheets · 39-slide appraisal deck

The same structure is stated in the schedule, the drawing, the deck and the estimate. Nobody can reconcile them all by hand, so review is sample-based and inconsistencies surface during construction as change of scope.

</div>
</div>

<!-- slide -->

# The solution: read everything, match by identity, let the officer decide

<div class="steps" markdown="1">

1. **Read everything.** Every Schedule B structure, drawing callout, deck table, estimate row and curve, each with a page or cell locator. Scanned pages by local OCR; other layouts through an editable profile
2. **Match by identity.** Class and design chainage only, never the disputed value. Near matches go to the officer, not to a guess
3. **Check.** A short, published criteria pack: attributes, counts, design speed, completeness, arithmetic, and IRC:SP:84-2019 clearances, pipe diameters and curve radii (clauses checked in the published text)
4. **Raise observations.** One per asset and problem: every source value, evidence, severity basis, draft consultant request
5. **Officer decides.** Accept / edit / dismiss / need evidence. Every action logged; register exported; resubmissions compared

</div>

<p class="note">Runs on the officer's laptop. No internet connection. No package content leaves the machine.</p>

<!-- slide -->

# Overview: where to look first

![Overview](../deck_shots/overview.png)

<!-- slide -->

# Every value opens its source

![Observation detail](../deck_shots/obs_OBS-003.png)

<!-- slide -->

# The match gate: no silent merges

![Match review](../deck_shots/match.png)

<!-- slide -->

# Results on the sample package

<div class="cols" markdown="1">
<div markdown="1">

| | |
|---|---|
| Analysis time (laptop) | **about 30 s** |
| Checks run | **609** (182 structures, 230 curves, 197 IRC checks) |
| Observations raised | **33** (10 Major, 23 Minor) |
| Near matches for an officer | **27** pairs |
| Not assessed (listed, not hidden) | **1** asset, 4 extraction failures |

</div>
<div markdown="1">

| Measured, without an engineer | |
|---|---|
| Planted defects detected · false alerts | **35 / 35** · **0 / 222** |
| Held-out rows re-read independently | **144 / 144** right |
| Evidence values confirmed at the cited spot | **107 / 107** |
| OCR, clean scan: structures recovered | **177 / 182** |
| Layout variants fully read | **9 / 9** |
| Engineer-confirmed precision | **pending** |

</div>
</div>

<p class="note">Measured against the package's own sources (AI-assisted independent re-reads) and synthetic edits, not engineering judgement. Nothing is presented as engineer-confirmed.</p>

<!-- slide -->

# Resubmissions: what was actually fixed

![Revisions](../deck_shots/revisions.png)

<!-- slide -->

# Built to be trusted, built to run tomorrow

<div class="cols" markdown="1">
<div markdown="1">

**AI where it is safe, rules where it decides**

- Extraction, matching and checks are deterministic, tested code (59 tests)
- A local LLM (Ollama) only *words* consultant requests. A draft is kept only if it passes a grounding check: no new numbers, every stated value kept, no uncited clauses
- IRC clauses cited only after checking the published text
- Coverage screen shows what was *not* checked

</div>
<div markdown="1">

**Stack**

- Python, PyMuPDF, openpyxl, python-pptx, Tesseract OCR
- FastAPI, Pydantic v2, SQLAlchemy 2.0 (SQLite, or PostgreSQL with one setting)
- One-file UI (Vue 3 + Bootstrap 5, vendored), works offline
- Append-only audit events; Excel / PDF / JSON register
- `python run.py` or `docker compose up`; pick or upload packages from the desk

</div>
</div>

<!-- slide -->

# Roadmap

<div class="cols3" markdown="1">
<div markdown="1">

**Pilot (3 months)**

- Engineer review of the criteria pack and severities
- Add widths and sight distance
- Run on live DPRs from several consultants; measure engineer-confirmed precision and time saved

</div>
<div markdown="1">

**Scale**

- Consultant self-check before submission
- Read structured deliverables directly: XLSX, LandXML, later IFC 4.3
- Background workers + PostgreSQL; same API

</div>
<div markdown="1">

**Known limits today**

- Engineer review pending
- Layouts tested on re-laid-out copies of one package
- Poor scans lose rows (reported, never invented)
- No BOQ recomputation or cross-section checks yet

</div>
</div>

<!-- slide -->

<div class="title" markdown="1">

# Every value from every document, reconciled, with evidence, in under a minute

## The officer decides.

<p class="foot">DPR Review Assistant · NHAI Hackathon 8.0 · Not an official NHAI product.</p>

</div>
