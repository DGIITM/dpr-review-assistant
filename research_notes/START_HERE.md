# NHAI hackathon explained from the beginning

These notes bring together the research and discussion so far, as recorded on 9 December 2026. Read this first when returning to the project. The linked files hold the detailed evidence.

**Latest addition — understanding the data before building the workspace.** Read the [DPR preparation research summary](DPR%20preparation%20and%20data%20requirements/README.md) and [full report](../reports/DPR%20preparation%20and%20data%20requirements.md). They explain why file counts vary and why import must establish the assignment, stage, civil package, expected deliverables and selected revisions before technical review.

**Our proposed solution helps an NHAI officer follow a highway structure or facility across its schedules, drawings and estimate, identify disagreements or missing evidence, and ask the consultant for a precise correction.** The officer can then review the revised documents and decide whether to close the issue.

**Current stage — research and feasibility checks are done in several areas. The folder has research notes, sample documents and local review registers. The working application, engineer validation and measured accuracy are still pending.**

## 1. What problem NHAI has

Before a highway project is appraised, a consultant prepares a Detailed Project Report, usually called a DPR. It describes what should be built, why it is needed, how it is designed and what it should cost.

A DPR package contains several kinds of material.

| Material | What an officer gets from it |
|---|---|
| Main report | Project explanation, proposals and design assumptions |
| Technical schedules | The project's site, promised works, facilities and standards |
| Drawings | Where and how the proposed road and structures are shown |
| Design spreadsheets | Calculations behind curves and other design choices |
| Cost estimate and BOQ | Quantities, rates and amounts for the proposed work |
| Appraisal presentation | A shorter account used during project review |

The same bridge may appear in several of these. Its location, dimensions or treatment can differ between them. A promised facility may have a general clause but little location-specific evidence. A correction in one document may leave an older value in another.

The reviewer has to find these relationships across a large package, decide whether the differences matter and obtain a response. Manual review takes time, and incomplete checks can leave scope or design questions unresolved until a later stage. Indian audit reports provided evidence that deficient project preparation and scope review have contributed to costly changes. Those historical findings explain the problem. Savings from our prototype still need measurement. [Indian problem evidence](../research/01_problem_evidence.md)

## 2. What this hackathon asks us to deliver

NHAI asks for a working prototype for technical schedule validation and consistency checking across documents. Each observation should be traceable to its supporting document, page, table or drawing. Relevant technical requirements, severity and a suggested action should accompany the finding where applicable. Officers retain engineering judgement.

The required submission includes a concept note, working demonstration, sample outputs, technical documentation covering architecture and accuracy, and source code. The scoring gives 30 marks each to innovation and feasibility, and 20 each to scalability and sustainability, and presentation and documentation.

The notice gives a deadline of **14 December 2026 at 11 AM**. Our project log sets **9 AM IST** as the internal submission target. [Hackathon notice](../Hackathon%20Notice%20extended.pdf) · [Project log](../PROJECT_LOG.md)

## 3. A few terms used throughout the research

| Term | Simple meaning |
|---|---|
| Chainage | Distance measured along a road alignment. A made-up example, 10+250, means 10 km and 250 m from that alignment's origin. |
| Existing and design chainage | Two ways of locating points along the existing and proposed road. Matching them requires a verified mapping. |
| Schedule A | Information about the existing project site |
| Schedule B | Proposed development and works |
| Schedule C | Project facilities |
| Schedule D | Applicable specifications, standards and listed exceptions |
| Span | The opening or distance between supports of a structure |
| Plan and Profile | Drawings showing the road's route and its vertical levels |
| TCS | Typical cross section, showing the arrangement across the road |
| GAD | General Arrangement Drawing for a structure |
| BOQ | Bill of Quantities, listing measured work items |
| Provenance | The exact source of a value and how we obtained it |

## 4. What the research taught us

We investigated four areas first.

| Research area | What we learned | Effect on our approach |
|---|---|---|
| Indian audits and NHAI's work | Scope, quantities, drawings, schedules and design assumptions need careful review. NHAI already describes a Schedule B/C analyser and a guidance assistant. | Focus on engineering evidence across different artifacts and the action an officer needs to take. |
| Highway authorities worldwide | Agencies use completeness checks, explicit design criteria, recorded exceptions and tracked consultant responses. | Give each observation a source, explanation, response and reviewer decision. |
| Commercial tools and peer prototypes | Evidence links, severity, issue lists and human review are established features. | Demonstrate a difficult real review task, with clear evidence and measured results. |
| Academic studies | Language models can help extract information, but extraction, linking and technical decisions each introduce errors. | Preserve original values and references. Apply explicit, engineer-reviewed rules to supported inputs. Test each stage. |

Examples we studied include UK departure registers, FHWA design checks, Florida's review-comment workflow, Singapore's staged model checks, and drawing-review products. Their methods inform our design. Indian project requirements determine whether a specific check applies. Some papers and product claims carry qualifications, recorded in the verification notes. [Agency studies](../research/02_agency_case_studies.md) · [Commercial research](../research/03_commercial_landscape.md) · [Academic research](../research/04_academic_sota.md) · [Claim verification](../research/verification_log.md)

## 5. What we discovered in the sample

The supplied sample includes schedules, reports, road drawings, design and cost spreadsheets, and an appraisal presentation. Much of it has selectable text, including drawing annotations. This makes direct extraction of labels and spreadsheet cells a practical starting point. A few pages still need other reading methods.

The first inventory recorded candidate issues involving structure counts, dimensions, design-speed assumptions, arithmetic, labels and referenced attachments. These are questions for engineering review. A difference can arise from revisions, measurement conventions, scope or the way a summary counts items.

Later checks gave us three useful directions.

- **Bridge reconciliation.** We found a bridge whose proposed span differs between the schedule and three other sources. We located the drawing annotation and estimate row using the bridge identity independently of the span. This supports a real evidence-viewing demo. The governing design still needs an engineer's decision.
- **Passenger facilities.** We built a local register that connects listed bus shelters to their road cross sections and, for some entries, explicit drawing labels. Schedule C also connects these facilities to crossing and lighting provisions. Evidence for those provisions still needs individual review.
- **Estimate dependencies.** We found a design description in the workbook that differs from the issued road cross-section document. Some quantity formulas refer to that worksheet. This deserves investigation of which calculations and submitted totals depend on it.

The bridge extraction probe also left many attempted matches unresolved. The passenger register similarly has drawing entries requiring further reading. Improving matching coverage is a major engineering task. Sample-specific values, counts, locations and source references are kept in the local confidential inventory. [Sample inventory and review registers](../research/00_data_inventory.md)

## 6. How the proposed solution would work

An officer imports a package. The software reads supported tables, drawing annotations and workbook cells. Every extracted claim keeps its original document and precise location.

The software then links claims referring to the same bridge, curve or facility. It compares values within the correct project scope and revision, runs applicable checks and assembles an observation.

The officer opens the original evidence, records a decision and can export an editable request to the consultant. A later revision can be checked against that request.


    Import documents → Extract values with source references → Match the same asset
       → Run checks → Show evidence → Officer records a decision → Review correction


An observation should answer five simple questions.

1. What needs attention?
2. Where is it on the road?
3. What do the relevant documents actually say?
4. Which requirement or comparison led to the observation?
5. What should the officer or consultant do next?

We can group several comparisons about the same disputed value into one clarification request. The individual source claims remain visible. [Latest build priorities](../reports/NHAI%20prototype%20priorities.md)

## 7. Where GraphRAG fits

You suggested GraphRAG to improve retrieval and relationship formation. We researched its potential for this problem.

A **knowledge graph** records relationships. For this project, a bridge can link to its schedule row, drawing callout, estimate row and review comment. These typed links can live in our existing SQL database.

**GraphRAG** uses a graph to retrieve information for a language model to answer a question. It could help with broader questions about linked changes across several documents or many projects. Its benefit depends on accurate relationships and needs testing against ordinary search using the same questions and evidence budget.

The latest recommendation is to build reliable asset links and evidence retrieval first. GraphRAG remains an option to evaluate after the core review case works. The project log records an earlier team decision to defer RAG in the prototype. Your later suggestion reopened the discussion as a research option. A final change to the implementation scope is still to be agreed. [GraphRAG research and comparison](Evidence%20Graph%20for%20NHAI/Graph%20retrieval.md) · [Graph architecture report](../reports/Evidence%20Graph%20for%20NHAI.md)

## 8. The strongest demo we have proposed

**Start with the bridge discrepancy.** Open the schedule entry, drawing, presentation and estimate together. Let the reviewer inspect the competing values and issue a precise clarification asking which revision governs.

**Then demonstrate a partial correction.** Use a clearly labelled synthetic revision where a change reaches some documents while a related artifact still needs review. Show the previous comment, updated evidence and the checks that need reopening. This feature remains proposed.

**Passenger safety is the proposed second case.** Select a promised shelter and gather its cross section, drawing, crossing and lighting evidence. The reviewer can request the specific missing detail. The existing register supports starting this case, while safety conclusions require further review.

The estimate dependency investigation is another candidate for later development. Its financial effect is still unresolved. The next build choice should depend on verified inputs and the time available. [Prototype and evaluation research](Evidence%20Graph%20for%20NHAI/Prototype%20and%20evaluation.md)

## 9. Why our plan became smaller

The initial plan proposed roughly 30–35 rules covering many documents. Later reviews exposed how much depends on correct asset matching, source context and handling revisions.

The latest recommendation gives priority to a complete bridge review case, an agreeing control, an unresolved case and a useful officer action. Additional checks follow once that path works. Large graph search, a map, broad duplicate detection, automated cost-impact estimates and extensive drawing interpretation remain possible future work.

Some earlier documents still contain ambitious draft wording about checking an entire DPR or running every check in minutes. Those statements need replacement with measured coverage and runtime before submission. Foreign severity frameworks, assumed station offsets and counts of agreeing documents also need project-specific judgement.

## 10. What exists and what remains

| Area | Current position |
|---|---|
| Problem understanding and research | Written in the research files |
| Sample inventory and selected source checks | Recorded locally |
| Passenger facilities register | Written as a local research table |
| Architecture and build recommendations | Proposed in the reports |
| Working FastAPI application and reviewer UI | Pending |
| Engineer confirmation of headline findings | Pending |
| Revision tracking feature | Proposed |
| Measured accuracy and officer time saved | Pending |
| Concept note | Earlier draft exists and needs updating |
| Final demo, documentation and submission | Pending |

The recorded stack is Python, FastAPI, SQLAlchemy and Pydantic, with SQLite locally. The frontend is a single Vue 3 and Bootstrap HTML file. The entry point is python run.py. LLM calls go through the central LLM service, with local Ollama in the recorded prototype plan. Configuration belongs in the central settings module. The log records a simple reviewer-name field and lightweight background processing for the prototype.

## 11. How we will know it helps

Test whether the software links the correct assets, retrieves the correct source locations, raises justified observations and handles agreeing cases correctly. Record how much of the eligible material was assessed and why some records remain unresolved.

Use engineer-reviewed examples, previously unused cases and clearly labelled synthetic edits. Measure how long an engineer takes to gather the evidence and draft a comment with and without the prototype. An unlocated annotation should lead to a request for review. A confirmed missing facility requires a stronger assessment of the applicable source coverage.

The next practical milestone is one imported bridge case that an officer can inspect, decide and export. Then add the correction replay or passenger facility case according to available evidence, followed by evaluation and submission preparation.

## 12. Where to read when you need more detail

| Your question | File |
|---|---|
| What should we build next? | [Latest prototype priorities](../reports/NHAI%20prototype%20priorities.md) |
| What were the exact sample findings? | [Confidential inventory](../research/00_data_inventory.md) |
| How could relationships and retrieval work? | [Evidence graph report](../reports/Evidence%20Graph%20for%20NHAI.md) |
| What did NHAI and other agencies already do? | [NHAI workflow notes](Evidence%20Graph%20for%20NHAI/NHAI%20workflow.md) |
| What were the original ideas and broad plan? | [Transfer matrix](../research/05_nhai_transfer_matrix.md) and [initial decision document](../research/06_decision.md) |
| Where are the original sources? | [Sources index](../research/sources.md) and source lists in research files 01–04 |
| What claims still need qualifications? | [Verification log](../research/verification_log.md), plus qualifications in the later reports |
| How did the work progress? | [Project log](../PROJECT_LOG.md) |

The newer reports refine several recommendations in the earlier plan. Their feature priorities are proposals for the team to confirm. Some later source checks also appear in the research notes before they have been reconciled into the original verification log.
