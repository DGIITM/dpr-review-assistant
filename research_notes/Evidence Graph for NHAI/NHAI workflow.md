# NHAI workflow and product adoption

## Where would a DPR checker fit?

### Takeaway

The natural pilot is an offline, post-upload or post-export quality check before technical scrutiny and appraisal. Its deliverable is an evidence-linked observation and disposition register that officers can use with the existing document review process.

### Cited Findings

- NHAI's 2020 Data Lake announcement describes online project workflow, document storage, contractual decisions and approvals, with GIS tags and unique project IDs. [PIB release](https://www.pib.gov.in/pressreleasepage.aspx?lang=2&prid=1631119&reg=48)
- The training portal describes the stage-wise DPR Deliverable and the Appraisal & Approval (SFC & PATSC) as separate modules. The public SOP describes consultant draft and final submissions, verification and recommendation by the relevant implementing unit, regional verification and approval, and a note plus digital signature. The SOP is for the roles shown on the MoRTH Data Lake instance. [Datalake modules](https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/PIU.html) · [DPR Deliverables SOP, technical schedules and DPR](https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/DPR/SOP_of_DPR_Deliverable.pdf#page=8)
- NHAI announced a dedicated DPR Cell in 2024 to supply expert input, monitor DPRs end to end, and improve consistency of highway and structure review. [NHAI release via PIB](https://www.pib.gov.in/PressReleseDetailm.aspx?PRID=2029088&lang=2&reg=48)
- NHAI's November 2026 institutional blog describes the Technical Schedule Analyser checking Schedules B and C against IRC, MoRTH and circulars, producing structured and prioritised findings for officers to verify. The same post describes Marg Sarthi searching official guidance. Independent media corroborates these described uses. [NHAI institutional blog](https://blognhai.wordpress.com/2026/11/12/leveraging-artificial-intelligence-to-strengthen-knowledge-access-and-technical-review/) · [Indian Express](https://indianexpress.com/article/business/nhai-deploys-its-in-house-built-ai-system-to-flag-faulty-dprs-track-road-defects-10746568/)
- The model DPR RFP dated 29 September 2025 §10.10 sets out a final package-wise DPR incorporating relevant revisions following agency comments. §13 specifies digital submissions, e.g. Excel or other importable form for inventories and investigation data, XYZ topography with references, DXF/DWG drawings, and editable final plan/profile, structural details, and cost workings. [MoRTH RFP §10.10 and §13, printed pp. 182 and 184–185](https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/CCC-130.247-%20DPR%20RFP.pdf)
- Annexure V and §6 of the Ministry's approval and expenditure document connect sub-stage quality checklists to PMIS updates and uploads. The older 2006 NHAI Works Manual §3.10.1 checklist includes compatibility between drawings, BOQ, and technical specifications, and §3.10.2 describes returning deficiencies for modification. Use the older manual only as precedent. [MoRTH approval document](https://morth.nic.in/sites/default/files/circulars_document/Approval%20and%20Expenditure%20on%20Projects.pdf#page=10) · [NHAI Works Manual](https://nhai.gov.in/nhai/sites/default/files/2023-06/NHAI_Works_Manual_2006.pdf)

### Inferences

- First deployment proposal: reviewer manually imports an approved local copy of a draft or revised package and selects project, civil package, stage and revision. Use a one-page review summary plus XLSX/CSV observation register for human handoff. A local JSON contract can carry stable IDs and exact source locators and serve as a future adapter interface. The one-page specialist summary should show conflicts by discipline/severity, unresolved/reopened items, coverage and missed prerequisites. Graph views are useful as optional drilldown from a finding or chainage, with the register as the home view.
- Machine result and officer disposition should be distinct fields. Each response should be linked to the new source revision, author, timestamp and evidence so an officer can accept/close, ask for more evidence or authorize a documented departure. Keep attachment and original evidence views local. Export only with permission and offer synthetic/redacted artifacts for the public submission.

### Gaps

- No public Data Lake integration specification, authenticated API, event hooks, draft export shape, linked TSA output schema or approval to integrate was verified. Present integration as a proposal pending those details. Stable mock JSON export and local imports are enough for the demonstration. No current comprehensive TSA feature specification was located.
- Government eProcurement's indexed corrigendum confirms that a 2 September 2026 amendment to the Standard RFP was used. The amendment itself was inaccessible on the Ministry URL, so its exact terms and any LandXML obligation are unconfirmed. [Indexed corrigendum](https://eprocure.gov.in/eprocure/app?component=%24DirectLink_0&page=CorrViewDetails&service=direct&session=T&sp=SdknELdrxYeemXslExNeizg%3D%3D)

## Which failure modes show demonstrable value?

### Takeaway

Lead with per-structure reconciliation and revision impact. The case for helping an officer find unpropagated changes is grounded in documented design/scope issues and in the agency's revision workflow.

### Cited Findings

- CAG Report 36/2014 attributes ₹662.53 crore of ₹856.80 crore (about 77%) of change-of-scope costs across 23 audited NHAI PPP projects to deficient DPRs or feasibility reports. The denominator is scoped to that historical audit. [CAG audit primary overview](https://cag.gov.in/en/audit-report/details/1017)
- CAG Report 19/2023 printed p.100 says ₹725.16 crore of change of scope was recommended in 22 sampled projects, of which ₹423.81 crore was approved by NHAI in 19 projects by October 2021. CAG associates these cases with improper review of site conditions and subsequent structural provisions including bridges, culverts and underpasses. Printed p.90 §5.3.1.1 says 35 of 46 NHAI sample projects that received approval after tender also received appraisal after tender. Printed pp.93–94 illustrate a pavement-design CBR discrepancy and a chainage connectivity gap, with a MoRTH response recorded in the report. [CAG 2023 primary PDF, pp.90, 93–94 and 100](https://cag.gov.in/uploads/download_audit_report/2023/Report-No.-19%2C-2023%2C-Union-Government-068b1756bd99986.27522696.pdf)
- Public same-hackathon project DPR Pariksha documents PDF/Excel extraction, drawing label extraction, deterministic checks for design speed and other generic cross-document values, chainage rules, BOQ checks, exact citations, human review, hybrid search and CSV/PDF reports. The README's rule table scopes the cross-document suite to project length, number of lanes, carriageway width and design speed. This is a self-described comparator. [DPR Pariksha public repository](https://github.com/XDecoder12/report-insight#readme)

### Inferences

- Strongest demonstration: show a proposed structure side by side in Schedule B, a Plan & Profile drawing callout and design or estimate evidence where available. Start with a genuine candidate whose source interpretation an engineer can confirm or present the uncertainty honestly. Then use an explicitly synthetic revision where the drawing and schedule now agree but an associated estimate or appraisal entry is stale. Offer the precise affected row, sheet, evidence trail, and suggested follow-up. If only an aggregate BOQ exists, show count reconciliation and leave the per-asset link unresolved.
- Officer value can be measured with completeness of the evidence bundle, time to locate supporting artifacts, and the rate of correctly reopened or correctly abstained findings on a held-out set. Published change-of-scope costs establish the problem context. Any modeled cost effect would need verified item quantities and rates, entitlement assumptions and officer validation.
- Produce an exact-scope coverage table with checked, conflict, missing/ambiguous and unassessed outcomes by family or package. An unreadable or missing source keeps the affected finding open for verification. A clean run is conditional on coverage.

### Gaps

- The historical audits do not establish what fraction of their documented failures this tool could have caught or the magnitude of present-day avoided cost. The public competitor scan is partial and its README claims were not independently benchmarked, so describe specific demo differentiation without a market-first claim.

## Which review practices transfer to change tracking?

### Takeaway

Tracked human closure and comparison across revisions are established practices. The distinctive application here is carrying one structure-level fact through multiple artifacts and re-running only the dependent checks after a changed revision.

### Cited Findings

- Florida DOT's Electronic Review Comments system keeps reviewer comments and consultant responses together and lets project managers track them. The user manual distinguishes response handling and accepted or resolved states. [FDOT ERC](https://www.fdot.gov/fpo/pm/erc/erc) · [FDOT user manual](https://www.fdot.gov/docs/default-source/designsupport/projectreview/erc/ercmanual.pdf#page=39)
- USDOT Federal Transit Administration's 2025 project guidelines, printed p.37 and Figure 3.1, provide a simple resolution matrix including submittal, reviewer comment, designer response, disposition and status. [FTA Project and Construction Management Guidelines](https://www.transit.dot.gov/sites/fta.dot.gov/files/2025-02/Project-and-Construction-Management-Guidelines-January-2025.pdf#page=55)
- Singapore CORENET X offers a supplementary model checker at its submission portal. The portal states actual current coverage as Quality Check, with Regulatory Compliance Check planned to expand progressively. An analogous separable pilot can start with demonstrable quality and scope checks. [CORENET X submission portal](https://info.corenet.gov.sg/submission-portal-resource/corenet-x-submission-portal)
- Autodesk formal review documentation describes human reviewers or approvers comparing file versions, adding markups and selecting a review status. Bluebeam Smart Overlay highlights changes organised by discipline and sheet between PDF drawing set revisions. Both are direct product sources for established review patterns. [Autodesk Docs](https://help.autodesk.com/cloudhelp/ENG/Docs-Reviews/files/Reviews_Review_and_Approve.html) · [Bluebeam Smart Overlay](https://support.bluebeam.com/revu/how-to/use-smart-overlay.html)
- buildingSMART BCF 3.0 defines issue topics, comments, viewpoints and document references for BIM. It provides an export design reference even when the pilot uses PDF locators and XLSX cells rather than BIM object identifiers. [buildingSMART BCF API 3.0](https://github.com/buildingSMART/BCF-API/blob/release_3_0/README.md)

### Inferences

- Store stable asset identity and observation key alongside immutable evidence variants. Derive an observation key from project/civil package, stable asset ID, check family and compared field; use version-specific evidence links. Reordered pages may update locators without changing the observation key. An uncertain asset match after a change must produce an explicit reviewer task, never silent issue disappearance.
- Proposed delta statuses include new, persists, candidate resolved, reopened and cannot recheck. Only an authorized reviewer can formally close an observation after evidence from the submitted revision supports closure. On recheck compare against the baseline revision and follow typed relationships into the selected new package, listing the inputs and downstream checks actually touched. Handle file-level changes conservatively by re-extracting touched files and checking the changed field set.
- High-value second pilot would be bid-pack consistency (e.g. design/BOQ/schedule/drawing changes captured before appraisal). Preserve a digest of the compared inputs and rule version plus a record of which codes or project deviations were actually applied.

### Gaps

- Direct NHAI access, native BCF usage and the approval conventions of a target PIU/RO remain interview questions. Documented precedents inform the prototype interaction and schema without implying that those practices are mandatory in NHAI.
