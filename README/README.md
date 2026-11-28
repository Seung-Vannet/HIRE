# HIRE — Human-guided Intelligent Recruitment Engine

> **Academic Thesis Project:** HIRE (Human-guided Intelligent Recruitment Engine) — AI-Assisted Candidate Screening for HR.  
> **Status:** Software Stages 1–4 are **100% COMPLETE and VERIFIED**.  
> 
> 📚 **Companion Documentation:**
> - 📋 **[HANDOVER.md](HANDOVER.md)**: **Master agent handover & knowledge base** (All-in-one comprehensive guide for incoming AI agents and developers).
> - 💡 **[PROJECT_CONCEPT.md](PROJECT_CONCEPT.md)**: Academic problem statement, ATS failure modes, core philosophy, ethical AI principles, and thesis research contributions.
> - 🗺️ **[ROADMAP.md](ROADMAP.md)**: 10-week experiment execution plan, dataset labeling, supervisor checkpoints, and evaluation milestones.

---

## 1. Product Summary & Core Tenets

**HIRE** (Human-guided Intelligent Recruitment Engine) is an AI-Assisted Candidate Screening tool for HR — an explainable, privacy-first recruitment screening system designed to assist human HR officers in evaluating large volumes of candidate applications. It focuses on transparency, grounded evidence verification, and mitigation of unconscious bias.

### Core Tenets:
1. **Decision Support Only:** The system **never** rejects anyone automatically. All decisions (`Shortlist`, `Interview`, `Not Shortlisted`) remain strictly with human recruiters.
2. **Grounded Explainability:** Every matched requirement cites an exact evidence snippet extracted directly from the candidate's CV. If an extracted snippet cannot be verified verbatim or near-verbatim in the raw text, it is discarded by the backend explainer.
3. **Privacy & Blind Screening:** Blind mode is **ON by default**. Candidate names, contact details (email, phone, location), and gender markers are redacted across all list views, profile cards, and raw CV viewers until a candidate is shortlisted/invited or blind mode is intentionally toggled off by HR.
4. **Reproducibility & Auditability:** Every screening score, profile correction, and HR decision is permanently logged into an immutable audit trail.

---

## 2. System Architecture

```
                                  ┌────────────────────────┐
                                  │   React 18 + Vite UI   │
                                  │ (TypeScript, Tailwind) │
                                  └───────────┬────────────┘
                                              │ REST API / JWT
                                              ▼
                                  ┌────────────────────────┐
                                  │     FastAPI Server     │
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

### Directory Structure:
```
project/
├── backend/
│   ├── app/
│   │   ├── api/             # API routes: auth, jobs, candidates, scoring, audit, admin
│   │   ├── core/            # Configuration, logging, JWT security
│   │   ├── db/              # SQLAlchemy session & canonical skill alias seeding
│   │   ├── llm/             # Pluggable LLM providers (MockProvider & live APIProvider)
│   │   ├── models/          # SQLAlchemy ORM models (User, Job, Candidate, Score, Decision, AuditLog)
│   │   ├── schemas/         # Strict Pydantic v2 schemas
│   │   ├── services/
│   │   │   ├── ingest/      # File validation (magic bytes), safe ZIP extraction, text extraction
│   │   │   ├── normalize/   # Date interval merging (no double counting), deduplication
│   │   │   ├── scoring/     # Methods A, B, C, D, anonymization & leakage detection
│   │   │   └── explain/     # Grounded evidence verification against CV text
│   │   └── workers/         # Multi-threaded JobRunner pipeline
│   ├── tests/               # 44 comprehensive pytest unit & integration tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/             # Centralized API client & TypeScript interfaces
│   │   ├── components/      # ScoreBar, KnockoutBadge, StatusChip, WeightSliders, Navbar
│   │   ├── hooks/           # useAuth JWT hook with local storage persistence
│   │   └── pages/           # Login, Jobs, JobForm, JobDetail (3 tabs), CandidateDetail, Audit
│   ├── package.json
│   ├── vite.config.ts
│   └── nginx.conf           # Production reverse proxy config
├── scripts/
│   └── generate_demo_data.py# Synthetic CV generator (~30 files) with edge cases & database seeder
├── docker-compose.yml       # Multi-container orchestration
└── cv_screener.db           # SQLite database
```

---

## 3. Scoring Methods Specification

The app stores scores per candidate per method so they can be compared side-by-side on the leaderboard:

| Method | Technique | Description |
| :--- | :--- | :--- |
| **Method A** | Classical Keyword Baseline | TF-IDF Cosine Similarity between job requirements and CV text using scikit-learn. |
| **Method B** | Dense Semantic Embeddings | Cosine similarity between job requirements and CV profiles using `sentence-transformers` (`all-MiniLM-L6-v2`) with threshold matching ($\ge 0.70$). |
| **Method C** | **Hybrid (Primary)** | Combines **Knockout Gates** (must-have skills, languages, minimum degree) with **Semantic Skills**, **Role Relevance** (embedding similarity $\ge 0.60$ for past roles), and non-overlapping experience intervals. Weighted combination of Skills, Experience, Education, and Language. |
| **Method D** | LLM Rubric Judge | Direct rubric scoring via language model (behind `METHOD_D_ENABLED=true` flag). |

---

## 4. Quickstart Guide

### Option A: Running with Docker Compose (Recommended)

1. Clone or navigate to the repository directory:
   ```bash
   cd /path/to/project
   ```

2. Start all containers (Backend on port 8000, Frontend on port 5173):
   ```bash
   docker-compose up --build
   ```

3. Open your browser and navigate to:
   - **Frontend UI:** `http://localhost:5173`
   - **Interactive API Docs:** `http://localhost:8000/api/docs`

4. Login with default administrator credentials:
   - **Email:** `hr_admin@company.com`
   - **Password:** `SecurePassword123!`

---

### Option B: Running Locally (Development Mode)

#### 1. Backend Setup:
```bash
# Create and activate Python 3.11 virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt

# Start backend server with reload
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Frontend Setup:
```bash
cd frontend

# Install node dependencies
npm install

# Start Vite development server
npm run dev
```
Access the application at `http://localhost:5173`.

---

## 5. Demo Data Generator & Edge Cases

To generate ~30 synthetic CVs and pre-populate the database with live demonstration data across 3 vacancy roles:

```bash
# Generate synthetic files and seed the database
PYTHONPATH=. ./.venv/bin/python scripts/generate_demo_data.py --seed-db
```

### Pre-Configured Demo Vacancies & Candidates:
1. **Senior Python Backend Developer (12 candidates):**
   - High-performing matches (FastAPI, Docker, PostgreSQL, Redis).
   - **Exact Duplicate File:** `py_08_exact_dup` (exact SHA-256 match of `py_01`).
   - **Fuzzy Duplicate:** `py_09_fuzzy_dup` (same email/phone with minor name variation).
   - **Knockout Trigger (Skill):** `py_10_knockout_skill` (Java/C++ expert with no Python).
   - **Knockout Trigger (Degree):** `py_11_knockout_edu` (High School only; Bachelor's required).
   - **Needs Review:** `py_12_needs_review` (Short text $< 200$ chars).

2. **Data Scientist / Machine Learning Engineer (10 candidates):**
   - High-performing matches (Python, PyTorch, Scikit-learn, Master's degrees).
   - **Exact Duplicate:** `ds_06_exact_dup`.
   - **Fuzzy Duplicate:** `ds_07_fuzzy_dup`.
   - **Knockout Trigger (Skill):** `ds_08_knockout_skill` (BI Analyst with no PyTorch/ML).
   - **Chronology Anomaly:** `ds_09_weird_dates` (reversed dates to test confidence gate).

3. **Product Manager (8 candidates):**
   - Candidates evaluated on Agile, Scrum, Product Roadmaps, and User Stories.
   - **Knockout Trigger:** `pm_06_knockout_skill` (Graphic designer with no Agile/Scrum).
   - **Fuzzy Duplicate:** `pm_07_fuzzy_dup`.
   - **Knockout Trigger (Degree):** `pm_08_knockout_edu`.

---

## 6. Key Application Features

### 1. Blind Screening & Data Privacy
- Blind mode is activated by default on every vacancy.
- Candidate real names are masked (`Candidate #<id>`), emails, phone numbers, locations, and gender pronouns are scrubbed.
- When an HR officer submits a decision to **Shortlist** or **Invite to Interview**, the candidate's real identity unmasks across all views.
- HR can toggle Blind Mode on or off at any time from the Job Details header.

### 2. Explainable Dossier & Evidence Highlighting
- Dual-pane candidate dossier:
  - **Left Pane:** Complete extracted raw CV text with in-text search.
  - **Right Pane:** Visual score breakdown and requirement explanations. Clicking any requirement evidence snippet immediately highlights the verbatim citation in the raw CV text.

### 3. HR Profile Verification & Manual Corrections
- Recruiters can manually edit extracted skills, experience, or education.
- Saving corrections flags the candidate as `HR Verified` and logs the previous and updated values in the audit trail.

### 4. Shortlist Export (CSV & XLSX)
- From the Ranked Leaderboard, click **CSV** or **Excel (.xlsx)** to download a complete screening report including candidate IDs, labels, scores, subscores, knockout status, and HR recruitment notes.

### 5. Immutable Audit Trail
- Accessible via the top navigation bar (`/audit`).
- Searchable and filterable by entity (`job`, `candidate`, `user`) and action (`CREATE_JOB`, `UPLOAD_CVS`, `RECORD_DECISION`, `UPDATE_CANDIDATE_PROFILE`, `RESCORE_JOB`).

---

## 7. Running the Test Suite

### Backend Pytest Suite:
```bash
PYTHONPATH=. ./.venv/bin/pytest -v backend/tests
```
*(All 44 automated unit and integration tests pass in ~8 seconds).*

### Frontend Production Build Test:
```bash
cd frontend
npm run build
```
*(TypeScript check + Vite production bundle compiles cleanly with 0 errors).*

---

## 8. Configuration Reference (`.env`)

| Variable | Default | Description |
| :--- | :--- | :--- |
| `PROJECT_NAME` | `"HIRE"` | Application title |
| `DATABASE_URL` | `"sqlite:///./cv_screener.db"` | SQLite or PostgreSQL connection string |
| `SECRET_KEY` | *(jwt key)* | Key used to sign JWT session tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` | Session duration (8 hours) |
| `LLM_PROVIDER` | `"mock"` | Provider: `mock`, `openai`, `anthropic`, `gemini` |
| `LLM_API_KEY` | `""` | API key if live LLM provider is selected |
| `LLM_MODEL` | `"gpt-4o-mini"` | Model name for live extraction |
| `EMBEDDING_MODEL` | `"all-MiniLM-L6-v2"` | Sentence transformer embedding model |
| `SEMANTIC_SKILL_THRESHOLD` | `0.70` | Cosine similarity cutoff for semantic skill equivalence |
| `ROLE_RELEVANCE_THRESHOLD` | `0.60` | Cosine similarity cutoff for relevant past roles |
| `METHOD_D_ENABLED` | `false` | Enable/disable experimental Method D LLM judge |
| `OCR_ENABLED` | `false` | Fallback OCR extraction for image-only PDFs |

---

## 9. Academic Methodology & Known Limitations

### Thesis Methodology:
1. **Non-Overlapping Work Duration:** Standard resume screeners often double-count concurrent or overlapping job dates. This system implements an interval-merging algorithm (`merge_overlapping_intervals`) that computes net contiguous months.
2. **Canonical Skill Aliasing:** 146 canonical skill aliases are seeded into the database, normalizing variations such as `js` $\rightarrow$ `JavaScript`, `k8s` $\rightarrow$ `Kubernetes`, and `postgres` $\rightarrow$ `PostgreSQL`.
3. **Anti-Hallucination Evidence Constraint:** Large Language Models are prone to inventing candidate qualifications. The explainer verifies that any cited evidence exists as an actual substring in the CV text before presenting it to recruiters.

### Known Limitations & Future Work:
- **Language Scope:** MVP strictly evaluates English CVs. Multilingual screening (e.g., German, French, Vietnamese) is slated for future iterations.
- **External Scraping:** In adherence to privacy-by-design principles, the system does not scrape LinkedIn, GitHub, or social media profiles.
- **OCR Throughput:** Full OCR processing of large scanned PDF batches is computationally intensive and should be backed by asynchronous Celery/Redis workers in high-volume enterprise deployments.
