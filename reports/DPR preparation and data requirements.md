# How highway DPRs are prepared and submitted

**There is no universal number of electronic files that makes a highway DPR complete.** The assignment defines required deliverables. Stage, project features, civil-package boundaries, revisions and file representations determine what an actual submission contains. Our application should establish those requirements and identify the supplied evidence before starting technical checks.

This research covers Indian national-highway DPR preparation, with dated project examples from NHAI and NHIDCL. It combines public requirements with proposed data engineering choices for our product. The complete terms of applicable 2026 amendments, live portal constraints and project-specific approval delegations still require confirmation. Research recorded on 9 December 2026.

## What a DPR package means

A DPR grows through a consultancy assignment. The authority commissions work under a contract and Terms of Reference, often abbreviated TOR. The consultant assembles multidisciplinary evidence and design outputs, submits deliverables and responds to review. Several workstreams can proceed together.

The September 2025 model RFP TOR §9 describes submissions by traffic-homogeneous links and primary survey evidence. Its staged deliverables include inception, feasibility, land and clearances, DPR and technical schedules, with later land-related milestones. §10.10 calls for package-wise final DPRs incorporating agency comments. Apply the model through the executed assignment and its amendments. PDF viewer page numbers are used here because the source includes multiple printed numbering sequences. [Model RFP, TOR §9, PDF p.170](https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/CCC-130.247-%20DPR%20RFP.pdf#page=170) · [TOR §10.10, PDF p.182](https://morth.gov.in/sites/default/files/comprehensive_compendium_circular/CCC-130.247-%20DPR%20RFP.pdf#page=182)

For our product, the word package needs a qualifier. A consultancy assignment is the commissioned preparation work. A civil works package defines a construction scope. A submission is what someone issues for a particular stage and purpose. An archive is a transfer container. These can have different boundaries and identities.

## How the information is produced

The following is a proposed dependency map for understanding the data. The actual contract determines the milestones and required outputs. Work can overlap, and a changed alignment can require earlier investigations or calculations to be revisited.

| Work | Information produced | Later work that depends on it |
|---|---|---|
| Mobilisation and inception | Scope interpretation, work programme, proposed data formats, quality responsibilities | Collection, checking and submission of evidence |
| Reconnaissance and alternatives | Existing conditions, constraints, route options and feasibility assumptions | Selection of alignment and project scope |
| Traffic studies | Observations, corrected counts, classifications and forecasts | Capacity, junction, pavement and economic studies |
| Engineering surveys | Topography, benchmarks, inventories and alignment references | Geometry, earthworks, structures and land requirements |
| Investigations | Soil, pavement, materials, hydrological and geotechnical evidence as applicable | Design inputs and discipline calculations |
| Engineering design | Road geometry, pavement, structures, drainage and facility proposals | Drawings, schedules and quantities |
| Land, utilities and clearances | Affected parcels and assets, proposals, status and external decisions | Acquisition, relocation and project readiness |
| Cost and procurement preparation | Measurements, rates, estimates, financial analysis and schedules | Appraisal and procurement documents |
| Review and revision | Observations, responses, revised deliverables and decisions | Accepted submission history and later project work |

NHAI's DPR Cell announcement describes expertise across highways, structures, tunnels, geotechnics, traffic, safety, land and forests, and includes site visits and design-based cost review. The workspace therefore needs both discipline-specific views and a shared submission record. Authorship, technical checking and an authority's decision can involve different people. [NHAI DPR Cell announcement](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2029088&lang=2&reg=3)

## Why file counts and contents change

There are several independent sources of variation.

- **Stage.** An early feasibility review and a final design submission require different evidence.
- **Engineering scope.** Tunnels, major structures, hill roads, railway crossings and affected utilities create additional questions and deliverables.
- **Packaging.** One assignment can lead to several construction packages, while a report can cover several links.
- **Representation.** One logical drawing can have a native version and an issued PDF. A volume can be combined or split for transfer.
- **Revision history.** Earlier versions and review correspondence can accompany the current submission.
- **Data containers.** Archives, GIS sidecars and CAD references create relationships among physical files.

A concrete example is the October 2021 NHIDCL tunnel TOR. §§10.1–10.2 require separate submissions for each tunnel and its approaches and editable plus non-editable soft copies. Stage 4 includes tunnel-specific topics such as ventilation, safety concepts, geology and support systems. Its listed copies are delivery requirements for that assignment. They cannot determine the electronic file count of a different road project. [NHIDCL tunnel TOR, §§10.1–10.2 and 10.4.4](https://www.nhidcl.com/sites/default/files/tenders/tendors/uploads/70b31/tendor/RFP.pdf#page=87)

**Synthetic example.** A drawing deliverable could arrive as one combined PDF or as twenty individual sheets. Both can cover the same scope. Completeness depends on the required sheets, their content and their issue status. A count of uploaded files would produce different answers for equivalent submissions.

## Which formats should we expect

The 2019 NHAI ring-road TOR provides a detailed electronic-delivery precedent. Enclosure IV specifies PDF and editable report representations, spreadsheets, data products and an indexed submission history. Item-specific formats include CSV/ODF, optional XLSX, RINEX survey data, LAS point clouds, GeoTIFF imagery, AVI/MP4 video, and GIS/CAD formats with alternatives. Its archive includes earlier reports, correspondence, comments and approvals. These are requirements of that dated contract, with particular formats tied to particular products. [NHAI TOR, Enclosure IV, PDF pp.131–135](https://nhai.gov.in/nhai/sites/default/files/tender/OtherDocuments/2_DPR-CRRR1.pdf#page=131)

For system design, group inputs by what they contain and how they will be inspected. This proposed support matrix describes operations, with actual obligations taken from each assignment.

| Input class | Import behaviour | Evidence locator to retain |
|---|---|---|
| Report PDF | Identify cover, contents, headings, tables and scanned pages | File revision, PDF page, printed page label and region |
| Drawing PDF | Identify sheet, title block, revision and labelled annotation | Sheet ID, page geometry and annotation region |
| Spreadsheet | Read cells, formulas, stored values, units and dependencies | File revision, tab, cell or range |
| Editable report or presentation | Read paragraphs, tables, slides and shapes | Section, table, slide or shape identity |
| Scans and images | Retain original image and OCR output with uncertainty | Image/page and region |
| CAD or engineering model | Inventory first, detect references and use a tested adapter where supported | Model, layer, entity and sheet references |
| GIS data | Preserve layer members and declared spatial metadata | Layer, feature ID and coordinate system |
| Survey, imagery, point cloud or video | Catalogue metadata and processing history, then support selected uses | Observation, timestamp, location or dataset region |
| Review records | Link transmittals, comments, responses and decisions | Submission, observation and document revision |

A shapefile can comprise SHP, SHX and DBF members, with PRJ and CPG supplying spatial and encoding information when present. A KMZ packages KML and supporting resources. Preserve these bundles and their internal paths during inventory. A collection of files can represent one dataset. [GDAL shapefile driver](https://gdal.org/en/stable/drivers/vector/shapefile.html) · [Google KMZ documentation](https://developers.google.com/kml/documentation/kmzarchives)

For Excel, preserve both formulas and stored results. Openpyxl's data_only option reads the value stored from the previous calculation rather than recalculating the workbook. A visible total therefore needs a recorded interpretation of freshness and calculation support. [Openpyxl workbook reading](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.reader.excel.html)

## The submitted files and the approval workflow

The public Data Lake SOP shows consultant submissions, verification and recommendation by the relevant implementing unit, and approval by RO-MoRTH. It shows PDF for draft alignment and PDF plus shape file for final alignment. After feasibility, subsequent submissions use civil packages. These are the roles and operations in the documented MoRTH instance. Confirm NHAI's applicable roles for a pilot. [DPR Deliverable SOP, PDF pp.3–9](https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/DPR/SOP_of_DPR_Deliverable.pdf)

The data model should distinguish receiving a file, accepting its format, assessing a technical claim, responding to a comment and recording an approval. A document named Final carries a claimed status. The reviewer needs its issue purpose, transmittal and relevant decision evidence.

We have not established a universal rule saying a signed PDF, editable spreadsheet or later-dated drawing always overrides every other representation. The importer should preserve conflicts and ask the authorised reviewer to identify the governing source. Filesystem timestamps help inventory files. They cannot establish engineering authority.

## The data model we should build around

The proposed model below describes relationships to support in SQLAlchemy. It is a design recommendation, with implementation still pending.

| Record | Why it needs its own identity |
|---|---|
| Assignment | Defines the contract, TOR and amendments governing expected work |
| Project, corridor and traffic link | Identify engineering scope and relevant segments |
| Civil package | Identifies the works scope for package-specific submissions |
| Submission | Freezes the received and selected revisions for a stage |
| Logical deliverable | Describes what was promised, such as a design report or drawing set |
| File and representation | Retains the original bytes and their role, such as editable or issued PDF |
| Component | Identifies a page range, drawing sheet, workbook range or GIS layer |
| Claim | Records an extracted value with its context and source |
| Asset or interval | Connects claims about a structure, facility or road section |
| Requirement and review record | Connects applicability, checks, comments, responses and decisions |

Use relationships that allow a deliverable to span files and a file to contain several deliverables. Keep the document's claimed revision and date separately from upload time. A file hash identifies the bytes, while a logical document ID links successive versions. Every analysis run should retain the exact input revisions used.

The important engineering relationship is the path from source evidence through design to the submitted work. For example, a survey observation can support an interpreted parameter, which feeds a calculation, a drawing dimension and a quantity. Record only links the available evidence supports. A workbook row containing an amount alone cannot establish how a design change alters cost.

The following proposed data catalogue shows what discovery should establish within each discipline. These are candidate relationships to verify in the pilot, with supported fields added incrementally.

| Discipline | Candidate identifiers and context | Relationship to investigate |
|---|---|---|
| Traffic | Survey station, date, time period, vehicle class, units and forecasting scenario | Observed counts to corrected traffic and design assumptions |
| Pavement | Test-pit ID, alignment location, sample/test date and layer | Investigation results to selected design inputs, pavement composition and quantities |
| Geometry | Alignment and revision, station system, curve ID or interval, design speed | Curve calculations to exception intervals and issued alignment |
| Structures | Structure ID, alignment, station system, type and existing/proposed treatment | Schedule entry to GAD, design workings and measurement row |
| Drainage | Catchment, structure or drain reach, design scenario and outlet | Hydrological inputs to hydraulic design and scheduled works |
| Land and utilities | Parcel or utility ID, jurisdiction, alignment revision and affected extent | Required acquisition or relocation to proposal, external decision and cost provision |
| Passenger facilities | Facility class, side, alignment location and design revision | Promised facility to layout, access, crossings, lighting and estimate scope |
| Costs | Work item, measurement scope, unit, rate basis/date and calculation cell | Quantity inputs to amount, subtotal and submitted recap |

Preserve the original units alongside normalized values. Record how location mapping was obtained and the interval where it applies. A shared station number alone can refer to opposite sides, different alignments or different stages of a design.

## What the importer should do before checking designs

1. **Record the context.** Ask for authority, assignment, TOR/amendments, stage, civil package and submission purpose.
2. **Preserve the delivery.** Store original files and archive relationships, detect actual formats and record unreadable or unsupported items. Retain files when extraction is unavailable.
3. **Reconstruct the index.** Compare supplied contents against the transmittal and deliverable list. Use covers, titles and document IDs to propose classifications.
4. **Confirm scope and revisions.** Identify alternative alignments, duplicate bytes, earlier versions and mixed projects. Have the reviewer confirm the set to assess.
5. **Assess readiness.** Establish which required deliverables and dependent resources are present and readable.
6. **Extract a limited supported set.** Keep source text, table headings, units, coordinates and the extraction method.
7. **Check identity before values.** Match the asset independently of the dimension being tested, retaining side, alignment and existing/proposed status.
8. **Run eligible checks.** Record the assessed denominator, result, source revisions and reason for any skipped check.

The first product screen should show the submission inventory and questions requiring confirmation. The reviewer can then proceed to structure or facility review with a known scope. These requirements fit the existing FastAPI, SQLAlchemy, Pydantic and single HTML frontend architecture.

## How to decide completeness

Build an expected-deliverable list from the executed TOR, amendments, project features, stage and consultant index. Internal references can reveal supporting documents that need checking. The authority should confirm disputed applicability.

| Proposed outcome | Meaning for the reviewer |
|---|---|
| Present and readable | Supplied evidence can proceed to content review |
| Present but unassessed | Evidence exists but this extraction or review has not covered it |
| Supporting resource missing | An identified dataset or model lacks a needed member |
| Required and absent | An applicable obligation has no located submission evidence |
| Applicability uncertain | Someone must establish whether this deliverable is needed |
| Not applicable with basis | A recorded scope decision explains why it is excluded |

Completeness of files, completeness of extraction and completeness of an engineering design need separate measures. A readable drawing can still lack a detail. A parser can miss an annotation that is visible on the drawing. A missing item in a selected hackathon sample says little about the complete original submission.

## The questions a pilot must resolve

Public requirements give the structure. A production pilot needs direct observation of real submissions and review work.

- Obtain the complete index, transmittal, executed TOR and amendments for an authorised assignment. Ask what the hackathon extract leaves out.
- Obtain two consecutive real submissions, their comments and responses. Determine whether revisions replace the whole package or selected files.
- Identify the accepted project, structure, drawing and document IDs. Check which survive revision and package changes.
- Confirm who establishes source precedence, applicability, technical acceptance and closure.
- Obtain station mappings, coordinate systems, units and alignment references. Preserve station equations and boundaries.
- Observe native authoring tools, file dependencies, scans, languages, sizes and format diversity across consultants.
- Confirm portal limits, integration options, permissions, retention and sharing arrangements with the operator.
- Observe an engineer preparing a comment and rechecking a correction. Record the actual bottlenecks.

For the pilot, measure classification errors, missing bundle members, unresolved revisions, locator accuracy and extraction coverage before measuring technical findings. Then test correct and conflicting cases and the effort required to resolve them. The supplied sample supports selected extraction probes. Generalisation across consultants, project types and genuine revision rounds remains unmeasured.

## Research files and limits

The current model RFP endpoint was intermittently accessible. The lifecycle researcher recovered specific September 2025 clauses, while some format checks relied on accessible dated contracts. The complete text of identified 2026 amendments remains to be obtained. The public SOP establishes its documented workflow and gives no verified universal file count, live upload limit, integration API or NHAI-wide approval matrix.

Read the [preparation lifecycle notes](../research_notes/DPR%20preparation%20and%20data%20requirements/Preparation%20lifecycle.md), [deliverables and formats notes](../research_notes/DPR%20preparation%20and%20data%20requirements/Deliverables%20and%20file%20formats.md), and [data engineering requirements](../research_notes/DPR%20preparation%20and%20data%20requirements/Data%20engineering%20requirements.md) for source details and proposed manifest fields. All recommendations here describe the proposed product. Application implementation and validation remain pending.
