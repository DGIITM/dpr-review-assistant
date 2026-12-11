# 01: Problem evidence. Why DPR review matters and what goes wrong

Agent A, research compiled 9 Dec 2026. Tags: **[independent]** = audit, government, court or peer-reviewed; **[vendor/press-reported]** = media, vendor or self-reported (including GitHub READMEs and LinkedIn). Bracketed numbers such as [1] refer to the Sources list. Figures marked "our arithmetic" are simple ratios of two sourced numbers; nothing has been estimated.

---

## Key takeaways for our solution

- **Five failure modes recur across 20 years of CAG audits, and all are machine-checkable.** The audits from 2005, 2014, 2023 and 2025 [4][3][1][5], together with PAC 2025 [6], keep finding the same problems: (a) quantity and estimate errors in BOQs; (b) structures omitted from scope (VUPs, PUPs, RE walls, service roads); (c) the DPR not matching the contract schedules (chainage, lengths, ROW coordinates, provisions missing from the Concession Agreement); (d) design parameters not matching site data (CBR, MSA, geotech); and (e) missing standard GADs and NOCs. We should build our rule families around these and cite the CAG paragraph for each one in the concept note.
- **The best quantified hooks:**
  - CAG 2014: Rs 662.53 cr of Rs 856.80 cr of positive change of scope (CoS) in NHAI PPP projects was due to deficient DPRs or feasibility reports, i.e. 77% (our arithmetic) [3].
  - CAG 2023: Rs 725.16 cr of CoS recommended in 22 of 66 sampled Bharatmala projects because consultants and NHAI did not review site conditions properly [1].
  - Individual DPR errors in CAG samples typically cost tens of crores, for example:
    - Rs 17.52 cr of extra land from a ROW-coordinate mismatch;
    - Rs 42 cr of over-estimation from a wrong CBR;
    - Rs 79.45 cr + Rs 10.89 cr of de-scoped ROBs;
    - Rs 327.33 cr of CoS on Pune–Satara, where DPR provisions were missing from the Concession Agreement [1][3][5].
- **The root cause is review capacity as much as consultant quality.**
  - NHAI's own Works Manual says in-house detailed examination of DPRs "may not be feasible" and that scrutiny looks for "glaring mistakes" [10].
  - In 35 of 46 sampled projects, the tender was floated before appraisal [1].
  - The PAC says NHAI's role is "limited to formal approvals" [6].
  - The DPR Cell has about 40 people [9].
  - Since Feb 2024, a DPR report is **deemed approved** if the client does not comment in time [16].
  - We should pitch the tool as making full-coverage review possible inside the deemed-approval window.
- **Speak MoRTH's own metrics.**
  - The DPR consultant rating gives its top quality KPI (20 of 100 marks) to cumulative CoS as a percentage of contract price. Other KPIs cover RoW variation, utility-shifting variation and cost against the normative cost [11][13].
  - The consultancy contract imposes a penalty of 4% of contract value when design-driven CoS exceeds 10% of project cost [15].
  - Works Manual checklist item (u) asks whether "Drawings, BOQ and Technical Specifications are compatible" [10].
  - Each observation we raise should map to one of these.
- **The official 8-stage DPR checklist only checks presence** (Yes/No/NA). Stage 5 (Technical Schedules) has 5 line items [11]. Checking content across documents (schedule against drawing, BOQ and design chapter) is not covered by the checklist, the Datalake workflow (PDF upload, then verify, then approve with a digital signature) [17], or anything public about the Technical Schedule Analyzer, which covers Schedules B and C only, per secondary press [20][21].
- **Nothing public describes NHAI doing drawing, GAD or BOQ-arithmetic review.** This is our clearest gap. MoRTH's model DPR RFP already requires machine-readable deliverables: CSV/XLSX tables, DXF/DWG/DGN drawings, LandXML and shapefiles. They appear in the 2024 RFP, were re-issued with the Sept 2026 amendment, and must be hosted online until COD [11][14]. That gives a credible scalability story: parse structured data first and fall back to OCR only when needed.
- **Competition is crowded and similar.** At least 20 public GitHub repos for Hackathon 8.0 were created between 28 Nov and 8 Dec 2026. Almost all are "deterministic rules + evidence link + severity", several claim 100% recall on errors they planted themselves, and only a few attempt drawings (mostly OCR or DXF text). Our differentiators should be:
  - real GAD and plan-profile reconciliation against Schedules A to D;
  - BOQ duplicate and arithmetic checks at 100% coverage;
  - a rupee-risk estimate per observation, anchored to CAG precedents;
  - evaluation on held-out errors, not self-planted ones.
- **Two framing cautions:**
  - Do **not** say poor DPRs caused Bharatmala's jump in civil cost from Rs 13.98 to Rs 23.89 cr/km. MoRTH attributes about Rs 1.7 lakh cr of the increase to deliberate upgrades in lanes and access control [1].
  - Under EPC/HAM, the contractor or concessionaire redoes the detailed design [1][6]. The real value of DPR review lies in scope, quantities, estimates, land, utilities and schedules (the contract basis), and in safety.

---

## Ranked DPR pain points (India)

The ranking weighs (1) how often each failure appears in primary audits, (2) the size of its quantified cost or time impact, and (3) how far a document-review tool can catch it before tender.

| # | Pain point | Evidence (quote or figure) | Impact (cost/time) | PS area | Source |
|---|---|---|---|---|---|
| 1 | **Omitted structures and scope items** (VUP, PUP, culverts, RE walls, service roads), found only during execution | **CAG 2023:** "in 22 sample projects, change of scope amounting to Rs 725.16 crore has been recommended out of which… Rs 423.81 crore was approved… in 19 projects". Cause: "Improper review of the existing site condition by DPR consultant/NHAI".<br>**Chakeri–Allahabad:** PUPs and RE walls "missing in the DPR".<br>**Shahbad–Thol (Delhi HC):** culverts specified where underpasses were needed, and service roads omitted.<br>**PAC 2025:** structures "added only after repeated demands… indicating systemic oversight". | Rs 725.16 cr recommended / Rs 423.81 cr approved [independent]. Chakeri–Allahabad CoS Rs 68.65 cr. Chittor–Mallavaram CoS Rs 49.10 cr. Shahbad–Thol CoS Rs 25.86 cr on a Rs 684 cr project | iv, iii | [1] paras 5.3.2, 5.4.1.8; [31]; [6] Rec. 3 |
| 2 | **Quantity and cost-estimate errors** (unrealistic quantities, out-of-date SoR, wrong scope estimate), which change bid outcomes | **CAG 2005:**<br>• executed cost exceeded awarded cost by 12.26% to 86.82% in 9 stretches;<br>• earthwork in excavation varied by up to 6,449%, and embankment in one stretch by 1,08,150%;<br>• "Had NHAI estimated quantities realistically it would have awarded the work to L-2 bidder";<br>• bituminous quantity per km varied up to 12.8×, an extra Rs 260.98 cr.<br>**CAG 2023:** 9 Delhi–Vadodara packages were estimated on old SoR although updated SoR existed.<br>**Bareilly–Sitapur:** estimate of Rs 767.89 cr against an Authority Engineer proposal of Rs 1,378.81 cr. | Bid ranking changed (Rs 3.75 cr lost in one case). Delhi–Vadodara L-1 bids showed as +0.98% to +16.45% over the stale estimate, but −3.88% to +5.55% against the updated SoR [independent] | i, iv | [4] ch. 3, para 5.4; [1] paras 5.4.1.2, 5.3.2.8 |
| 3 | **DPR not consistent with contract schedules and site** (provisions dropped from the CA/schedules; chainage, length and ROW coordinate errors) | **CAG 2014:** Rs 334.73 cr of CoS "Due to DPR proposal not included in CA" (Pune–Satara alone: Rs 327.33 cr).<br>**CAG 2025:** EPC contractor built to Schedule A coordinates while land was acquired along a different line, a "mismatch of 5 to 25 meters along the entire length" (31 km).<br>**CAG 2023 examples:**<br>• end chainage left a 433 m gap to NH-11;<br>• a further 417 m was needed because the DPR consultant "wrong[ly] estimat[ed]… road length";<br>• bridge taken as 0.240 km where the river is 2.340 km wide;<br>• 0.9 km of the "4 km road" was actually a bridge. | Rs 334.73 cr CoS (2 projects). Rs 17.52 cr of extra land plus idle land. Rs 6.59 cr CoS plus extra land acquisition. Bridge de-scoped and re-tendered, breaking connectivity [independent] | iii, iv | [3] para 5.9; [5] para 8.4; [1] paras 5.3.2.2, 5.3.2.4, 5.3.2.9, 5.4.1.4 |
| 4 | **Design parameters not matching site or investigation data** (CBR, MSA, geotech), leading to over-design or failure | **CAG 2023, Khajuwala–Poogal–Bap:** DPR assumed CBR 8% where actual CBR was 19–29%, so DBM of 85 mm was built at 60 mm, "over-estimation of project civil cost by around Rs 42 crore".<br>**Tumkur–Shivamogga:** CBR 8% vs 10%.<br>**Dwarka Expressway:** designed for 20 MSA against 60 MSA for Delhi–Meerut.<br>**PAC 2025 (NH-66, Kooriyad):** Ministry admitted "design parameters were wrongly assumed"; "initial DPR did not reflect actual ground conditions". | Rs 42 cr over-estimate on one project. The savings go to the contractor ("more reasonable bids could have been received"). Slope failures and collapse on NH-66, with debarments [independent] | ii | [1] paras 3.5.2.2 (Dwarka), 5.3.2.2, 5.3.2.6; [6] paras 82–83, Rec. 4 |
| 5 | **Missing standard designs, GADs and third-party NOCs** | **Koida–Rajamunda:** "NHAI erroneously approved DPR with two ROBs… with six lane bow string girders. However, no RDSO approved general arrangement drawings for six lane… were available".<br>**IGNP canal bridge:** 40 m span designed without the canal authority's NOC; 55 m was required. | Negative CoS of Rs 79.45 cr + Rs 10.89 cr. Level crossing retained at Roxy. Progress 82.93% in Mar 2022 against a May 2020 completion date [independent] | ii, iv (GAD) | [1] paras 5.3.2.5, 5.3.2.2 |
| 6 | **Utility-shifting, land and tree estimates far off** | **CAG 2014:** in 71 of the projects reviewed, actual against DPR/FR utility-shifting cost varied by 2.34% to 2,831.43%, and by more than 100% in 34 of them.<br>**CAG 2005:** wrong land area on the LA map caused a 4-month delay; tree-count discrepancy cost Rs 1.08 cr; sub-soil discrepancy caused 6 months' delay and Rs 1.75 cr.<br>MoRTH now penalises this through the rating KPIs and graded PBG penalties. | Very large variance in pass-through costs; delays of 4 to 12 months per stretch [independent] | iv, i | [3] para 5.10; [4] para 3.2; [13][14] |
| 7 | **Appraisal skipped or too thin** (the capacity gap) | **CAG 2023:**<br>• 35 of 46 sampled NHAI projects were appraised only after the tender was floated;<br>• approval came 7 to 404 days after the NIT;<br>• "nothing was available on record to indicate that penal action was taken" against erring DPR consultants.<br>**Works Manual:** "Considering the lean and thin structure… it may not be feasible to carry out in-house detailed examination".<br>**PAC:** NHAI's role is "limited to formal approvals". | This is the systemic enabler of rows 1–6. Approval timelines are compressed by the deemed-approval rule [independent] | v (all) | [1] paras 5.3.1.1, 5.3.2; [10] 3.10.1.2; [6]; [16] |
| 8 | **Wrong traffic forecasts**, leading to unviable toll plazas or structures and mispriced premia | **Munabao–Tanot:** 3 toll plazas, 3 LVUPs and a flyover de-scoped (Rs 20.20 cr).<br>**Hapur–Moradabad:** premium estimated at Rs 97.77 cr/yr; Rs 31.50 cr/yr accepted (about 68% lower), justified by the DPR consultant's traffic and WPI assumptions. | Wasted design and BOQ provisions; revenue risk [independent] | ii (weaker fit for document review) | [1] paras 5.3.2.1, 5.4.1.3 |
| 9 | **Safety deficiencies in DPR design** (ministerial claim, not quantified) | **Gadkari, Mar 2025:** "those who make DPRs in which there are thousands of mistakes are responsible (for deaths)".<br>**Gadkari, Aug 2026:** "5 lakh accidents… 1.8 lakh deaths, and all have problem of defective DPR".<br>**Gadkari, Jan 2024:** "not a single highways project that does not have black spots". | Not quantified. The causal claim is rhetorical [vendor/press-reported] | ii, v | [28][30][27] |

**Policy and enforcement context.** These show that the ministry treats DPR quality as a priority. They are mostly [independent] government documents unless marked.

- **Minister.** Gadkari, Jan 2024: "I am worried about the poor quality of DPRs prepared by consultants"; he added that "no good work had been done in preparation of DPRs" over 10 years [27, press]. Jul 2025: "In India, quality of DPRs prepared by consultancy firms is not good… We have started rating consultants" [29, press].
- **Consultant rating and RFP.**
  - MoRTH rating circulars of 29.09.2025 and 21.01.2026: ratings apply from 01.11.2025 and feed into the scoring of DPR consultancy bids [12][13][14].
  - The model RFP (09.02.2024) contains "Appendix VII: DPR Checklist for 8 stages" (Inception, Feasibility, LA & Clearances I, DPR, Technical Schedules, LA & Clearances II, Award determination, Land possession), with separate sheets for pavements and structures [11].
- **Penalties in consultancy contracts** [15]:
  - 4% of contract value when CoS above 10% of project cost arises from design deficiencies;
  - 0.5–2% for survey, geotech or traffic inaccuracies;
  - "structural designs found to be unsafe or grossly over…" (penalty clause truncated in source);
  - total recovery capped at **15% of the consultancy fee**, a small sum next to the CoS amounts above.
- **Debarment policy.** NHAI Policy Circular 97/12 (2012) provides for a warning, debarment of under 12 months, or debarment of 1–5 years [32].
- **Enforcement in court:**
  - SA Infrastructure: 3-month debarment and Rs 20 lakh penalty for DPR defects; upheld in writ, appeal dismissed on 23 Aug 2024 [31].
  - Sai Consulting: 2-year debarment set aside on 11 Aug 2026 [32].
  - A 2024 petition challenged a Rs 3.06 lakh penalty with 2-year debarment [33, search excerpt].
  - Secon: 6-month debarment plus Rs 8.57 lakh [34, search excerpt].
- **Downstream disputes.**
  - 2019 Lok Sabha reply: more than 300 arbitration cases with claims of Rs 78,653 cr; "damages due to Change in Scope" is among the main reasons [35, press report of reply].
  - Aug 2023 reply: contractor claims of about Rs 1,18,717 cr [35, search excerpt of eparlib].

---

## What NHAI already has

| Asset | What it does (per sources) | What's missing / not evidenced publicly | Sources |
|---|---|---|---|
| **Technical Schedule Analyzer (TSA)** | Part of an in-house AI system deployed by June 2026 that "review[s] detailed project reports, identif[ies] errors and inconsistencies and flag[s] deviations from prescribed technical standards". TSA "reviews DPR Schedules B and C, the technical annexures that define a project's physical scope". Reportedly trained on NHAI circulars, IRC codes and MoRTH policy. The wider system reportedly surfaces "lessons from past arbitration and project delays" and detects defects from uploaded photos. Officials use it now; access for consultants and contractors is planned [vendor/press-reported] | • No official NHAI/PIB release found.<br>• Not evidenced: Schedules A (site, ROW coordinates) and D (specifications); drawings and GADs; BOQ and cost arithmetic; reconciliation of chainages across DPR volumes; published accuracy.<br>• **Drawing review "in development": could not verify.** None of the accessible sources mention it; the original TOI article was not accessible. | [20] (4 Dec 2026), [21] (19 Jun 2026), [22] (18 Jun 2026), [23] |
| **Margsarthi** | Chat assistant over "technical codes, circulars and guidelines" for officials. A Times of India repost headline says "flags defects, contradictions and dispute risks" and "cuts… processing time from… days to… minutes" [press]. An AI Cell member reports an internal AI Tools Portal, "5000+ internal queries" in 3 days, answers with citations, and live dashboards from the data lake [self-reported]. Reported to be built on open-source LibreChat (IndiaFOSS 2026) [press, search excerpt] | A Q&A and retrieval tool, not structured validation with severity and a suggested action. The hackathon brief explicitly asks for more than "a general-purpose document chatbot alone". | [20][23][24][25] |
| **Data Lake / Datalake 3.0** | Since 12 Jun 2020: cloud project management, and "All project documentation, contractual decisions and approvals are now being done through portal only"; claims to "forecast the delays, likely disputes" [independent: PIB]. The DPR deliverable module: the consultant uploads a PDF for each stage (plus a shapefile for the final alignment, and traffic templates); the PIU verifies and downloads; the RO approves with a DSC [independent: NHAI SOP, undated]. Datalake 3.0 integrates Infracon, RAMS, iRAD, ATMS, Bhoomirashi, e-Procurement, Parivesh and PM Gati Shakti. NSV data has been uploaded since Oct 2025 | A **workflow and repository, with no automated content checks** on DPR deliverables. It is the natural integration point: our tool could run on each DPR stage upload before the RO approves. | [18] (12 Jun 2020), [17], [19] (upd. 23 Jun 2025), [26] (22 Oct 2025) |
| **DPR Cell** (NHAI HQ) | Set up 27 Jun 2024. Around 40 professionals (principal DPR experts plus specialists in road safety, traffic, LA, bridges, tunnels, geotech and forest). Remit: uniform review, finalising parameters "as per IRC", studying bid documents and technical schedules, and cost estimates. CAG Recommendation 18 (2023) asked for exactly this cell | Human capacity only. The PS itself says review is "sample-based" and depends on the officer. No public throughput figures; no national count of DPRs under preparation was found. | [9]; [1] Rec. 18 |
| **MoRTH policy levers** | Model DPR RFP with the 8-stage checklist (2024), revised 29.09.2025 and amended 02.09.2026. Consultant rating (CoS % is the top KPI). Deemed approval (Feb 2024). Penalty and debarment clauses. **Digital deliverables required** (2024 RFP; re-issued Sept 2026) (CSV/XLSX tables; .dxf/.dwg/.dgn; LandXML; .shp; online hosting until COD) | The checklist is Yes/No/NA presence checks. The rating is backward-looking (it scores CoS after award). None of it validates content before approval. | [11][12][13][14][16] |

---

## Prior and competing work

**Previous NHAI hackathons.** Hackathon 8.0 appears to be the first edition focused on DPRs; this is based on public listings, which may be incomplete.

| Edition | Problem | Entries | Source |
|---|---|---|---|
| Hackathon 4.0 (2026 results) | Street lighting automation | 137 entries | [37] |
| 2025 hackathon (announced 4 Jul 2025) | Real-time visualisation of NSV reports | 42 entries | [37] |
| 6th edition (2026) | Retroreflectivity measurement | not found | [37] |
| 7.0 (May–Jun 2026) | Offline face recognition and liveness for Datalake 3.0 | not found | [37] |

No winners list was found for 7.0. All of these are [vendor/press-reported] listings or NHAI result PDFs.

**GitHub.** At least 20 public repos target this problem statement. All were created between 28 Nov and 8 Dec 2026 and had 0 stars when we checked on 9 Dec 2026 (GitHub API) [38]. All of the following claims are self-reported.

- **PRAMAAN** (Rishit1105/NHAI):
  - 32 deterministic rule families: technical 12, schedule 10, completeness 7, cost 3;
  - provenance down to page bounding box or sheet cell; clause library covering IRC:73, IRC:SP:84 and IRC:37;
  - Ollama only for explanations; XGBoost overrun model; a 3-D digital twin;
  - **no GAD analysis**; 9 of its 10 DPRs are synthetic.
- **DPR Sentinel** (psywarrior1998): 39 rules; claims "100%" parameter and finding recall on its own QA suite; OCR fallback for scanned drawings.
- **DPR-AuditAI / NIRIKSHAK** (ajinkyachalke008):
  - ezdxf/DXF and PaddleOCR; resolves document revisions;
  - a "Ground Truth F1 1.00" badge;
  - its CAD rule falls back to manual review for raster or large PDFs.
- **Nhai-reports** (Zeeshan3h3):
  - the most serious drawing work found: plan-and-profile parsing, box culverts on drawings checked against Schedule B, and evidence crops;
  - but "profile grades vs curve report" is "not run yet";
  - recall measured on errors it planted itself.
- **Others:** DPR Pariksha (XDecoder12, Tesseract OCR on drawings), DPR-Guardian (ezdxf, OpenCV, LangGraph), TRACER-NH, nirikshak ("no LLM in the verdict path"), DPR Saarthi (two repos), DRISHTI, DPR-Drishti, dpr-sentinel-v5, nhai-dpr-guard (two repos).
- **Implication:** evidence-linked, severity-graded, deterministic checking with an officer in the loop is now **table stakes**. Nobody publicly shows independent evaluation, rupee impact per finding, or robust reading of GAD and cross-section geometry.

**Indian startups.** We found **no Indian startup doing DPR review AI**. The nearest are road-condition and safety computer-vision tools: AiSPRY "Drishti" (IRC/MoRTH safety audits from video), HanuAI, and RoadVision AI (IRC:82-compatible pavement assessment) [39, vendor].

**Global analogues** (buildings only, not highways) [39, vendor/press-reported]:
- InspectMind (YC W24): drawing and spec plan checker; claims $2M of rework saved on a $100M project.
- Buildcheck: $12M Series A.
- Trunk Tools, Structured AI, Document Crunch.
- UpCodes AI Plan Review (13 Oct 2026): 1,300+ plan sets, 180,000+ potential issues, an average of 21 critical issues per set; "no accuracy or precision metrics are reported".

---

## Global evidence on design-error-driven overruns

| # | Statistic | Context / caveat | Tag | Source (date) |
|---|---|---|---|---|
| G1 | Road projects: **average cost overrun of 20.4%** (n=167, SD 29.9). About 9 in 10 transport projects overrun, and estimates have "not improved" over 70 years | Baseline overrun; does not isolate the cause | [independent] | Flyvbjerg, Holm & Buhl, *Transport Reviews* 23(1), 2003 [40] |
| G2 | Quality deviations averaged **12.4% of total project cost**. **Design** deviations (changes, errors, omissions) were **78% of deviations by number and 79% by cost** | 9 fast-track industrial projects, not roads | [independent] | Burati, Farrington & Ledbetter, *J. Constr. Eng. Mgmt* 118(1), 1992 [41] |
| G3 | TxDOT, 842 highway projects (2016–2020, $3.1B low-bid award): **40% of projects and 30% of change orders had a PS&E (design) error or omission**, worth **$23.6M of $116M (20%)** of change-order value. The engineer's estimate was within ±10% of the low bid in only 42–53% of projects, against the FHWA goal of 50% | Design E&O change orders come to about 0.8% of award value (our arithmetic): frequent, but individually small | [independent] | TxDOT Internal Audit, Jul 2021 [42] |
| G4 | TxDOT over 11 years: **31% of all change orders** (about **$45M/yr**) relate to design errors and omissions | Highway agency data; TRB conference paper | [independent] | Jalili, Ford & Morgan, TRB 95th Annual Meeting, Jan 2016 [43] |
| G5 | 115 civil-infrastructure projects: **mean total rework cost about 10% of contract value**. Rework is significantly correlated with cost and schedule growth | Survey-based; the 10% comes from an abstract fragment (another source cites 10.29%) | [independent] | Love et al., *J. Constr. Eng. Mgmt* 136(3), 2010 [44] |
| G6 | ADB-financed rural roads, Nepal: in **4 of 6 civil works contracts**, variation orders for "additional works, increases in the quantity of materials, and adjustment of inadequate BOQ requirements" raised contract prices by **4.9% to 14.9%**, and every one of the four needed an extension of time | Attributed to project preparation that "was not thorough" | [independent] | ADB OAI Project Procurement-Related Review, Loan 2685-NEP, Oct 2014 [45] |
| G7 | ADB, Sri Lanka transport: "Most road projects suffered cost overruns, due in part to delays, as detailed design work could not be carried out in a timely manner" | Qualitative; quote taken from a search excerpt, page not opened | [independent] | ADB IED evaluation via OECD DEReC [46] |

---

## Gaps / could not verify

- **NHAI AI tools.**
  - No official NHAI or PIB release on the TSA or Margsarthi was found.
  - The TOI original (articleshow/131838573) could not be accessed.
  - Whether **drawing review is listed as "in development"** is **unverified**: none of the accessible sources mention it.
  - Accounts differ on whether consultants and contractors already have access or only will later [20][21][22].
- **The "Rs 200–300 crore cost variation from faulty DPRs" attributed to Gadkari** appears only in a coaching-site write-up [21]. No primary source was found, so do not cite it.
- **No portfolio-wide share of CoS due to DPR errors after 2014.** The 77% figure covers 23 of 94 PPP projects in the 2014 audit; the Bharatmala figure covers 22 of 66 sampled projects.
- **Counter-evidence to note.**
  - Official delay and overrun diagnoses name land acquisition, clearances, disputes and contractor performance, not DPR quality. Per the Standing Committee (2023), via PRS: road cost escalation of Rs 20,778 cr, 5.4% over a sanctioned Rs 3,82,180 cr [7]. The Committee on Estimates (2024) noted delays in 189 projects due to land acquisition, via PRS [8].
  - Bharatmala's per-km escalation is mostly policy-driven: +Rs 1 lakh cr for higher lane configurations and +Rs 70,000 cr for access control, per MoRTH's reply quoted by CAG [1].
  - CAG's DPR findings are case-based, from a sample, not statistical.
- **Parliament material not retrieved.**
  - Rajya Sabha answers on DPR consultants (e.g. PQ 11 Dec 2024, Unstarred 1851) redirected and could not be read, so the **number of consultants penalised or debarred is unknown**.
  - The Committee on Estimates (2024, Report 33) and PAC 144th Report (17th Lok Sabha) PDFs were unreachable.
  - The ThePrint "house panel recommends CAG audit of consultants" article, which reportedly says 32 consultants prepared DPRs without adequate consultation, has an unverified date and committee [36].
- **Not located.** MoRTH's "policy guidelines for penal action on defaulting consultants", mentioned at the CAG exit conference in May 2022, was not found. The Delhi HC judgment cites NHAI Circulars 97/12 (17.04.2012) and 186/2015 instead [32].
- **Not confirmed.** Whether the 29.09.2025 revised RFP keeps the 8-stage checklist; only its table of contents was read, which shows "Section 14: Responsibility for Accuracy of Project Documents".
- **Not reviewed.** CAG Report No. 12 of 2024 (NHAI, Commercial), which PAC cites, was not reviewed.
- **No data on the size of the DPR pipeline** (number of DPRs or km under preparation), so review workload cannot be quantified.
- **Timing figures not opened.** MoRTH's planning benchmark ("DPR 10 months, scrutiny 2 months") and the exact per-report comment periods behind deemed approval come from search excerpts; the PDFs were not opened [16].
- **Press release typo.** The CAG press release calls the Bharatmala audit "Report No.19 of 2022"; the report itself and the CAG portal say No. 19 of 2023 [1][2].

---

## Sources

1. CAG, Report No. 19 of 2023, *Performance Audit on Implementation of Phase-I of Bharatmala Pariyojana*, MoRTH. Tabled 10 Aug 2023. https://cag.gov.in/en/audit-report/details/119177 ; full text https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2023/Report-No.-19-of-203--Bharatmala-English-064d5db7bc63c20.06754442.pdf (paras 3.5, 4.1, 5.1, 5.3, 5.4; Rec. 18–20)
2. CAG press release on Report No. 19, 10 Aug 2023. https://cag.gov.in/uploads/PressRelease/PR-PR-PRESS-RELEASE-ON-AUDIT-REPORT-NO-19-ENGLISH-064d5b601ef3ed6-18810489-064e83c8ccceda2-92720020.pdf
3. CAG, Report No. 36 of 2014, *PPP Projects in NHAI*. Tabled 23 Dec 2014. https://cag.gov.in/en/audit-report/details/1017 ; ch. 5 https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2013/Union_Performance_Commercial_PPP_Projects_Ministry_Road_Transport_Highways_36_2014_chapter_8.pdf (paras 5.4, 5.9, 5.10)
4. CAG, Report No. 7 of 2005 (PSUs), NHAI / NHDP Phase-I, 2005. https://cag.gov.in/uploads/old_reports/union/union_performance/2004_2005/Commercial/Report_no_7/3-NHAI-Report.pdf (ch. 3, para 5.4)
5. CAG, Report No. 18 of 2025, Union Govt (Commercial) Compliance Audit, para 8.4 (Sanchore–Santalpur). Tabled 15 Dec 2025 per CAG portal. https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2025/English-Report-No.-14-08-2025_signed-06940fc3c5ab018.06543958.pdf ; https://cag.gov.in/en/audit-report/details/123567
6. Public Accounts Committee (2025-26), 33rd Report, 18th Lok Sabha, MoRTH. Presented 12 Aug 2025. https://sansad.in/getFile/lsscommittee/Public%20Accounts/18_Public_Accounts_33.pdf?source=loksabhadocs (paras 66, 82–83; Rec. 2–4)
7. PRS, *Demand for Grants 2025-26 Analysis: Road Transport and Highways*, 20 Feb 2025. https://prsindia.org/files/budget/budget_parliament/2025/DFG_Analysis_2025-26_Road_Transport_and_Highways.pdf
8. PRS, *Demand for Grants 2026-27 Analysis: Road Transport and Highways*, 19 Feb 2026. https://prsindia.org/files/budget/budget_parliament/2026/DfG_Analysis_2026-27-Road.pdf
9. NHAI press release, "NHAI Sets Up Dedicated Cell to Review DPR", 27 Jun 2024. https://nhai.gov.in/nhai/sites/default/files/2024-06/Press_Release_27-06-2024.pdf (also PIB PRID 2029088)
10. NHAI Works Manual 2006, para 3.10 (scrutiny and acceptance of FS/DPR). https://nhai.gov.in/nhai/sites/default/files/2023-06/NHAI_Works_Manual_2006.pdf
11. MoRTH, revised RFP for DPR consultancy, circulated 09 Feb 2024 (Appendix VII 8-stage DPR checklist; Appendix IX consultant rating criteria). https://morth.gov.in/backend/old_files/Uploaded-Circulated-09022024.pdf
12. MoRTH circular RW/NH-33044/29/2021-S&R(P&B) (Comp 248404), revised DPR RFP, 29 Sep 2025. https://morth.gov.in/backend/old_files/comprehensive_compendium_circular/CCC-130.247-%20DPR%20RFP.pdf
13. MoRTH circular DPR-12024/2/2026-DPR Cell, "Rating of DPR Consultant… Amendment in evaluation criteria", 21 Jan 2026. http://morth.gov.in/backend/documents/uploaded/Rating%20of%20DPR%20Consultant%20on%20National%20Highways%20Project-%20Amendment%20in%20evaluation%20criteria%20-%20reg.pdf
14. MoRTH circular (Comp 262799), amendments to DPR RFP (PBG penalties; Stage-I/II split; consultant feedback from meetings on 26 May and 27 Jul 2026; Enclosure-IV digital formats re-attached), 02 Sep 2026. http://morth.gov.in/backend/documents/uploaded/1788337895_nfInoxntMO.pdf
15. NHAI RFP, DPR consultancy for UP bypasses / ring roads (NHDP-VII), Aug 2017: clauses 7.2–7.4 on retention, penalties and debarment. https://infracon.nic.in/WriteReadData/consultantprojectsDPR/408_FileM3439123717.pdf
16. Deemed approval provision in the DPR RFP, Feb 2024 (press, search excerpts): https://www.thehitavada.com/Encyc/2024/2/11/MoRTH-revises-RfP-document-to-include-deemed-approval-provision.html ; https://business-standard.com/amp/pti-stories/national/road-ministry-revises-rfp-document-to-include-deemed-approval-provision-124020901412_1.html ; planning-zone circular (DPR 10 months, scrutiny 2 months; excerpt) https://morth.nic.in/sites/default/files/circulars_document/Planning-zone-circular.pdf
17. NHAI/MoRTH Datalake, *SOP: DPR Deliverables* (undated). https://datalakem.nhai.gov.in/MoRTH/Content/misc/TrainingHtml/DPR/SOP_of_DPR_Deliverable.pdf
18. PIB, "NHAI becomes first construction sector organisation to go 'Fully Digital'", 12 Jun 2020. https://pib.gov.in/PressReleasePage.aspx?PRID=1631119
19. Digital India Corporation, Datalake 3.0 page (last updated 23 Jun 2025). https://dic.gov.in/datalake-3-0/
20. Indian Infrastructure, "Expanding Footprint: Increasing use of AI across the road project lifecycle", 4 Dec 2026. https://indianinfrastructure.com/roads-bridges/expanding-footprint-increasing-use-of-ai-across-the-road-project-lifecycle-12865792
21. CLAT Gurukul, "NHAI Goes AI: In-House System to Flag Faults in Highway Project Reports", 19 Jun 2026. https://clatgurukul.com/nhai-goes-ai-in-house-system-to-flag-faults-in-highway-project-reports-ai-governance-for-clat/
22. Whalesbook, "NHAI's AI Push…", 18 Jun 2026. https://www.whalesbook.com/news/English/technology/NHAIs-AI-Push-A-Potential-Game-Changer-for-Road-Investors/6a34048dd017fdb50999eb2d
23. R News 24x7 (repost of Times of India articleshow/131838573), "AI comes to highways: NHAI tool flags defects, contradictions and dispute risks", 19 Jun 2026. https://rnewsx7.blogspot.com/2026/06/ai-comes-to-highways-nhai-tool-flags.html
24. NewsBytes, "NHAI announces AI open source project…" (IndiaFOSS 2026; search excerpt, page returned 403). https://www.newsbytesapp.com/news/science/nhai-announces-ai-open-source-project-to-preserve-staff-knowledge/tldr
25. LinkedIn post by an NHAI AI Cell member on the AI Tools Portal and MargSarthi (self-reported; search excerpt, 2026). https://www.linkedin.com/in/vishal-agrawal-232702a5/
26. News On Air, "NHAI to deploy 3D survey vehicles in 23 states for AI-based highway monitoring", 22 Oct 2025. https://www.newsonair.gov.in/nhai-to-deploy-3d-survey-vehicles-in-23-states-for-ai-based-highway-monitoring
27. PSU Watch (PTI), "Gadkari raises concerns over 'poor quality DPRs'…", 9 Jan 2024. https://psuwatch.com/amp/story/newsupdates/gadkari-raises-concerns-over-poor-quality-dprs-for-highway-construction
28. The Tribune, "Engineers drafting faulty DPRs must be arrested for road deaths: Gadkari", 7 Mar 2025. https://www.tribuneindia.com/news/india/engineers-drafting-faulty-dprs-must-be-arrested-for-road-deaths-gadkari
29. Daily Excelsior (PTI), "Govt to penalise consultants not making proper DPRs, says Gadkari", 15 Jul 2025. https://www.dailyexcelsior.com/govt-to-penalise-consultants-not-making-proper-dprs-says-gadkari-2/
30. Business Today, "Defective DPRs responsible for accidents…", 20 Aug 2026. https://www.businesstoday.in/india/story/defective-dprs-responsible-for-accidents-nitin-gadkari-warns-contractors-over-highway-deaths-550284-2026-08-20 ; Daily Pioneer, 20 Aug 2026. https://dailypioneer.com/news/gadkari-warns-of-action-against-faulty-project-reports
31. Delhi High Court, *SA Infrastructure Consultants v. NHAI*, LPA 676/2024, 23 Aug 2024. https://www.courtkutchehry.com/judgements/1207572/sa-infrastructure-consultants-pvt-ltd-vs-national-highway-au
32. Delhi High Court, *Sai Consulting Engineers v. NHAI*, W.P.(C) 15518/2025, 11 Aug 2026. https://indiankanoon.org/doc/182957616/
33. Delhi High Court petition on NHAI order of Apr 2024 (Rs 3.06 lakh penalty, 2-year debarment; search excerpt). https://delhihighcourt.nic.in/app/showlogo/696311501715924540232_2495_69862024.pdf/2024
34. Delhi High Court, *Secon Pvt Ltd v. NHAI*, 22 Apr 2025 (search excerpt). https://delhihighcourt.nic.in/app/showFileJudgment/MKO22042025CW79362020_172122.pdf
35. Arbitration claims: Business Insider on the Lok Sabha reply, Dec 2019. https://www.businessinsider.in/business/news/over-300-highways-arbitration-cases-with-rs-78653-cr-claims-ongoing-gadkari/amp_articleshow/72492598.cms ; Lok Sabha unstarred question AU2432, Aug 2023 (search excerpt). https://eparlib.nic.in/bitstream/123456789/2501224/1/AU2432.pdf
36. ThePrint, "House panel recommends CAG audit of consultants' work in Centre's flagship Bharatmala project" (date unverified). https://theprint.in/india/governance/house-panel-recommends-cag-audit-of-consultants-work-in-centres-flagship-bharatmala-project/2564506/
37. NHAI hackathon results and listings: https://nhai.gov.in/nhai/sites/default/files/mix_file/NHAI_Hackathon_4-Results.pdf ; https://nhai.gov.in/nhai/sites/default/files/mix_file/Results_Real_time_Visualization_of_NSV_report.pdf ; https://internshala.com/competitions/nhai-innovation-hackathon-7-0/ ; https://www.lawctopus.com/6th-nhai-innovation-hackathon-2026/
38. GitHub repos (accessed 9 Dec 2026): github.com/Rishit1105/NHAI ; /psywarrior1998/dpr-sentinel ; /ajinkyachalke008/nhai-dpr-auditai ; /Zeeshan3h3/Nhai-reports ; /XDecoder12/report-insight ; /soham10667/DPR-Guardian-AI ; /flashvenkat/TRACER-NH ; /abinivesh-m/nirikshak ; /Naman-Katiyar/dpr-saarthi ; /Arya202004/dpr-saarthi ; /Aravkataria/DRISHTI ; /kumarshubham20/DPR-Drishti ; /ayushdixit1-av/dpr-sentinel-v5 ; /shwet0075-jpg/nhai-dpr-guard ; /sawbanarshad/nhai-dpr-guard ; /shhubhhaam/NHAI_8.0 ; /chiraghs/NHAI-DPR ; /ahsankarimi/buildestimate-nhai-dpr ; /sahelsasmal705/NHAI-DPR-REPORTER ; /Dhanush9365/DPR-SmartAudit-AI ; /physicsisawesome7/NHAI-Dpr-Validation
39. Startups and vendors: AiSPRY Drishti https://aispry.ai/case-studies/highway-inspection-road-safety-audit ; HanuAI https://smefutures.com/how-hanu-ai-is-using-ai-to-for-construction-and-maintenance-of-indian-roads/ ; RoadVision AI https://www.roadvision.ai/india ; InspectMind (YC W24) https://www.ycombinator.com/companies/inspectmind-ai ; Buildcheck https://aecmag.com/construction/buildcheck-raises-12m-in-series-a/ ; UpCodes, 13 Oct 2026 https://www.constructiondive.com/press-release/20261013-upcodes-ai-reviews-1300-plan-sets-identifying-more-than-180000-potenti/
40. Flyvbjerg, Holm & Buhl, "How common and how large are cost overruns in transport infrastructure projects?", *Transport Reviews* 23(1):71–88, 2003. https://econpapers.repec.org/RePEc:taf:transr:v:23:y:2003:i:1:p:71-88
41. Burati, Farrington & Ledbetter, "Causes of Quality Deviations in Design and Construction", *JCEM* 118(1):34–49, 1992. https://ascelibrary.com/doi/10.1061/%28ASCE%290733-9364%281992%29118%3A1%2834%29
42. TxDOT Internal Audit Division, *Plan Review and Bid Estimation Effectiveness*, Jul 2021. https://ftp.txdot.gov/pub/txdot-info/aud/reports/Plan_Review_and_Bid_Estimation_Effectiveness_Final_Internal_Audit_Report.pdf
43. Jalili, Ford & Morgan, "The impacts of design errors and omissions change orders on highway projects", TRB 95th Annual Meeting Compendium, Jan 2016. https://researchoutput.csu.edu.au/en/publications/the-impacts-of-design-errors-and-omissions-change-orders-on-highw/
44. Love, Edwards, Watson & Davis, "Rework in Civil Infrastructure Projects: Determination of Cost Predictors", *JCEM* 136(3):275–282, 2010. https://ascelibrary.com/doi/10.1061/%28ASCE%29CO.1943-7862.0000136
45. ADB Office of Anticorruption and Integrity, *Project Procurement-Related Review: Loan 2685-NEP, Subregional Transport Enhancement Project*, Oct 2014. https://www.adb.org/sites/default/files/project-documents//44143-013-pprr.pdf
46. ADB Independent Evaluation, transport sector support, Sri Lanka (OECD DEReC copy; quote from search excerpt). https://www.oecd.org/content/dam/oecd/en/toolkits/derec/evaluation-reports/derec/adb/50582596.pdf
