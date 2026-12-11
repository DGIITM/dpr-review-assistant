# How an Indian highway DPR is produced

Research recorded on 9 December 2026. Sources below distinguish the September 2025 model RFP from a concrete 2019 NHAI contract, the MoRTH Data Lake SOP and project-specific material. Clause references are more reliable than page labels because the 2025 PDF has a PDF viewer page number and two printed numbering sequences.

## Who prepares the DPR and what passes through the preparation lifecycle?

### Takeaway

Treat a DPR as a growing collection of stage submissions, surveys, design decisions and contract-package outputs. Start the data model with the consultancy assignment and its governing terms, then identify the corridor, links, packages, stages and revisions.

### Cited Findings

- The September 2025 model RFP ToR §9.1 requires submissions separately for traffic-homogeneous links, using primary surveys and investigations with identified data sources. §9.2 names inception, feasibility, LA and clearances I, DPR, technical schedules, LA and clearances II, LA award determination and possession. It permits overlapping work. §10.10 requires package-wise final DPRs incorporating relevant agency comments on the draft. §9.3.2 of the general contract conditions covers kick-off, inception, periodic and deliverable reviews. These are model provisions to check against the executed project contract. [2025 model, ToR §§9–10, PDF p.170](https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/CCC-130.247-%20DPR%20RFP.pdf#page=170) · [Final DPR clause, PDF p.182](https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/CCC-130.247-%20DPR%20RFP.pdf#page=182) · [Contract review milestones, PDF p.82](https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/CCC-130.247-%20DPR%20RFP.pdf#page=82)
- A June 2019 NHAI ring-road RFP invited a consultant for the defined assignment. Its inception provisions establish methodology, staffing, data forms, design standards and quality assurance. §10.9 requires draft reports and drawings by construction package. §10.11 prepares bid documents for the selected contracting mode and project-specific technical schedules. Supplements cover hill roads, bridges and safety audits. This is an actual historical procurement example. [2019 NHAI project RFP, §§10.2, 10.9 and 10.11, PDF pp.90, 96 and 99](https://nhai.gov.in/nhai/sites/default/files/tender/OtherDocuments/2_DPR-CRRR1.pdf)
- NHAI's June 2024 DPR Cell announcement identifies highway, bridge, tunnel, geotechnical, road safety, traffic, land acquisition and forest expertise. It describes lifecycle monitoring, study of bid documents and schedules, design-based cost review and site visits. [NHAI announcement via PIB](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2029088&lang=2&reg=3)

### Inferences

A useful conceptual production flow follows. The ordering expresses engineering dependencies and allows parallel work. It should not enforce a universal sequence of portal screens.

| Work area | Inputs the product should expect | Outputs to recognise | Dependency to preserve |
|---|---|---|---|
| Commission and mobilise | Project scope, contract, ToR, amendments, available earlier studies | Agreed work plan, quality plan, source register | Which agreement defined the expected work? |
| Establish the corridor | Reconnaissance, terrain, existing road, constraints and alternative routes | Alignment options, feasibility findings and selected proposal | Which alternative and alignment does a later design use? |
| Collect engineering evidence | Survey observations, laboratory and field investigations, traffic and environmental information | Checked datasets, inventories, test reports and interpreted parameters | Which observation supports a design input, at what date and location? |
| Develop the design | Agreed project requirements and interpreted inputs | Geometry, pavement, structures, drainage, facility plans and calculations | Which assumptions and standards apply to each design element? |
| Prepare land, utility and clearance work | Alignment footprint, parcels, affected assets and jurisdictional requirements | Strip plans, proposals, estimates, status reports and approvals | Does a clearance concern this alignment, package and revision? |
| Assemble quantities and procurement material | Design outputs, measurement methods, applicable rates and delivery mode | BOQ, estimate, bid documents and project-specific schedules | Which design element and rate source support a quantity? |
| Submit, review and revise | Stage deliverables and reviewer observations | New document revisions, responses and recorded decisions | Which comment was addressed by which change? |

This table is a proposed organising scheme for data engineering. Every project profile should retain its actual stage names and responsible bodies.

### Gaps

- The full terms of every 2026 amendment have not been verified here. A government tender record explicitly references the Ministry's 2 September 2026 amendment. The model date alone cannot identify the complete requirements of a particular contract. [Official tender corrigendum record](https://eprocure.gov.in/eprocure/app?component=%24DirectLink&page=CorrViewDetails&service=direct&session=T&sp=S9kR2NM%2FWhJhNXAVRO5YZsw%3D%3D)
- Published requirements do not reveal each consultancy's actual software, folder conventions, internal approvals or frequency of interim data exchange. These require a consultant interview and an authorised example assignment.

## Who reviews each submission and how does it change?

### Takeaway

Keep document revisions, submission status, technical-review status and approval decisions as separate records. Roles should be configured for the organisation and contract.

### Cited Findings

- The public Data Lake training SOP has draft and final entries for inception, alignment, feasibility, technical schedules, DPR and land or clearances work. It shows a consultant submitting, the relevant NH Division, BRO or PIU-MoRTH verifying and recommending, and RO-MoRTH approving with a note and digital signature at final submission. These are the roles of that documented MoRTH instance. [Data Lake DPR SOP, PDF pp.2–9](https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/DPR/SOP_of_DPR_Deliverable.pdf)
- The Ministry's published DPR guidelines explicitly distinguish its own implementation agencies from NHAI and NHIDCL. §4.5(a) supplies a review and acceptance table for MoRTH agencies other than those two, while §4.5(c) allows NHAI and NHIDCL to prescribe their procedures. It also describes consultant support for bidder queries and applicable clearances. Use this older guidance to understand role variation. [DPR guidelines, §4.5, PDF pp.3–4](https://nhai.gov.in/nhai/sites/default/files/mis_report/GuidelinesonDPR.PDF#page=3)

### Inferences

- A draft can be submitted and under review while another document remains accepted. A folder's newest modification date cannot establish the governing revision.
- Model a submission snapshot as a list of immutable file revisions. Keep the consultant's transmittal, date, purpose, recipient and claimed status when available. A subsequent package can include changed files and references to unchanged files.
- Let one technical observation link to several assets or source locations where necessary. Preserve the reviewer who made the observation, consultant response, evidence of correction and actual disposition.
- Treat final submission and engineering acceptance as different events. An upload event alone cannot establish approval.
- Some evidence is supplied by utilities, laboratories or clearance agencies. Record authorship and issuing authority separately from the consultancy assembling the DPR.

### Gaps

- A current authoritative NHAI-wide delegation matrix for every project, value and stage has not been established in this research. A portal training example cannot supply that matrix.
- Public documentation establishes a process, while actual review duration, resubmission behaviour and officer browsing effort need observation or interviews.

## What varies and what must the ingestion model preserve?

### Takeaway

The required content depends on the assignment, project features, delivery model and stage. Physical file count is a packaging choice unless the project's own agreement imposes a specific convention.

### Cited Findings

- The Ministry's November 2025 hill-road circular adds planning, investigation, slope-safety and design concerns and directs changes to the DPR ToR and EPC documents. Its Appendix I maps changes into alignment, survey, geotechnical, land, DPR and technical-schedule clauses. Applicability is tied to the circular's stated conditions. [Hill-road circular, Appendix I, PDF p.7](https://morth.gov.in/backend/old_files/Approved%20Circular%20dated%207.11.25_circulated.pdf#page=7)
- A Maharashtra state-road environmental document published by ADB assigns preliminary-design tasks to the DPR consultant and detailed-design tasks to the EPC contractor. This is a project example illustrating a later design stage, with a different authority and contract. [Maharashtra project environmental document, Appendix 1](https://www.adb.org/sites/default/files/project-documents/52298/52298-001-iee-en.pdf#page=188)

### Inferences

- Preserve consultancy assignment, corridor, traffic link and construction package as different entities. They may have many-to-many relationships across a portfolio.
- A hill-road profile can require slope and geology evidence that a simple widening profile does not. A bridge, tunnel, railway crossing, bypass or land-intensive alternative can add discipline-specific documents and external approvals.
- Maintain separate identities for the logical deliverable, physical file, report section, drawing sheet, source dataset and design element. One PDF can contain several deliverables. A drawing volume can span several files. Editable and signed representations may describe the same logical document.
- Record which design stage a drawing belongs to. A later construction design can supersede a DPR design within an applicable process. A dimension difference between those stages needs context before becoming an error.
- Model the expected deliverables from the contract profile and their applicability. A fixed total file count cannot establish package completeness. A small early-stage submission and a final multi-package submission have different expectations.
- Preserve raw observations, interpreted results, model inputs, issued design outputs, submitted representations and approval evidence as distinct data roles. Lineage can then answer which original evidence produced a design claim and which quantities rely on it.

### Gaps

- There is no census in this research establishing typical numbers of files, revisions or external approvals per NHAI DPR. A sample package cannot establish those distributions.
- Native applications, 3D models, survey instruments and interchange formats need a separate technical inventory. The adjacent file-format research covers their documented requirements and operational implications.
