# Data engineering requirements for a DPR workspace

## What should the system treat as a DPR package?

### Takeaway

Model a DPR as a scoped submission of deliverables with linked physical files and revisions. The number of uploaded files alone cannot establish completeness. Separate a project, a civil works package, a submission event, a logical deliverable, and its file representations.

### Cited Findings

- The public MoRTH Data Lake DPR SOP describes draft and final submissions for several deliverables, indicates that further submissions after feasibility proceed by civil package, and specifies a PDF and shape file for final alignment. It describes PDF upload for the DPR and human verification, recommendation, approval and a final note with DSC. This is evidence for the public workflow shown in that SOP, whose publication date and present deployment coverage are unstated. [DPR Deliverable SOP, PDF pp. 3–9](https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/DPR/SOP_of_DPR_Deliverable.pdf)
- An official NHAI consultancy tender from June 2019, §13 on printed p. 103, asks for basic and processed field-study data, reports and drawings, importable investigation tables, referenced XYZ topography, DXF/DWG drawings, an indexed digital catalogue and editable final documents and cost workings. This is a concrete contract precedent for several representations and underlying datasets. Its terms should be checked against each live assignment. [Capital Region Ring Road DPR tender](https://nhai.gov.in/nhai/sites/default/files/tender/OtherDocuments/2_DPR-CRRR1.pdf#page=103)
- A shapefile layer uses a file set including SHP, SHX and DBF. A PRJ may supply the coordinate reference system, and a CPG may supply character encoding. A GIS deliverable can therefore occupy several physical files. [GDAL shapefile driver](https://gdal.org/en/stable/drivers/vector/shapefile.html)
- KMZ is a ZIP archive that can contain KML and related resources. Internal links refer to those resources, so extracting only a line from KML can lose part of the delivered content. [Google KMZ documentation](https://developers.google.com/kml/documentation/kmzarchives)
- W3C PROV-O distinguishes entities, activities and agents and provides derivation, revision, membership and attribution relationships. These are useful precedents for preserving originals and recording how a parsed fact was obtained. [PROV-O](https://www.w3.org/TR/prov-o/)

### Inferences

The proposed relational model should support these separate concepts. These are design choices for our application.

| Concept | Meaning and relationship |
|---|---|
| Project | Authority project identity, road and section, consultant engagement and overall scope |
| Civil package | A works package or segment under the project. A preparation assignment and a civil package may have different boundaries. |
| Submission | A frozen record of what was received at a particular stage, with its transmittal and submitter |
| Logical deliverable | The thing promised by a contract, such as a traffic report, alignment submission or structure drawing set |
| File object | Original bytes, original name, hash and source path. The same bytes may appear in several submissions. |
| Representation | A PDF issued for review, an editable workbook, a CAD model, a scanned copy, or another rendering of a deliverable |
| Component | A PDF page range, drawing sheet, spreadsheet tab/range, GIS layer or model entity |
| Assertion | A value claimed in one component, with its location, context and extraction history |
| Asset or interval | A bridge, bus facility, curve or road interval used to relate claims across components |
| Review record | A finding, consultant reply, reviewer decision and the exact sources reviewed |

Do not implement a one-file-to-one-document assumption. One PDF can bundle several report volumes. A drawing set can be one PDF or many sheets. A workbook can hold several logical datasets. One native model can feed several drawings. One report can cover multiple project segments. A submission can include unchanged references alongside revised documents.

The import screen should first build an inventory, then propose mappings to logical deliverables. Filenames provide clues. A cover, table of contents, sheet title block, document number, section headings, workbook headers and a consultant's transmittal provide stronger identity evidence. Conflicting identity clues need a visible reviewer decision.

Store claimed document revision and issue date separately from filesystem modification time and upload time. Freeze the selected set of revisions for every analysis run. A newly uploaded file should not silently change the inputs of an already issued observation.

### Gaps

- The current model DPR RFP URL returned an HTML response without readable clauses in this research stream. Another stream is verifying it. The 2019 tender above is explicitly a dated project example.
- The public SOP does not establish a universal filename convention, upload size, API contract or fixed digital-file count for all NHAI packages.
- We have not established a universal precedence rule among a signed PDF, an editable workbook, an issued drawing and a later transmittal. Capture declared status and let the contract and authorised reviewer settle conflicts.

## What must be preserved when importing different formats?

### Takeaway

Extract source claims into a common representation while retaining the original files and enough context to inspect each extraction. Normalize units and identifiers only with a recorded method, and keep the original literal alongside the normalized value.

### Cited Findings

- Openpyxl can read a formula or its last stored value using the data_only option. Its documentation describes that stored value as the value saved the last time Excel read the sheet. A workbook parser cannot assume the stored value is a fresh recalculation. [Openpyxl workbook reader](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.reader.excel.html)
- KML point coordinates use longitude, latitude and optional altitude in that order. The reference describes longitude and latitude in degrees and altitude in metres, with altitude mode affecting interpretation. [KML coordinate reference](https://developers.google.com/kml/documentation/kmlreference#point)
- The released IFC 4.3 IfcReferent definition includes broken chainage, where measurements can reset, reverse or jump. This supports explicit stationing-system context even if the pilot does not read IFC. [IFC 4.3 IfcReferent](https://standards.buildingsmart.org/IFC/RELEASE/IFC4_3/HTML/lexical/IfcReferent.htm)
- The local inventory records report PDFs, vector drawing PDFs, workbooks, an alignment archive and an appraisal presentation, with some pages requiring different extraction methods. This is evidence about one provided sample. Detailed quantities and file contents remain in the confidential inventory. [Local sample inventory](../../research/00_data_inventory.md)

### Inferences

Proposed extraction and preservation requirements follow from those format properties and the observed sample.

| Format or content | Preserve | First supported operation |
|---|---|---|
| Report PDF | Original page order, PDF page index and printed page label, section and table headings, word coordinates and page rotation | Text/table extraction and exact source opening |
| Drawing PDF | Drawing number, title, sheet/revision, annotation block, coordinates and page geometry | Extract labelled text in a local region, retaining the crop |
| Scanned PDF or image | Original resolution, page identity, OCR output and OCR method | OCR with a visible uncertainty state |
| XLSX | Tab name, cell address, formula, stored value, number format, merged cells, hidden tabs/rows and external references | Read formulas and stored values separately. Trace only supported formula semantics. |
| DOCX or PPTX if supplied | Paragraph, table, slide or shape identity plus original order | Extract structured text and tables with source locators |
| GIS bundle | Whole sidecar set, layer names, feature IDs, attributes, CRS and encoding | Inventory and map only when CRS and alignment correspondence are known |
| Native CAD or design file | Native file, referenced files, layers, units, design-software/version metadata where available | Inventory and request an accompanying issued PDF until a tested adapter exists |
| ZIP or other archive | Container identity, member paths, member hashes and dataset grouping | Enumerate and extract supported members to controlled storage |

Before extraction, detect file type from content as well as the extension. Record encrypted, damaged, unsupported and incomplete bundles as separate import outcomes. Preserve original bytes. Store previews, OCR and normalized records as derived outputs. Restrict extraction paths to the import directory and apply configured limits to expanded size, archive depth and processing resources. These are implementation controls, not asserted NHAI submission rules.

Use per-page extraction routing. A PDF can mix selectable text, raster images and complicated tables. Record the pages and regions assessed, rather than assigning one extraction quality label to an entire PDF.

For numeric claims retain raw text, decimal value, unit, scale and semantic meaning. Rupees, lakhs and crores need explicit scale. A zero, an empty cell, a dash, “Nil” and a missing extraction need different states. Record whether a computed figure is a formula result, a cached spreadsheet value, a stated total or an application calculation.

For stationing retain route/alignment, existing or proposed reference system, original chainage, normalized measure, side, carriageway and scope. For a length of road, retain start and end and the interval boundary convention. For spatial coordinates retain the declared CRS and datum, coordinate order, elevation reference and transformation provenance. A nearby coordinate does not establish equal chainage without an alignment mapping.

Asset matching should use available independent identifiers and scope. Store exact reference, same station and class, engineer-confirmed station mapping, and fuzzy proposal as distinct matching methods. Keep ambiguous links pending. The dimension being tested should not also be required to agree before two claims are linked.

### Gaps

- One sample cannot establish the prevalence of scans, language mix, the range of design software, native file availability, layout variability or maximum package size.
- Signed-PDF verification, CAD external-reference handling and spreadsheet recalculation need tested implementation choices. Viewing a signature image cannot establish its cryptographic validity.
- A survey/model archive may contain point clouds or imagery in a real assignment. Availability, need and acceptance criteria must come from the assignment and pilot corpus.

## How should completeness and readiness be decided?

### Takeaway

Use a contract- and stage-specific expected-deliverable list, then assess whether the supplied evidence fulfils it. Record the reason a check cannot run. A reliable manifest and explicit unknowns are prerequisites for a useful review workspace.

### Cited Findings

- The public Data Lake SOP separates named deliverables and draft/final stages, and includes stage-specific supporting material. That provides a basis for a scoped manifest, while the dated tender's §13 supplies an example of indexed underlying datasets and editable outputs. [DPR SOP](https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/DPR/SOP_of_DPR_Deliverable.pdf) · [2019 NHAI tender §13](https://nhai.gov.in/nhai/sites/default/files/tender/OtherDocuments/2_DPR-CRRR1.pdf#page=103)
- Revision and derivation are distinct provenance relationships in PROV-O. The distinction supports an audit record linking an original source, a revised source and an extraction activity. It does not decide engineering approval. [PROV-O revision property](https://www.w3.org/TR/prov-o/#wasRevisionOf)

### Inferences

The proposed minimum import manifest should hold these fields.

| Level | Fields |
|---|---|
| Assignment | Authority/project ID, consultant/contract ID, project scope, delivery model, governing TOR/RFP and amendments, civil-package boundaries |
| Submission | Submission ID, stage, declared draft/final/issue purpose, transmittal reference, submitter, received timestamp, selected source revisions |
| Deliverable | Class, discipline, applicable package/interval, required/conditional status, requirement source and clause, expected representations, reviewer-confirmed applicability |
| File | File ID/hash, original name/path, detected format, byte size, container/member relationship, document/drawing ID, claimed revision/date/status, parse outcome |
| Component | Page/sheet/layer ID, logical deliverable mapping, region/cell/feature locator, classification and identity confidence |
| Extraction | Parser/version, extraction timestamp, method, assessed scope, unresolved regions and normalization method |

Expected contents should be assembled from the applicable contract, TOR, amendments and required stage, supplemented by references inside the submitted documents and the consultant's index. Conditional documents may depend on bridges, tunnels, rail crossings, environmental or land requirements, but the actual requirement needs the applicable source. Ask a reviewer to confirm applicability and unresolved conditions.

Suggested readiness outcomes are “present and readable,” “present but not assessed,” “present with missing supporting files,” “required and absent,” “applicability uncertain,” and “not applicable with a recorded basis.” A file named Final is only a claim until the submission status or reviewer establishes its role. A gap in the hackathon sample does not prove a gap in the original consultant's complete submission.

Separate file inventory quality from content checking. A readable drawing may still omit a structure detail. A required drawing absent from the import may block a check. An extracted structure with ambiguous identity calls for a matching decision. These lead to different officer actions.

For the pilot, ask NHAI and consultants for the following evidence and decisions.

1. A complete issued submission with its transmittal, index and governing TOR/amendments. Which parts of the provided sample are a selection?
2. At least two consecutive real submissions, their comment register and the consultant's response. Are revisions full packages or incremental files?
3. Which artifact is authoritative at each review stage, and who confirms that status when PDF and native files differ?
4. The identifiers used for projects, civil packages, documents, drawings and structures. Which survive revisions or package splits?
5. Existing/design chainage mapping, approved alignment references, coordinate systems, units and known station equations.
6. Actual native file formats and software versions used by several consultants, including CAD external references and spreadsheet dependencies.
7. Which required deliverables are universally checked at a given stage and which need project-specific applicability decisions?
8. What a reviewer does when a source is missing, a drawing reference is ambiguous or a cached spreadsheet total cannot be recalculated.
9. File-size distribution, pages/sheets, submission frequency, concurrent users and any portal upload constraints confirmed by the operator.
10. Access permissions, confidentiality, retention, export and authorised processing rules for the pilot corpus, plus a separate decision on any model-training use.

A first import test should reconstruct the submitted index, connect logical deliverables to files and component ranges, preserve original ordering and revisions, and report what remains unclassified. Then validate a sample of locators against originals. Measure document-classification errors, lost bundle members, unresolved revision identities and extraction coverage before measuring technical finding accuracy.

Keep the prototype in the agreed SQLAlchemy 2 and Pydantic 2 stack with the single HTML frontend. These concepts need explicit relational keys and join tables. A separate graph database is a later infrastructure decision. The source and revision model must work before any generated answer can cite it reliably.

### Gaps

- We have no representative corpus across consultants, project types and multiple genuine review rounds. The local sample can test selected extractors but cannot establish production recall or generalisation.
- Current portal limits, APIs, export schemas, document precedence, actual approval delegations and required signature validation need confirmation with the responsible operator.
- Contractual applicability and engineering judgement require a named owner. A language model's classification is a proposal for that owner to confirm.
