# Verification log: headline claims before they enter the concept note

Each headline figure from the agent reports was spot-checked independently on 9 Dec 2026. Status key:
- **Verified:** confirmed against the source.
- **Exists, figure unconfirmed:** the source exists, but the number could not be checked.
- **Caveat:** usable only with the stated qualification.
- **Unverified:** do not cite yet.

| Claim (as reported by agent) | Agent file | Status | Notes / how to cite |
|---|---|---|---|
| Yang, Jing & Liu (2025), *Buildings* 15(19):3465: LLM rule extraction from Chinese highway-bridge codes at **79.5%** accuracy | 04 | **Verified** (79.5%). The 76.9% F1 is unconfirmed | Cite 79.5% only: "even purpose-built LLM rule extraction from highway-bridge codes reaches only 79.5% accuracy", so we hand-code rules. https://www.mdpi.com/2075-5309/15/19/3465 |
| arXiv 2606.09500: deterministic gates caught 27/27 seeded defects vs 11/27 for a single-prompt LLM reviewer | 04 | **Verified, caveat** | Domain is **biomedical manuscript preparation**, not construction. Cite as cross-domain evidence for "deterministic checks + LLM assist" and state the domain. https://arxiv.org/pdf/2606.09500 |
| arXiv 2607.29058 (Mushkani et al. 2026), "Evidence-Grounded Constraint Checking in Construction Documents": LLM checkers passed 38–52% of cases that should fail | 04 | **Exists, figure unconfirmed** | Title confirmed; only the reference list is indexed. Open the PDF before citing the 38–52% figure. https://arxiv.org/pdf/2607.29058 |
| Shenzhen AI drawing review (launched 18 Jan 2021): about 7× the issues and about 9× faster than manual, on 53 projects / 40 design institutes | 02 | **Caveat: press-reported** | Source is Sina Tech reporting the bureau announcement; the bureau page is 404. English search found no corroboration. Cite as "reported (Sina Tech, 2021)". https://finance.sina.com.cn/tech/2021-01-18/doc-ikftpnnx8954233.shtml |
| China MOT case, YUZHU review agent: 93% accuracy, more than 1,000 plans, 500+ codes | 02 | **Unverified** (developer-reported per agent) | Open source [25] in 02 before citing. |
| Peer GitHub prototypes (DPR Drishti, NHAI-Dpr-Validation, PRAMAAN, DPR Saarthi) with features as listed | 03 | Agent-observed 9 Dec | Repos may change. Re-check before the final positioning. |

| CAG Report No. 36 of 2014 (NHAI PPP projects): Rs 662.53 cr of Rs 856.80 cr change of scope in 23 projects due to deficient DPR/FR (77%) | 01 | **Verified** | Strongest problem-framing number. https://cag.gov.in/uploads/download_audit_report/2014/Union_Performance_Commercial_PPP_Projects_Ministry_Road_Transport_Highways_36_2014.pdf |
| CAG Report No. 19 of 2023 (Bharatmala Phase-I): Rs 725.16 cr change of scope recommended in 22 of 66 sampled projects; 35 of 46 projects appraised after tender floating | 01 | **Verified 11 Dec 2026 from the report text** | Report PDF p. 128: "in 22 sample projects, change of scope amounting to Rs 725.16 crore has been recommended" (Rs 423.81 cr approved in 19), caused by "improper review of the existing site condition by detailed project report consultant/NHAI". PDF p. 118: of 46 sample projects, "in case of 35 sample projects, even the appraisal of the projects was carried out after floating of notice inviting tender". Sample of 66 projects: PDF p. 29. https://cag.gov.in/en/audit-report/details/119177 |
| MoRTH DPR RfP "deemed approval" (Feb 2024): reports deemed approved if the client does not comment in time; the consultant remains responsible | 01 | **Verified, caveat** | Confirmed by PTI/Business Standard and Mondaq. Not confirmed whether it is retained in the Sept 2025 RFP revision, so say "introduced in Feb 2024". https://www.mondaq.com/india/rail-road-cycling/1504910/morth-issues-revised-request-for-proposal-for-consultants-for-preparation-of-detailed-project-reports |
| "Rs 200–300 cr overrun" quote attributed to Gadkari | 01 | **Unverified** (agent flagged no primary source) | Do not cite. |

## Still to spot-check during synthesis (10 Dec AM)
- Agent A: CAG 2025 Schedule-A coordinate-mismatch case (Rs 17.52 cr) and TxDOT audit figures. Open the primary PDFs if we use them.
- Agent B: UK DMRB GG 101 Departures process and FHWA 10 controlling criteria. These are well-known and low risk, but quote the clause and document numbers correctly.
- Agent C: Docling CPU speed (about 3 s/page, authors' figure) and licences (PyMuPDF AGPL: note the implication for source release).

## IRC:SP:84-2019 clauses used by the criteria pack (verified 11 Dec 2026)

Source: published text of IRC:SP:84-2019, *Manual of Specifications & Standards for Four Laning of Highways*,
Public.Resource.Org copy (https://law.resource.org/pub/in/bis/irc/irc.gov.in.sp.084.2019.pdf). This is the manual
the sample package itself declares. Page numbers are PDF pages. Each value below was read in the text.

| Clause | What it says (paraphrased) | PDF page | Used by |
|---|---|---|---|
| Table 2.1, §2.2.1 | Plain and rolling terrain: ruling design speed 100 km/h, minimum 80 km/h; mountainous and steep: 60 / 40 | 19 | R-03 |
| §2.2.2 | Ruling speed in general; a speed other than the ruling speed only where indicated as a deviation in Schedule D | 19 | R-03 |
| §2.4 | Standard lane width 3.5 m | 19 | (reference) |
| §2.9.1 | Geometric design conforms to IRC:73 except as indicated in the manual | 21 | (reference) |
| §2.9.3 | Superelevation at most 7 % below the desirable minimum radius, 5 % above it | 21 | R-09 |
| §2.9.4, Table 2.6 | Plain and rolling: desirable minimum radius 400 m, absolute minimum 250 m; below desirable only for sections indicated in Schedule B | 22 | R-09 |
| §2.9.5, Table 2.7 | Safe stopping sight distance 180 m at 100 km/h, 130 m at 80 km/h; desirable minimum 360 m / 260 m | 22 | (reference) |
| §2.10.2 | Minimum clearance at underpasses: VUP 5.5 m vertical / 20 m horizontal; LVUP 4 m / 12 m; SVUP 4 m / 7 m | 23 | R-07 |
| §2.11.1 | Span arrangement of overpass structures as specified in Schedule B | 23 | R-01 |
| §2.13.1 | Type and location of grade-separated structures as specified in Schedule B; a clearance different from the minimum is also specified in Schedule B | 25 | R-01, R-02, R-07 |
| §2.13.4 (ii) | Pedestrian crossings are SVUP / FOB (no separate pedestrian or cattle underpass in this edition) | 25 | R-07 |
| §7.7 (ii), (iii) | New pipe culverts at least 1200 mm diameter; existing pipes of 900 mm or more may be extended, smaller ones replaced | 68 | R-08 |

Not verified, so not cited: IRC:SP:23 (vertical curves; the manual refers to it in §2.9.6) and IRC:73. Vertical-curve K values
are therefore still judged against the package's own K table (R-03).
