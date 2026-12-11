# Demo video: script and recording checklist

*Target length about 6 minutes. Audience: the NHAI expert evaluation panel. Record the real sample package in real mode. Narration is in the right-hand column; say it plainly and do not rush the evidence clicks.*

## Before recording (15 minutes)

1. In `.env`, set `DATA_MODE=real` and `DATA_DIR=data/<package>`. Use a **fresh database** so no earlier decisions show, for example `DATABASE_URL=sqlite:///runtime/demo_video.db`.
2. Warm everything once, so nothing waits on camera:
   - `python run.py`, click **Run analysis** once (the LLM drafts are cached afterwards);
   - `python scripts/make_resubmission.py` (Revisions screen);
   - `python scripts/run_seeded_eval.py`, `run_ocr_eval.py`, `run_layout_eval.py`, `check_heldout.py --write` and, with the server running, `check_evidence.py` (Coverage → Evaluation).
3. Restart `python run.py` and open `http://127.0.0.1:8000`. Use a 1440×900 browser window at 100% zoom; the **Projector** button in the header gives larger type. Type a reviewer name in the header.
4. Close other apps and turn off notifications. Record the screen at 1080p with a headset microphone.

## Script

| # | Time | Screen and action | Narration |
|---|---|---|---|
| 1 | 0:00–0:30 | Title card, then the **Overview** | "DPR reviews are sample-based because a package runs to thousands of pages. The CAG found deficient DPRs behind 77% of change-of-scope costs in NHAI PPP projects, and in Bharatmala Phase-I, missed bridges, culverts and underpasses. This is the DPR Review Assistant. It checks every structure in a package, across every document, and shows the evidence." |
| 2 | 0:30–1:00 | Point to the **DPR package** menu and **＋ Upload .zip**, then click **Run analysis**. Show the stages and per-file progress; let it complete (about 30 s, or cut the wait) | "An officer picks a package, or uploads a new one. It runs on this laptop, offline. It reads the schedules, the plan and profile drawings, the appraisal deck, the cost estimate, the curve report and the alignment file, and scanned pages by OCR: 650 pages, 84 sheets and 39 slides in about half a minute." |
| 3 | 1:00–1:30 | **Submission**: file inventory, the partly-read files, expected deliverables | "First, completeness. Every file is inventoried, and pages with no text layer are read by OCR and marked as such. The deliverables the schedules say are enclosed are checked against the package. Two are missing." |
| 4 | 1:30–2:50 | **Observations**, then open the top Major span finding. Click each evidence tile: the Schedule B page, the drawing callout, the deck row, the estimate row | "Each observation is one structure and one problem. Here, the span arrangement differs: three documents agree and the estimate prices a different span. Every value opens its source. This is the schedule row, this is the callout on the drawing sheet, this is the deck table, and this is the estimate cell. The severity is a suggestion with its stated basis. The requirement is cross-document consistency. Where a code applies, the clause is cited only after we checked it in the published IRC:SP:84 text." |
| 5 | 2:50–3:20 | The **Request to consultant** box: point to the "AI-drafted · edit before issuing" label; click **Accept and add to register** | "The request to the consultant is drafted by a local language model, and that is the only thing the model does. A draft is used only if it adds no number and drops no value from the facts. Otherwise the template is used. The officer accepts, edits or dismisses with a reason, and every action is logged." |
| 6 | 3:20–3:50 | Press **J** to step through: the count finding (Schedule B summary vs the deck), the design-speed finding with its speed strip, then the pedestrian-underpass clearance finding | "Counts are compared between the Schedule B summary, its own lists and the appraisal deck. Design speed is checked curve by curve against Schedule D, using the designer's own K table. And the package is checked against the IRC manual it declares: here, pedestrian underpasses below the 4 metre clearance the manual sets, which Schedule B may allow, so the officer is asked to confirm it is intended." |
| 7 | 3:50–4:20 | **Match review**: one near-chainage pair; click **Same asset** | "When two documents put a structure a few metres apart, the tool does not guess. Identity is class plus chainage, never the disputed value. Near matches come here for the officer, and the decision is reused on the next revision." |
| 8 | 4:20–4:45 | **Chainage explorer**: the corridor strip; toggle **Existing (≈)** | "The whole corridor at a glance: every structure, per document, with Schedule D speed sections and curve speeds." |
| 9 | 4:45–5:20 | **Coverage**: the class table, the extraction failures, then scroll to **Evaluation** | "It also says what it did not check. Every class shows what agreed, what conflicted and what is uncertain, and every extraction failure is listed. Accuracy is measured, not claimed: 35 planted defects caught out of 35 with no false alerts; 144 held-out values re-read independently, all correct; every value shown as evidence confirmed at its source; and the same readers still work on scanned and re-laid-out copies. Engineer confirmation is shown as pending, because it is." |
| 10 | 5:20–5:45 | **Revisions**: R1 → R2 (synthetic); click **Close (officer)** on a resolved item | "When the consultant resubmits, it shows what was actually fixed, what persists and what is new. This R2 is a labelled synthetic edit. Closing an item still needs an officer." |
| 11 | 5:45–6:10 | **Register & export**: export Excel and PDF; open the file | "The accepted items become the clarification register, with every locator, ready to issue." |
| 12 | 6:10–6:30 | Overview, then an end card | "Machine proposes, officer decides. It runs offline on a laptop, every finding carries its evidence, and accuracy is measured. Thank you." |

## After recording

- Check that no personal information (names, e-mail addresses, desktop notifications) is visible.
- Export as MP4 (H.264, 1080p). Upload the video where the submission form's link should point, as decided by the team lead.
