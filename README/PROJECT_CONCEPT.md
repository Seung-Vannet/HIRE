# HIRE — Human-guided Intelligent Recruitment Engine: Project Concept & Core Philosophy

> **Project Title:** HIRE (Human-guided Intelligent Recruitment Engine) — AI-Assisted Candidate Screening for HR  
> **Academic Context:** Final-Year Engineering & Computer Science Thesis Project  
> **System Classification:** Human-in-the-Loop Decision Support System (AI-Assisted Recruitment)

---

## 1. Executive Summary

**HIRE** (Human-guided Intelligent Recruitment Engine) is an AI-Assisted Candidate Screening web application engineered to assist HR recruitment teams in evaluating large volumes of candidate applications.

Unlike conventional Applicant Tracking Systems (ATS) that function as opaque "black boxes" and automatically reject candidates based on crude keyword matches, HIRE is designed as a **transparent decision-support tool**. It prioritizes **grounded evidence verification**, **algorithmic fairness via blind screening**, and **strict human oversight**. The system never makes autonomous hiring or rejection decisions; rather, it empowers human recruiters to make informed, evidence-based, and unbiased choices rapidly.

---

## 2. Problem Statement & Motivation

Traditional recruitment software suffers from four fundamental flaws:

### 1. The "Black Box" Dilemma & Lack of Trust
Most commercial ATS solutions assign candidates an arbitrary percentage score without explaining *why* or *where* the qualification was found. Recruiters are forced to either blindly trust an opaque number or manually read every resume anyway, nullifying the efficiency gains of automated screening.

### 2. High Risks of Automated Rejection
When systems are programmed to automatically reject applicants:
- Qualified candidates with non-standard formatting or synonymous phrasing are mistakenly discarded (false negatives).
- Recent AI/LLM tools frequently **hallucinate** candidate skills or credentials that do not exist in the source document.
- Automated rejection creates serious legal, ethical, and reputational risks under modern employment and AI compliance frameworks (e.g., EU AI Act, EEOC guidelines).

### 3. Unconscious Demographic Bias
Human recruiters and unconstrained AI models routinely demonstrate unconscious bias influenced by candidate names, gender cues, photos, physical locations, or graduation years. This undermines diversity, equity, and inclusion (DEI) initiatives.

### 4. Experience Calculation Inaccuracies
Standard recruitment tools compute years of experience through naive arithmetic, often **double-counting concurrent or overlapping roles** (e.g., a candidate working two part-time freelance projects concurrently for 12 months is mistakenly credited with 24 months of experience).

---

## 3. The 4 Foundational Pillars (Core Tenets)

```
┌────────────────────────────────────────────────────────────────────────┐
│                           HIRE ARCHITECTURE                            │
├──────────────────┬──────────────────┬──────────────────┬───────────────┤
│    PILLAR 1      │    PILLAR 2      │    PILLAR 3      │   PILLAR 4    │
│ Decision Support │ Grounded Evidence│  Blind Mode by   │ Multi-Method  │
│  (No Auto-Reject)│ (Anti-Hallucinate│     Default      │  Comparative  │
│  Human in Loop   │ Exact Citations) │ (Fairness/DEI)   │  Scoring Rigor│
└──────────────────┴──────────────────┴──────────────────┴───────────────┘
```

### Pillar 1: Decision Support Only (Never Auto-Reject)
* **The Rule:** The system **never** rejects any candidate automatically.
* **Human-in-the-Loop:** All final decisions remain strictly with human HR officers. 
* **Terminology:** The interface supports `"Shortlist"`, `"Interview"`, and `"Not Shortlisted"`. The word **"Reject"** is explicitly banned from the database and user interface to reinforce that candidates are not discarded by an algorithm.

### Pillar 2: Grounded Explainability & Verification
* **The Rule:** Every score awarded must cite an exact evidence quote extracted directly from the candidate's CV.
* **Anti-Hallucination Gate:** An internal verification engine (`create_verified_explanation`) checks every LLM-extracted snippet against the candidate's raw text. If an extracted snippet does not exist verbatim or near-verbatim in the CV, **the snippet is discarded and zero credit is awarded**.
* **Interactive Dossier:** Recruiters can click any requirement in the score breakdown, and the web interface immediately jumps to and highlights the verbatim citation in the raw CV text.

### Pillar 3: Blind Screening by Default (Mitigating Bias)
* **The Rule:** Blind mode is **ON by default** for every job vacancy.
* **Redaction Scope:** Candidate real names, contact details (email addresses, phone numbers, physical locations), and gender pronouns/honorifics (`Mr.`, `Mrs.`, `Ms.`, `he/him`, `she/her`, `they/them`) are scrubbed from candidate lists, profile summaries, and raw CV viewers.
* **Bias Lock:** Original CV downloads are locked while in blind mode to prevent recruiters from bypassing anonymization prior to evaluation.
* **Unmasking Lifecycle:** A candidate's real identity and contact info are revealed **only after** an HR recruiter reviews their qualifications on merit and submits a decision to `"Shortlist"` or `"Invite to Interview"`.

### Pillar 4: Multi-Method Comparative Scoring Rigor
The application computes and stores scores across multiple distinct algorithmic paradigms so recruiters and researchers can compare them side-by-side:

| Method | Algorithmic Paradigm | Function & Characteristics |
| :---: | :--- | :--- |
| **Method A** | **Classical Keyword Baseline** | Scikit-learn TF-IDF Vectorizer + Cosine Similarity between job requirements and CV text. Serves as the traditional baseline. |
| **Method B** | **Dense Semantic Embeddings** | `sentence-transformers` (`all-MiniLM-L6-v2`) generating dense vector embeddings. Matches candidate profiles against job criteria using cosine similarity and per-skill semantic thresholds ($\ge 0.70$). |
| **Method C** | **Hybrid Model (Primary)** | Combines **Knockout Gates** (mandatory must-have skills, languages, minimum degrees) with **Non-Overlapping Experience Duration**, semantic skill coverage, and role relevance embeddings ($\ge 0.60$). Candidates who fail knockouts are visible and ranked below passers. |
| **Method D** | **LLM Rubric Judge** | Direct multi-criteria evaluation via language models following an explicit scoring rubric (accessible behind an experimental flag). |

---

## 4. What Does the System Do? (Core Capabilities)

### 1. Secure Multi-Format Bulk Ingestion
* Ingests individual PDF, DOCX, or bulk ZIP archives containing up to 300 resumes per batch.
* Validates true file formats via header magic bytes (preventing renamed malicious binaries).
* Safe archive decompression with directory-traversal protection (Zip-Slip defense).
* Computes SHA-256 hashes for immediate exact file duplicate detection.

### 2. Information Extraction & Normalization
* High-speed text extraction using PyMuPDF (`fitz`) and `python-docx` with OCR fallback.
* Normalizes candidate tech skills using **146 pre-seeded canonical aliases** (e.g., `k8s` $\rightarrow$ `Kubernetes`, `js` $\rightarrow$ `JavaScript`, `postgres` $\rightarrow$ `PostgreSQL`).
* Deduplicates candidates fuzzily across phone numbers and email addresses.
* Flags low-confidence parses (future dates, inverted chronology, $<200$ characters) as `Needs Review` for manual recruiter verification.

### 3. Net Experience Calculation (No Double-Counting)
* Implements interval arithmetic (`merge_overlapping_intervals`) that merges concurrent or overlapping job dates into a contiguous set of months, ensuring accurate, fair experience evaluation.

### 4. Interactive Human Review & Profile Correction
* Recruiters can inspect extracted skills, experience, and degrees.
* Recruiters can manually edit extracted fields directly in the UI. Saving corrections marks the profile as `HR Verified` and permanently records the modification in the audit trail.

### 5. Shortlist Export & Immutable Audit Logging
* Comprehensive search and filtering across all system actions (`CREATE_JOB`, `UPLOAD_CVS`, `UPDATE_CANDIDATE_PROFILE`, `RECORD_DECISION`, `RESCORE_JOB`).
* Export ranked shortlists to **CSV** or styled **Excel (.xlsx)** spreadsheets, with identity masking automatically enforced if blind mode is active.

---

## 5. System Architecture & Tech Stack

```
                                  ┌────────────────────────┐
                                  │   React 18 + Vite UI   │
                                  │ (TypeScript, Tailwind) │
                                  └───────────┬────────────┘
                                              │ REST API (JSON / JWT)
                                              ▼
                                  ┌────────────────────────┐
                                  │     FastAPI Server     │
                                  │      (Python 3.11)     │
                                  └───────────┬────────────┘
                                              │
                      ┌───────────────────────┼───────────────────────┐
                      ▼                       ▼                       ▼
            ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
            │ Ingestion Pipeline│   │ Background Queue │   │  Scoring Engine  │
            │ (PyMuPDF, docx,  │    │  (JobRunner /    │    │ (Methods A, B,   │
            │  magic validator)│    │   ThreadPool)    │    │   C-Hybrid, D)   │
            └─────────┬────────┘    └─────────┬────────┘    └─────────┬────────┘
                      │                       │                       │
                      └───────────────────────┼───────────────────────┘
                                              ▼
                                  ┌────────────────────────┐
                                  │  SQLite (Portable to   │
                                  │  PostgreSQL) + Storage │
                                  └────────────────────────┘
```

* **Frontend:** React 18, TypeScript 5, Vite 5, Tailwind CSS 3, TanStack Query 5, React Router 6, Lucide Icons.
* **Backend:** Python 3.11, FastAPI, Pydantic v2, Uvicorn, Passlib (Bcrypt), PyJWT.
* **Database & Storage:** SQLite (`cv_screener.db`) via SQLAlchemy 2.0 ORM; local partitioned storage (`uploads/{job_id}/...`).
* **Machine Learning & NLP:** `sentence-transformers` (`all-MiniLM-L6-v2`), Scikit-learn (TF-IDF), PyMuPDF (`fitz`), `python-docx`, Tesseract OCR.
* **Packaging & DevOps:** Docker, Docker Compose, Nginx (Alpine), Pytest (48 automated tests).

---

## 6. Academic Thesis Relevance & Research Objectives

For an engineering degree thesis, building the web application is only half of the requirement. The scientific contribution lies in **empirical evaluation and comparative analysis**:

1. **Extraction Accuracy ($E_1$):** Quantifying parsing precision, recall, and $F_1$ score across standard digital resumes vs. messy scanned documents.
2. **Algorithmic Ranking Correlation ($E_2$):** Comparing Methods A, B, and C against human recruitment professionals (using ranking correlation metrics like Spearman's $\rho$ and NDCG).
3. **Reproducibility & Consistency ($E_3$):** Measuring score stability and token costs across repeat evaluations.
4. **Algorithmic Bias Mitigation ($E_4$):** Demonstrating measurable reduction in demographic score variance using controlled counterfactual resumes (swapping gender/names while holding qualifications constant).
5. **Human Productivity Impact:** Measuring reduction in recruiter screening time per application and user satisfaction in an HR pilot study.
