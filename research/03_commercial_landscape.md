# 03 — Commercial and tooling landscape for AI review of highway DPRs

*Agent C research note. Compiled 9 Dec 2026 for the NHAI Hackathon 8.0 build decision (deadline 14 Dec 2026). Citations such as [S12] refer to the numbered list in "Sources". Accuracy and performance figures are tagged **[vendor-reported]**, **[independent benchmark]**, or **[vendor-affiliated benchmark]**. "PS i–v" means the five problem-statement areas: (i) extract, (ii) validate against IRC/MoRTH, (iii) cross-check schedules, reports and drawings, (iv) find missing or inconsistent information, (v) structured observations with evidence, severity and officer review.*

---

## Key takeaways for our prototype

1. **No commercial product does what NHAI is asking for.** The AI plan-review products (UpCodes, Buildcheck, Archiboost, InspectMind, Nomic, Bluebeam Max) check US building drawings against building codes such as IBC, NFPA and ADA, and all of them run as cloud SaaS [S1][S4][S8][S15][S21][S42]. Road-design software (Civil 3D, OpenRoads) does check alignments against design standards, but only for geometry inside its own native model, not for parameters printed in PDFs [S27][S32]. NHAI's AI Cell already runs a **Technical Schedule Analyzer** that checks Schedules B and C against IRC, MoRTH and NHAI norms, and it lists **"AI-assisted drawing reviews" as still in development** [S47][S48]. The gap we can fill is cross-document consistency (report ↔ schedules ↔ GAD/drawings ↔ BOQ/estimate), with page-level visual evidence and deterministic IRC geometric checks applied to the extracted parameters.
2. **The issue-card format is settled across the market, so it is now a baseline.** Every serious tool shows each issue with a severity, a category or discipline, a link to the exact sheet location, a code or spec citation, assignment and comments, and export [S1][S5][S8][S21]. Most also have a human verify or approve each finding [S5][S21][S40]. Public peer repositories for this same hackathon already show evidence-linked findings, Critical/Major/Minor/Advisory grades, officer accept/reject and Excel export [S82–S85]. **We need to beat that baseline, not just match it.**
3. **The credible products split the work: AI extracts, rules decide, AI writes the explanation.** Archiboost uses rule-based software for deterministic logic and is built "not to guess" when information is missing [S9]. InspectMind runs constraint-based spatial checks over a callout graph [S14]. Trunk Tools builds perception, then a knowledge graph, then LLM agents [S19]. Civil 3D and OpenRoads use criteria tables plus expressions [S32][S33][S27]. We should copy this split. The LLM should never be the component that decides pass or fail.
4. **Vision-language models read drawing text well and drawing geometry badly.** In AECV-Bench, OCR and text QA on architectural/engineering drawings reached up to 0.95 accuracy, while symbol counting sat at 0.40–0.55 **[independent benchmark]** [S74]. On GADs, use VLMs to read labels, title blocks, span notes and chainages. Do not use them to measure or count.
5. **Recommended extraction stack (local, Windows, confidential):**
   - **Routing and evidence:** PyMuPDF for page triage, vector text with bounding boxes, and evidence crops.
   - **Tables:** Docling (MIT) for report and schedule tables, with page and bbox provenance.
   - **Scans:** PaddleOCR PP-OCR / PP-StructureV3 (Apache-2.0).
   - **Drawing crops:** Qwen3-VL-8B-Instruct (Apache-2.0) through Ollama.
   - **Hard tables, if a GPU is available:** PaddleOCR-VL (0.9B, Apache-2.0).

   Running a heavy parser on all of a 3,000-page DPR takes hours on CPU, so triage pages first. Details are in §4.
6. **Almost every accuracy number in this market is vendor-reported.** No AI plan-review vendor publishes precision or recall. On Hacker News, practitioners asked InspectMind for benchmarks and hallucination rates and got no formal answer [S14]. A small seeded-defect test on the sample DPR, reporting precision, recall and false positives per rule family, would directly support the 30-point Feasibility score.
7. **Store the IRC/MoRTH limits as editable data, as Civil 3D and OpenRoads do.** Civil 3D keeps its standards in an editable design-criteria file [S32]. OpenRoads keeps per-speed "design standards" (minimum radius, transition tables, tangent and arc limits, maximum deflection) [S27]. A versioned YAML "criteria pack" per code (IRC:73, IRC:38, IRC:SP:23, IRC:SP:84/87) lets NHAI update limits without changing code, which supports the 20-point Scalability & Sustainability score.
8. **Copy Solibri's severity model.** Solibri derives severity from the issue category or from how far a value deviates from the requirement, and lets users override it per rule [S22]. Map this to NHAI's Critical/Major/Minor/Advisory so that grades can be explained and reproduced, not left to an LLM.

---

## Product case cards

### 1. UpCodes — AI Plan Review
| Field | Detail |
|---|---|
| **Company · country** | UpCodes · USA (Austin, TX per press release) [S2] |
| **What it checks (PS map)** | Code review against local codes (ii). Plan-vs-spec coordination: missing, contradictory or inconsistent items (iii, iv). Cross-discipline conflicts across arch, structural, MEP and fire (iii). Custom firm checklists and constructability (ii). "Civil review" is listed as *coming soon* [S1] |
| **How it works** | Projects inherit jurisdiction, code year and building type. Users pick what to check against: codes, specs, firm standards or other disciplines. Only relevant pages are analysed. Revisions can be re-uploaded and re-run [S1][S3] |
| **Technology** | AI models combined with building-code and construction content libraries. Interprets geometry, scale, clearances and symbols [S2]. States it "has never used customer drawings, specs, or conversations to train AI models" [S1] |
| **Input format** | Drawing sets and specs uploaded to a project. Accepted file formats are not listed [S1] |
| **How findings are presented** | Labelled by severity (e.g., "Critical", "Moderate"). Sortable and filterable by severity, category and status. **Identical issues at multiple locations are grouped into one finding.** Each issue links to its drawing page and governing code or spec section. Supports comment, assign, ask Copilot inside an issue, named and dated revision history, an audit trail, and export of issues, statuses and comments [S1] |
| **Claimed results** | 1,300+ plan sets and 180,000+ potential issues. Average of 21 critical issues per plan. 46% of critical issues relate to life safety. Over $1M average estimated error cost per project **[vendor-reported]** [S2]. No precision or recall published. Describes itself as a "first-pass analysis" [S1][S2] |
| **Maturity / customers** | Launched in June (year not stated in release). Named adopters: DFW Airport, BDG Architects, Hereford Dooley [S2]. Pricing not public [S1] |
| **Transferability to NHAI** | **M.** The UX pattern transfers well: severity, grouping, page link, code clause, audit trail. The content does not: it is US-building-code centric and civil review is not yet available |
| **Sources** | [S1][S2][S3] |

### 2. Buildcheck
| Field | Detail |
|---|---|
| **Company · country** | Buildcheck · USA (Palo Alto/SF; reports differ) [S5] |
| **What it checks** | About 300+ automated checks in four groups [S4][S5]: *drawing health* such as missing tags or dimensions, sheet-index mismatches and broken detail references (iv); *2D clash detection* (iii); *omissions and logic rules* such as panel schedule vs single-line diagram (iii, iv); *spec ↔ drawing conflicts* (iii). Also revision "Diffs", code issues, and custom agents built from a contractor's QA/QC playbooks [S4][S6] |
| **How it works** | Computer vision on 2D PDFs reads components, geometry, dimensions and spatial relationships. Needs no BIM model or metadata. **In-house experts review every AI output and set its severity before delivery** [S4] |
| **Input format** | 2D PDF drawings and specs. Prior revisions are optional, for backcheck [S5] |
| **How findings are presented** | Ranked by severity, grouped to reduce duplicates, **marked up directly on the drawings** in a web dashboard, with exportable issue reports. Procore sync as coordination issues or draft RFIs (per third-party profile) [S5]. In Diffs, flags go into a log, and selecting a flag highlights the change on the sheet. Users dismiss or act on each flag. A customer notes that "plenty of changes … are not pertinent, so they just get dismissed" [S6] |
| **Claimed results** | 50%+ more relevant issues than manual review. 10–35x ROI. Turnaround of 2–14 days vs 6–8 weeks **[vendor-reported via third-party profile]** [S5]. No independent precision or recall [S5] |
| **Maturity / customers** | $5.9M seed (Dec 2025) [S5][S7] and $12M Series A (Oct 2026) [S4]. Customers include DPR Construction, EllisDon, Power, IMC and EMJ [S4], plus AvalonBay and BXP [S5]. Per-sheet pricing, not published [S5] |
| **Transferability to NHAI** | **M–H.** The check taxonomy (drawing health, omissions, logic rules, spec↔drawing, revision diffs) maps almost one-to-one onto PS iii/iv. Expert-in-the-loop review is the trust model NHAI wants |
| **Sources** | [S4][S5][S6][S7] |

### 3. Archiboost AI
| Field | Detail |
|---|---|
| **Company · country** | Archiboost AI · USA (San Francisco office) [S9] |
| **What it checks** | Full drawing sets for code risk, constructability, arch/structural/MEP conflicts, drawing↔spec discrepancies, and missing information likely to cause RFIs or permit comments (ii–iv). Separate code Q&A agent ("Rus") [S8] |
| **How it works** | Agentic engine: one agent reads drawings while another researches regulations. Agents can search, inspect images and calculate. **Rule-based software handles deterministic logic.** Designed not to guess when information is missing or the regulation is ambiguous [S9] |
| **Technology** | Multi-agent LLM plus tools plus rules. Models not disclosed [S8][S9] |
| **Input format** | Drawings, BIM models, specs, schedules, codes [S8] |
| **How findings are presented** | **Structured tickets tied to source sheets and views.** Each ticket gives the issue, the affected documents, supporting references and a suggested resolution. Code answers cite sources and keep code requirements separate from project criteria. **Export to Bluebeam** [S8] |
| **Claimed results** | 550,000+ sheets reviewed across $3.5B+ of projects **[vendor-reported]** [S8]. No accuracy figures [S9] |
| **Maturity / customers** | $6.2M pre-seed and seed (per headline cited in [S8]). Customers not named [S8] |
| **Transferability to NHAI** | **H (pattern).** The "issue → affected documents → references → suggested resolution" ticket is almost exactly NHAI's required observation format (PS v), and the "do not guess" stance fits NHAI's emphasis on reliability |
| **Sources** | [S8][S9] |

### 4. Document Crunch (Trimble)
| Field | Detail |
|---|---|
| **Company · country** | Document Crunch · USA (Atlanta). Trimble agreed to acquire it on 2 Apr 2026 [S12] |
| **What it checks** | Contract and spec risk, scope gaps, obligations, compliance with company standards, version correctness (iii, iv) [S10]. Drawing review indexes notes, allowances and scope language across sheets and checks drawings against contracts and specs, including sheet-index and missing-sheet checks. *This drawing-review detail comes from a search summary; the article itself returned 403* [S13] |
| **How it works** | "CrunchAI" reads documents with construction-domain understanding and "verifies findings before responding." Project-level platform since Jun 2026 [S10][S11] |
| **Input format** | Contracts, specs, drawings, addenda, flow-downs (PDF) [S11] |
| **How findings are presented** | **Every answer carries direct citations to the source document and clause** [S10]. Drafts redlines, notices and RFIs for review [S10] |
| **Claimed results** | 10,000+ customer projects. 80% reduction in contract review time (customer quote) **[vendor-reported]** [S10]. 75% faster reviews (case study) **[vendor-reported]** [S11] |
| **Maturity / customers** | 500+ contractors, including Balfour Beatty [S11] |
| **Transferability to NHAI** | **M.** Clause-level citation and "verify before responding" transfer directly. The focus is contract risk, not engineering design parameters |
| **Sources** | [S10][S11][S12][S13] |

### 5. InspectMind AI
| Field | Detail |
|---|---|
| **Company · country** | InspectMind AI · USA (YC W24, Peak XV seed) [S16][S17] |
| **What it checks** | Dimensions that do not reconcile across sheets, blocked clearances, missing fire/safety details, spec requirements absent from drawings, **callouts referencing non-existent details**, cross-discipline mismatches, and code triggers (ii–iv). Structural code items are flagged for a licensed engineer to review, not judged [S14][S16] |
| **How it works** | Multimodal OCR on rendered tiles, plus **reading of the vector geometry embedded in CAD-origin PDFs**, plus CAD layer data when present. Builds a **callout graph across the sheet set** and runs constraint-based spatial checks. Retrieval-augmented code interpretation. Works best on CAD PDFs; scans are harder [S14] |
| **Input format** | PDF, including plotted or scanned files, plus specs, schedules, jurisdiction and code edition [S15] |
| **How findings are presented** | Prioritised findings with **source evidence, sheet references, severity and suggested next steps**. Related conflicts are clustered into higher-order issues to cut noise. Exportable report [S14][S15] |
| **Claimed results** | "A few hundred" issues per typical project. Some finding types above 90% accuracy, but accuracy is "not super stable yet". No formal benchmark **[vendor-reported, founder comments on HN]** [S14]. $2M rework saved on a $100M project (anecdote) **[vendor-reported]** [S16] |
| **Maturity / customers** | Pay-as-you-go. "Standard starts at $49 for small sets" [S15]. Data on AWS, with an enterprise VPC option [S14] |
| **Transferability to NHAI** | **H (technique).** Vector-text extraction from CAD PDFs plus a cross-sheet reference graph is the right approach for GADs and plan-and-profile sheets, and needs no BIM |
| **Sources** | [S14][S15][S16][S17] |

### 6. Trunk Tools — Cortex
| Field | Detail |
|---|---|
| **Company · country** | Trunk Tools · USA (New York) [S18] |
| **What it checks** | Drawing review with change narratives (TrunkReview), submittal vs spec compliance gaps, RFI drafting, Q&A with cited sources (iii, iv) [S18][S19] |
| **How it works** | Three layers: **perception** (reads PDFs, drawings, scans), **ontology and knowledge graph** (a door links to its detail, spec and trade), then **LLM agents** [S19]. Bespoke models trained on 2D drawings [S18] |
| **Technology** | Argues against relying on general-purpose LLMs for symbol-heavy drawings. Ships an agent only at about 95% accuracy, measured against customer and expert ground truth plus LLM-as-judge **[vendor-reported]** [S19] |
| **Input format** | Drawings, specs, RFIs, submittals, schedules, change orders [S18] |
| **How findings are presented** | Click an object or symbol to see linked documents. Written change narratives. Visual overlay of additions and removals between versions [S18][S19] |
| **Claimed results** | 20-sheet bulletin reviewed in under 5 minutes. Submittal cycle time down 74% **[vendor-reported]** [S18]. Submittal cycles from 50–60 days to 10 **[vendor-reported]** [S19] |
| **Maturity / customers** | $40M round (2025) [S20]. Customers include Gilbane, Suffolk, HITT and DPR [S18] |
| **Transferability to NHAI** | **M.** The knowledge-graph idea (structure ID ↔ GAD sheet ↔ schedule row ↔ BOQ item) is exactly what PS iii needs. The product itself is US-contractor-workflow software |
| **Sources** | [S18][S19][S20] |

### 7. Nomic (AEC drawing review) — included as an extra
| Field | Detail |
|---|---|
| **Company · country** | Nomic · country not stated on product page [S21] |
| **What it checks** | Discipline checklists **including civil sheets**, cross-references, coordination, constructability, missing information, codes (380+ on request), firm standards, revision compare (ii–iv) [S21] |
| **Input format** | PDFs, or synced from Autodesk Forma, Procore, Fieldwire, **Bentley ProjectWise**, SharePoint [S21] |
| **How findings are presented** | Each finding is **"linked to the exact spot on the drawing"**, with summary, source check or code section, **severity and discipline tag**. Accepted findings push to Forma, Fieldwire or ProjectWise as issues or RFIs. **Exports: Bluebeam-ready PDF markups, Excel, JSON** [S21] |
| **Claimed results** | Aurecon reports +30% productivity **[vendor-reported]**. Each finding is verified before it reaches the review table [S21] |
| **Transferability to NHAI** | **M–H (pattern).** The finding schema and export trio (marked-up PDF, Excel, JSON) is a good template |
| **Sources** | [S21] |

### 8. Solibri (Nemetschek) — rule-based model checking
| Field | Detail |
|---|---|
| **Company · country** | Solibri · Finland (Nemetschek Group) [S26] |
| **What it checks** | Rule-template checks on IFC/BIM models: clashes, clearances, missing components, data quality, and IDS requirements. Point-cloud checks added in 2026 (ii, iii) [S22][S24][S26] |
| **How it works** | Deterministic rulesets built from parameterised rule templates. Rulesets are attached to roles [S22]. A beta AI assistant (Premium only) "does not change how Solibri's core checking engine works" [S25] |
| **Input format** | IFC / BIM, plus point clouds. **Not PDF** [S24] |
| **How findings are presented** | **Severity is computed automatically from the result category or from the size of the deviation from the requirement**, as Critical / Moderate / Low, with per-rule overrides. Each result is accepted or rejected. A summary shows counts per severity. Reports can be filtered by severity [S22]. Issues become presentation slides with a viewpoint, then **BCF** export. Round-trip statuses run Active → Resolved → Closed. On re-check, new issues are added and resolved ones are kept until closed [S23] |
| **Claimed results** | Deterministic engine, so no accuracy claims apply |
| **Maturity** | Long-established. Product line reorganised Apr 2026 [S26] |
| **Transferability to NHAI** | **H (workflow), L (input).** NHAI DPRs are PDFs, not IFC. The severity-from-deviation logic, accept/reject flow and re-check-on-resubmission flow are the best patterns to borrow |
| **Sources** | [S22][S23][S24][S25][S26] |

### 9. Bentley — OpenRoads Designer design standards, iTwin, Copilot
| Field | Detail |
|---|---|
| **Company · country** | Bentley Systems · USA |
| **What it checks** | Horizontal geometry against per-speed "Civil Geometry Design Standards" (ii) [S27]. Vertical standards with min/max slope and a K-table option (per search summary of Bentley docs) [S90] |
| **How it works** | See §3. A violation shows as an icon on the element; hover for a tooltip report; the same message appears in the **Civil Message Center** [S27] |
| **AI features** | Bentley Copilot in OpenRoads Designer 2026 is described as a **technology preview** (Jul 2026). It covers drawing-production automation and grading optimisation. iTwin and an MCP server act as the data layer [S30][S31]. GA status conflicts across sources [S30] |
| **Input format** | Native OpenRoads / iModel. Not PDF |
| **How findings are presented** | In-model icons, tooltips and a filterable message list [S27][S28] |
| **Transferability to NHAI** | **M.** Its check logic and standards-as-tables are worth replicating. It cannot review a consultant's PDF DPR |
| **Sources** | [S27]–[S31][S90] |

### 10. Autodesk — Civil 3D design criteria, Forma/ACC (AutoSpecs, Assistant, Civil Tools)
| Field | Detail |
|---|---|
| **Company · country** | Autodesk · USA |
| **What it checks** | *Civil 3D:* alignments and profiles against a design-criteria file and user-defined design checks (ii) [S32][S33]. *Forma/ACC:* sheet number and title extraction from multi-page PDFs, OCR of title blocks (i). AutoSpecs builds submittal logs from specs and flags potentially missing items (iv) [S38][S89]. Autodesk Assistant answers questions on specs and documents with referenceable answers [S38] |
| **How it works** | Criteria tables plus expression-based checks (§3). *Civil Tools for Autodesk Docs* (Feb 2025) adds **alignment stationing navigation, perpendicular sections and station-offset measurement** inside the cloud design-review viewer [S36]. Agentic Assistant roadmap includes "highlight areas that violate specified surface slope tolerances" (roadmap, not GA) [S37] |
| **Input format** | Civil 3D DWG / models. Forma accepts PDFs for sheets and specs |
| **How findings are presented** | Warning symbol on the violating sub-entity **and** next to the value in the grid. Tooltip says which standard was violated and how to fix it. Design-criteria report per station range showing "violates or meets" [S32]. ACC Issues use pushpins with statuses draft / open / pending / in_review / closed and a root-cause field [S39] |
| **Claimed results** | No accuracy claims. AutoSpecs "in minutes" **[vendor-reported]** [S38] |
| **Transferability to NHAI** | **M–H (logic).** The criteria-file structure and station-based navigation are directly reusable ideas |
| **Sources** | [S32]–[S39][S89] |

### 11. Procore — AI agents (Helix)
| Field | Detail |
|---|---|
| **Company · country** | Procore Technologies · USA |
| **What it checks** | Out-of-box agents: "Drawings and Specs Specialist" ("cross-check drawings against specs to catch conflicts and gaps"), "Drawing Analyst" (coordination issues, missing details), Deep Search with citations, and agents for Submittal Review, RFI drafting and Bid Analyst (iii, iv) [S40] |
| **How findings are presented** | Drafts only: "You review, adjust, and approve every RFI draft, submittal review…". Contract Review flags conflicts "directly within the document" [S40] |
| **Maturity** | Agent Builder is no longer available for new activations. New custom agents require an Enterprise package [S41][S40] |
| **Transferability to NHAI** | **L–M.** The pattern is useful (AI drafts, a human approves), but the product is tied to the Procore platform |
| **Sources** | [S40][S41] |

### 12. Bluebeam Max (Nemetschek) — included as an extra
| Field | Detail |
|---|---|
| **What it checks** | *Smart Review* scans documents for design issues, scope gaps and discrepancies. *Smart Overlay* detects changes across phases, disciplines and scales (iii, iv) [S42] |
| **How findings are presented** | AI-generated markups, dashboards and trackable issues [S42]. Revu's Markups List has statuses Accepted / Rejected / Completed / Cancelled / None and CSV/XML/PDF summary export [S43] |
| **Transferability** | **M.** Bluebeam is the de facto markup format reviewers already use. Exporting our findings as PDF annotations lets officers open them in Revu or any PDF viewer |
| **Sources** | [S42][S43] |

### 13. Kreo (AI takeoff)
| Field | Detail |
|---|---|
| **Company · country** | Kreo Software · UK (London) [S45] |
| **What it checks** | Not a review tool. It does AI quantity takeoff (Auto Measure, Auto Count) and the "Caddie" agent builds BoQs and estimates. Relevant to PS i (BOQ quantity cross-checks) [S44] |
| **Input format** | PDF, CAD, images, with AI scale detection [S44] |
| **Outputs** | Excel/CSV, annotated PDF, IFC [S44] |
| **Claimed results** | Auto Measure 3.0 at 94% outline accuracy on busy plans **[vendor-reported]** [S44] |
| **Pricing** | $100 (no AI) / $175 (AI) / $250 per user per month, annual billing [S44] |
| **Transferability** | **L–M.** Independent re-measurement of BOQ quantities from drawings is out of scope for 3 days. Quantity *consistency* checks (BOQ vs schedule vs report) are feasible without takeoff |
| **Sources** | [S44][S45] |

*Nyfty:* targeted searches returned no information on this company, so it is not covered.

### 14. Indian landscape
| Product | What it is | PS map | Evidence | Transferability |
|---|---|---|---|---|
| **NHAI AI Cell (in-house)**: *Margsarthi* assistant and *Technical Schedule Analyzer* | Margsarthi (launched Apr 2026) answers questions from circulars, codes and approved documents, **linking each response to source documents**. It reports 50,000+ queries from ~1,100 users **[vendor-reported]**. The Analyzer compares **Schedule B and C** quantities and specs against IRC, MoRTH and NHAI norms. "AI-assisted drawing reviews" is in development. Tools are meant to "assist rather than replace decision-making" [S47][S48] | i–iv | Secondary press only (Construction World; Indian Express via summary) | **Critical context.** Position our prototype as a complement that covers drawings and GADs plus cross-document evidence, not a rival to Schedule B/C checks |
| **Tagbin Brixx** (Gurugram) | Began as an **AI-based DPR system for MoDoNER under the IndiaAI Mission** (work order Mar 2026): validation and compliance checks, cost comparison against government benchmarks, BoQ and cost-abstract generation. Now a prompt-to-design platform. $10M raised Dec 2025 [S46] | i, ii, iv | Press interview **[vendor-reported]** | M. Closest Indian analogue. It shows government appetite for AI DPR validation |
| **DesignDrafter** (Digital Draftsman Engg.) | BOQ takeoff and code-compliance and clash checks for Indian EPC contractors. Inputs DWG, PDF, Revit, IFC. Outputs Excel BOQ and clash reports [S49] | i, iii | Vendor page; no accuracy figure | L. Buildings and MEP |
| **Deepsa AI** (Hyderabad) | Drawing-to-BOQ with IS 1200 deductions. Claims "96%+ AI BOQ generation accuracy" **[vendor-reported, no method]** [S50] | i | Vendor page | L–M |

Note: Indian "AI DPR" tools such as Onsite AI use DPR to mean *Daily Progress Report*. Filter these out when searching.

### 15. Peer prototypes on public GitHub (same hackathon)
These are not commercial products, but judges will see similar submissions.
- **DPR Drishti:** FastAPI + SQLite. Observations link to the source page or cell and stay "Pending officer review". Seeded test found 8 of 9 planted issue groups [S82].
- **NHAI-Dpr-Validation:** 9 rule suites (chainage math, structure-span reconciliation, Schedule-D alignment, Excel formula integrity). Gemini on Vertex. Verbatim-quote verification. CSV/XLSX/JSON exports [S83].
- **PRAMAAN:** local Ollama qwen2.5:7b. PyMuPDF with bbox and openpyxl with cells. 32 rule families. Mutation-testing benchmark. Critical/Major/Minor/Advisory grades. 3-D twin [S84].
- **DPR Saarthi:** Flask + React with Gemini. 4-level approval. **Drawing geometry not interpreted** [S85].

**Implication:** drawing/GAD understanding with visual evidence, revision re-check, and measured precision/recall are where we can still stand out.

---

## Highway design-check logic in road design software

### How Civil 3D does it
- **Design criteria file (XML, editable)** [S32]:
  - Alignments: *minimum radius by design speed*, *superelevation rate by radius* (tables keyed by e-max), *attainment method*, and *minimum transition length by radius*.
  - Profiles (road files): **minimum K tables by design speed** for stopping, overtaking and headlight sight distance [S32][S35].
- **Design checks** cover rules the tables cannot express. They are written as expressions, for example `IF({Design Speed}>=50, Length>=310, 1)`, and grouped into *design check sets* applied to an alignment [S33][S34]. Autodesk's examples include radius by speed band and tangent length by speed band [S33].
- **Known gap:** compound transition length is **not** validated by the criteria file and needs a custom check [S32].
- **How a violation is shown:**
  - A **warning symbol on the offending sub-entity in the drawing and beside the violated value** in the entities grid.
  - The tooltip states *which standard was violated and how to correct it*.
  - A **design-criteria report** lists, per station range, whether each element "violates or meets" the criteria [S32].
  - For profiles, the remedy is to adjust K, or the curve length and tangent grades, until the minimum is met [S35].

### How OpenRoads Designer does it
- **A design standard per design speed** holds [S27]:
  - Speed, default radius, and **minimum radius** ("values lower than this radius will cause a warning")
  - Transition type: a table of default and minimum transition lengths by radius, or the AASHTO 2004 equation with a user-set C value
  - Min/max arc length and min/max tangent length
  - **Maximum deflection** where two tangents meet without a curve
  - Tangency (kink) checks
- **Vertical standards** add min/max slope and a K-table option (per search summary of Bentley docs) [S90].
- The minimum radius depends on the e-max chosen. A Bentley forum answer cites the AASHTO table for 75 mph at e = 6% [S29].
- **Display:** an icon on the element, a hover tooltip "report of the error", and a **Civil Message Center** list filterable to errors or warnings [S27][S28]. Training material frames the fix as either changing the design or seeking a **design exception** [S28].

### Replicating this on parameters extracted from PDFs (proposal)
1. **Criteria pack as data.** Write one YAML file per code (e.g., `irc_73.yaml`, `irc_38.yaml`, `irc_sp_23.yaml`, `irc_sp_84.yaml`). Each row holds: parameter, design-speed band, terrain, desirable value, absolute value, unit, clause, and code edition. This mirrors Civil 3D's criteria file and OpenRoads' speed table. The *values* must come from the codes research stream. Our scan of IRC:73 on law.resource.org was image-only and could not be parsed [S88].
2. **Parameter register.** Extract every design parameter with full provenance: doc, page, bbox, quote, value, unit, and source type (report / schedule / drawing / BOQ). Parameters include design speed, terrain, curve radius, superelevation, transition length, grades, vertical-curve length/K, carriageway and shoulder widths, and ROW.
3. **Check types to implement:**
   - **Threshold checks**, as in Civil 3D tables. Examples: R ≥ R_min(V, terrain, e_max); grade ≤ ruling/limiting; K or L ≥ requirement from SSD.
   - **Formula checks**, as in Civil 3D design-check expressions. Example: required superelevation from the standard IRC formulation e = V²/225R capped at e_max, and minimum radius from V²/[127(e+f)]. *The formulae and coefficients must be confirmed against the current IRC text before the demo.*
   - **Consistency checks**, which no road software does across documents. Examples: the same curve's radius in the report vs the plan-and-profile drawing vs the alignment schedule; design speed declared in the report vs schedule vs drawing title block.
   - **Completeness checks.** Example: a curve exists but has no transition length or superelevation stated.
4. **Display like Civil 3D.** Show the value, the limit, the warning chip, a tooltip ("violates IRC:xx cl. y.z; desirable ≥ …; absolute ≥ …; fix by …"), and a per-chainage "violates / meets" report.
5. **Grade severity like Solibri,** from the size of the deviation [S22]. For example: below the absolute minimum → **Critical**; between absolute and desirable → **Major**; parameter missing or ambiguous → **Minor**; meets the requirement but no justification is quoted where a deviation was declared → **Advisory**. This last case is the OpenRoads "design exception" idea. Make these mappings editable per rule.

---

## Document-AI building blocks

### Comparison table
| Tool | Local / cloud | Licence | Windows | Table-quality evidence (2025–26) | Speed evidence | Fit: DPR tables / BOQ | Fit: drawings (GAD) |
|---|---|---|---|---|---|---|---|
| **PyMuPDF / PyMuPDF4LLM** | Local CPU | **AGPL-3.0 or commercial** (Artifex) [S66] | Yes | `find_tables()` for ruled tables. PyMuPDF4LLM 1.28 upgraded table extraction [S67]. LLM-judge table score 5.25/10 **[independent benchmark]** [S54] | ~30 s per 100 pages on CPU, fastest tested **[independent benchmark]** [S54] | Good for digital ruled tables; weak on complex merges | **Best for vector GADs**: exact words with coordinates for evidence boxes |
| **Docling** (IBM / LF AI) | Local CPU/GPU | **MIT** code [S57]. TableFormer weights CDLA-Permissive-2.0 [S91]; Granite-Docling Apache-2.0 [S59] | Yes (x86_64/arm64) [S57] | Not in OmniDocBench v1.5/v1.6 end-to-end tables or the 21-parser study. Vendor benchmark: table-cell accuracy 0.606 vs LlamaParse 0.522 **[vendor-reported by Unstructured]** [S56] | 3.1 s/page average on 8-thread x86 CPU; 0.49 s on L4 GPU **[vendor-reported, Docling authors]** [S58] | **Strong default.** Provenance (page, bbox) per item; DOCX/XLSX/PDF input [S57] | Weak alone; use for title-block text only |
| **Marker** (Datalab) | Local | GPL code plus RAIL weights. Free commercial use only under $5M revenue/funding [S64] | Yes | OmniDocBench v1.5 table TEDS 57.88; v1.6 65.77 **[public benchmark]** [S53][S52] | — | Weaker on tables | Low |
| **MinerU 4.x** (OpenDataLab) | Local CPU/GPU | "MinerU Open Source License", Apache-2.0-based with extra conditions [S60] | **CPU inference on Windows** in default install [S60] | MinerU2.5-Pro TEDS 93.42 (v1.6). Pipeline 81.88 **[public benchmark; maintainer also builds MinerU]** [S52]. LLM-judge 6.49/10 for MinerU2.5 **[independent benchmark]** [S54] | — | Strong. Check licence conditions | Medium |
| **PaddleOCR PP-OCRv5/v6, PP-StructureV3** | Local CPU/GPU | **Apache-2.0** [S61] | Yes [S61] | PP-StructureV3 TEDS 81.68 (v1.5) **[public benchmark]** [S53]. Gives table cell coordinates [S61] | OpenVINO CPU speed-ups claimed **[vendor-reported]** [S61] | **Best scanned-page OCR option on CPU** | OCR of raster drawings |
| **PaddleOCR-VL 1.5–1.8 (0.9B)** | Local GPU | **Apache-2.0** [S62] | GPU path. CPU not supported per PaddleX 3.4 docs [S63] | v1.6 overall 97.43 / TEDS 96.63 (1.8) **[public benchmark]** [S52]. Cross-page table merging [S61] | Benchmarked on A100 [S62] | **Top open model for hard tables** if a GPU exists | Medium |
| **Unstructured (OSS)** | Local | Apache (per PyPI classifier) [S68] | Yes | hi_res strategy needed for tables. Defaults vary by version [S68] | hi_res can be ~20x slower than fast [S68] | Medium | Low |
| **LlamaParse** | Cloud | Commercial (credits) [S80] | n/a | ParseBench: LlamaParse Agentic 84.9% overall **[vendor-affiliated benchmark]** [S55] | — | Good, but **cloud means confidentiality risk** | Medium |
| **Azure Document Intelligence (Layout v4)** | Cloud, or **disconnected container** (request form + commitment plan; Layout needs 8 cores / 16 GB) [S77] | Commercial | Docker | Does not support nested tables (known issue) [S78] | — | Good on forms and tables | Low–Medium |
| **Google Document AI Layout Parser** | Cloud | Commercial, ~$10 per 1,000 pages [S79] | n/a | — | — | Good, but cloud | Low |
| **AWS Textract** | Cloud (Mumbai region) | Commercial. Tables $0.015/page at 2021 pricing [S81] | n/a | — | — | Good, but cloud | Low |
| **Qwen3-VL (2B–235B)** | Local via Ollama (≥0.12.7) [S70] | **Apache-2.0** [S69] | Yes (Ollama) | Qwen3-VL-235B TEDS 83.07 (v1.6) **[public benchmark]** [S52]. **Best information-extraction F1 (0.911) on AEC drawings** in a 2026 study **[independent benchmark]** [S75] | 8B/4B recommended for documents. Keep quantisation ≥Q4 (guides) [S70] | Fallback for odd tables | **Best local choice for reading drawing crops** |
| **Qwen2.5-VL-72B** | Local (large GPU) | Mixed by size (not re-verified) | — | v1.5 TEDS 82.15 **[public benchmark]** [S53]. Applied to bridge-drawing title blocks (EC3 2026; full text not accessible) [S87] | — | — | Superseded by Qwen3-VL |
| **olmOCR 2 (7B)** | Local GPU ≥12 GB, Linux/Docker [S71] | Apache-2.0 code [S71] | Not documented | olmOCR-Bench 82.4 (self-reported) [S71]. LLM-judge 4.05/10 on tables **[independent benchmark]** [S54] | "<$200 per million pages" **[vendor-reported]** [S71] | Poor on tables | Low |
| **Florence-2 (0.23/0.77B)** | Local | **MIT** [S73] | Yes | No table support stated [S73]. Fine-tuned for GD&T in literature | Fast, small | No | Region OCR / detection only |
| **GOT-OCR2.0** | Local | Apache tag, but repo says research-use only, data CC BY-NC [S72] | — | LLM-judge 5.13/10 **[independent benchmark]** [S54] | ~20 min per 100 pages on GPU [S54] | Avoid (licence) | Low |
| **dots.ocr / DeepSeek-OCR 2 / Chandra** | Local GPU | Not verified (Chandra weights: modified OpenRAIL-M, under $2M threshold) [S65] | — | dots.ocr TEDS 87.18; DeepSeek-OCR 2 83.89 (v1.6) [S52]. LLM-judge: dots.ocr 8.73, Chandra 8.43, DeepSeek-OCR 5.75 **[independent benchmark]** [S54] | dots.ocr ~20 min; DeepSeek-OCR ~4 min; Chandra ~4 h per 100 pages [S54] | Good (dots.ocr) | Low–Medium |

**How to read the benchmarks:**
- **OmniDocBench** is maintained by OpenDataLab, which also builds MinerU [S52]. Treat it as a public benchmark, not a neutral one.
- The **21-parser, 451-table study** (Mar/Jun 2026) is the most independent table evidence [S54]:
  - Gemini 3 Pro/Flash scored highest (9.55 / 9.50).
  - Small local models scored well: LightOnOCR-2-1B 9.08, dots.ocr 8.73.
  - Rule-based tools lagged.
  - LLM-as-judge correlated far better with human ratings (r = 0.93) than TEDS (0.68) did.
  - Its tables are synthetic, not engineering tables. **No benchmark covers IRC-style schedules, BOQs or GADs.** We must test on the sample package ourselves.

### Recommended local stack (Windows, confidential, 3-day build)
| Stage | Tool | Why |
|---|---|---|
| 0. Ingest and triage (every page) | **PyMuPDF**: classify each page (text layer? vector-drawing density? landscape title block?), extract words with bbox, render PNG crops for evidence | ~30 s per 100 pages on CPU [S54]. Gives exact coordinates for highlight boxes. AGPL is acceptable for a prototype; for production, buy a licence or swap to a permissive renderer [S66] |
| 1. Report and schedule tables | **Docling** (standard pipeline, TableFormer), only on pages triaged as "table". Keep `prov.page_no` and `bbox` | MIT; runs on Windows CPU; provenance supports PS v evidence [S57]. At ~3 s per page on CPU [S58], running it on every page of a 3,000-page DPR would take about 2.5 h, so triage matters |
| 1b. Excel BOQ and estimates | **openpyxl / pandas**, keeping `sheet!cell` refs and formulas | Cell-level evidence and formula-integrity checks |
| 2. Scanned pages | **PaddleOCR PP-OCRv5/PP-StructureV3** on CPU (or Docling's OCR option) | Apache-2.0, Windows [S61] |
| 3. Drawings (GAD, plan and profile, TCS) | Vector text plus regex from PyMuPDF for chainages, span arrangements, levels and title block. Fall back to **Qwen3-VL-8B-Instruct via Ollama** on *cropped regions* with a JSON schema; it must return the verbatim string read. Where a text layer exists, numbers are verified against it | VLMs read text well but count and measure poorly [S74]. Qwen3-VL led information extraction on AEC drawings [S75]. A YOLO + Donut title-block pipeline reached only F1 0.533 **[independent]** [S76], so verification against the text layer is essential. Apache-2.0 [S69] |
| 3b. Hard tables, GPU only | **PaddleOCR-VL-1.5+** (GPU on Windows, or WSL) | Best open table scores [S52]. CPU unsupported per PaddleX docs [S63] |
| 4. Rules | Pure-Python rule engine over the parameter register plus YAML criteria packs | Deterministic, explainable, testable |
| 5. LLM drafting | Local text LLM via Ollama behind `llm_service` (provider switch). Temperature 0, JSON schema. Drafts only the observation wording and suggested action from rule output | Confidential data stays on the machine. Keeps the LLM out of pass/fail decisions |

Avoid for this build: cloud parsers (LlamaParse, Azure, Google, AWS) on confidential data unless NHAI approves; olmOCR (Linux, ≥12 GB GPU, weak on tables) [S71][S54]; GOT-OCR2.0 (licence) [S72].

---

## UI/UX patterns to borrow

**1. Three-pane reviewer layout.** This combines patterns from Buildcheck, Nomic, UpCodes, Civil 3D and Solibri.
- **Left pane: observation register.**
  - Severity chips with counts (Critical/Major/Minor/Advisory), as in Solibri's per-severity summary [S22].
  - Filters by severity, category (geometry, structures, chainage, quantities, completeness), document and status [S1].
  - **Grouping of identical findings across locations** ("Curve radius below desirable at 7 curves") [S1], and clustering of related conflicts [S14].
- **Centre pane: page viewer.**
  - Opens the cited page and draws a **highlight box from the stored bbox**, as Buildcheck marks issues on drawings and Nomic links to "the exact spot" [S5][S21].
  - For cross-document findings, show **two pages side by side** (e.g., report p. 112 vs GAD sheet 14), each with its own box.
- **Right pane: evidence card.**
  - Extracted value vs required value.
  - Code clause, with the clause text quoted.
  - Verbatim source quote.
  - Rule ID.
  - Suggested action.
  - Tooltip-style explanation of "which standard is violated and how to correct it", as in Civil 3D [S32].

**2. Chainage-strip navigation.** Autodesk added station navigation and station-offset measurement to cloud review for civil models [S36]. Our version: a horizontal chainage bar for the corridor, showing structures and curves from each source (report, schedule, GAD) as separate lanes, with observations pinned by chainage. Mismatches then show up visually as lanes that do not line up.

**3. Status workflow with mandatory officer action.**
- Bluebeam uses Accepted / Rejected / Completed / Cancelled [S43]. ACC uses draft / open / pending / in_review / closed [S39]. Solibri and BCF use Active → Resolved → Closed [S23].
- Proposed NHAI flow:
  - **AI-proposed (pending officer review)**
  - → Accepted / Modified (re-graded) / Rejected (reason required)
  - → Issued to consultant
  - → Resolved by consultant
  - → Verified and closed on resubmission
- This follows Procore's "you review, adjust, and approve" stance [S40] and Buildcheck's expert verification [S4].

**4. Re-check on resubmission.** Solibri re-runs checks, adds new issues and keeps resolved ones until they are verified as closed [S23]. Buildcheck Diffs and Bluebeam Smart Overlay highlight what changed between revisions [S6][S42]. For NHAI's multi-stage DPR submissions, we should show "closed / still open / new" per observation.

**5. An explicit "insufficient evidence" outcome.** Archiboost's engine is built not to guess when information is missing [S9]. Make "cannot verify, parameter not found" a first-class Minor or Advisory finding, rather than letting the LLM fill the gap.

**6. Three exports.**
- **Excel register**, like Bluebeam CSV summaries and Nomic Excel [S43][S21].
- **Annotated PDF** with highlight boxes, Bluebeam-ready like Nomic's export [S21].
- **JSON whose fields map onto the BCF 3.0 Topic schema**: Guid, TopicType, TopicStatus, Title, Priority, Labels, DueDate, AssignedTo, Stage, Description, plus DocumentReferences, Comments and Viewpoint snapshot [S51]. BCF is designed for 3D models, but reusing its field names signals interoperability to judges.

**7. A trust panel.** Show the rule ID, the extraction method (vector text / OCR / VLM), the confidence, and a "how this was checked" note. UpCodes calls its output a "first-pass analysis" and makes no training use of customer data [S1]; NHAI expects the same posture [S47].

---

## Gaps / could not verify

- **Accuracy:** no vendor in §2 publishes precision or recall. All product accuracy figures are vendor-reported.
- **Pricing:** not public for UpCodes, Buildcheck (per-sheet), Archiboost, Nomic, Document Crunch, Bluebeam Max or Procore agents.
- **Document Crunch drawing review:** the details come from a search summary only, because engineering.com returned 403 [S13]. The release date is unknown.
- **Docling:** not in OmniDocBench v1.5/v1.6 end-to-end tables or in the 21-parser study. Its 2026 table quality on engineering tables is untested. The Docling speed figures are the authors' own, from Jan 2025.
- **Licences not verified:** dots.ocr, DeepSeek-OCR and Qwen2.5-VL per-size licences. The Marker "GPL" label comes from Datalab's on-prem table [S64]. The MinerU licence's extra conditions were not read in full [S60].
- **OpenRoads vertical/K-value warnings:** the Bentley help pages were partly unreadable, and the vertical-standards detail comes from search summaries [S28][S90]. The exact Civil 3D K-violation symbol behaviour comes from 2015 help [S35].
- **Bentley Copilot:** GA status conflicts across sources (preview vs GA) [S30][S31].
- **IRC values:** the IRC:73 scan could not be parsed [S88]. The IRC formulae quoted in §3 must be confirmed by the codes research stream.
- **NHAI AI Cell tools:** known only from secondary press. No primary NHAI release was found [S47][S48].
- **EC3 2026 Qwen2.5-VL bridge-drawing paper:** full text was blocked [S87].
- **Nyfty:** no information found.
- **Kreo founding year:** sources conflict (2016–2018) [S45].
- **AWS Textract pricing:** the figure is from 2021 [S81].
- **Peer repositories:** may have changed after the original 7 Dec deadline [S82–S85].

---

## Sources

*"Accessed" = read on 9 Dec 2026. Dates are publication dates where known.*

1. UpCodes — Plan Review feature page. https://cms-v2.up.codes/features/plan-review (accessed 2026-12-09)
2. UpCodes press release via Construction Dive, "UpCodes AI reviews 1,300+ plan sets…". https://www.constructiondive.com/press-release/20261013-upcodes-ai-reviews-1300-plan-sets-identifying-more-than-180000-potenti/ (2026-10-13)
3. UpCodes — AI-native plan review. https://cms-v2.up.codes/a/ai-native-plan-review (accessed 2026-12-09)
4. AEC Magazine — "Buildcheck raises $12m in Series A". https://aecmag.com/construction/buildcheck-raises-12m-in-series-a/ (2026-10-07)
5. Data Driven AEC — Buildcheck AI tool profile. https://datadrivenaec.com/tools/buildcheck-ai (accessed 2026-12-09)
6. Construction Dive — Novo Construction uses Buildcheck Diffs. https://www.constructiondive.com/news/novo-construction-buildcheck-drawing-diffs-ai/826758/ (2026-08-05)
7. ENR — Buildcheck raises $5.9M. https://enr.com/articles/62124-design-review-platform-buildcheck-raises-59m-to-boost-construction-ai-tools (c. Dec 2025; via search)
8. aec+tech — "Archiboost AI is rethinking…". https://www.aecplustech.com/blog/archiboost-ai-is-rethinking-how-aec-teams-handle-code-knowledge-and-qa-qc (2026-11-18)
9. TechNode Global — "Building AI that AEC professionals can trust" (Archiboost). https://technode.global/2026/09/11/building-ai-that-aec-professionals-can-trust-ian-ku-the-engineering-behind-archiboost-ai/ (2026-09-11)
10. Trimble News — Document Crunch project-level AI risk intelligence platform. https://news.trimble.com/2026-06-09-Document-Crunch-Launches-Constructions-First-Project-Level-AI-Risk-Intelligence-Platform (2026-06-09)
11. Trimble — Document Crunch product page. https://www.trimble.com/en/products/document-crunch (accessed 2026-12-09)
12. Trimble News — Trimble to acquire Document Crunch. https://news.trimble.com/2026-04-02-Trimble-to-Acquire-Document-Crunch-to-Add-AI-Powered-Risk-Management-and-Document-Compliance-to-Trimble-Construction-One-Project-Delivery-Ecosystem?asPDF=1 (2026-04-02)
13. engineering.com — "Document Crunch adds AI review for construction drawings". https://www.engineering.com/document-crunch-adds-ai-review-for-construction-drawings/ (undated; 403, search summary only)
14. Launch HN: InspectMind (YC W24). https://hn.svelte.dev/item/46219386 (c. Dec 2025)
15. InspectMind — AI drawing checker. https://www.inspectmind.ai/ai-drawing-checker (accessed 2026-12-09)
16. Y Combinator — InspectMind launch. https://www.ycombinator.com/launches/OtS-inspectmind-ai-the-ai-checker-agent-for-construction (accessed 2026-12-09)
17. Peak XV — InspectMind. https://www.peakxv.com/companies/inspectmind (accessed 2026-12-09)
18. Amerisurv — "Trunk Tools launches Cortex…". https://amerisurv.com/2026/06/17/trunk-tools-launches-cortex-to-tackle-constructions-hardest-ai-problem-drawings/ (2026-06-17)
19. VentureBeat — Trunk Tools stack. https://venturebeat.com/orchestration/trunk-tools-stack-cut-document-review-from-60-days-to-10-by-ditching-general-purpose-models (2026-07-04)
20. ENR — Trunk Tools nets $40M. https://www.enr.com/articles/61084-trunk-tools-nets-40m-in-funding-round-led-by-insight-partners (2025)
21. Nomic — Automated drawing review. https://www.nomic.ai/use-cases/automated-drawing-review (accessed 2026-12-09)
22. Solibri — Understanding the severity levels of checking results. https://www.solibri.com/learn/understanding-the-severity-levels-of-checking-results (accessed 2026-12-09)
23. Solibri — SMC workflow with BCF. https://www.solibri.com/learn/smc-workflow-with-bcf (accessed 2026-12-09)
24. Solibri — Release notes June 2026. https://www.solibri.com/articles/solibri-release-notes-june-2026 (2026-06)
25. Solibri — AI-powered assistant. https://www.solibri.com/solutions/bim-quality-assurance/solibri-ai-powered-assistant (accessed 2026-12-09)
26. Solibri — Introducing the next evolution of Solibri. https://www.solibri.com/articles/introducing-the-next-evolution-of-solibri (2026-04-13)
27. Bentley Docs — OpenRoads Designer: Civil Geometry Design Standards. https://docs.bentley.com/LiveContent/web/OpenRoads%20Designer-v2024.0.2/Help/en/topics/405971/GUID-361B45F6-7BCA-857E-D2C9-53B81FC259E3.html (v2024.0.2; accessed 2026-12-09)
28. Michigan Tech CTT — ORD Lesson 3 (Design Standards toolbar, Civil Message Center). https://ctt.mtu.edu/sites/default/files/inline-files/hands_on_activities_for_transportation_engineering/ORD-Lesson%203_Final%20Jan%202025.pdf (Jan 2025; search summary, PDF 404 on fetch)
29. Bentley Communities — Min vs default radius thread. https://communities.bentley.com/products/road___site_design/f/geopak-inroads-mx-openroads-forum/178242/min-versus-default-radius---horizontal-geometry/517749 (search summary)
30. Tresca — Bentley Copilot status. https://tresca.app/assistants/bentley-copilot/ (2026-07)
31. Manila Times — "Infrastructure AI drives automated engineering shift at Bentley". https://www.manilatimes.net/2026/07/04/business/science-technology/infrastructure-ai-drives-automated-engineering-shift-at-bentley-systems/2374651 (2026-07-04)
32. Autodesk Help — Civil 3D: About Criteria-Based Alignment Design. https://help.autodesk.com/cloudhelp/2024/ENG/Civil3D-UserGuide/files/GUID-888F1041-0B17-464B-BBAC-4472FAB8F8D1.htm (2024 help; accessed 2026-12-09)
33. Autodesk Help — Civil 3D: Alignment Design Check Examples. https://help.autodesk.com/cloudhelp/2024/ENG/Civil3D-UserGuide/files/GUID-19E70E00-7672-40DA-86E1-349CF1025D88.htm (2024 help)
34. Autodesk Help — Civil 3D 2026 tutorial: Working with Design Checks. https://help.autodesk.com/cloudhelp/2026/ENG/Civil3D-Tutorials/files/GUID-18AF0EFE-37DA-4B04-B663-7BC6B4A5CCF3.htm (2026 help)
35. Autodesk Help — Civil 3D: criteria-based profile design (K values). https://help.autodesk.com/cloudhelp/2015/ENU/Civil3D-UserGuide/files/GUID-FFE978DE-6282-4D40-8C16-7A1D6288D7A1.htm (2015 help)
36. Autodesk Blog — Introducing Civil Tools for Autodesk Docs. https://www.autodesk.com/blogs/aec/2025/02/20/introducing-civil-tools-for-autodesk-docs-transforming-infrastructure-design-review/ (2025-02-20)
37. Autodesk Blog — Agentic AI developments for Autodesk Assistant in Civil 3D. https://www.autodesk.com/blogs/aec/2025/11/17/agentic-ai-developments-for-autodesk-assistant-in-civil-3d/ (2025-11-17)
38. Autodesk Construction — AI for construction. https://construction.autodesk.com/workflows/artificial-intelligence-construction/ (accessed 2026-12-09)
39. Autodesk Platform Services — ACC Issues API (GET issues). https://aps.autodesk.com/en/docs/acc/v1/reference/http/issues-issues-GET (accessed 2026-12-09)
40. Procore — AI Agent Library. https://www.procore.com/ai/agents (accessed 2026-12-09)
41. Procore Support — Agent Builder (project). https://v2.support.procore.com/product-manuals/agent-builder-project (accessed 2026-12-09)
42. Bluebeam Blog — Bluebeam Max for builders. https://blog.bluebeam.com/bluebeam-max-for-builders/ (2026-05-20)
43. Bluebeam Support — Markups List (Revu 20). https://support.bluebeam.com/online-help/revu20/Content/RevuHelp/Menus/Window/Panels/Markups/Markups-List--MTV.htm (accessed 2026-12-09)
44. Kreo — homepage and pricing. https://kreo.net ; https://www.kreo.net/pricing (accessed 2026-12-09)
45. Kreo — About us. https://kreo.net/about-us (accessed 2026-12-09)
46. YourStory — Tagbin Brixx AI building-design platform. https://yourstory.com/2026/08/tagbin-brixx-ai-building-design-bim-platform (2026-08-14)
47. Construction World — "NHAI uses in-house AI to flag highway project issues". https://www.constructionworld.in/transport-infrastructure/highways-and-roads-infrastructure/nhai-uses-in-house-ai-to-flag-highway-project-issues/93482 (2026-06-26)
48. SuperKalam current affairs (summary of Indian Express p.14) — "In-house system to flag faults in highway project reports". https://superkalam.com/current-affairs/19-06-2026/in-house-system-to-flag-faults-in-highway-project-reports-pg14-40373b6c-35d2-49f1-923e-0d20989278d4 (2026-06-19)
49. DesignDrafter — Contractors solution. https://designdrafter.com/contractors-solution/ (accessed 2026-12-09)
50. Deepsa AI — homepage. https://deepsaai.com/ (accessed 2026-12-09)
51. buildingSMART — BCF-XML 3.0 documentation. https://github.com/buildingSMART/BCF-XML/tree/release_3_0/Documentation (accessed 2026-12-09)
52. OpenDataLab — OmniDocBench (v1.6_full leaderboard, updated 2026-12-07). https://github.com/opendatalab/OmniDocBench (accessed 2026-12-09)
53. OpenDataLab — OmniDocBench v1.5 leaderboard. https://github.com/opendatalab/OmniDocBench/tree/v1_5 (accessed 2026-12-09)
54. arXiv 2603.18652 — Table extraction benchmark of 21 PDF parsers (451 tables; LLM-as-judge). https://arxiv.org/html/2603.18652v2 (v1 2026-03-19; v2 2026-06-01)
55. arXiv 2604.08538 — ParseBench. https://arxiv.org/abs/2604.08538 (2026-04-09/13)
56. Unstructured — Benchmarks. https://unstructured.io/benchmarks (updated 2026-03-31)
57. Docling — GitHub README. https://github.com/docling-project/docling (accessed 2026-12-09)
58. arXiv 2501.17887 — Docling: An Efficient Open-Source Toolkit… https://arxiv.org/html/2501.17887v1 (2025-01)
59. The Next Web — IBM Granite Docling V2. https://thenextweb.com/news/ibm-granite-docling-v2-open-document-conversion-models (c. 2026-11/12)
60. OpenDataLab — MinerU GitHub. https://github.com/opendatalab/MinerU (accessed 2026-12-09)
61. PaddlePaddle — PaddleOCR GitHub. https://github.com/PaddlePaddle/PaddleOCR (accessed 2026-12-09)
62. Hugging Face — PaddleOCR-VL-1.5 model card. https://huggingface.co/PaddlePaddle/PaddleOCR-VL-1.5 (2026-01-29)
63. PaddleX 3.4 docs — PaddleOCR-VL pipeline. https://paddlepaddle.github.io/PaddleX/3.4/en/pipeline_usage/tutorials/ocr_pipelines/PaddleOCR-VL.html (accessed 2026-12-09)
64. Datalab docs — On-prem overview (licence thresholds). https://documentation.datalab.to/docs/on-prem/overview (accessed 2026-12-09)
65. Datalab — Chandra GitHub. https://github.com/datalab-to/chandra (accessed 2026-12-09)
66. Artifex — Licensing. https://artifex.com/licensing (accessed 2026-12-09)
67. Artifex Blog — Enhanced table extraction in PyMuPDF4LLM 1.28. https://artifex.com/blog/enhanced-table-extraction-in-pymupdf4llm-1-28 (accessed 2026-12-09)
68. Unstructured docs — Table extraction from PDF. https://docs.unstructured.io/examplecode/codesamples/apioss/table-extraction-from-pdf (accessed 2026-12-09)
69. Hugging Face — Qwen3-VL-8B-Instruct. https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct (accessed 2026-12-09)
70. Ollama — qwen3-vl library. https://ollama.com/library/qwen3-vl (accessed 2026-12-09)
71. AllenAI — olmOCR GitHub. https://github.com/allenai/olmocr (v0.4.0, 2025-10-21)
72. GOT-OCR2.0 — HF model card / repo mirror. https://huggingface.co/stepfun-ai/GOT-OCR2_0 ; https://gitee.com/oo/GOT-OCR2.0 (accessed 2026-12-09)
73. Hugging Face — Florence-2-large. https://huggingface.co/microsoft/Florence-2-large (accessed 2026-12-09)
74. arXiv 2601.04819 — AECV-Bench. https://arxiv.org/abs/2601.04819 (2026-01-08)
75. arXiv 2607.18997 — Benchmarking DL approaches for AEC drawing layout detection and information extraction. https://arxiv.org/abs/2607.18997 (2026-07-21)
76. arXiv 2510.21862 — Multi-stage hybrid framework for multi-view engineering drawings (title-block F1 0.533; search summary). https://arxiv.org/pdf/2510.21862 (2025-10)
77. Microsoft Learn — Document Intelligence disconnected containers. https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/containers/disconnected (updated 2026-10-19)
78. Microsoft Learn — Document Intelligence known issues (nested tables). https://learn.microsoft.com/azure/ai-services/document-intelligence/reference/known-issues (entry c. 2026-06)
79. Google Cloud — Document AI pricing. https://cloud.google.com/document-ai/pricing (accessed 2026-12-09)
80. LlamaIndex — LlamaParse pricing. https://developers.llamaindex.ai/llamaparse/general/pricing/ (accessed 2026-12-09)
81. AWS — Textract reduced pricing incl. Mumbai. https://aws.amazon.com/about-aws/whats-new/2021/08/amazon-textract-reduced-pricing-analyzedocument-detectdocumenttext-region-expansion (2021-08)
82. GitHub — DPR Drishti. https://github.com/kumarshubham20/DPR-Drishti (accessed 2026-12-09)
83. GitHub — NHAI-Dpr-Validation. https://github.com/physicsisawesome7/NHAI-Dpr-Validation (accessed 2026-12-09)
84. GitHub — PRAMAAN (Rishit1105/NHAI). https://github.com/Rishit1105/NHAI (accessed 2026-12-09)
85. GitHub — DPR Saarthi. https://github.com/Arya202004/dpr-saarthi (accessed 2026-12-09)
86. Civils.ai — Plan compliance (not carded; civil-focused AI document search and compliance checking). https://civils.ai/ai-for-construction-plan-compliance (accessed 2026-12-09)
87. EC3 2026 paper 252 — Qwen2.5-VL title-block extraction on bridge drawings. https://ec-3.org/wp-content/uploads/2026/08/EC32026_252.pdf (2026-08; full text blocked)
88. IRC:73-1990 scan, law.resource.org. https://law.resource.org/pub/in/bis/irc/irc.gov.in.073.1990.pdf (image-only; not parsed)
89. Autodesk Help — About ACC AutoSpecs. https://help.autodesk.com/cloudhelp/ENG/Docs-About-ACC/files/about-acc/About_Autodesk_Construction_Cloud_AutoSpecs.html (accessed 2026-12-09)
90. Bentley Docs — OpenRoads Designer Standards (Civil Standards tab, vertical K table; search summary). https://docs.bentley.com/LiveContent/web/OpenRoads%20Designer-v2024.0.2/Help/en/topics/243631/GUID-AEEBB996-FC2A-D3A2-7E24-E4F7FD682A9B.html (v2024.0.2; accessed 2026-12-09)
91. Hugging Face — docling-project/docling-models (TableFormer weights licence). https://huggingface.co/docling-project/docling-models (accessed 2026-12-09)
