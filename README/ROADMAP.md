# HIRE — Human-guided Intelligent Recruitment Engine: Project Roadmap (Evaluation, Experiments & Thesis Completion)

> **Context:** The core web application (frontend, backend, database, multi-method scoring engine, and blind mode UI) is fully built and operational (Stages 1–4 complete).  
> **Current Phase:** The software development phase has transitioned into the **experimental validation, data collection, benchmarking, and thesis evaluation phase** required for final academic defense.

---

## 1. Where We Are: Status Against the 4 Supervisor Phases

| Phase | Description | Current Status | Remaining Work |
| :---: | :--- | :---: | :--- |
| **Phase 1** | **Read** (Ingestion & Extraction) | **Mostly Done** | Parsing works reliably on digital CVs (PDF & DOCX). Still missing: Scanned image CVs (OCR fallback) and formal measured parsing accuracy ($F_1$ score). |
| **Phase 2** | **Rank and Explain** (Scoring & Dossier) | **Website Complete** | Methods A, B, and C functional with grounded evidence citations. Still missing: Method comparison against human rankings ($E_2$) and measured evidence verification rate. |
| **Phase 3** | **Trust and Learn** (Fairness & Auditing) | **Built & Operational** | Blind mode, immutable audit log, and HR decision support complete. Still missing: Counterfactual bias tests ($E_4$), repeat-run consistency tests ($E_3$), and learning-to-rank exploration. |
| **Phase 4** | **Scale and Validate** (User Study & Load) | **Not Started** | Formal load testing at scale, inference cost analysis, and human HR pilot study. |

> **Key Takeaway:** What remains is primarily **data collection, ground-truth labels, controlled experiments, and the ML/evaluation step**, not additional website features.

---

## 2. Thesis Priorities (Protecting the Academic Decision)

* **MUST HAVE (Core Thesis Requirements):**
  1. **OCR Fallback:** Support for scanned image CVs via Tesseract.
  2. **Evaluation Dataset:** 60–100 CVs with human ground-truth reviewer labels.
  3. **Parsing Accuracy ($E_1$):** Formal precision, recall, and $F_1$ evaluation (digital vs. scanned).
  4. **Scoring Method Comparison ($E_2$):** Empirical benchmark of Methods A, B, and C against human recruitment rankings.
  5. **Bias & Leakage Test ($E_4$):** Controlled counterfactual testing of blind mode on vs. off.
  6. **Final Thesis Write-Up:** Comprehensive methodology, experiment results, and defense presentation.

* **SHOULD HAVE (High-Impact Additions):**
  1. **LLM Judge & Consistency ($E_3$):** Method D evaluation across 5 repeat runs and cost per 100 CVs.
  2. **Learning-to-Rank Model:** Training a ranker on reviewer labels to test if learned weights outperform heuristic weights.
  3. **HR Recruiter Pilot Study:** 2–3 HR users evaluating 20–50 CVs (measuring time per CV, shortlist overlap, usability).

* **COULD HAVE (Nice-to-Have if Time Permits):**
  1. Large-scale asynchronous load testing (Celery/Redis queue benchmark).
  2. Automated candidate interview question generator.

* **DEMO ONLY (Not Part of Core Research Scope):**
  1. Email dispatch automation and calendar interview scheduling.

---

## 3. 10-Week Execution Schedule

| Week | Focus Area | Specific Actions | Target Deliverable |
| :---: | :--- | :--- | :--- |
| **Week 1** | **Robust Reading & Setup** | • Activate OCR fallback for scanned CVs and image uploads.<br>• Refine candidate filter edge-cases.<br>• Tag current codebase in git as `v1.0.0`.<br>• **Contact 2–3 recruitment reviewers to secure labeling commitment.** | Scanned CV support active; Codebase tagged as `v1.0.0` |
| **Week 2** | **Dataset Assembly** | • Collect 60–100 CVs (public, synthetic, consented; ~15–20% scanned).<br>• Write 2–3 detailed job descriptions.<br>• Split dataset into **Dev Set (60%)** and **Test Set (40%)**. | Dataset v1 & Data Documentation Sheet |
| **Week 3** | **Parsing Accuracy ($E_1$)** | • Hand-label ground-truth profiles for 30 CVs.<br>• Build automated $F_1$ evaluation script.<br>• Benchmark digital vs. scanned extraction accuracy.<br>• Identify and fix top extraction error categories. | Extraction Accuracy Benchmark Table ($E_1$) |
| **Week 4** | **Method Comparison ($E_2$)** | • Run Methods A, B, and C on Dev Set against human rankings.<br>• Tune semantic thresholds and subscore weights strictly on Dev Set.<br>• Measure correlation with human reviewer selections. | **Supervisor Checkpoint 1:** Methods Comparison Results Table |
| **Week 5** | **Judge & Consistency ($E_3$)** | • Enable Method D (LLM rubric judge).<br>• Run 5 repeat iterations per candidate to measure score variance/stability.<br>• Profile API latency and cost per 100 CVs. | Consistency & Token Cost Analysis Report |
| **Week 6** | **Fairness & Bias Tests ($E_4$)** | • Build counterfactual CV generator (swapping names, genders, and locations while keeping skills constant).<br>• Measure score drift with Blind Mode ON vs. OFF.<br>• Audit API payloads for identity leakage. | Comprehensive Bias Mitigation Report ($E_4$) |
| **Week 7** | **Learning-to-Rank** | • Use subscores as feature vectors.<br>• Train lightweight ranking model (e.g., RankSVM / LambdaMART) using cross-validation.<br>• Compare learned weights against manual heuristic weights. | Machine Learning Experiment Report |
| **Week 8** | **Scale & Optimization** | • Implement caching for sentence embeddings.<br>• Benchmark batch throughput (ThreadPool vs. Async).<br>• Run synthetic load test (100–300 CV batch). | **Supervisor Checkpoint 2:** Throughput & Scalability Benchmark |
| **Week 9** | **HR Pilot Study** | • Conduct user study with 2–3 HR recruiters evaluating 20–50 CVs.<br>• Compare manual screening time vs. tool-assisted screening time.<br>• Measure shortlist overlap and system usability scale (SUS). | HR Pilot Case Study & Usability Metrics |
| **Week 10** | **Final Test & Defense Prep** | • **Run unseen Test Set ONCE** for final thesis numbers.<br>• Compile final thesis document and charts.<br>• Record backup demonstration video.<br>• Prepare defense slide deck. | Final Thesis Report & Defense Presentation |

---

## 4. Contingency Plan: Scope Trimming

If the project deadline is compressed to fewer than 10 weeks, reduce scope strictly in this order:

1. **Cut 1 (Week 8):** Skip large-scale distributed load testing; keep local batch metrics.
2. **Cut 2 (Week 5):** Simplify Method D repeat runs; focus on Methods A, B, and C.
3. **Cut 3 (Week 7):** Omit the machine learning Learning-to-Rank model; defend Method C's weighted hybrid approach.
4. **CRITICAL NEVER-CUT CORE:**  
   **Weeks 1–4 (OCR, Dataset, Parsing $E_1$, Methods $E_2$), Week 6 (Bias $E_4$), and Week 10 (Final Test & Write-Up) must NEVER be cut.**

---

## 5. Critical Path & Research Rules

1. **Reviewer Ground-Truth Labels:** The primary bottleneck. All ranking evaluation (Weeks 4–7) depends on human labels. Recruit reviewers immediately in Week 1.
2. **Dataset Integrity:** Required for every subsequent experiment.
3. **Holdout Test Set Discipline:** **Never touch or evaluate against the Test Set until Week 10.** Early access to the test set invalidates academic findings due to data snooping / overfitting.

---

## 6. Weekly Rhythm & Progress Tracking

* **Time Commitment:** Dedicate **10–12 focused hours per week**:
  * *Deep Work Block (Weekend / Free Day):* Running experiments, building evaluation scripts, data labeling.
  * *Evening Blocks (2–3 times/week):* Analyzing results, documenting findings, thesis chapter drafting.
* **Weekly Progress Log:** Record what was built, one empirical chart or screenshot, and next week's goal.
* **Supervisor Checkpoints:**
  * **Checkpoint 1 (Week 4):** Live system, parsing accuracy ($E_1$), and initial A/B/C comparison table ($E_2$).
  * **Checkpoint 2 (Week 8):** Fairness/bias audit report ($E_4$), learning-to-rank findings, and scalability numbers.
  * **Final Defense (Week 10):** Unseen test set results, HR pilot case study, final report, and live demo.

---

## 7. Immediate Next 7 Days (Action Plan)

- [ ] **Action 1:** Reach out to 2–3 HR practitioners or senior engineers to recruit them for labeling ~30 CVs.
- [ ] **Action 2:** Verify and enable Tesseract OCR fallback for scanned PDF/image inputs.
- [ ] **Action 3:** Begin assembling the initial 60–100 CV evaluation corpus and define 3 benchmark job descriptions.
