# HIRE — MASTER AGENT HANDOVER & KNOWLEDGE BASE
> **Instructions for the Incoming AI Agent:**  
> Read this entire document first before taking any action. This file contains the complete system architecture, business logic, academic tenets, current state, and execution roadmap. With this document alone, you have full context to continue development, run experiments, or assist the student without missing a step.

---

## 1. PROJECT IDENTITY & ACADEMIC TENETS

### Project Overview
* **Name:** HIRE (Human-guided Intelligent Recruitment Engine) — AI-Assisted Candidate Screening for HR
* **Purpose:** An explainable, privacy-first, bulk CV-screening decision support web application tailored for HR recruitment teams.
* **Context:** Final-year university engineering/computer science thesis project.
* **Guiding Principle:** **Correctness, explainability, reproducibility, and clean code take strict priority over adding flashy or unlisted features.**

### The 4 Non-Negotiable Core Tenets:
1. **Decision Support Only (NEVER Auto-Reject):**  
   The system **NEVER** rejects any applicant automatically. Final decisions remain strictly with the human HR officer.  
   *Allowed statuses:* `"Shortlist"`, `"Interview"`, and `"Not Shortlisted"` (initial: `"New"`).  
   *Strict Rule:* The word `"Reject"` is **banned** from UI labels, database models, and code logic.
2. **Grounded Explainability & Anti-Hallucination:**  
   Every score and matched requirement must cite an exact evidence snippet extracted directly from the candidate's CV. If an LLM-extracted snippet cannot be verified verbatim or near-verbatim as a substring in the raw CV text, the backend verification engine (`create_verified_explanation`) **discards the snippet and awards zero score**.
3. **Privacy & Blind Screening by Default:**  
   Blind mode is **ON by default** on every job vacancy. In blind mode:
   * Names, emails, phone numbers, physical locations, and gender pronouns (`he/she/him/her/they`, `Mr./Mrs./Ms.`) are scrubbed from list views, profile cards, and raw CV viewers.
   * Downloading the original unredacted CV file is **bias-locked** (disabled).
   * **Unmasking Lifecycle:** The candidate's real identity, contact info, unredacted CV, and file download unlock **only after** an HR recruiter reviews their qualifications on merit and submits a decision to `"Shortlist"` or `"Invite to Interview"` (or if HR explicitly toggles Blind Mode OFF).
4. **Scope Boundaries:**  
   English CVs only (MVP). Formats: PDF, DOCX, ZIP. In adherence to privacy-by-design, **no external web scraping** of LinkedIn, GitHub, or social media.

---

## 2. TECH STACK & LOCAL ENVIRONMENT

| Layer | Technology | Configuration / Version | Notes |
| :--- | :--- | :--- | :--- |
| **Language** | Python | `3.11.18` | Virtualenv: `./.venv/bin/python` |
| **Backend Framework** | FastAPI | `0.115.x` | REST API, auto Swagger docs at `/docs` |
| **Server** | Uvicorn | `0.30.x` | ASGI web server |
| **Data Validation** | Pydantic v2 | Strict JSON models with custom field validators |
| **ORM & Database** | SQLAlchemy 2.0 | SQLite (`./cv_screener.db`) | Portable to PostgreSQL |
| **Authentication** | PyJWT + Passlib | JWT Bearer tokens (8-hr expiry), Bcrypt hashing |
| **Document Parsers** | PyMuPDF (`fitz`), python-docx | Text extraction; OCR fallback via Tesseract |
| **NLP & Scoring** | Sentence-Transformers (`all-MiniLM-L6-v2`), Scikit-Learn (TF-IDF) | Embeddings & keyword matching |
| **Background Queue** | Python `ThreadPoolExecutor` | `JobRunner` service (4 worker threads) |
| **Frontend Framework**| React 18 + TypeScript 5 + Vite 5 | SPA with Hot Module Replacement |
| **Styling** | Tailwind CSS 3 | Corporate HR palette: Navy (`#0F172A`), Slate, Teal |
| **State / Cache** | TanStack React Query v5 | Async cache, auto-refetch, polling |
| **Routing & Icons** | React Router DOM v6 + Lucide React | Clean, accessible UI components |
| **Containerization** | Docker & Docker Compose | Multi-stage frontend (Nginx) + Python backend |

### Active Local Credentials & System Paths:
* **Project Directory:** `/Users/macbook/Documents/Year 4/PP/CV screening/CV_Screening/project`
* **Admin Login Email:** `hr_admin@company.com`
* **Admin Login Password:** `SecurePassword123!`
* **Database File:** `./cv_screener.db`
* **CV Uploads Storage:** `./uploads/{job_id}/...`
* **Web UI URL:** `http://localhost:5173`
* **API Documentation:** `http://localhost:8000/docs`

---

## 3. CURRENT IMPLEMENTATION STATUS

All software development stages (Stages 1 through 4) are **100% COMPLETE and TESTED**:

* [x] **Stage 1 (Backend Core & Ingestion):** User auth, Job CRUD, file upload validation (magic bytes, safe zip extraction), PyMuPDF/docx extraction, date interval merging, deduplication, progress polling.
* [x] **Stage 2 (Multi-Method Scoring Engine):** Method A (TF-IDF), Method B (MiniLM Embeddings), Method C (Hybrid with knockouts), Method D (LLM judge flag), evidence verification, rescore & ranking endpoints.
* [x] **Stage 3 (Frontend Web Application):** Full UI with React 18, Vite, Tailwind CSS, TanStack Query, Login, Jobs dashboard, Job form with AI proposal, Upload progress monitor, Ranked Leaderboard, Dual-pane Candidate Dossier with text highlighting.
* [x] **Stage 4 (Privacy, Decisions, Audit, Export, Docker):**
  * End-to-end blind mode masking with unmasking lifecycle.
  * Human decision recording with recruiter notes (`shortlisted`, `interview`, `not_shortlisted`).
  * Immutable audit trail (`/audit`) capturing all system mutations with JSON diffs.
  * Shortlist export in both **CSV** and styled **Excel (.xlsx)** with masked labels in blind mode.
  * Browser download support via `?token=` query param authentication in `deps.py`.
  * Demo data generator (`scripts/generate_demo_data.py`) with 30 realistic CVs covering edge cases.
  * Production Docker packaging (`docker-compose.yml`, backend Dockerfile, frontend Dockerfile with Nginx).

### Active Codebase Health Metrics:
* **Backend Pytest Suite:** **48/48 tests passing** in ~8.5 seconds (`backend/tests/`).
* **Frontend Production Build:** `npm run build` bundles cleanly in ~1.2s with **0 TypeScript errors**.
* **Database State (`cv_screener.db`):** 1 admin user, 4 vacancies, 42 candidate dossiers, 126 scores computed, 12 decisions recorded, 38 immutable audit logs.

---

## 4. ARCHITECTURE & CODEBASE DIRECTORY MAP

```
project/
├── HANDOVER.md                 # THIS FILE (Master knowledge base for any incoming AI agent)
├── README.md                   # Operations, developer manual, and setup guide
├── PROJECT_CONCEPT.md          # Academic thesis philosophy, ATS failure modes, core tenets
├── ROADMAP.md                  # 10-week experimental evaluation schedule & thesis milestones
├── docker-compose.yml          # Container orchestration (backend:8000 + frontend:5173/80)
├── cv_screener.db              # Active SQLite database
├── uploads/                    # Local candidate file storage (partitioned by job_id)
├── demo_cvs/                   # 30 synthetic test CVs (PDF & DOCX)
├── scripts/
│   └── generate_demo_data.py   # Generates realistic synthetic CVs & seeds database
│
├── backend/
│   ├── app/
│   │   ├── main.py             # FastAPI entrypoint, CORS configuration, lifespan startup/shutdown
│   │   ├── api/
│   │   │   ├── deps.py         # JWT auth dependency (checks Bearer header OR ?token= query param)
│   │   │   ├── auth.py         # POST /auth/login, POST /auth/register, GET /auth/me
│   │   │   ├── jobs.py         # Job CRUD, /parse-description, GET /jobs/{id}/export (CSV & XLSX)
│   │   │   ├── candidates.py   # Uploads, /progress, /candidates/{id}, profile edits, /decision, /retry, /file
│   │   │   ├── scoring.py      # POST /jobs/{id}/rescore, GET /jobs/{id}/ranking
│   │   │   ├── audit.py        # GET /audit (filterable by entity_type, action, date)
│   │   │   └── admin.py        # GET /health, GET /config
│   │   ├── core/
│   │   │   ├── config.py       # Pydantic Settings (.env configuration loader)
│   │   │   ├── security.py     # Password hashing (Bcrypt) and JWT encode/decode
│   │   │   └── logging.py      # Structured application logging
│   │   ├── db/
│   │   │   ├── session.py      # SQLAlchemy engine and session factory
│   │   │   ├── base.py         # Declarative model base
│   │   │   ├── seed.py         # Database initialization & default admin seeder
│   │   │   └── seed_aliases.py # 146 canonical skill aliases seeded at boot
│   │   ├── models/             # SQLAlchemy ORM Models
│   │   │   ├── user.py         # User account (hr_admin)
│   │   │   ├── job.py          # Job vacancy specifications, weights, blind mode flag
│   │   │   ├── candidate.py    # Candidate records, statuses, parse confidence, raw text, profiles
│   │   │   ├── score.py        # Computed scores per candidate per method (A, B, C, D)
│   │   │   ├── decision.py     # HR decisions, notes, recruiter id, timestamps
│   │   │   ├── audit_log.py    # Immutable system mutation audit log
│   │   │   └── skill_alias.py  # Synonym dictionary for skill normalization
│   │   ├── schemas/            # Pydantic v2 validation models
│   │   │   ├── user.py, job.py, candidate.py, score.py, profile.py, decision.py, audit.py
│   │   ├── services/           # Core algorithmic engines
│   │   │   ├── ingest/
│   │   │   │   ├── validator.py# Magic bytes sniffing & safe Zip-Slip archive extraction
│   │   │   │   └── extractor.py# PyMuPDF, python-docx, and OCR text extraction
│   │   │   ├── normalize/
│   │   │   │   ├── dates.py    # Non-overlapping interval merging algorithm
│   │   │   │   ├── skills.py   # Skill alias normalization dictionary lookup
│   │   │   │   └── duplicates.py# SHA-256 exact & email/phone fuzzy duplicate detection
│   │   │   ├── scoring/
│   │   │   │   ├── engine.py   # Coordinates scoring execution across methods
│   │   │   │   ├── method_a.py # TF-IDF keyword cosine similarity
│   │   │   │   ├── method_b.py # Dense MiniLM sentence embeddings (threshold >= 0.70)
│   │   │   │   ├── method_c.py # Hybrid model: Knockouts + weighted coverage + role relevance
│   │   │   │   ├── method_d.py # LLM rubric judge (behind METHOD_D_ENABLED flag)
│   │   │   │   └── anonymize.py# Blind mode regex scrubbing, pronoun redaction, leakage detection
│   │   │   ├── explain/
│   │   │   │   └── explainer.py# Grounded substring verification against candidate raw CV text
│   │   │   └── audit/
│   │   │       └── audit_service.py # Helper to write structured audit records
│   │   ├── workers/
│   │   │   └── job_runner.py   # ThreadPool background processing queue
│   │   └── llm/                # Pluggable LLM interface
│   │       ├── base.py         # Abstract LLMProvider interface with retry policy
│   │       ├── mock.py         # Deterministic offline mock provider
│   │       └── api.py          # Live API provider (OpenAI, Anthropic, Gemini)
│   ├── tests/                  # 48 pytest unit and integration tests
│   ├── requirements.txt        # Backend dependencies
│   └── Dockerfile              # Python 3.11-slim container specification
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   ├── client.ts       # Fetch wrapper injecting Bearer token from localStorage
│   │   │   ├── types.ts        # TypeScript interfaces matching backend schemas
│   │   │   └── index.ts        # Central API functions
│   │   ├── components/         # Navbar, ScoreBar, KnockoutBadge, StatusChip, WeightSliders
│   │   ├── hooks/
│   │   │   └── useAuth.tsx     # Auth context hook with persistent token state
│   │   └── pages/
│   │       ├── LoginPage.tsx   # Login page
│   │       ├── JobsPage.tsx    # Vacancies list dashboard
│   │       ├── JobFormPage.tsx # Create/Edit vacancy with AI requirement extraction
│   │       ├── JobDetailPage.tsx # 3 tabs: Upload/Queue monitor, Ranked Leaderboard, Settings/Rescore
│   │       ├── CandidateDetailPage.tsx # Dual-pane dossier: CV text highlights + score breakdown
│   │       └── AuditPage.tsx   # Filterable immutable audit trail
│   ├── package.json            # Frontend dependencies
│   ├── nginx.conf              # Reverse proxy configuration
│   └── Dockerfile              # Multi-stage container build
```

---

## 5. CORE DOMAIN LOGIC & ALGORITHMIC SPECIFICATIONS

### 1. Ingestion & Security Safeguards (`backend/app/services/ingest/`)
* **Header Magic Bytes:** Inspects the first 2048 bytes of every uploaded file using binary signature matching. If an executable `.exe` or script is renamed to `.pdf`, it is rejected before extraction.
* **Zip-Slip Directory Traversal Defense:** `safe_extract_zip` validates that every target file path resolves strictly inside the designated job upload directory, preventing archive traversal exploits.
* **Exact Duplicate Detection:** Computes SHA-256 hash upon ingestion. If an identical file exists in the vacancy, it is flagged as `duplicate_of = <original_candidate_id>`.

### 2. Date Normalization & Non-Overlapping Experience (`normalize/dates.py`)
* Standard resume parsers naively sum job durations, double-counting concurrent or overlapping roles.
* `merge_overlapping_intervals`: Parses dates into normalized `(year, month)` tuples, merges overlapping or contiguous ranges, and computes **net contiguous months**.
* Experience Score: $\min\left(1.0, \frac{\text{net\_relevant\_months}}{\text{required\_years} \times 12}\right)$. Past role relevance is determined by dense embedding similarity ($\ge 0.60$).

### 3. Canonical Skill Aliasing (`normalize/skills.py` & `db/seed_aliases.py`)
* Normalizes non-standard skill phrasing before scoring (e.g., `react.js` $\rightarrow$ `React`, `k8s` $\rightarrow$ `Kubernetes`, `golang` $\rightarrow$ `Go`, `postgres` $\rightarrow$ `PostgreSQL`). 146 aliases are pre-seeded in the database.

### 4. Grounded Anti-Hallucination Explainer (`explain/explainer.py`)
* `create_verified_explanation`: For every requirement, the explainer receives the extracted qualification and candidate raw text.
* It strictly verifies that the evidence snippet is present as an actual substring in the raw CV. **If the citation cannot be verified, `evidence_snippet` is set to `None` and the requirement is marked unverified.**

### 5. Multi-Method Scoring Engine (`services/scoring/`)
* **Method A (TF-IDF):** Cosine similarity between job requirement text and candidate CV text.
* **Method B (Dense Embeddings):** Cosine similarity between candidate profile vectors and requirement vectors using `all-MiniLM-L6-v2` ($\ge 0.70$ threshold).
* **Method C (Hybrid Primary):**
  1. *Knockout Gates:* Any must-have skill with importance 5, required language, or minimum education level not satisfied sets `knockout.passed = false`. Knockout failures remain visible to recruiters but are ranked below all passers.
  2. *Weighted Linear Combination:* $\text{Total Score} = w_{\text{skills}} \cdot S_{\text{skills}} + w_{\text{exp}} \cdot S_{\text{exp}} + w_{\text{edu}} \cdot S_{\text{edu}} + w_{\text{lang}} \cdot S_{\text{lang}}$ (Default weights: 45% skills, 30% experience, 15% education, 10% language).
* **Method D (LLM Judge):** Strict rubric-based evaluation via language model returning subscores and rationale (enabled behind `METHOD_D_ENABLED=true`).

### 6. Blind Mode Anonymization (`scoring/anonymize.py`)
* `redact_text_identity`: Uses regex patterns to replace candidate names, name tokens, emails, phone numbers, locations, and gender pronouns (`he`, `she`, `him`, `his`, `her`, `they`, `Mr.`, `Mrs.`, `Ms.`) with `[REDACTED_...]` tags.
* `check_identity_leakage`: Recursively inspects structured JSON profiles to guarantee no candidate identity fields accidentally leak into scoring prompts or API payloads.

---

## 6. SUPERVISOR ROADMAP: WHERE TO GO NEXT

Now that the **software v1 is fully built and tested**, the project transitions into the **academic evaluation, data labeling, and experimentation phase**.

### The 4 Supervisor Phases Status:
1. **Phase 1: Read** $\rightarrow$ **Mostly Done.** Works on digital CVs. Remaining: OCR fallback for scanned images and formal parsing accuracy measurement ($F_1$).
2. **Phase 2: Rank & Explain** $\rightarrow$ **Website Done.** Remaining: Empirical comparison against human recruiter rankings ($E_2$) and measured citation accuracy.
3. **Phase 3: Trust & Learn** $\rightarrow$ **Built & Operational.** Remaining: Counterfactual bias tests ($E_4$), repeat-run consistency tests ($E_3$), and machine learning Learning-to-Rank exploration.
4. **Phase 4: Scale & Validate** $\rightarrow$ **Not Started.** Formal load testing at scale, token cost analysis, and an HR user pilot study.

### The Critical Path for Incoming Work:
1. **Reviewer Ground-Truth Labels:** The primary bottleneck. Recruit 2–3 HR reviewers to label ~30 CVs. Everything in weeks 4–7 depends on this.
2. **Evaluation Dataset:** Assemble 60–100 CVs (~15–20% scanned) and split into **Dev Set (60%)** and **Test Set (40%)**.
3. **Holdout Test Set Rule:** **Never touch or evaluate against the Test Set until Week 10**, or the academic evaluation will suffer from data snooping/overfitting.

---

## 7. ESSENTIAL DEVELOPER COMMANDS CHEAT SHEET

### 1. Run Automated Test Suite
```bash
cd "/Users/macbook/Documents/Year 4/PP/CV screening/CV_Screening/project"
PYTHONPATH=. ./.venv/bin/pytest -v backend/tests
```
*(All 48 tests must pass in ~8.5 seconds).*

### 2. Run Backend API Server Locally
```bash
cd "/Users/macbook/Documents/Year 4/PP/CV screening/CV_Screening/project"
source .venv/bin/activate
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Run Frontend Development Server Locally
```bash
cd "/Users/macbook/Documents/Year 4/PP/CV screening/CV_Screening/project/frontend"
npm run dev
```

### 4. Build Frontend for Production
```bash
cd "/Users/macbook/Documents/Year 4/PP/CV screening/CV_Screening/project/frontend"
npm run build
```

### 5. Run with Docker Compose
```bash
cd "/Users/macbook/Documents/Year 4/PP/CV screening/CV_Screening/project"
docker compose up --build
```

### 6. Re-seed Synthetic Demo Data
```bash
cd "/Users/macbook/Documents/Year 4/PP/CV screening/CV_Screening/project"
PYTHONPATH=. ./.venv/bin/python scripts/generate_demo_data.py --seed-db
```

---

## 8. KNOWN GOTCHAS & RULES FOR THE NEXT AGENT

1. **Interactive zsh Terminal:**  
   In interactive macOS zsh, lines starting with `#` are executed as commands (`command not found: #`), and unquoted `?` triggers file globbing (`no matches found: ?token=`). When running curl commands with query strings, always quote the URL (e.g., `"http://localhost:8000/api/...?token=..."`).
2. **Browser Downloads & Authentication:**  
   Standard `<a href="...">` browser links cannot send `Authorization: Bearer` headers. All download routes (`/api/jobs/{id}/export` and `/api/candidates/{id}/file`) are authenticated via `get_current_user` in [backend/app/api/deps.py](backend/app/api/deps.py), which accepts both the Bearer header and a `?token=` query parameter.
3. **Profile Updates & Candidate State:**  
   Always use `_build_candidate_out` in [backend/app/api/candidates.py](backend/app/api/candidates.py) when returning candidate data from profile edits or retries. This ensures decision status, recruitment notes, scores, and unmasked status are preserved rather than resetting to defaults.
4. **Offline Testing vs Sentence-Transformers:**  
   The automated test suite runs offline using deterministic trigram hashing when `TESTING=1` (set automatically in `conftest.py`). In live production mode, `all-MiniLM-L6-v2` is loaded into memory.
5. **No Features Outside the Plan:**  
   Do not introduce unrequested third-party dependencies, microservices, or complex message brokers (like Kafka/RabbitMQ) unless the user explicitly requests them. The lightweight SQLite + ThreadPool architecture is intentional for thesis clarity, portability, and defense.
