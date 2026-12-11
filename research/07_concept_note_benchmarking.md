# 07 · Draft concept-note section: Problem evidence and global benchmarking

*Audience: the NHAI expert evaluation panel. Draft for the concept note (deliverable 1); paste and trim. Bracketed numbers refer to the list at the end.*

---

## 2. Why DPR review needs to change

**Deficient DPRs are a documented, recurring cost driver.** The Comptroller and Auditor General found that of Rs 856.80 crore of change-of-scope in 23 NHAI PPP projects, **Rs 662.53 crore (77%) arose from deficient Detailed Project Reports or Feasibility Reports** [1]. The Bharatmala Phase-I performance audit found that in 22 of its 66 sample projects, change of scope of Rs 725.16 crore was recommended. It attributed this to improper review of existing site conditions by the DPR consultant/NHAI, which "necessitated additional structural provisions such as bridges/culverts/vehicular underpasses/pedestrian underpasses" [2, report PDF p. 128]. In 35 sample projects, appraisal was carried out only after the notice inviting tender had been floated [2, PDF p. 118].

**The bottleneck is review capacity, not only consultant quality.**
- NHAI's Works Manual acknowledges that detailed in-house examination of every DPR "may not be feasible" [3].
- Since February 2024, a DPR report is **deemed approved** if no comments are issued within the stipulated period, while the consultant remains responsible for its correctness [4].
- Review today therefore tends to be sample-based. Observations depend on the individual officer. Inconsistencies between reports, schedules, drawings and estimates often surface only during execution, as change of scope.

**What a reviewer actually has to reconcile.** The sample package for this hackathon contains:
- 4 technical schedules (116 pages)
- 3 reports (368 pages)
- 83 plan & profile sheets
- 58 road-furniture sheets
- 20 cross-section sheets
- a 75-sheet cost estimate
- a design spreadsheet with 29 horizontal and 131 vertical curves
- a 39-slide appraisal deck

Our prototype cross-checks all of these, every structure and every curve, in minutes. On this sample it surfaced inconsistencies an officer would want to see before approval (Section 5 / sample outputs).

## 3. How highway authorities elsewhere approach the same problem

| Authority / system | What they do | What we adopt |
|---|---|---|
| **UK National Highways:** DMRB GG 101 and the Departures Approval System [5][6] | Every deviation from a standard is a formal record: requirement, location, justification, risk and criticality, mitigation and decision. DMRB defines the force of each verb (*must / shall / should / may*) | Our **observation record** follows this structure. Default severity is derived from clause wording and criticality |
| **US FHWA:** controlling criteria for design exceptions [7]; IHSDM Policy Review Module [8] | A short list of controlling geometric criteria (design speed, lane/shoulder width, curve radius, superelevation, stopping sight distance, grade, cross slope, vertical clearance, structural capacity) requires formal design exceptions. IHSDM checks designs against policy values element by element and reports location, design value, policy value and comment | Controlling criteria form our **Critical** tier. Geometric checks run deterministically on the designer's own alignment data |
| **Singapore:** CORENET X [9] | Even after years of development, the model checker's first production step is **file validity and information completeness**; full regulatory-compliance checking is staged for later phases | We lead with **completeness and cross-document consistency**, then add a curated set of geometric rules |
| **Shenzhen, China:** AI drawing review (2021) [10] | AI reviews submissions first; humans recheck. Reported as finding about 7× more issues and running about 9× faster than manual review in pilot testing *(press-reported)* | **100% machine screening, with officers deciding.** Every machine finding is marked "pending officer review" |
| **Road-design software:** Civil 3D / OpenRoads design criteria [11] | Standards are stored as editable criteria tables per design speed, not hard-coded | Our IRC/MoRTH limits live in a **versioned criteria pack** (clause, value, edition, effective date), so new circulars change data, not code |

**What the research literature says about using AI for compliance:**
- Large language models remain unreliable at interpreting codes on their own. On highway-bridge design codes, LLM rule extraction reached **79.5% accuracy** [12], which is not good enough for approval decisions.
- Generated statements frequently lack full support from their cited sources [13][14].
- AI vision models read drawing text well but count drawing symbols poorly [15].
- **Our design response:**
  - The AI extracts and drafts.
  - Deterministic, tested rules decide.
  - Every extracted value must literally appear at its cited page or cell, or it is discarded.

## 4. Where this solution fits

| Need named in NHAI's problem statement | Existing tools | This solution |
|---|---|---|
| Technical schedule validation | NHAI Technical Schedule Analyzer (Schedules B/C vs norms) [16] | Schedules A–D cross-checked against each other **and** against drawings, design data, cost estimate and appraisal deck |
| Code and circular lookup | Margsarthi assistant [16] | Not duplicated. Clause references are embedded in each observation |
| Drawings / GADs | Reported as under development at NHAI [16] | Structure callouts read from plan & profile sheets and reconciled by chainage, with sheet-level visual evidence |
| Quantities and estimates | Sample-based arithmetic checks | 100% arithmetic and integrity checks on the estimate workbook (totals, bases, broken formulas) |
| Traceable, officer-controlled observations | Manual notes | Departure-style records with evidence, clause, severity, suggested action, officer accept/reject and an audit trail |

**Roadmap to scale.** MoRTH's DPR RFP already requires machine-readable deliverables (tables in XLSX/CSV, drawings in DXF/DWG, alignment in LandXML) [17]. The same engine can therefore run:
- as a **pre-submission self-check for DPR consultants**, as Singapore and several US cities offer;
- on structured submissions, which raises accuracy;
- eventually, on IFC 4.3 infrastructure models.

---

### Sources for this section
1. CAG Report No. 36 of 2014, *PPP Projects in NHAI*. https://cag.gov.in/en/audit-report/details/1017
2. CAG Report No. 19 of 2023, *Performance Audit on Implementation of Phase-I of Bharatmala Pariyojana*. https://cag.gov.in/en/audit-report/details/119177
3. NHAI Works Manual 2006, para 3.10. https://nhai.gov.in/nhai/sites/default/files/2023-06/NHAI_Works_Manual_2006.pdf
4. MoRTH revised DPR RFP, deemed-approval provision (Feb 2024). https://www.mondaq.com/india/rail-road-cycling/1504910/morth-issues-revised-request-for-proposal-for-consultants-for-preparation-of-detailed-project-reports
5. DMRB GG 101, *Introduction to the DMRB* (Rev 0, 2018). https://www.milton-keynes.gov.uk/sites/default/files/2022-04/INQ6%20-%20GG%20101%20Introduction%20to%20the%20Design%20Manual%20for%20Roads%20and%20Bridges.pdf
6. National Highways Departures Approval System help. https://das-help.highwaysengland.co.uk/?p=732
7. FHWA, Revisions to the Controlling Criteria for Design (5 May 2016). https://www.fhwa.dot.gov/design/standards/160505.cfm
8. FHWA IHSDM Policy Review Module. http://ihsdm.org/public/html/user/prm/prm_em.5.html
9. BCA Singapore, CORENET X Model Checker MVP Industry Guide v1.0 (June 2026). https://info.corenet.gov.sg/docs/default-source/submission-portal/corenet-x-model-checker-mvp-step-by-step-industry-guide_qc_v-1-0.pdf
10. Sina Tech, Shenzhen AI drawing-review system goes live (18 Jan 2021). https://finance.sina.com.cn/tech/2021-01-18/doc-ikftpnnx8954233.shtml
11. Autodesk Civil 3D design criteria / Bentley OpenRoads design standards (see 03_commercial_landscape.md [S27][S32]).
12. Yang, Jing & Liu (2025), *Automated Checking of Highway Bridge BIM Models Based on LLMs*, Buildings 15(19):3465. https://doi.org/10.3390/buildings15193465
13. Gao et al. (2023), *Enabling LLMs to Generate Text with Citations* (ALCE). https://arxiv.org/abs/2305.14627
14. Liu et al. (2023), *Evaluating Verifiability in Generative Search Engines*. https://arxiv.org/abs/2304.09848
15. AECV-Bench (2026). https://arxiv.org/abs/2601.04819
16. Construction World, *NHAI uses in-house AI to flag highway project issues* (2026). https://www.constructionworld.in/transport-infrastructure/highways-and-roads-infrastructure/nhai-uses-in-house-ai-to-flag-highway-project-issues/93482
17. MoRTH revised DPR RFP (09 Feb 2024), digital deliverables; amendment 02 Sep 2026. https://morth.gov.in/backend/old_files/Uploaded-Circulated-09022024.pdf
