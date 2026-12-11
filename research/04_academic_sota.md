# 04: Academic and technical state of the art (Agent D)

Prepared 9 Dec 2026 to support tomorrow's architecture decision for NHAI Hackathon 8.0 (AI review of DPRs). Scope: 2019 to 2026, with emphasis on 2024 to 2026.

**Notation.** "PS (i) to (v)" refers to the problem-statement areas: (i) extraction from text, tables, drawings and BOQs; (ii) validating design parameters against IRC and MoRTH; (iii) cross-checking schedules against reports and drawings; (iv) completeness and consistency; (v) structured observations with evidence, severity and action.

**How each source was read.** Where a card says *abstract-only*, I could not open the full text and summarised the abstract or a catalogue record. All other figures come from the full text, or from the HTML version I fetched.

---

## Key takeaways for our architecture

1. **Let the LLM extract and let code decide.** Every strong result in this review separates language understanding from the compliance verdict.
   - Logic-LM (LLM translates to symbolic form, solver decides) beats standard prompting by 39.2% and chain-of-thought by 18.4% (Pan et al., 2023).
   - ARCHER's deterministic multi-agent orchestration lifts mean accuracy by 82% over single-pass prompting (Anand et al., 2026).
   - Deterministic gates caught 27 of 27 seeded defects; a single-prompt LLM reviewer caught 11 of 27 (Nam et al., 2026).
   - Extraction calls should use JSON-schema constrained decoding, which never hurt accuracy and gave gains of up to about 4% (Geng et al., 2025). Keep the reasoning itself out of strict formats, because format restrictions degrade reasoning (Tam et al., 2024).
2. **Hand-encode the IRC and MoRTH geometric rules as a versioned Python rule table. Do not let the LLM interpret the clauses at run time.**
   - LLM rule interpretation is the weakest link in the literature. On Chinese JTG highway-bridge codes, 79.5% of LLM-extracted rules were correct, and end-to-end checking reached only 65.2% accuracy (Yang et al., 2025).
   - LLM-generated Revit check scripts had average success rates of 0% to 76.7% across eight LLMs (Madireddy et al., 2025).
   - FHWA's IHSDM Policy Review Module is the direct precedent for highways. It runs deterministic AASHTO Green Book checks and reports station limits, road value, policy value and a comment for each element.
3. **Every extracted value must pass a grounding gate.** Each value carries its document, page and bounding box (or sheet and cell). It must appear literally, after unit and format normalisation, in that span. If it does not, it is dropped or marked "unverified".
   - Unverified citation is the norm without such a gate. Even the best models lacked complete citation support about 50% of the time on ALCE's ELI5 set (Gao et al., 2023).
   - Only 51.5% of generative-search sentences were fully supported by their citations (Liu et al., 2023).
4. **Use four-state, fail-closed verdicts:** *Does not meet* > *Missing information* > *Uncertain* > *Meets* (Mushkani et al., 2026), plus *Not applicable*.
   - Never infer compliance from the absence of a detected defect. LLM document checkers in that study had false-pass rates of 38% to 52%.
   - IHSDM uses the same idea, with categories such as "no data", "no policy" and "close to controlling criteria".
5. **Base confidence on evidence, not on the LLM's own score.**
   - Verbalised LLM confidence is overconfident (Xiong et al., ICLR 2024).
   - Five-call majority agreement averaged 0.86 to 0.93 even on wrong decisions, with ECE of 0.36 to 0.67 (Mushkani et al., 2026).
   - Compute confidence from checkable signals: was the value verified in the source span, did it come from the text layer or OCR, and do the other documents agree? Route anything below threshold to the human reviewer queue.
6. **Treat the cross-document check (iii) as key-based entity resolution on normalised chainage.**
   - Gu et al. (2026) cross-checked structural calculations against drawings without BIM by using member codes as join keys. They reported extraction accuracy of 95.56% and 90.47%, and found 253 discrepancies on one project.
   - Our key is chainage (km+m) plus structure type, with a tolerance. An LLM matcher only breaks ties on fuzzy descriptions; GPT-4 zero-shot matched or came within about 5 F1 of fine-tuned matchers across six benchmarks (Peeters et al., EDBT 2025).
7. **Parse with specialised document tools, read spreadsheets natively, and chunk long documents.**
   - On OmniDocBench, specialised parsers reach Overall 94 to 97 and table TEDS 88 to 97, against 78.4 and 65.8 for Marker.
   - Long-document question answering is still weak: GPT-4o scored 44.9% F1 on 47.5-page documents (MMLongBench-Doc), and accuracy drops for information in the middle of long contexts (Liu et al., TACL 2024). So retrieve per section; do not stuff whole DPRs into one prompt.
   - Read BOQ spreadsheets with a spreadsheet parser, not OCR or an LLM.
8. **Keep drawings in narrow scope.** Handle title blocks and text annotations (drawing number, scale, chainage, span arrangement) with a detect, crop, then VLM-with-schema pipeline.
   - Numeric annotation VLMs reach F1 0.963 (Khan et al., 2025/26).
   - On AEC drawings, an RF-DETR layout detector reaches mAP@50 0.949 and Qwen3-VL reaches F1 0.911 (Huang et al., EC3 2026).
   - Symbol-level and graphical reasoning is not ready. Symbol counting scored 0.40 to 0.55 (AECV-Bench); the best of 11 MLLMs scored 52.65% on large-format drawings (LED-BENCH); and VLMs hallucinate symbols (BlueprintSymVL). Present values taken only from drawings as "reviewer to confirm" unless another document corroborates them.
9. **Check BOQs with arithmetic rules, robust per-item statistics and text-similarity duplicate detection.** Add learned ranking only once reviewer labels exist.
   - In public-procurement unit prices, a learned ranker raised average precision from 0.51 (best statistical rule) to 0.81. The authors also needed a separate gross-extreme rule to keep recall on unit-scale (×10, ×1000) errors (Babarytskyi et al., 2026).
   - Free-text BoQ item descriptions can be classified to a standard code set at above 90% F1 (Deza et al., 2022), so normalising items to MoRTH item numbers is feasible.
10. **Prove accuracy with seeded defects and clean controls, not with demos.**
    - The literature shows unaided LLM reviewers miss most defects. SPOT reported at most 21.1% recall and 6.1% precision; on FLAWS, the best model found 39.1% of errors at k=10.
    - A hybrid design should show per-defect-type recall, precision, false-pass rate and evidence validity, with confidence intervals. This is our strongest Feasibility and Documentation argument.

---

## 1. Automated code compliance checking (ACC)

| Paper (year, venue) | Method | Reported results | Relevance (PS) | URL |
|---|---|---|---|---|
| Eastman, Lee, Jeong & Lee, *Automatic rule-based checking of building designs* (2009, Automation in Construction 18(8):1011–1033) | Survey of rule-checking systems (Solibri and others). Defines four functional stages: rule interpretation and logical structuring, model preparation, rule execution, and rule-check reporting. *Abstract-only plus secondary citations.* | Framework paper, used to compare five systems. No accuracy figures. | (ii), (v): our pipeline maps directly onto the four stages, which gives a citable architecture skeleton. | https://doi.org/10.1016/j.autcon.2009.07.002 |
| Zhang & El-Gohary, *Semantic NLP-based information extraction from construction regulatory documents for ACC* (2016, J. Comput. Civ. Eng. 30(2)) | Rule-based semantic information extraction (pattern rules over syntactic and semantic features, plus an ontology) that turns building-code sentences into semantic tuples. *Abstract not retrievable.* | Could not verify the exact P/R. A related 2013 conference paper from the same group reports 96% precision and 92% recall on IBC 2006 quantitative requirements. | (ii): classic "information extraction → logic" pipeline for code clauses. | https://doi.org/10.1061/(ASCE)CP.1943-5487.0000346 |
| Zhang & El-Gohary, *Integrating semantic NLP and logic reasoning into a unified system for fully-automated code checking* (2017, Automation in Construction 73:45–57) | Semantic NLP extracts the rules; EXPRESS-based extraction reads the BIM; logic programming does the reasoning. | Against a manually built gold standard (IBC 2009 Ch. 19): **98.7% recall and 87.6% precision** in non-compliance detection. | (ii), (v): the reference point for how ACC papers report accuracy (P/R against an expert gold standard). | https://doi.org/10.1016/j.autcon.2016.08.027 |
| Zheng, Zhou, Lu & Lin, *Knowledge-informed semantic alignment and rule interpretation for ACC* (2022, Automation in Construction 142:104524) | Ontology and domain knowledge align terms in the regulation text with model entities, then generate queries. *Abstract via mirror.* | **90.1%** semantic-alignment accuracy, well above keyword matching. Rule interpretation was about 5× faster than experts. | (ii), (iii): aligning DPR vocabulary ("carriageway", "formation width") with code vocabulary. | https://doi.org/10.1016/j.autcon.2022.104524 |
| Zheng et al., *LLM-FuncMapper* (2026, Eng. Appl. of AI; arXiv 2023) | Defines 66 atomic check functions; the LLM matches clauses to functions and composes executable code. | **+19%** function-matching accuracy over fine-tuning methods. *Abstract-only.* | (ii): supports a fixed library of check primitives (min radius, max gradient, width ≥ x) that the LLM can only select from, not invent. | https://arxiv.org/abs/2308.08728 |
| Madireddy, Gao et al. (2025, Electronics 14(11):2146) | LLMs (GPT-4, Claude 3.5, Gemini, Llama 3.1, Grok, DeepSeek, and others) write Python checks for Revit from 12 code rules, with an error-feedback loop. | Average success: Grok 76.7%, DeepSeek 33.3%, Claude 3.5 Sonnet 23.7%, GPT-4 13.2%, Gemini 9.7%; Llama 3.1-405B and Copilot 0%. Manual intervention was still needed. | (ii): evidence against generating check code on the fly. Hand-written checks are more reliable. | https://doi.org/10.3390/electronics14112146 |
| Anand, Tan, Teo & Tan, *ARCHER* (2026, NeurIPS 2026 Workshop on AI for Verifiable Coding) | Test-driven, deterministically orchestrated multi-agent synthesis of auditable verification code from Codes of Practice. Compares six harnesses across four LLMs. | Best accuracy with every backbone; **+82% mean union accuracy** over single-pass prompting. A self-hosted open-weights model reached **97.8% of frontier accuracy at about ¼ of the cost**. *Abstract-only.* | (ii), Scalability: harness design (deterministic orchestration plus tests) closes most of the gap between open and frontier models, which supports an on-premise deployment story. | https://arxiv.org/abs/2607.25566 |
| Shi, Dang, Solihin & Yeoh, *P4IR* (2026, arXiv) | SFT followed by GRPO reinforcement learning to produce code skeletons of rules. | Tree-edit distance down by up to 21.3% and token Levenshtein distance down by up to 41.0% vs SFT. False positives fell significantly. *Abstract-only.* | (ii): names "incorrect and hallucinated computer-processable rules" as the main failure mode. | https://arxiv.org/abs/2606.22402 |
| Wan et al. (PNNL), *Automatic Building Code Review: A Case Study* (2025, arXiv) | LLM agents extract BIM data and either call the deterministic DOE COMcheck engine or use RAG over code text. | No numbers. Agent pipelines that call the deterministic engine were more rigorous and reliable than RAG reasoning. *Abstract-only.* | (ii): independent support for "LLM calls deterministic checker". | https://arxiv.org/abs/2510.02634 |
| **Yang, Jing & Liu, *Automated checking of highway bridge BIM models based on LLMs*** (2025, Buildings 15(19):3465) | GPT-4.1 and DeepSeek-V3 (temperature 0) turn **Chinese JTG highway-bridge codes** (JTG D60-2015, JTG 3363-2019, JTG/T 3365-05-2022) into JSON rules stored in a Neo4j graph. IFC attributes are then checked with Cypher queries. | Rule extraction: **79.5%** correct (198 of 967 entries wrong or irrelevant). Compliance checking: **accuracy 65.2%, precision 84.4%, recall 70.7%, F1 76.9%**. | (ii), (iv): the closest published highway-code LLM work. Its numbers set realistic expectations and justify hand-encoded rules. | https://doi.org/10.3390/buildings15193465 |
| FHWA **IHSDM Policy Review Module** (Engineer's Manual; software, not a paper) | Deterministic checks of horizontal alignment against AASHTO *Policy on Geometric Design* (1990 to 2004 editions): radius vs design speed and e_max, superelevation, curve length, compound-curve ratio. Vertical and cross-section checks are in other sections of the manual. | Reports one row per element: station limits, road value, policy value, and a comment ("within", "varies from", "close to" controlling criteria, "no data", "no policy", "not applicable"). | (ii), (v): the template for our observation row. It is the strongest precedent for a deterministic highway geometric checker. | http://ihsdm.org/public/html/user/prm/prm_em.5.html |
| Senousy et al., *ACC in AEC in the era of AI and LLMs: a review (2022–2025)* (2026, Automation in Construction 191:107165) | LLM-assisted PRISMA review with a stage-based gap analysis. | Calls for interpretable, auditable, multimodal ACC. *Abstract-only.* | Framing for Innovation. | https://orca.cardiff.ac.uk/id/eprint/188810/ |

**Also relevant:**
- *CODE-ACCORD* (Hettiarachchi et al., Scientific Data 2025): 862 regulation sentences annotated with 4,297 entities and 4,329 relations. A good annotation template for an IRC clause gold set. https://arxiv.org/abs/2403.02231
- Fuchs et al. (2024): GPT-3.5 and GPT-4 translate regulations to LegalRuleML. Results are qualitative only. https://arxiv.org/abs/2407.21060
- Chen et al. (Buildings 2024): a BERT classifier routes clauses by complexity before LLM extraction. Precision and recall are 0.969/0.94 on simple clauses. https://doi.org/10.3390/buildings14071983

**Highway-specific gap.** I found no peer-reviewed LLM-based ACC work on IRC or MoRTH, AASHTO alignment design or DMRB. What exists for roads is the deterministic IHSDM PRM, IFC-to-RDF road-model checking (an EG-ICE paper, seen as an excerpt only), a TU Eindhoven master's thesis on an IfcAlignment geometry checker (excerpt only), and the JTG bridge study above. All of these take BIM or IFC as input. **ACC over PDF-plus-spreadsheet DPRs for road geometry appears unaddressed in the literature.** That is a legitimate novelty claim for the Innovation criterion. It also means the accuracy figures we cite come from buildings or bridges, not roads.

---

## 2. Document intelligence for engineering documents

| Paper (year, venue) | Method | Reported results | Relevance (PS) | URL |
|---|---|---|---|---|
| Zhong, ShafieiBavani & Jimeno Yepes, *PubTabNet / TEDS* (2020, ECCV) | 568k table images with HTML ground truth. An encoder-dual-decoder model. **TEDS** (tree-edit-distance similarity) metric for table structure and content. | EDD beat the prior state of the art by 9.7 absolute TEDS points. | (i): TEDS is the standard metric for reporting our table-extraction accuracy. | https://arxiv.org/abs/1911.10683 |
| Smock, Pesala & Abraham, *PubTables-1M* (2022, CVPR) and *GriTS* (2022, arXiv) | About 1M tables with canonicalised structure. Table Transformer (DETR-based) for detection and structure. GriTS scores tables as matrices for topology, location and content. | Abstract claims are qualitative. GriTS bounds are nearly tight in practice. | (i): open-source table model, plus an alternative metric (GriTS) that suits grid-like schedules. | https://arxiv.org/abs/2110.00061 ; https://arxiv.org/abs/2203.12555 |
| Ouyang et al., *OmniDocBench* (2025, CVPR; leaderboard to v1.7, 2026) | 1,651 PDF pages across 10 document types. Metrics: text edit distance, table **TEDS**, formula CDM, and an Overall score. | v1.6 leaderboard: PaddleOCR-VL-1.8 Overall 97.43 (table TEDS 96.63); MinerU2.5-Pro 95.75 (93.42); MinerU pipeline 86.47 (81.88); Marker 78.44 (65.77). | (i): choose a specialised parser such as MinerU, PaddleOCR-VL or Docling rather than a raw general VLM. The benchmark does not cover engineering documents, so measure our own TEDS. | https://github.com/opendatalab/OmniDocBench ; https://arxiv.org/abs/2412.07626 |
| Auer et al., *Docling Technical Report* (2024, arXiv; IBM) | MIT-licensed PDF converter: DocLayNet layout model plus TableFormer, runs on commodity hardware. | No numbers in the abstract. | (i), Scalability: free, local and CPU-capable. A good default extractor that also keeps page and bounding-box provenance. | https://arxiv.org/abs/2408.09869 |
| Dong et al., *SpreadsheetLLM* (2024, arXiv; Microsoft) | SheetCompressor encodes spreadsheets for LLMs. | 25× compression; **78.9% F1** on table detection (state of the art). | (i): even the state of the art for LLM spreadsheet reading is under 80% F1, so read BOQ sheets deterministically and use the LLM only for header mapping. | https://arxiv.org/abs/2407.09025 |
| Ma et al., *MMLongBench-Doc* (2024, NeurIPS D&B) | 1,082 questions over 135 PDFs averaging 47.5 pages, including unanswerable questions. | Best: **GPT-4o 44.9% F1**; GPT-4V 30.5%. | (i), (iv): whole-document LLM reading of a multi-thousand-page DPR is unreliable. Retrieve and chunk instead. | https://arxiv.org/abs/2407.01523 |
| Liu et al., *Lost in the Middle* (2024, TACL) | Controlled position experiments in long contexts. | Performance is highest when the relevant information is at the start or end of the context, and degrades in the middle. | (i): justifies section-level chunking and retrieval. | https://arxiv.org/abs/2307.03172 |
| Li, Raheja & Kumar, *ContraDoc* (2024, NAACL) | Human-verified dataset of contradictions planted in long documents. | GPT-4 is the best model and can beat humans, but is "still unreliable", especially on subtle, context-dependent contradictions. Factual ("object") contradictions are detected better. *Abstract-only.* | (iv), (iii): LLMs can flag numeric or factual inconsistencies, but they need deterministic confirmation. The planted-contradiction method is also an evaluation template. | https://aclanthology.org/2024.naacl-long.362 |
| Peeters, Steiner & Bizer, *Entity Matching using LLMs* (2025, EDBT) | Zero-shot and few-shot LLM entity matching vs fine-tuned PLMs (Ditto, RoBERTa) on six benchmarks. | GPT-4 zero-shot F1, e.g., 89.61 vs Ditto 84.90 (WDC Products) and 89.82 vs 94.31 (DBLP-Scholar). It beat the best PLM on 3 of 6 datasets by 2.65 to 4.71 F1 and trailed by 0.73 to 4.49 on the rest. | (iii): fallback matcher for structures whose chainage differs or is missing, e.g., "Minor bridge near Km 23" vs "MNB at 23+180". | https://arxiv.org/abs/2310.11244 |
| Gu, Jeong et al., *Detection of human errors in construction structural design documents using automated extraction algorithm* (2026, Eng. Appl. of AI) | DocLayNet-YOLO layout plus Surya-OCR on calculation reports. Table localisation on drawings uses OCR and Hough lines. Records are **joined on member code plus direction** and inconsistencies classified. No BIM. *Summarised from a TechXplore report of the paper.* | Extraction accuracy **95.56%** (calculation documents) and **90.47%** (drawings). 253 discrepancies: 224 missing, 15 main-rebar, 3 stirrup, 8 dimensional, 3 duplicates. | (iii), (iv): the closest analogue to our schedule ↔ report ↔ drawing cross-check. Swap member code for chainage. | https://techxplore.com/news/2026-11-ai-method-documents-errors.html (DOI 10.1016/j.engappai.2026.116556) |

---

## 3. Engineering drawing understanding

| Paper (year, venue) | Method | Reported results | Relevance (PS) | URL |
|---|---|---|---|---|
| Khan et al., *Fine-tuning VLM for engineering drawing information extraction* (2024 arXiv; ICIAI 2025 submission) | Full fine-tune of Florence-2 (0.23B parameters) on 400 GD&T drawings, compared with zero-shot GPT-4o and Claude 3.5 Sonnet. | vs the best closed model: precision +29.95%, recall +37.75%, F1 +52.40%, **hallucination rate −43.15%**. Only relative figures are given in the abstract. | (i): a small fine-tuned VLM can beat frontier models on narrow drawing fields. Report hallucination rate as a metric. | https://arxiv.org/abs/2411.03707 |
| Khan et al., *Multi-stage hybrid framework for multi-view engineering drawings using VLM* (2025 arXiv; ICIEA 2026) | YOLOv11 for layout (views, title block, notes) and oriented boxes for annotations. Two Donut VLMs: one for text and categories, one for numbers. JSON output. | Numerical VLM **F1 0.963**; alphabetical (title block and notes) VLM **F1 0.672**. Datasets: 1,000 and 1,406 drawings. | (i): numbers are easier than free text. Detect, then crop, then parse. | https://arxiv.org/abs/2510.21862 |
| Peng, Cui, Marx & Kang (TU Dresden), *Open-source VLMs for engineering drawing metadata: Qwen-VL title-block detection and information extraction* (2026, EC3) | Qwen2.5-VL: promptable visual grounding finds the title block on the full sheet, then **schema-constrained extraction** runs on the crop. Fields: scale, drawing name, route. Includes historical scans of bridge drawings. | "Promising" (abstract). Full text was blocked, so no figures. *Abstract-only.* | (i): the pattern we should copy for GAD title blocks, with no separate detector training needed. | https://ec-3.org/publication/ec32026_252/ |
| Peng, Cui, Kang & Marx, *AI-based extraction of text and view information from 2D bridge drawings* (2025, EG-ICE) | YOLOv7 view detection on **2,000 real bridge drawings**, Handprint OCR, and post-processing that matches view titles to views. | mAP@0.5 about **0.92**; mAP@0.5:0.95 about 0.64 to 0.68. OCR accuracy about 99% printed and 98% handwritten (Levenshtein; their earlier work). | (i), (iii): bridge GAD views and titles can be indexed reliably. | https://doi.org/10.17868/strath.00093312 |
| Huang, Lombardi et al., *Benchmarking DL approaches for AEC drawing layout detection and information extraction* (2026, EC3) | Custom AEC layout dataset; five architectures benchmarked. | **RF-DETR mAP@50 0.949**; **Qwen3-VL F1 0.911**. Models pre-trained on generic documents did worse ("domain interference"). *Abstract-only.* | (i): use a drawing-specific layout model, not a generic document-layout model, on GAD sheets. | https://arxiv.org/abs/2607.18997 |
| *Deep learning-based structural element extraction and knowledge-graph-based validation of 2D bridge drawings* (2025/26; TRID record; authors not retrieved) | YOLO element detection, OCR, identifier-to-element matching, then KG validation. | On 29 drawings: mAP@50 up to **97.4%**; OCR **93.0% exact match, 2.2% CER**. *Search-snippet only.* | (i), (iv): KG-based consistency validation on bridge drawings. | https://trid.trb.org/View/2767657 |
| Villena Toro, Wiberg & Tarkian, *eDOCr* (2023, Frontiers in Manufacturing Technology) | keras-ocr pipeline specialised for dimensions, tolerances and GD&T. | Detection precision and recall 90%; recognition F1 94%; CER 8%. | (i): baseline for dimension OCR on drawings. | https://doi.org/10.3389/fmtec.2023.1154132 |
| Kondratenko et al., *AECV-Bench* (2026, arXiv) | 120 floor plans for counting; 192 drawing-grounded QA pairs. | OCR and text QA up to **0.95**; symbol-centric counting often **0.40 to 0.55**; spatial reasoning "moderate". | (i): VLMs read text on drawings well but do not understand graphics. Recommends human-in-the-loop, tool-augmented workflows. | https://arxiv.org/abs/2601.04819 |
| Li et al., *LED-BENCH* (2026, arXiv) | Large-format mechanical, architectural and **transportation** drawings; 11 MLLMs. | Best average accuracy **52.65%**. All models are weaker when evidence must be combined from across the sheet. *Abstract-only.* | (i): do not claim end-to-end sheet comprehension of road drawings. | https://arxiv.org/abs/2610.19571 |
| Shteriyanov et al., *BlueprintSymVL* (2025, Results in Engineering 28:108171) | One-shot visual symbol recognition on dense industrial blueprints, testing GPT-4o, Gemini 2.5 Pro, InternVL2.5-78B and Qwen2.5-VL-72B. | Failure modes: clutter, confusion with similar distractors, **hallucinated symbols**. "Not yet ready for autonomous blueprint analysis". *Abstract-only.* | (i): justifies keeping symbol detection out of scope, or reviewer-confirmed only. | https://doi.org/10.1016/j.rineng.2025.108171 |

**Also relevant:**
- Lombardi et al., EC3 2025: a CNN detects title blocks and GPT-4o extracts the metadata. https://arxiv.org/abs/2504.08645
- Seefried et al., 2026, *Blueprint*: region-restricted VLM OCR plus identifier normalisation, deployed on about 770k drawing files. https://arxiv.org/abs/2602.13345
- Kou et al., ICML 2026, *MechVQA*: a domain fine-tuned VLM beats the best closed model by 7.57 points on mechanical drawings. https://arxiv.org/abs/2605.30794

**What works today.** Scores around 0.9 are reported for locating title blocks and views, OCR of printed text, and extracting numeric annotations from crops. Scores fall to about 0.4 to 0.55 for counting or recognising symbols, spatial reasoning across a full sheet, and combining evidence from several sheets. For the hackathon, extract only text annotations from GADs: drawing number, title and scale; structure chainage; span arrangement and overall length; and carriageway and deck width. Cross-check each against the schedule, and show the cropped image next to the value in the reviewer UI.

---

## 4. Grounding and hallucination control

| Paper (year, venue) | Method | Reported results | Relevance (PS) | URL |
|---|---|---|---|---|
| Gao, Yen, Yu & Chen, *ALCE: enabling LLMs to generate text with citations* (2023, EMNLP) | Benchmark plus automatic citation-recall and citation-precision metrics. | On ELI5, even the best models lacked complete citation support about **50%** of the time. | (v): citation metrics we can reuse; motivates verifying citations rather than trusting them. | https://arxiv.org/abs/2305.14627 |
| Liu, Zhang & Liang, *Evaluating verifiability in generative search engines* (2023, Findings of EMNLP) | Human audit of four generative search engines. | **51.5%** of sentences fully supported; **74.5%** citation precision. | (v): a strong one-liner for why the system verifies its own citations. | https://arxiv.org/abs/2304.09848 |
| Google, *LangExtract* (2025, open-source library; not peer-reviewed) | Extraction with an LLM, where each extraction is aligned to **character offsets** in the source. Extractions that cannot be aligned get a null interval. | No benchmark. Documented risk: the model sometimes copies values from the few-shot examples. | (i), (v): a ready-made pattern for our literal-span verification gate. | https://github.com/google/langextract |
| Geng et al., *JSONSchemaBench* (2025, arXiv) | 10k real-world JSON schemas; evaluates Guidance, Outlines, llama.cpp, XGrammar, OpenAI and Gemini. | Guidance had the best coverage on 6 of 8 datasets. Frameworks fail through compile errors and over- or under-constraint. Constrained decoding never hurt accuracy and gave **up to about 4%** gains (e.g., GSM8K 80.1 → 83.8). | (i): use schema-constrained extraction, and test that our schema features are supported (enums, nested arrays). | https://arxiv.org/abs/2501.10868 |
| Tam et al., *Let Me Speak Freely?* (2024, arXiv) | Compares free-form and format-restricted answers. | Reasoning ability declines significantly under format restrictions; stricter formats cause larger drops. | (i), (ii): keep reasoning out of strict JSON. Our reasoning is in code anyway. | https://arxiv.org/abs/2408.02442 |
| Pan et al., *Logic-LM* (2023, Findings of EMNLP) | The LLM formalises the problem; a symbolic solver decides; solver errors drive self-refinement. | **+39.2%** vs standard prompting; **+18.4%** vs chain-of-thought (averaged over five datasets). | (ii): the canonical "LLM translates, solver decides" citation. | https://arxiv.org/abs/2305.12295 |
| **Mushkani, Berard & Koseki, *Evidence-grounded constraint checking in construction documents*** (2026, arXiv) | Normalised facts go to a deterministic four-state reducer (*Meets*, *Does Not Meet*, *Missing Information*, *Uncertain*) with fail-closed precedence. Every fact keeps a doc id, excerpt, page and bounding box. Cases are escalated if unresolved, if any fact's confidence is below 0.8, or if any fact lacks a source. Tested on 160 tasks from 29 construction projects. | Overview plus tiles raised accuracy by **10.6 points** (95% CI 4.3 to 18.0). Exact task correctness was only **15.9 to 20.5%**. False-pass rates were **38 to 52%**. Majority-vote confidence was 0.86 to 0.93 even when wrong (ECE 0.36 to 0.67). The systems are "unsuitable for autonomous approval". | (iii), (iv), (v): the single closest paper to our problem. Copy its verdict states, provenance schema and escalation rules, and cite its negative results to justify keeping a human in the loop. | https://arxiv.org/abs/2607.29058 |
| Nam, Jeong & Kim, *Deterministic integrity gates for LLM-assisted clinical manuscript preparation* (2026, arXiv) | Halt-on-fail pipeline. A tier of 21 deterministic detectors runs, and LLM probes are used only where interpretation is needed. | Seeded-defect ablation: gates detected **27/27** with no false positives on clean fixtures; a single-prompt LLM reviewer detected **11/27**. *Abstract-only.* | (ii), (iv), evaluation: direct evidence for deterministic checks plus seeded-defect evaluation. | https://arxiv.org/abs/2606.09500 |
| Xiong et al., *Can LLMs express their uncertainty?* (2024, ICLR) | Benchmarks verbalised, consistency-based and white-box confidence. | Verbalised confidence is **overconfident**. AUROC for failure prediction is only about 0.52 to 0.61. All methods struggle on professional-knowledge tasks. | (v): do not show "LLM says 95% confident" to reviewers. | https://arxiv.org/abs/2306.13063 |
| Mohri & Hashimoto, *Language models with conformal factuality guarantees* (2024, arXiv) | Conformal back-off makes outputs less specific until a coverage guarantee holds. | **80 to 90% correctness guarantees** while keeping most of the output. | (v), future work: calibrated abstention once reviewer labels exist. | https://arxiv.org/abs/2402.10978 |

**Also relevant:**
- RAG (Lewis et al., NeurIPS 2020): https://arxiv.org/abs/2005.11401
- AIS attribution standard (Rashkin et al., Computational Linguistics 2023): https://arxiv.org/abs/2112.12870
- SelfCheckGPT, sampling consistency (Manakul et al., EMNLP 2023): https://arxiv.org/abs/2303.08896
- Abstention survey (Wen et al., TACL): https://arxiv.org/abs/2407.18418
- Selective classification and risk-coverage curves (Geifman & El-Yaniv, NeurIPS 2017): https://arxiv.org/abs/1705.08500

---

## 5. Evaluation methodology

| Paper (year, venue) | Method | Reported results | Relevance (PS) | URL |
|---|---|---|---|---|
| Jia & Harman, *An analysis and survey of the development of mutation testing* (2011, IEEE TSE 37(5)) | Seed small faults ("mutants") and measure how many the test suite "kills". | Survey. | Gives us the vocabulary for "mutation testing of DPRs": mutation operators and a mutation score equal to recall on seeded defects. | https://doi.org/10.1109/TSE.2010.62 |
| Son et al., *SPOT* (2025, arXiv) | 83 papers with 91 real errors that were confirmed through errata. | Best recall about **21.1%**, precision about **6.1%**. Eight runs rarely found the same errors. | Evaluation: LLM-only review has low recall on real defects. Use it as the baseline we beat. | https://arxiv.org/abs/2505.11855 |
| Xi et al., *FLAWS* (2025/26, arXiv) | 713 paper-error pairs; errors inserted by an LLM into peer-reviewed papers; scored on identification and localisation. | Best: GPT-5 at **39.1%** identification at k=10. | Evaluation: injected-error protocol plus localisation scoring, which matches our "evidence must point to the right page" requirement. | https://arxiv.org/abs/2511.21843 |
| Cohen (1960); Landis & Koch (1977) | Cohen's κ for agreement between two raters on categorical labels, with interpretation bands. | Standard. | Inter-reviewer agreement on observation validity and severity. Use weighted κ for ordinal severity. | https://doi.org/10.1177/001316446002000104 |
| Babarytskyi et al. (2026), annotation finding | Ran a blind and a sighted annotation round of flagged items. | Sighted annotators **confirmed system flags more often** (anchoring). An LLM labeller agreed with a human at κ = 0.64. | Evaluation: build the gold standard **blind**, before looking at system output. | https://arxiv.org/abs/2611.41551 |

**Also relevant:**
- MEDEC (Ben Abacha et al., 2024): 3,848 clinical texts with injected errors of five types, with a doctor baseline. https://arxiv.org/abs/2412.19260
- PaperAudit-Bench (Tu et al., EMNLP 2026): more than 2,200 synthetic errors in eight categories. https://arxiv.org/abs/2601.19916
- ContraDoc (section 2) and Nam et al. (section 4) are also seeded-defect templates.

**How ACC papers report accuracy.**
- The convention is precision, recall and F1 of non-compliance detection against a manually built gold standard. Zhang & El-Gohary and Yang et al. both follow it.
- Some papers also report rule-extraction accuracy separately; Yang et al. report 79.5%.
- Code-generation papers report script success rates.
- Few report false passes, abstention or evidence correctness. Mushkani et al. is the exception, and reporting these would differentiate our submission.

---

## 6. Cost estimation and BOQ anomaly detection

| Paper (year, venue) | Method | Reported results | Relevance (PS) | URL |
|---|---|---|---|---|
| Babarytskyi, Bilova & Babarytskyi, *Explainable detection of anomalous unit prices in public procurement* (2026, arXiv) | Normalise units, group items by classification code and unit, screen with robust statistics and DBSCAN, then re-rank with monotone gradient boosting and explain with SHAP. Tested on 16,103 Prozorro items. | Average precision: first version 0.49 → best rule 0.51 → **learned ranker 0.81** (+0.30, 95% CI 0.10 to 0.44). Gross-extreme flags had to be kept separate to preserve recall on **unit-scale errors**. Labels came from an LLM with κ = 0.64 against a non-expert human. *Abstract-only.* | (i), (iv), (v): directly reusable design for BOQ unit-rate outliers. Group by item code and unit, use robust z-scores, flag ×10/×1000 errors separately, explain every flag. | https://arxiv.org/abs/2611.41551 |
| Deza, Ihshaish & Mahdjoubi, *ML approach to classifying construction cost documents into ICMS* (2022, arXiv) | Over 50,000 BoQ item descriptions from 24 UK infrastructure projects; RNN, CNN and TCN classifiers. | Average F1 **above 90%** across 32 ICMS categories. | (i), (iv): BOQ free text can be mapped to standard item codes, which enables per-item rate comparison and duplicate detection. | https://arxiv.org/abs/2211.07705 |
| Jafary, Shojaei, Rajabifard & Ngo, *AI-augmented construction cost estimation: ensemble NLP to align quantity take-offs with cost indexes* (2025, Int. J. Construction Management) | Nine similarity models compared; spaCy phrase matching combined with BERT embeddings. | 592 items priced. Total price within **−2.05%** of the quantity surveyor's BOQ, but about 17% item-level disagreement. *Search-snippet only; not opened.* | (iv): matching BOQ items to a rate database (for us, SoR or MoRTH data) is feasible, and item-level errors cancel out in totals, so check items, not just totals. | https://doi.org/10.1080/15623599.2025.2558070 |
| Fürstenberg, Hjelseth, Klakegg, Lohne & Lædre, *Automated quantity take-off in a Norwegian road project* (2024, Scientific Reports) | 48 IFC domain models plus 10 interviews on a real road project. | Automated take-off was reproducible across revisions for only **40%** of cost items. | (iv): quantities in road projects are fragile, so reasonableness and traceability checks add value. | https://doi.org/10.1038/s41598-023-50486-6 |
| TxDOT Project 0-7184 (UT Arlington, 2025, research report) | Unit-price database built from public bid data; neural, ensemble and mixed-effects models. | No single model fits every scenario. | Scalability: a historical-rate database is the long-term route, and NHAI holds this data. | https://rosap.ntl.bts.gov/view/dot/86897/dot_86897_DS1.pdf |

**Also relevant:**
- Modified z-score with the median absolute deviation, flagging |z| > 3.5 (Iglewicz & Hoaglin, 1993). The cheapest defensible outlier rule for small samples.
- Isolation Forest (Liu, Ting & Zhou, ICDM 2008). A multivariate screen once enough projects exist. https://doi.org/10.1109/ICDM.2008.17
- A Korean national-roadway BoQ work-code classifier (JCEM 149(2), 2023; not opened). https://doi.org/10.1061/JCEMD4.COENG-12730

**Implied BOQ check set for the hackathon.** All checks are deterministic unless marked.
1. **Arithmetic:** quantity × rate = amount, and sub-totals and totals add up.
2. **Units:** unit matches the item type (e.g., earthwork in cum, not sqm).
3. **Duplicates:** exact duplicates, then near-duplicates by normalised description similarity within the same chainage range. Confirm with the LLM only for candidates.
4. **Unit-rate outliers:** modified z-score by item code and unit against the project or SoR rates, plus a separate ×10/×1000 gross-error rule.
5. **Quantity reasonableness:** quantities per km or per structure (e.g., bearings per span, crash barrier length vs structure lengths) checked against values derived from the schedule. This is also a cross-document check (iii).
6. **Completeness:** every structure in the schedule has corresponding BOQ items.

---

## Recommended evaluation protocol (1 day)

**Goal.** Produce a one-page "Performance and Accuracy Assessment" table with honest numbers and 95% confidence intervals. It rests on three pillars: extraction accuracy, detection of seeded defects, and the quality of evidence and observations.

**Inputs.**
- One or two sample DPR packages, trimmed to about 150 to 300 pages:
  - the geometric-design chapter of the main report;
  - the structure schedule (bridges and culverts);
  - 10 to 20 GADs;
  - the BOQ workbook.
- Keep pristine copies.

**Schedule.**

1. **Blind gold set (09:00–11:00, two people).**
   - Before anyone looks at system output, two team members independently annotate about 150 atomic facts. Each fact records type, value, unit, document, page or cell, and bounding box.
   - Fact types: design speed, horizontal radius, superelevation, gradient, carriageway and shoulder width, structure chainage, span arrangement, structure length, and BOQ quantity, rate and amount.
   - Annotating blind avoids the anchoring effect reported by Babarytskyi et al. (2026).
   - Reconcile disagreements; record agreement as percent agreement (fields) and Cohen's κ (categorical fields).

2. **Mutation set (11:00–12:30, one person scripting).**
   - Write `make_mutants.py`, which generates 40 to 60 single-defect mutants from the pristine set and keeps a manifest with ground truth.
   - Edit spreadsheets with openpyxl. Edit text-layer PDFs with PyMuPDF redact-and-insert. For scanned pages, mutate the extracted intermediate representation instead, and label those cases "checker-level" rather than "end-to-end".
   - Suggested operators (about 5 instances each), with expected severity:
     - **M1** Radius below the minimum for the stated design speed (Critical).
     - **M2** Gradient above the ruling or limiting value (Major).
     - **M3** Superelevation outside the allowed range for the radius (Major).
     - **M4** Structure chainage shifted between schedule and report, e.g., 12+340 → 12+430 (Major).
     - **M5** Span arrangement differs between schedule and GAD title or notes (Major).
     - **M6** Structure deleted from one document (completeness; Major).
     - **M7** BOQ amount ≠ quantity × rate (Minor or Major by value).
     - **M8** BOQ duplicate line (Minor).
     - **M9** Unit-rate error of ×10 (Major).
     - **M10** Unit inconsistency, e.g., m vs km, or sqm vs cum (Minor).
     - **M11** Missing mandatory drawing or section (Advisory or Major).
   - Also keep **at least 5 clean controls**: pristine copies, or mutants of irrelevant text.

3. **Rule unit tests (12:30–13:00).**
   - For each encoded IRC or MoRTH rule, add boundary tests at limit − ε, limit and limit + ε.
   - Expect 100%. This shows the clause encoding is correct and separates checker errors from extraction errors (mutation-testing logic; Jia & Harman, 2011).

4. **Run (13:30–15:00).**
   - Run the pipeline on the pristine set and all mutants.
   - Log every extraction before and after the grounding gate, plus tokens, time and cost per 100 pages.

5. **Score (15:00–17:00).** Report the following metrics.

| Metric | Definition | Expected framing |
|---|---|---|
| Extraction P/R/F1 | Against the gold facts; exact match after normalisation (numbers within stated tolerance) | Per fact type, plus TEDS on 5 to 10 tables |
| Grounding pass rate | Share of LLM extractions whose value literally appears in the cited span | Show pre-gate vs post-gate; the gate should bring unsupported claims in the output to zero |
| Seeded-defect recall | Detected mutants / injected, per operator M1–M11 | Wilson 95% CI. With 50 mutants, 90% recall gives a CI of about 79 to 96% |
| Precision | True observations / all observations on mutants and clean controls, adjudicated by a reviewer | Genuine defects found in pristine documents count as true positives, but list them separately |
| False-pass rate | Seeded defects whose verdict was *Meets* | The critical safety metric (Mushkani et al., 2026) |
| Abstention rate | Share of checks ending in *Missing information* or *Uncertain* | Report with the risk-coverage trade-off |
| Evidence validity | Share of observations whose doc, page and value reference is correct (human spot check of 30) | Directly answers "no unsupported assertions" |
| Severity agreement | Weighted κ between system severity and reviewer severity on 30 to 50 observations | The human-in-the-loop measure |
| Reviewer acceptance | Accept / Modify / Reject rates from 2 reviewers | Plus κ between the two reviewers |
| Throughput | Pages per minute; cost per 1,000 pages | Scalability criterion |

6. **Baseline (optional, 30 min).**
   - Give one frontier LLM the same mutated documents with a single "review this DPR" prompt.
   - Report its recall and precision next to ours. The literature predicts low recall (SPOT, FLAWS, Nam et al.), which makes the comparison persuasive.

**Caveats to state in the document.**
- Seeded-defect recall only covers the defect types we chose to inject. It is not an estimate of recall on real, unanticipated defects, so list any genuine defects found in the pristine documents separately.
- The sample is small, so report confidence intervals.
- Mutants on scanned pages test the checker, not OCR.

---

## Citable one-liners for the concept note

1. "Rule-based compliance checking has a long-established four-stage structure: rule interpretation, model preparation, rule execution and reporting (Eastman et al., 2009). Our system implements the same stages for PDF and spreadsheet DPRs rather than BIM."
2. "LLM-only interpretation of highway design codes remains error-prone. On Chinese JTG highway-bridge specifications, 79.5% of LLM-extracted rules were correct, and compliance checking reached 76.9% F1 (Yang et al., 2025). We therefore encode IRC and MoRTH limits as deterministic, unit-tested rules and use the LLM only to locate and extract values."
3. "Pairing an LLM with a deterministic solver improved reasoning accuracy by 39.2% over standard prompting (Pan et al., 2023). Deterministic orchestration improved compliance-code accuracy by 82% over single-pass prompting (Anand et al., 2026)."
4. "Unverified citations are common: only 51.5% of sentences from generative search engines were fully supported by their citations (Liu et al., 2023). Every observation in our system is therefore gated on the cited value appearing literally at the cited page or cell."
5. "Recent work on construction-document checking found false-pass rates of 38 to 52% and miscalibrated self-agreement in LLM checkers, and judged them unsuitable for autonomous approval (Mushkani et al., 2026). Our design is fail-closed, treats missing evidence as a finding rather than a pass, and routes every observation to a human reviewer."
6. "Vision-language models read text on engineering drawings with up to 0.95 accuracy, but symbol-level understanding scores only 0.40 to 0.55 (Kondratenko et al., 2026). We therefore restrict drawing extraction to title blocks and annotations, and display the source crop for reviewer confirmation."
7. "Cross-document error detection without BIM is feasible when records are joined on shared identifiers. Gu et al. (2026) found 253 discrepancies between structural calculations and drawings by matching member codes. We use chainage as the join key across schedule, report, GAD and BOQ."
8. "In a seeded-defect evaluation, deterministic checks detected 27 of 27 injected defects, against 11 of 27 for a single-prompt LLM reviewer (Nam et al., 2026). We report accuracy the same way: recall per defect type on seeded mutants, precision on clean controls, and false-pass rate."
9. "In unit-price anomaly detection, robust statistical screening followed by learned ranking raised average precision from 0.51 to 0.81 (Babarytskyi et al., 2026). This is our upgrade path once NHAI reviewer labels accumulate."

---

## Gaps / could not verify

**No published work found**
- No peer-reviewed LLM-based ACC study on **IRC or MoRTH, AASHTO alignment or DMRB** geometric design. The nearest are the JTG highway-bridge study (Yang et al., 2025) and FHWA's IHSDM PRM, a tool rather than a paper. I did not search Chinese-language literature on JTG road-alignment checking.
- No benchmark of end-to-end **report ↔ schedule ↔ drawing ↔ BOQ** consistency checking on highway DPRs. Gu et al. (2026) and Mushkani et al. (2026) are the closest.
- No peer-reviewed work on **duplicate BOQ line detection** specifically. The duplicate check recommendation is inferred from classification and matching work.

**Numbers I could not verify**
- **Zhang & El-Gohary (2016):** exact precision and recall; the publisher blocked access to the abstract.
- **EC3 2026 Qwen-VL title-block paper (Peng et al.):** no numeric results. The full text was behind bot protection.
- **TUM title-block thesis (Heilmair, 2026):** a search snippet said Qwen3-VL-8B scored 0.716 vs Qwen2.5-VL-7B 0.5605 on a VLM-to-JSON metric. Unverified; the page was blocked.
- **TUM bridge-drawing VLM work:** I found only a 2025 software-lab project description and a thesis call building on Khan et al. (2411.03707); no TUM paper with results.
- **Senousy et al. (2026) review:** full text blocked (403), so I could not extract its tabulated accuracies.

**Partial or second-hand summaries**
- **Gu et al. (2026):** summarised from the TechXplore news report, not the paper.
- **Jafary et al. (2025):** summarised from a search snippet.
- **Korean roadway BoQ paper (JCEM 2023):** authors and results not retrieved.
- **Bridge KG-validation paper:** summarised from a TRID snippet, authors not retrieved.
- **Unreviewed 2026 preprints:** ARCHER, P4IR, LED-BENCH, Nam et al. and Babarytskyi et al. were summarised from their abstracts only. Mushkani et al. was read in full (HTML), but it is also an unreviewed preprint. Treat all their numbers as preliminary.
- **Venues:** I recorded venues as listed on arXiv. A few (Tam et al. 2024; Mohri & Hashimoto 2024; GriTS) may have later peer-reviewed versions that I did not confirm.

**Not academic, possibly relevant**
- A public GitHub repository (`Rishit1105/NHAI`, "PRAMAAN") surfaced in search. Its description says it checks DPR design values against IRC and MoRTH with clause-cited, severity-graded findings, which looks like another team working on this problem statement. I did not inspect it.

---

## Sources

**ACC**
- Eastman et al. 2009: https://doi.org/10.1016/j.autcon.2009.07.002
- Zhang & El-Gohary 2016: https://doi.org/10.1061/(ASCE)CP.1943-5487.0000346
- Zhang & El-Gohary 2017: https://doi.org/10.1016/j.autcon.2016.08.027
- Zheng et al. 2022: https://doi.org/10.1016/j.autcon.2022.104524
- CODE-ACCORD: https://arxiv.org/abs/2403.02231
- LLM-FuncMapper: https://arxiv.org/abs/2308.08728
- Fuchs et al. 2024: https://arxiv.org/abs/2407.21060
- Chen et al. 2024: https://doi.org/10.3390/buildings14071983
- Madireddy et al. 2025: https://doi.org/10.3390/electronics14112146 and https://arxiv.org/abs/2506.20551
- ARCHER: https://arxiv.org/abs/2607.25566
- P4IR: https://arxiv.org/abs/2606.22402
- Wan et al. 2025: https://arxiv.org/abs/2510.02634
- Yang et al. 2025: https://doi.org/10.3390/buildings15193465
- IHSDM PRM: http://ihsdm.org/public/html/user/prm/prm_em.5.html
- Senousy et al. 2026: https://orca.cardiff.ac.uk/id/eprint/188810/

**Document intelligence**
- PubTabNet/TEDS: https://arxiv.org/abs/1911.10683
- PubTables-1M: https://arxiv.org/abs/2110.00061
- GriTS: https://arxiv.org/abs/2203.12555
- OmniDocBench: https://arxiv.org/abs/2412.07626 and https://github.com/opendatalab/OmniDocBench
- Docling: https://arxiv.org/abs/2408.09869
- SpreadsheetLLM: https://arxiv.org/abs/2407.09025
- MMLongBench-Doc: https://arxiv.org/abs/2407.01523
- Lost in the Middle: https://arxiv.org/abs/2307.03172
- ContraDoc: https://aclanthology.org/2024.naacl-long.362
- Peeters et al.: https://arxiv.org/abs/2310.11244
- Gu et al. 2026: https://techxplore.com/news/2026-11-ai-method-documents-errors.html

**Drawings**
- Khan et al. 2024: https://arxiv.org/abs/2411.03707
- Khan et al. 2025: https://arxiv.org/abs/2510.21862
- Peng et al. EC3 2026: https://ec-3.org/publication/ec32026_252/
- Peng et al. EG-ICE 2025: https://doi.org/10.17868/strath.00093312
- Huang et al. 2026: https://arxiv.org/abs/2607.18997
- Lombardi et al. 2025: https://arxiv.org/abs/2504.08645
- Bridge KG validation: https://trid.trb.org/View/2767657
- eDOCr: https://doi.org/10.3389/fmtec.2023.1154132
- AECV-Bench: https://arxiv.org/abs/2601.04819
- LED-BENCH: https://arxiv.org/abs/2610.19571
- BlueprintSymVL: https://doi.org/10.1016/j.rineng.2025.108171
- MechVQA: https://arxiv.org/abs/2605.30794
- Blueprint: https://arxiv.org/abs/2602.13345
- TUM Software Lab 2025 description: https://cee.ed.tum.de/fileadmin/w00cbe/cms/Softwarelab/2025/17_SL2025_Description_TD_VLMs.pdf

**Grounding**
- RAG: https://arxiv.org/abs/2005.11401
- ALCE: https://arxiv.org/abs/2305.14627
- Liu et al. 2023: https://arxiv.org/abs/2304.09848
- AIS: https://arxiv.org/abs/2112.12870
- LangExtract: https://github.com/google/langextract
- JSONSchemaBench: https://arxiv.org/abs/2501.10868
- Tam et al.: https://arxiv.org/abs/2408.02442
- Logic-LM: https://arxiv.org/abs/2305.12295
- Mushkani et al.: https://arxiv.org/abs/2607.29058
- Nam et al.: https://arxiv.org/abs/2606.09500
- Xiong et al.: https://arxiv.org/abs/2306.13063
- SelfCheckGPT: https://arxiv.org/abs/2303.08896
- Mohri & Hashimoto: https://arxiv.org/abs/2402.10978
- Wen et al.: https://arxiv.org/abs/2407.18418
- Geifman & El-Yaniv: https://arxiv.org/abs/1705.08500

**Evaluation**
- Jia & Harman: https://doi.org/10.1109/TSE.2010.62
- MEDEC: https://arxiv.org/abs/2412.19260
- SPOT: https://arxiv.org/abs/2505.11855
- FLAWS: https://arxiv.org/abs/2511.21843
- PaperAudit-Bench: https://arxiv.org/abs/2601.19916
- Cohen 1960: https://doi.org/10.1177/001316446002000104
- TransportBench (context on LLM inconsistency in transportation engineering): https://arxiv.org/abs/2408.08302

**BOQ and cost**
- Babarytskyi et al.: https://arxiv.org/abs/2611.41551
- Deza et al.: https://arxiv.org/abs/2211.07705
- Jafary et al.: https://doi.org/10.1080/15623599.2025.2558070
- JCEM 2023 roadway BoQ: https://doi.org/10.1061/JCEMD4.COENG-12730
- Fürstenberg et al.: https://doi.org/10.1038/s41598-023-50486-6
- Isolation Forest: https://doi.org/10.1109/ICDM.2008.17
- TxDOT 0-7184: https://rosap.ntl.bts.gov/view/dot/86897/dot_86897_DS1.pdf
