# DPR deliverables and electronic files

Research recorded on 9 December 2026. This note fills in the format evidence behind the lifecycle and data engineering notes. Project-specific examples establish variation. Apply a requirement to a live assignment only after checking its contract and amendments.

## Is the number of files fixed

The reviewed sources support a variable file inventory governed by stage, scope, required representations and the assignment's submission instructions. A deliverable list can be prescribed while the count of electronic files varies. One report can be split into volumes, and drawings can be combined or issued separately. The physical copies required by a contract are a different count.

The October 2021 NHIDCL tunnel TOR §§10.1–10.2 requires separate reports, documents and drawings for each tunnel and its approaches, with editable and non-editable soft copies. Its stage 4 main report adds tunnel safety, ventilation, geology, support and portal matters. These change the required content relative to an ordinary road submission. This is an NHIDCL project example. [Tunnel TOR, §§10.1–10.2 and 10.4.4](https://www.nhidcl.com/sites/default/files/tenders/tendors/uploads/70b31/tendor/RFP.pdf#page=87)

## A concrete electronic-delivery precedent

The June 2019 NHAI ring-road TOR, Enclosure IV, specifies PDF reports, editable ODF and available MS Office representations, and spreadsheets for referenced tables and models. Its data-product table includes CSV/ODF, optional XLSX, RINEX, LAS, GeoTIFF, AVI/MP4, SHP, DXF and selected DWG/DGN or LandXML/model options for particular products. This is evidence of the formats contemplated by that contract, with item-specific alternatives. Each-stage media retain earlier draft/final reports, correspondence, comments, external approvals and an updated index. [NHAI project TOR, Enclosure IV, PDF pp.131–135](https://nhai.gov.in/nhai/sites/default/files/tender/OtherDocuments/2_DPR-CRRR1.pdf#page=131)

The public Data Lake SOP shows draft alignment PDF and final alignment PDF plus shape file, with subsequent submissions by civil package after feasibility. Portal upload instructions and a consultant's contractual delivery obligations need their own records. [Data Lake SOP, PDF pp.4–6](https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/DPR/SOP_of_DPR_Deliverable.pdf#page=4)

## What counts as one thing

For product design, distinguish the concepts below. This table is our proposed interpretation for ingestion.

| Concept | Example | Implication |
|---|---|---|
| Required deliverable | Alignment report | Can require several representations and supporting datasets |
| Volume | A design report's structural part | Can be a separate file or a section of a combined file |
| Drawing sheet | One bridge plan | Needs a sheet identity even inside a combined PDF |
| Representation | PDF export of a CAD drawing | Preserve its relationship to native data when documented |
| Dataset | One alignment GIS layer | Can require several physical files |
| Submission event | A revised DPR issued for review | Selects files and revisions for a stated scope |
| Archive | A ZIP used for transfer | Its members need individual identities and a retained container relationship |
| Printed copy | A bound report set | Has no direct conversion into a count of uploaded files |

A shapefile commonly uses SHP, SHX and DBF members, with PRJ for coordinate reference information and CPG for encoding when supplied. A KMZ can contain KML and related resources within a ZIP. Preserve their member relationships. [GDAL shapefile documentation](https://gdal.org/en/stable/drivers/vector/shapefile.html) · [Google KMZ documentation](https://developers.google.com/kml/documentation/kmzarchives)

## Format classes to discover during onboarding

These are proposed inventory classes, with handling chosen after inspecting the actual delivery. The list does not imply that every project must supply every format.

| Class | Possible inputs to identify | Questions the importer must resolve |
|---|---|---|
| Issued documents | PDF reports, scanned correspondence | What stage, revision and issue purpose does the document claim? |
| Editable documents | Office or ODF files | Which issued document do they represent? |
| Workings | Spreadsheets and calculation outputs | Are inputs, formulas, units and external links available? |
| Drawing data | CAD, drawing PDFs, referenced assets | Are model references and sheet identifiers available? |
| Location data | GIS layers, alignment exports, survey tables | Which alignment, CRS and stationing system apply? |
| Observation data | Test results, traffic surveys, point clouds, imagery or video | What instrument, date, location and processing history produced them? |
| Review history | Index, transmittal, comments, responses, approvals | Which submission and revision does each decision concern? |

## Currentness and remaining questions

The adjacent lifecycle note records clauses recovered from the September 2025 model RFP. That primary endpoint was intermittently inaccessible during the format review. Some 2026 amendments were identified through official tender records, and their complete terms remain unverified. The 2019 and 2021 contracts are dated precedents. Obtain the executed TOR and amendments for each pilot project before declaring missing or invalid deliverables.

A pilot should also establish actual bundle sizes, native software versions, filename conventions, signature requirements, drawing-reference dependencies, and which representations reviewers treat as governing. The supplied hackathon sample gives a useful extraction test. It cannot establish a universal production-package schema.
