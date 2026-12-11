# 02. How highway and infrastructure authorities worldwide review and approve designs

*Agent B research note for the NHAI Hackathon 8.0 concept note. Compiled 9 Dec 2026.*

**Evidence tags:**
- **[agency-reported]:** the figure comes from the authority itself, or from the developer through an official listing.
- **[vendor-reported]:** the figure comes from the company selling the tool.
- **[media-reported]:** the figure comes from press coverage.
- **[independent]:** the figure comes from a third party that has no stake in the tool.

*(snippet only)* means the fact comes from a search-result snippet and I could not open the page. Numbers in square brackets such as [12] point to the Sources list at the end.

---

## Key takeaways for NHAI

1. **Check completeness first, then consistency, and leave compliance rules until last.**
   - Singapore's CORENET X started in 2018. As of June 2026 its Model Checker is still a beta that only checks the IFC schema and whether the required information is present ("Quality Check"). The regulatory-compliance check is still listed for "next phases" [3].
   - A Japanese government study reported a 70-person team working through about 5,400 check items, with about 700–800 done by June 2024 [4].
   - **What this means for the 3-day prototype:** lead with completeness checks (PS iv) and cross-document consistency checks (PS iii). Then add a small, curated set of geometric rules (PS ii), with an LLM extracting the values from PDFs.

2. **Treat every finding as a record in a "departure register".**
   - UK DMRB GG 101 and National Highways' Departures Approval System (DAS) record each non-compliance with a fixed set of fields: clause, location, justification, alternatives rejected, safety, cost and programme impacts, mitigation, criticality (0–5), and a decision [5–9]. The decision is one of approved, approved with conditions, rejected, or returned for rework.
   - US FHWA design exceptions [13] and Queensland TMR's design-domain tiers [40] follow the same logic.
   - **What this means for NHAI:** use this as the schema for NHAI observations, with the Critical/Major/Minor/Advisory scale as the classification.

3. **Use FHWA's 10 "controlling criteria" as the "Critical" rule shortlist.**
   - The list is: design speed, lane width, shoulder width, curve radius, superelevation, stopping sight distance, maximum grade, cross slope, vertical clearance and structural design loading [13].
   - All ten are numeric values found in DPR design chapters and Schedule B/C tables, so they can be checked against IRC:73, IRC:SP:84 and IRC:SP:87 within 3 days.

4. **Set default severity from the wording of each clause.**
   - DMRB defines its verbs: *must* means statutory, *shall* means a requirement (a departure is needed), *should* means advice, and *may* means permissible. Departures do not apply to advice [5].
   - FDOT separates "Response Required" comments (violations, citing the clause) from "FYI" comments [16].
   - **What this means for NHAI:** an LLM can tag the wording of each IRC/MoRTH clause and propose a default severity, which a human reviewer confirms. For example:
     - a "shall" breach on a controlling criterion is Critical
     - any other "shall" breach is Major
     - a "should" breach is Minor
     - an FYI is Advisory

5. **Close every comment through a tracked response loop.**
   - FDOT's ERC system requires a designer response to every comment, a reviewer accept/reject decision, and closure before the next phase can be submitted [16].
   - Hubei's 2026 template requires non-compliances to be listed "clause by clause", with every opinion "closed, with a trace left" [27].
   - **What this means for NHAI:** each observation in the human-in-the-loop UI needs a status: Open → Consultant response → Accepted/Rejected → Closed.

6. **Use AI as a first pass on 100% of submissions, with humans as the final check.**
   - Shenzhen's government AI drawing-review runs first on sampled projects, then humans recheck. In testing it found about 7× the issues and was about 9× faster than manual review [23]. [agency-reported]
   - China's Ministry of Transport (MOT) lists an LLM + RAG agent built on more than 500 codes that reviews transport construction method statements. It reports 93% accuracy on more than 1,000 documents [25]. [agency-reported, developer-submitted]
   - **What this means for NHAI:** the pitch moves from "sample-based" to "100% machine screening, with expert review targeted by risk".

7. **Let consultants run the same checker before they submit.**
   - CORENET X offers a pre-submission check [3]. Honolulu's CivCheck and LA's eCheck pre-check PDF plans [44, 45].
   - Rijkswaterstaat makes contractors responsible for verification and audits them on a risk basis [29].
   - **Scaling story:** NHAI publishes its rule library, DPR consultants self-check, and NHAI audits.

8. **Roadmap: move from PDF, to structured data, to open models.**
   - Precedents include Korea turning 3,432 national codes into an ontology with a planned free API in 2026 [41], Rijkswaterstaat's object library (OTL) and requirement-verification matrices [28–31], Finland's LandXML-based Inframodel [33], UDOT and PennDOT treating models as the legal document [21, 22], and Singapore's IFC-SG format [1–3].
   - Proposed NHAI phases:
     - **Phase 1:** PDF plus LLM extraction.
     - **Phase 2:** mandatory machine-readable annexes: Schedules and BOQ as XLSX, alignment as LandXML.
     - **Phase 3:** IFC 4.3 models with a rules engine.

---

## Case cards

### 1. UK: DMRB Departures from Standard, DAS and road safety audit

- **Agency · country:** National Highways (with Transport Scotland, Welsh Government and DfI NI as "Overseeing Organisations") · UK.
- **Challenge:** Real schemes need justified deviations from the DMRB, and these must be recorded, assessed and approved consistently. This maps to PS (ii) and (v).
- **What they built/adopted and how it works:**
  - **Clause wording (GG 101).** GG 101 fixes verb meanings: *must* is statutory, *shall* is a requirement, *should* is advice, and *may* is permissible.
  - **Departures.** Where a requirement is not met, "a departure application shall be submitted… and approved before the design is finalised" [5].
    - Departures are location-specific.
    - An approved departure "can be quoted to support a new and similar submission".
    - Bulk departures are preferred for repeated issues.
  - **Relaxations.** These are pre-authorised lesser values. Their adoption and justification "shall be recorded", and the authority must be notified where relaxations could have a cumulative effect [5].
  - **DAS (v3.0, from 2019).** Departures are recorded in DAS "as soon as they are identified" [8]. The template captures:
    - an overview with location plan
    - linked similar or repeat departures and relaxations
    - technical description, consultations, alternatives rejected
    - impacts on safety (road users and workers), technical, programme, budget, carbon, environment, durability and network availability
    - safety risk treatment reduced "so far as is reasonably practicable" (SFAIRP), and an overall justification [6]
  - **Criticality and outcomes.** Each departure has a criticality from 0 to 5, where 5 means "fundamental to the viability of the scheme", plus a GG 104 risk category A/B/C [9].
    - Outcomes are approved, approved with conditions, rejected, withdrawn, or returned for rework.
    - Approved departures need a "post-determination" close-out: incorporated or not at each location, realised cost-benefit, and conditions met [7].
  - **Road safety audit (GG 119).** Separately, GG 119 audits list problems and recommendations. The designer accepts or rejects each item, and disputes go into an exception report [11].
- **Technology:** Workflow and register (web application with audit trail). No automated checking.
- **Input format assumed:** Web form plus PDF attachments (drawings, GG 104 risk assessments).
- **Documented results:**
  - Intended outcomes were shorter end-to-end time and fewer quality-based rejections [8]. No published metrics.
  - DAS described as providing "a detailed audit trail… for each submitted departure" [10]. [agency-reported]
- **Maturity:** Production. DAS 3.0 since 2019. Current GG 101 is v0.1.0 (Sept 2021) *(snippet only)*; the text quoted is from Rev 0 (2018).
- **Transferability to NHAI:** **High.** It is format-independent, and the DAS fields form a ready-made observation schema:
  - clause
  - chainage
  - requirement vs provided
  - justification
  - risk
  - mitigation
  - status
  - linked items

  "Relaxation vs departure" mirrors the difference between IRC desirable and absolute minimum values.
- **Sources:** [5]–[12]

### 2. Singapore: CORENET X (BCA/URA with LTA, SCDF, NEA, PUB, NParks)

- **Agency · country:** Building and Construction Authority (BCA) and Urban Redevelopment Authority (URA), with other agencies · Singapore.
- **Challenge:** More than 20 approval stages across 7–8 agencies, conflicting comments and rework. This maps to PS (i), (ii) and (iv).
- **What they built/adopted and how it works:**
  - **One model, three gateways.** One coordinated BIM submission is reviewed jointly at three gateways: Design, Construction and Completion, plus an optional Piling gateway [2, 4].
  - **IFC-SG.** The format is IFC4 Reference View plus Singapore subtypes and "SG"-prefixed property sets. The IFC schema itself is unchanged [4].
  - **Model Checker MVP (June 2026).** It runs in three steps:
    1. IFC Schema Check: is the file valid?
    2. Quality Check: are the required properties present, storey names correct, discipline models geo-aligned, and are there clashes?
    3. Regulatory Compliance Check, for example headroom or bicycle-parking size. This step is "not in current MC MVP" [3].
  - **Results and self-checking.** Results are pass/fail messages with rule IDs, exported as BCF. QPs can run a pre-submission check. The checker "is not intended to replace QP's review of code compliance" [3]. Complex rules stay manual [2].
- **Technology:** BIM model checking (rules engine on IFC), shared data environment, workflow.
- **Input format assumed:** BIM-IFC (IFC-SG) for 5,000 m² or more of new GFA. Drawings via the portal for smaller projects [1].
- **Documented results:**
  - More than 20 approval stages reduced to 3 milestones [2]. [agency-reported]
  - Review described as shortened from 8 to 4 weeks [4]. [third-party report of agency briefing]
  - Rule encoding: about 700–800 of about 5,400 items done by June 2024, with a 70-person team [4].
  - No checker accuracy metrics published.
- **Maturity:**
  - Initiated 2018, soft launch Dec 2023.
  - Mandatory for new projects of 30,000 m² GFA or more from Oct 2025, and for all new projects from Oct 2026 [1].
  - Checker still in beta (June 2026).
- **Transferability to NHAI:** **Medium.**
  - Process ideas transfer well: the gated sequence (schema → completeness → compliance), pre-submission self-check, rule IDs and BCF-style issue lists.
  - The technology does not fit PDFs.
  - It is also a cautionary benchmark: hand-coding rules is slow.
- **Sources:** [1]–[4]

### 3. USA: FHWA design exceptions, BIM roadmap, e-Construction

- **Agency · country:** Federal Highway Administration (FHWA) · USA.
- **Challenge:** Ensuring National Highway System (NHS) designs meet AASHTO criteria, with documented exceptions, and moving from paper to data. This maps to PS (ii) and (v).
- **What they built/adopted and how it works:**
  - **Design exceptions memo (5 May 2016).** The memo cut the controlling criteria from 13 to 10: design speed, lane width, shoulder width, horizontal curve radius, superelevation rate, stopping sight distance, maximum grade, cross slope, vertical clearance and design loading structural capacity. All 10 apply to high-speed NHS roads.
    - "A design exception is required to justify not meeting any of the controlling criteria."
    - Documentation covers the criteria not met, existing characteristics, alternatives, comparative safety and operations, other impacts, mitigation, and compatibility with adjacent sections, with analysis "commensurate with the complexity of the project" [13].
  - **BIM roadmap (June 2021).** FHWA-HRT-21-064 sets out a maturity model (levels 0–3), open data standards and a 10-year plan [14].
  - **e-Construction.** Promoted through the Every Day Counts programme [15].
- **Technology:** Policy and documentation framework, open standards.
- **Input format assumed:** Narrative PDF reports (design exceptions). Moving toward IFC 4.3 (roadmap).
- **Documented results:**
  - Design exceptions: no published metrics.
  - e-Construction: Michigan DOT estimated $12M and 6M sheets of paper saved a year [15]. [agency-reported; later called "very rough"]
- **Maturity:** Production (2016 policy). Roadmap in implementation since 2021.
- **Transferability to NHAI:** **High** for the 10 criteria as a "Critical" rule set extractable from PDF tables. **Medium** for the roadmap narrative.
- **Sources:** [13]–[15]

### 4. USA state DOTs: FDOT plan review (ERC), UDOT and PennDOT digital delivery

- **Agency · country:** Florida DOT (FDOT), Utah DOT (UDOT), Pennsylvania DOT (PennDOT) · USA.
- **Challenge:** Phase-gated plan review, and inconsistencies between plans and calculations. This maps to PS (iii), (iv) and (v).
- **What they built/adopted and how it works:**
  - **FDOT.** "All plan reviews shall be facilitated using the Department's Electronic Review Comment (ERC) system."
    - The designer responds to each comment that needs a response, and the reviewer must "either reject or accept each comment response".
    - Comments must be resolved before the next phase submittal can be entered.
    - On design-build and P3 reviews, comments are split into two types. **Response Required** comments cover AASHTO or FDOT Design Manual violations, omissions, and "inconsistencies between the plans and calculations"; reviewers are "expected to include the specific contract reference or requirement that is being violated". **FYI** comments need no response [16, 17].
  - **UDOT.** Model-Based Design and Construction makes 3D models the official contract documents. Design review covers model geometry and reinforcement, and is moving toward IFC 4.3 [21].
  - **PennDOT.** The Digital Delivery Directive 2025 replaces contractual PDF plans with sealed 3D models. "Model as Legal Document" pilots since 2023 [22].
- **Technology:** Comment-database workflow (FDOT). 3D model review (UDOT, PennDOT).
- **Input format assumed:** PDF plan sets (FDOT). Native 3D models, with IFC as the goal (UDOT, PennDOT).
- **Documented results:**
  - FDOT ERC: no published metrics.
  - UDOT: digital delivery on 10 awarded projects since 2015 *(snippet only)*. [agency-reported]
  - PennDOT: none found.
- **Maturity:** FDOT ERC in enterprise production (manual 2017, CPAM revised 2025). UDOT in production on selected projects. PennDOT at pilot or early production.
- **Transferability to NHAI:** **High** for the FDOT comment model (clause-cited "Response Required" vs FYI, accept/reject, phase gate), which already works on PDFs. **Low** near-term for model-as-legal-document, which is a roadmap target.
- **Sources:** [16], [17], [21], [22]

### 5. USA: Estimate and bid verification (FHWA guidelines, AASHTOWare BAMS/DSS)

- **Agency · country:** FHWA, AASHTO and state DOTs · USA.
- **Challenge:** Verifying engineer's estimates, and spotting unbalanced or collusive pricing. This maps to PS (i) and (iv) for BOQ and cost checks.
- **What they built/adopted and how it works:**
  - **FHWA guidelines (Oct 2021).** Historical bid-based estimating "matches estimates of line-item quantities from project plans to appropriate historical unit bid prices".
    - Reviewers "examine significant items that are mathematically unbalanced". A bidder-rank change after quantity corrections "is an indicator of a materially unbalanced bid".
    - Most state transportation agencies use BAMS/DSS, which "provides collusion detection capabilities". Its output is "intended only to provide information to indicate whether further investigation is warranted" [18].
  - **BAMS/DSS.** A historical price database with standard and ad hoc models for item price estimation, bid monitoring and collusion detection [19].
  - **FHWA bid review.** Checks competition, reasonableness against the estimate, unbalancing, and bid rigging [20].
- **Technology:** Statistical analytics on a structured price database.
- **Input format assumed:** Structured data (item code, quantity, unit price).
- **Documented results:** Adopted by most state transportation agencies (2017 survey) [18]. [agency-reported] No accuracy metrics.
- **Maturity:** Production for decades.
- **Transferability to NHAI:** **High** for the method:
  - Parse the DPR BOQ (often XLSX).
  - Map items to MoRTH specification clauses.
  - Compare rates with Standard Data Book or past awarded rates.
  - Flag outliers as "warrants investigation".
  - Cross-check BOQ quantities against drawings and schedules.

  NHAI needs its own historical rate table.
- **Sources:** [18]–[20]

### 6. China: Shenzhen AI drawing review and Hunan BIM review

- **Agency · country:** Shenzhen Housing and Construction Bureau, Hunan Provincial Department of Housing and Urban-Rural Development · China.
- **Challenge:** Construction-drawing review took more than a month. Shenzhen replaced pre-approval review with random-sample quality checks and needed scalable checking. This maps to PS (ii) and (v).
- **What they built/adopted and how it works:**
  - **Shenzhen.** Launched an AI drawing-review system on 18 Jan 2021, as a pilot for the Ministry of Housing and Urban-Rural Development (MOHURD).
    - It covers residential buildings across 5 disciplines and is linked to the city's design-management system.
    - Sampled projects are reviewed by AI first, then "checked and rechecked manually", and results are sent for correction [23].
  - **Hunan.** Added a BIM review layer on top of its online 2D drawing review. A "code-clause review engine" checks models one-click against selected mandatory clauses [24].
- **Technology:** AI drawing recognition plus rules (Shenzhen). BIM rules engine (Hunan).
- **Input format assumed:** Electronic 2D drawings (Shenzhen; DWG vs PDF not stated). BIM plus 2D (Hunan).
- **Documented results:** Shenzhen internal test across 40 design institutes and 53 projects [23]. [agency-reported] Hunan: none published.
  - AI found "nearly 7 times" the issues manual review found.
  - Efficiency "nearly 9 times" that of manual review.
- **Maturity:** Shenzhen in production since 2021. Hunan BIM pilot 2020–2025 [24].
- **Transferability to NHAI:** **Medium-High.** The governance model is exactly right for NHAI: AI on 100%, human recheck, inside an existing sampling regime. But the content is building drawings, not highway DPRs.
- **Sources:** [23], [24]

### 7. China: MOT LLM-agent cases and Hubei standard review template

- **Agency · country:** Ministry of Transport (MOT) typical-case listings; Hubei Provincial Department of Transport · China.
- **Challenge:** Reviewing large transport design and construction documents against hundreds of codes, and inconsistent review-report quality. This maps to PS (i)–(v).
- **What they built/adopted and how it works:**
  - **MOT "typical cases" of large-model agents.** Batch 1 was published Dec 2025 [25] and batch 2 in Nov 2026 [26]. The most relevant are:
    - **YUZHU construction-plan review agent.** Uses multimodal models, RAG and in-context learning over a structured knowledge base of more than 500 codes. It identifies high-risk works, checks compliance and drafts corrections [25].
    - **Anhui bridge modelling and load-checking agent.** Extracts drawing parameters traceably, runs parallel checks and report review. "Safety conclusions are reviewed and signed by engineers" [26].
    - **China Railway Eryuan "Xianfeng" design model.** Includes compliance review of survey reports [26].
    - **Wuhan compliance-report agent.** Uses a Planner–Writer–Critic design with RAG, and grades findings into low, medium, high and critical risk [26].
  - **Hubei template (Jan 2026).** A mandatory 17-chapter review report for expressway construction drawings.
    - Breaches of standards and mandatory clauses must be listed "clause by clause".
    - Reviewers verify that prerequisite studies and approvals exist and have been implemented: safety evaluation, EIA, geohazard, seismic, flood, land.
    - Opinions must close through design response and reviewer confirmation "with a trace left" [27].
- **Technology:** LLM, RAG, multimodal parsing, multi-agent workflows; standard checklist template.
- **Input format assumed:** Text-heavy documents and drawings (Word/PDF). BIM for some agents.
- **Documented results:** [agency-reported; developer-submitted, not independently verified]
  - **YUZHU:** more than 1,000 plans reviewed, 93% accuracy, 30–45 minutes per review, about 70% efficiency gain [25].
  - **Anhui bridge agent:** used on 5,497 bridges; route-level checking cut from days to hours [26].
  - **Xianfeng:** survey-report review 60% more efficient [26].
- **Maturity:** Pilot or early production (2025–26). Hubei template is a 2026 trial.
- **Transferability to NHAI:** **High.** This is the closest analogue to an LLM DPR reviewer: RAG over codes, traceable extraction, engineer sign-off, and risk-graded findings. Hubei's prerequisite-clearance checklist maps directly to PS (iv).
- **Sources:** [25]–[27]

### 8. Netherlands: Rijkswaterstaat systems engineering, V&V, OTL and SCB

- **Agency · country:** Rijkswaterstaat (RWS) · Netherlands.
- **Challenge:** Showing that design-and-construct deliverables meet requirements without re-checking everything. This maps to PS (iii) and (iv).
- **What they built/adopted and how it works:**
  - **Systems engineering since 2007.** Requirements are written as function performance, and the contractor must "verify and validate the technical solutions" [28].
  - **V&V matrix.** It links each requirement to a verification method, criterion, timing, owner, evidence and verdict [32] *(snippet only)*.
  - **System-oriented contract management (SCB), since 2003.** RWS "assesses whether the contractor's quality management functions effectively", and "interaction and testing are risk-driven" [29].
  - **Object Type Library (OTL).** Defines object types, properties and relations, and is published as linked data [30].
  - **Research.** TU Delft research shows OTLs can make requirements machine-verifiable, but "poor definition of requirements is an obstacle" [31]. [independent]
- **Technology:** Requirements management, linked-data ontology, risk-based audit.
- **Input format assumed:** Structured requirement databases, OTL data, and documents as evidence.
- **Documented results:** No quantitative metrics found.
- **Maturity:** Production (SCB 2003, SE 2007, OTL 2.x around 2019).
- **Transferability to NHAI:** **Medium-High.** A requirement → evidence matrix is easy to prototype for PS (iii). Each row holds:
  - the requirement, from the concession agreement or an IRC clause
  - the DPR page, table or drawing that satisfies it
  - the method
  - the verdict

  Risk-based audit supports the scaling story. An OTL-style object dictionary belongs in the Phase 2–3 roadmap.
- **Sources:** [28]–[32]

### 9. Nordics: Finland (Väylävirasto), Norway (Statens vegvesen), Sweden (Trafikverket)

- **Agency · country:** Finnish Transport Infrastructure Agency (Väylävirasto), Norwegian Public Roads Administration (Statens vegvesen), Swedish Transport Administration (Trafikverket).
- **Challenge:** Fragmented client data requirements, and the move from drawings to models. This maps to PS (i) and (iv).
- **What they built/adopted and how it works:**
  - **Finland.**
    - Published the first Common InfraBIM Requirements (YIV2015), with guidelines, the **Inframodel** format (a LandXML 1.2 subset) and a classification [33, 34].
    - YIV2019 added a model-coordinator role that quality-assures construction models [33].
    - IFC and ISO 19650 are now named as base standards [35].
  - **Norway.** Handbook V770 (2015) required checking of base data and models in a five-step control process; it has since been withdrawn [36] *(snippet only)*.
  - **Sweden.** Trafikverket targets "machine-readable" requirement databases and an independent technical review of road-data deliverables [37] *(partly snippet only)*.
- **Technology:** Open standards (LandXML, IFC), model QA roles.
- **Input format assumed:** LandXML, IFC.
- **Documented results:** Once YIV2015 was required by major asset owners, over 50% of Finnish infrastructure projects used the same practices [33]. [independent practitioner paper] No review-time metrics.
- **Maturity:** Production (Finland since 2015).
- **Transferability to NHAI:** **Medium.** Requiring alignment as LandXML is a cheap Phase 2 step that makes geometric checks exact.
- **Sources:** [33]–[37]

### 10. Germany: BIM Masterplan for Federal Trunk Roads

- **Agency · country:** Federal Ministry for Transport (BMDV/BMV), Autobahn GmbH, DEGES · Germany.
- **Challenge:** Uniform BIM across the federal road network.
- **What they built/adopted and how it works:** The 2021 Masterplan sets a three-stage rollout (standards → all branches → all new projects), with standard BIM use cases. BIM is planned as the standard process from 2026 [38] *(partly snippet only)*.
- **Technology:** BIM standards and procurement requirements.
- **Input format assumed:** BIM/IFC.
- **Documented results:** None found.
- **Maturity:** Rollout (2021–2026).
- **Transferability to NHAI:** **Low-Medium.** A governance template for a phased national mandate.
- **Sources:** [38]

### 11. Australia: TfNSW Digital Engineering and Queensland TMR design-domain tiers

- **Agency · country:** Transport for NSW (TfNSW); Queensland Department of Transport and Main Roads (TMR) · Australia.
- **Challenge:** Verifying model deliverables, and controlling geometric deviations from standards. This maps to PS (ii), (iv) and (v).
- **What they built/adopted and how it works:**
  - **TfNSW.** Suppliers submit a Model Validation Certificate and a Model Property Check report (in .xlsx and .pdf) comparing model attributes with the BIM Schema [39].
  - **TMR.** Uses three tiers: Normal Design Domain, Extended Design Domain (EDD), and Design Exceptions.
    - Exception reports for geometric minima that are "not yet commonly accepted" need approval by a designated TMR role.
    - Even minor justifications "still require engineering certification" [40].
- **Technology:** Workflow, self-certification, attribute-check templates.
- **Input format assumed:** BIM plus spreadsheet/PDF reports (TfNSW). PDF reports (TMR).
- **Documented results:** None published.
- **Maturity:** Production (TfNSW framework v4.x, 2022–23).
- **Transferability to NHAI:** **High** for the tiering, which maps to IRC values: within desirable, within absolute minimum with justification, or below absolute minimum needing approval. Those map to OK, Minor/Major, and Critical.
- **Sources:** [39], [40]

### 12. South Korea: MOLIT machine-readable construction standards

- **Agency · country:** Ministry of Land, Infrastructure and Transport (MOLIT) and the Korea Institute of Civil Engineering and Building Technology (KICT) · South Korea.
- **Challenge:** Checking designs and documents against standards "requires highly experienced engineers and considerable time" [41]. This maps to PS (ii).
- **What they built/adopted and how it works:**
  - Since 2022, MOLIT has been digitising 3,432 national codes (508 KDS design standards, 683 KCS specifications, and others). The work produces three things:
    - clause-to-member "standard maps"
    - BIM libraries
    - an ontology for machine reasoning
  - Bridges, buildings, roads, railways and tunnels are reported complete. Tested with industry in 2025, with a free API planned for 2026 [41].
  - BIM design review has been mandatory for public works of KRW 100 billion or more since 2023 [42].
- **Technology:** Ontology/knowledge graph, BIM rules.
- **Input format assumed:** BIM, with the codes themselves as structured data.
- **Documented results:** None yet [41].
- **Maturity:** Pilot (2025), release targeted for 2026.
- **Transferability to NHAI:** **Medium-High** as a roadmap item: a government-owned, machine-readable IRC/MoRTH clause library served by API, which complements NHAI's Margsarthi.
- **Sources:** [41], [42]

### 13. Dubai: Dubai Municipality BIM checks and AI permit agent

- **Agency · country:** Dubai Municipality · UAE.
- **Challenge:** Permit speed and consistency. This maps to PS (ii) and (iv).
- **What they built/adopted and how it works:**
  - Automated BIM checks against the Dubai Building Code since 2023.
  - In Aug 2026 the Municipality announced an AI agent that reads drawings and documents. It checks:
    - planning, architecture, MEP and structural safety
    - cross-checks data between drawings and supporting documents

    It offers pre-submission checks, and manual review is kept for exceptions. The rollout runs three phases over 26 weeks [43].
- **Technology:** BIM checking, AI document and drawing understanding.
- **Input format assumed:** BIM (2023), and drawings plus documents (2026).
- **Documented results:** Target only: "from days to just minutes" [43].
- **Maturity:** BIM checks in production since 2023. AI agent in pilot (2026).
- **Transferability to NHAI:** **Medium.** The explicit drawing-to-document cross-check mirrors PS (iii).
- **Sources:** [43]

### 14. US local permitting: Honolulu CivCheck and Los Angeles eCheck (PDF-based AI pre-check)

- **Agency · country:** Honolulu Department of Planning and Permitting (DPP); LA County and the City of Los Angeles · USA.
- **Challenge:** Permit backlogs and repeated correction cycles. This maps to PS (ii) and (v).
- **What they built/adopted and how it works:**
  - **Honolulu CivCheck.** Flags "common code compliance issues early", before human review.
    - Launched Dec 2025, and mandatory for residential applicants from Sep 2026.
    - It "does not replace the official City review" [44].
  - **LA eCheck/PreCheck (Archistar).** Applicants upload "architectural drawings in PDF format", receive a zoning report, then revise and re-upload [45].
- **Technology:** AI/computer vision on PDFs, plus rules.
- **Input format assumed:** **PDF.**
- **Documented results:**
  - **Honolulu, Q1 2026, 19 CivCheck vs 17 other residential permits** [44]. [agency-reported; small sample]
    - time to decision 73 → 32.5 days
    - review cycles 3.4 → 1.4
    - corrections 23.5 → 7.7
  - Reviewer time per plan from 60–90 minutes to 15–20 minutes [44b]. [media-reported]
  - Overall backlog still 9,252 in Sep 2026 [44c]. [media-reported]
- **Maturity:** Honolulu in production. LA in pilot (since Jul 2025).
- **Transferability to NHAI:** **High** for the pattern: PDF pre-check, consultant self-check, human decision. The rule content (building permits) does not transfer.
- **Sources:** [44], [44b], [44c], [45]

### 15. Hong Kong: Development Bureau BIM and AI mandates

- **Agency · country:** Development Bureau (DEVB) · Hong Kong SAR.
- **Challenge:** Driving digital adoption across public works.
- **What they built/adopted and how it works:**
  - BIM is mandatory for capital works above HK$30M (TC(W) No. 1/2025) [46].
  - TC(W) No. 3/2026 reportedly requires AI uses from a DEVB inventory on larger consultancies and works contracts from June 2026 [46] *(snippet only)*.
- **Technology:** Policy mandates.
- **Input format assumed:** BIM.
- **Documented results:** None found.
- **Maturity:** BIM mandate since 2018; AI mandate 2026.
- **Transferability to NHAI:** **Medium** as a policy precedent for mandating AI through threshold-based circulars.
- **Sources:** [46]

---

## Cross-cutting patterns

1. **Clause-strength taxonomy.**
   - Requirements are separated from advice: DMRB's must/shall/should/may [5], and FDOT's violation vs FYI [16]. Only breaches of requirements trigger formal departures.
   - IRC uses the same verbs, so LLM tagging of clause wording gives a defensible default severity.
2. **Tiered deviation domains.**
   - Examples: UK relaxation vs departure [5], TMR Normal / Extended / Exception [40], and FHWA's 10 controlling criteria needing formal exceptions [13].
   - For NHAI: desirable value met is compliant; absolute minimum met is Minor or Major with justification; below absolute minimum is Critical unless an approved deviation exists.
3. **Structured departure registers.** DAS [6], FHWA [13] and NZTA's departure form [47] converge on the same fields:
   - requirement and clause
   - location
   - justification
   - alternatives
   - safety, cost and programme impacts
   - mitigation
   - criticality
   - decision and conditions
   - close-out
   - links to related items

   DAS also tracks the **cumulative effect** of several relaxations [5]. In a DPR this becomes a consistency check by chainage, for example several minimum-radius curves in a row.
4. **Comment-response closure.** Every comment is answered, accepted or rejected, and the next phase is blocked until closure. Seen in FDOT ERC [16], Hubei's "close with a trace" [27], and GG 119 exception reports [11].
5. **Completeness before compliance.** Seen in CORENET X's schema → quality → compliance sequence [3], Hubei's prerequisite-approval checks [27], and TfNSW's property checks [39]. These checks are deterministic, cheap and valuable, which makes them ideal for prototype day 1.
6. **Self-check plus risk-based audit.** Seen in CORENET X pre-submission [3], TfNSW certificates [39], CivCheck and eCheck [44, 45], and RWS SCB [29].
7. **AI as first pass, human as decision-maker.**
   - Seen in Shenzhen [23], Anhui's engineer sign-off [26], CORENET X ("not intended to replace QP's review") [3], Honolulu [44], and BAMS/DSS (outputs only indicate that "further investigation is warranted") [18].
   - No highway authority found lets AI approve designs. Dubai's villa permits are the only full-automation claim [43].
8. **Machine-readable standards as the long-term enabler.** Seen in Korea [41], Singapore [4], RWS OTL [30] and Trafikverket [37]. Hand-encoding is slow, so the pragmatic route is LLM extraction of clause → parameter → limit tables, verified by humans.
9. **Severity taxonomies in use.**
   - DAS criticality 0–5 plus GG 104 risk categories A/B/C [7, 9].
   - FDOT Response Required vs FYI [16].
   - MOT Wuhan agent low/medium/high/critical [26].

   NHAI's four-level scale fits this practice. We should publish a written rubric so reviewers apply it consistently.

---

## Gaps / could not verify

- **CORENET X:** no official notice that regulatory compliance checks are live after June 2026. The 8→4-week and 5,400-item figures come from a Japanese study, not BCA [4].
- **National Highways:** GG 101 v0.1.0 was not opened (Rev 0 quoted). The 42-day DAS appraisal period comes from a snippet only and is not used above. No DAS throughput statistics found. The Departures Manual was not retrieved.
- **US state DOTs:**
  - Iowa DOT, NYSDOT and Caltrans QC checklists were not retrieved.
  - The Caltrans AI study timed out, and FHWA-HRT-26-063 returned 403.
  - No state DOT found publishing results of AI-based plan review.
  - UDOT figures come from snippets, as Esri and ENR returned 403.
- **Shenzhen:** the official bureau page returned 404, so figures come from Sina Tech reporting the bureau's announcement. Input file type unconfirmed. No post-2021 data.
- **MOT cases:** all metrics are developer self-reports. No confirmation of AI used specifically for highway DPR review.
- **Rijkswaterstaat:** the Leidraad SE site was offline, so V&V matrix fields come from snippets.
- **Norway, Germany:** primary pages were unreachable, so some details come from snippets.
- **Saudi Arabia:** the Saudi Roads Code was launched May 2024 and is mandatory for public bodies from 2025 [48]. No digital review tool found.
- **New Zealand:** a technical departure form and Departures Committee exist [47]. No automation found.
- **World Bank/ADB:** no published highway design-review checklist or tool found. ADB lessons stress thorough detailed-design and cost review [49]. Main Roads WA's guideline returned 404 [50].
- **Independent evaluations:** none found for any automated highway design-review system. Every efficiency figure here is agency-, vendor- or media-reported.

---

## Sources

Retrieval date for all sources: 9 Dec 2026. Dates shown are publication dates where known.

1. URA/BCA Circular DC25-01, "Updates to CORENET X Implementation Plan", 23 Jan 2025. https://www.ura.gov.sg/Corporate/Guidelines/Circulars/dc25-01
2. CORENET X, "Overview of CORENET X" (updated 16 May 2024). https://info.corenet.gov.sg/overview/about-corenet-x/overview-of-corenet-x
3. BCA, *CORENET X Model Checker MVP Step-by-Step Industry Guide* v1.0, June 2026. https://info.corenet.gov.sg/docs/default-source/submission-portal/corenet-x-model-checker-mvp-step-by-step-industry-guide_qc_v-1-0.pdf
4. MLIT 13th Building BIM Promotion Council, Material 6 (buildingSMART Japan CORENET X study), 19 Dec 2024. https://www.mlit.go.jp/jutakukentiku/build/content/001853530.pdf
5. DMRB GG 101 *Introduction to the DMRB*, Revision 0, June 2018 (Milton Keynes inquiry copy). https://www.milton-keynes.gov.uk/sites/default/files/2022-04/INQ6%20-%20GG%20101%20Introduction%20to%20the%20Design%20Manual%20for%20Roads%20and%20Bridges.pdf
6. National Highways DAS Help, "Completing the General template submission detail" (undated). https://das-help.highwaysengland.co.uk/?p=732
7. National Highways DAS Help, FAQs (undated). https://das-help.highwaysengland.co.uk/?p=14
8. National Highways DAS Help, "Information for Designers" (DAS 3.0, c. 2019). https://das-help.highwaysengland.co.uk/?p=30
9. National Highways DAS Help, criticality and risk categories (undated). https://das-help.highwaysengland.co.uk/?p=580
10. National Highways, Planning Inspectorate submission TR010025 8.10.16 (undated; snippet). https://nsip-documents.planninginspectorate.gov.uk/published-documents/TR010025-000797-8-10-16_Traffic_and_Tran.pdf
11. DMRB GG 119 *Road Safety Audit* (Nottinghamshire copy, undated); CIHT SoRSA exception report page (undated). https://www.nottinghamshire.gov.uk/media/5083526/1284-gg119.pdf ; https://www.ciht.org.uk/sorsa/manual-home/audit-report-accepted/
12. National Highways, Digital Roads (undated); Smart Motorways Alliance ISO 19650 notice (undated). https://nationalhighways.co.uk/our-work/digital-data-and-technology/digital-roads/ ; https://www.contractsfinder.service.gov.uk/Notice/Attachment/13b9e111-313a-4b47-a146-e8362b451caa
13. FHWA memo, "Revisions to the Controlling Criteria for Design and Documentation for Design Exceptions", 5 May 2016. https://www.fhwa.dot.gov/design/standards/160505.cfm
14. FHWA-HRT-21-064, *Advancing BIM for Infrastructure: National Strategic Roadmap*, June 2021. https://www.fhwa.dot.gov/publications/research/infrastructure/pavements/21064/index.cfm
15. FHWA EDC News (Michigan e-Construction), 24 Mar 2016. https://www.fhwa.dot.gov/innovation/everydaycounts/edcnews/20160324.cfm
16. FDOT *Construction Project Administration Manual* Ch. 1 §1.1 (redline, revised 2025). https://www.fdot.gov/docs/default-source/construction/manuals/cpam/NewHistory/Chapter1s1Redline.pdf
17. FDOT ERC page (undated); ERC User Manual, June 2017. https://fdot.gov/fpo/pm/erc ; https://www.fdot.gov/docs/default-source/designsupport/projectreview/erc/ercmanual.pdf
18. FHWA, *Guidelines on Preparing Engineer's Estimate, Bid Reviews and Evaluation*, 7 Oct 2021. https://www.fhwa.dot.gov/programadmin/contracts/ta508046.cfm
19. AASHTOWare Project, BAMS/DSS page (undated). https://aashtowareproject.org/bds
20. FHWA Construction Program Guide, Award (undated). https://www.fhwa.dot.gov/construction/cqit/award.cfm
21. Esri, UDOT digital delivery (undated; snippet); UDOT presentation, WBES 2023. https://www.esri.com/about/newsroom/blog/utah-dot-digital-delivery-transformation ; https://wsdot.wa.gov/eesc/bridge/WBES/2023/Session10/10A2-Christensen.pdf
22. PennDOT Digital Delivery and pilot projects pages (undated). https://www.pa.gov/agencies/penndot/programs-and-doing-business/digital-delivery.html ; https://pa.gov/agencies/penndot/programs-and-doing-business/digital-delivery/pilot-projects.html
23. Sina Tech, Shenzhen AI drawing-review system goes live, 18 Jan 2021 (reporting Shenzhen Housing and Construction Bureau; bureau page 404 at retrieval). https://finance.sina.com.cn/tech/2021-01-18/doc-ikftpnnx8954233.shtml ; http://zjj.sz.gov.cn/gkmlpt/content/8/8471/post_8471798.html
24. Hunan Provincial Department of Housing and Urban-Rural Development, BIM review notice interpretation, May 2021; pilot notice, Aug 2020. https://zjt.hunan.gov.cn/zjt/xxgk/xinxigongkaimulu/zcjd/202105/t20210514_16548244.html ; http://zjt.hunan.gov.cn/zjt/xxgk/xinxigongkaimulu/tzgg/tzgg2jzjnykj/202008/t20200812_33704059.html
25. MOT, *Typical Cases of Large-Model Agent Innovation in Integrated Transport (Batch 1)*, Dec 2025. https://xxgk.mot.gov.cn/2020/jigou/kjs/202601/P020260128736640059082.pdf
26. MOT, *Typical Cases… (Batch 2)*, Nov 2026. https://xxgk.mot.gov.cn/jigou/kjs/202611/P020261119536850405478.pdf
27. Hubei Provincial Department of Transport, *Hubei Expressway (Construction-Drawing Design) Consultation Review Report Template (Trial)*, Jan 2026. http://jtt.hubei.gov.cn/bmdt/tzgg/202601/P020260107312848786946.pdf
28. Rijkswaterstaat, "Systems engineering" (undated). https://www.rijkswaterstaat.nl/zakelijk/zakendoen-met-rijkswaterstaat/werkwijzen/werkwijze-in-gww/systems-engineering
29. Rijkswaterstaat, "Systeemgerichte contractbeheersing" (undated). https://www.rijkswaterstaat.nl/zakelijk/zakendoen-met-rijkswaterstaat/werkwijzen/werkwijze-in-gww/systeemgerichte-contractbeheersing
30. Rijkswaterstaat, *Objecttypenbibliotheek (OTL) versie 2.4.0*, 2019. https://open.rijkswaterstaat.nl/overige-publicaties/2019/objecttypenbibliotheek-otl-versie-2-4-0
31. S. Raghavendra Rao, *Semantic enrichment of design requirements using Object Type Libraries for automated verification*, TU Delft MSc thesis, Aug 2021. https://repository.tudelft.nl/record/uuid:08697af4-851c-4bf0-8940-76cbc436d6de
32. ProRail/Leidraad SE, "Systems Engineering, meer dan techniek alleen" (undated; snippet, site offline). https://www.leidraadse.nl/assets/files/downloads/PRO%20SE%20boekje_LR.pdf
33. M. Kostamo and P. Palviainen, "10 Years of Development in Model-Based openBIM Workflow in Infrastructure Surveying in Finland", FIG e-Working Week, June 2021. https://www.fig.net/resources/proceedings/fig_proceedings/fig2021/papers/ws_01.2/WS_01.2_kostamo_palviainen_10945.pdf
34. buildingSMART Finland, InfraModel repository (undated). https://github.com/buildingSMART-Finland/InfraModel
35. Väylävirasto-linked project attachment, Aug 2025 (snippet). https://api.hankeikkuna.fi/asiakirjat/af12a426-69d2-43c5-a467-6f4031fe8add/8c02759f-7693-4ba8-ae1e-c72e9e3cf59f/LIITE_20250818095138.PDF
36. Statens vegvesen, Håndbok V770 *Modellgrunnlag*, 2015 (snippet). https://vegvesen.brage.unit.no/vegvesen-xmlui/handle/11250/3071942
37. Trafikverket, "Gemensam bild – BIM på Trafikverket" (undated); road-data requirements (undated; snippet). https://trafikverket.diva-portal.org/smash/get/diva2:1744080/FULLTEXT01.pdf ; https://trafikverket.diva-portal.org/smash/get/diva2:1542356/FULLTEXT01.pdf
38. BMV, "Masterplan BIM Bundesfernstraßen" (2021; snippet); English PDF. https://www.bmv.de/SharedDocs/DE/Artikel/StB/masterplan-bim-bundesfernstrassen.html ; https://www.bmv.de/SharedDocs/EN/Documents/StB/bim-masterplan-englisch.pdf
39. TfNSW Digital Engineering Framework (2022); Model Validation Certificate v4.1 (2023). https://www.transport.nsw.gov.au/digital-engineering/digital-engineering-framework-0 ; https://www.transport.nsw.gov.au/system/files/media/documents/2023/Model-Validation-Certificate-v4.1.docx
40. Queensland TMR, RPDM 2nd ed. Vol 3 Part 1 FAQ (undated; snippet). https://www.tmr.qld.gov.au/business-industry/technical-standards-publications/road-planning-and-design-manual-2nd-edition/frequently-asked-questions-rpdm-volume-3-part-1
41. Smart Today, MOLIT digital construction standards results, 11 Dec 2025. https://www.smarttoday.co.kr/news/articleView.html?idxno=98761
42. MTN News, MOLIT BIM design fee standards for roads and rail, 4 Sep 2023. https://news.mtn.co.kr/news-detail/2023090410301753098
43. Dubai Government Media Office, AI permit system, 9 Aug 2026. https://cd1.mediaoffice.ae/en/news/2026/august/09-08/dubai-redefines-the-future-of-building-permits-with-an-ai-system-that-issues-licences-automatically ; Dubai Media Office, 26 May 2023. https://mediaoffice.ae/en/news/2023/May/26-05/Dubai-Municipality-launches-new-online-system-for-building-permits-and-control-services
44. Honolulu DPP, "City earns national AI 50 award…" (2026, Q1 2026 data). https://www.honolulu.gov/dpp/city-earns-national-ai-50-award-for-innovative-permit-review-technology/
    - 44b. Route Fifty, May 2025. https://www.route-fifty.com/artificial-intelligence/2025/05/how-tech-sped-honolulus-housing-permits/405065/
    - 44c. Hawaiʻi Public Radio, 24 Sep 2026. https://www.hawaiipublicradio.org/local-news/2026-09-24/honolulu-building-permit-applications-rise-under-ai-processing-tools
45. LA County Recovery, eCheck/PreCheck (undated); LA County release, 15 Jul 2025. https://recovery.lacounty.gov/la-county-echeck/ ; https://lacounty.gov/2025/07/15/la-county-launches-echeck-ai-pilot-as-part-of-express-lane-for-faster-rebuilding/
46. DEVB TC(W) No. 1/2025 (Jan 2025); TC(W) No. 3/2026 (snippet; 404 at retrieval). https://devb.gov.hk/filemanager/technicalcirculars/en/upload/1401/1/C-2025-01-01.pdf ; https://www.devb.gov.hk/filemanager/technicalcirculars/en/upload/1408/1/C-2026-3-1.pdf
47. NZTA, "Request for Technical Departure – Instructions and guidance" (undated; snippet). https://www.nzta.govt.nz/assets/Highways-Information-Portal/HIP-standards-and-guidelines/nzta-technical-departure-request-form.docx
48. Argaam, "RGA launches Saudi Roads Code", May 2024. https://www.argaam.com/en/article/articledetail/id/1730911
49. ADB Lessons, detailed design review (undated). https://lessons.adb.org/lesson/4297
50. Main Roads WA, Design Review Guideline (404 at retrieval). https://www.mainroads.wa.gov.au/technical-commercial/technical-library/road-traffic-engineering/typical-project-processes/design-review-guideline
