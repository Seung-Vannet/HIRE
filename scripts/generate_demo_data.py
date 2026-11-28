#!/usr/bin/env python3
"""Synthetic Demo Data Generator for CV Screener.

Generates ~30 realistic CVs (PDF & DOCX) across 3 job roles with edge cases:
- Exact file hash duplicates
- Fuzzy duplicates (same email or phone with name variations)
- Unreadable / short CVs triggering 'needs_review'
- Knockout candidates (missing must-have skills or degree)

Optionally seeds the database and processes candidates so the app is
ready for immediate demonstration out of the box.
"""

import argparse
import io
import os
from pathlib import Path
import shutil
import sys
import time

# Ensure project root in python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import docx
from docx.shared import Inches, Pt, RGBColor
import fitz  # PyMuPDF


def create_pdf_cv(output_path: Path, cv_data: dict, layout_style: str = "standard") -> None:
    """Generates a realistic PDF CV using PyMuPDF."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4 standard points

    name = cv_data["name"]
    contact = f"Email: {cv_data['email']}  |  Phone: {cv_data['phone']}  |  Location: {cv_data['location']}"
    summary = cv_data.get("summary", "")

    if layout_style == "standard":
        # Header
        page.insert_text((50, 60), name, fontsize=20, fontname="helv", color=(0.12, 0.16, 0.23))
        page.insert_text((50, 80), contact, fontsize=9, fontname="helv", color=(0.35, 0.40, 0.48))
        page.draw_line(fitz.Point(50, 92), fitz.Point(545, 92), color=(0.8, 0.82, 0.86), width=1)

        y = 115
        if summary:
            page.insert_text((50, y), "PROFESSIONAL SUMMARY", fontsize=11, fontname="helv", color=(0.05, 0.58, 0.53))
            y += 16
            page.insert_textbox(fitz.Rect(50, y, 545, y + 40), summary, fontsize=9, fontname="helv", color=(0.2, 0.2, 0.2))
            y += 45

        # Experience
        page.insert_text((50, y), "WORK EXPERIENCE", fontsize=11, fontname="helv", color=(0.05, 0.58, 0.53))
        y += 18
        for exp in cv_data.get("experience", []):
            title_line = f"{exp['title']}  —  {exp['employer']}"
            date_line = f"{exp['start']} to {exp['end']}"
            page.insert_text((50, y), title_line, fontsize=10, fontname="helv", color=(0.12, 0.16, 0.23))
            page.insert_text((420, y), date_line, fontsize=9, fontname="helv", color=(0.4, 0.45, 0.5))
            y += 14
            duties = exp.get("responsibilities", "")
            page.insert_textbox(fitz.Rect(50, y, 545, y + 45), duties, fontsize=8.5, fontname="helv", color=(0.25, 0.25, 0.25))
            y += 48

        # Education
        y += 6
        page.insert_text((50, y), "EDUCATION", fontsize=11, fontname="helv", color=(0.05, 0.58, 0.53))
        y += 18
        for edu in cv_data.get("education", []):
            deg_line = f"{edu['degree']} in {edu['field']}  —  {edu['institution']}"
            yr_line = f"Graduated: {edu.get('end_year', '2020')}"
            page.insert_text((50, y), deg_line, fontsize=9.5, fontname="helv", color=(0.12, 0.16, 0.23))
            page.insert_text((440, y), yr_line, fontsize=9, fontname="helv", color=(0.4, 0.45, 0.5))
            y += 18

        # Skills & Languages
        y += 8
        page.insert_text((50, y), "TECHNICAL SKILLS & COMPETENCIES", fontsize=11, fontname="helv", color=(0.05, 0.58, 0.53))
        y += 16
        skills_str = ", ".join(cv_data.get("skills", []))
        page.insert_textbox(fitz.Rect(50, y, 545, y + 30), f"Core Skills: {skills_str}", fontsize=9, fontname="helv", color=(0.2, 0.2, 0.2))
        y += 30

        langs_str = ", ".join([f"{l['name']} ({l['level']})" for l in cv_data.get("languages", [])])
        if langs_str:
            page.insert_text((50, y), f"Languages: {langs_str}", fontsize=9, fontname="helv", color=(0.25, 0.25, 0.25))

    elif layout_style == "sidebar":
        # Two-column layout with tinted sidebar
        page.draw_rect(fitz.Rect(0, 0, 190, 842), color=(0.95, 0.96, 0.98), fill=(0.95, 0.96, 0.98))
        page.draw_line(fitz.Point(190, 0), fitz.Point(190, 842), color=(0.85, 0.88, 0.92), width=1)

        # Left Column: Contact, Skills, Languages
        page.insert_text((20, 50), "CONTACT", fontsize=10, fontname="helv", color=(0.05, 0.58, 0.53))
        page.insert_text((20, 70), cv_data["email"], fontsize=8, fontname="helv", color=(0.2, 0.2, 0.2))
        page.insert_text((20, 85), cv_data["phone"], fontsize=8, fontname="helv", color=(0.2, 0.2, 0.2))
        page.insert_text((20, 100), cv_data["location"], fontsize=8, fontname="helv", color=(0.2, 0.2, 0.2))

        page.insert_text((20, 140), "KEY SKILLS", fontsize=10, fontname="helv", color=(0.05, 0.58, 0.53))
        sy = 160
        for s in cv_data.get("skills", [])[:10]:
            page.insert_text((20, sy), f"• {s}", fontsize=8.5, fontname="helv", color=(0.2, 0.2, 0.2))
            sy += 16

        page.insert_text((20, sy + 15), "LANGUAGES", fontsize=10, fontname="helv", color=(0.05, 0.58, 0.53))
        ly = sy + 35
        for l in cv_data.get("languages", []):
            page.insert_text((20, ly), f"• {l['name']}: {l['level']}", fontsize=8.5, fontname="helv", color=(0.2, 0.2, 0.2))
            ly += 16

        # Right Column: Name, Experience, Education
        page.insert_text((215, 60), name, fontsize=20, fontname="helv", color=(0.12, 0.16, 0.23))
        page.insert_text((215, 80), cv_data.get("title_tag", "Experienced Specialist"), fontsize=11, fontname="helv", color=(0.4, 0.45, 0.5))

        ry = 115
        if summary:
            page.insert_text((215, ry), "PROFILE", fontsize=11, fontname="helv", color=(0.05, 0.58, 0.53))
            ry += 16
            page.insert_textbox(fitz.Rect(215, ry, 565, ry + 40), summary, fontsize=9, fontname="helv", color=(0.2, 0.2, 0.2))
            ry += 48

        page.insert_text((215, ry), "PROFESSIONAL HISTORY", fontsize=11, fontname="helv", color=(0.05, 0.58, 0.53))
        ry += 18
        for exp in cv_data.get("experience", []):
            page.insert_text((215, ry), f"{exp['title']} | {exp['employer']}", fontsize=9.5, fontname="helv", color=(0.12, 0.16, 0.23))
            page.insert_text((470, ry), f"{exp['start']} - {exp['end']}", fontsize=8.5, fontname="helv", color=(0.4, 0.45, 0.5))
            ry += 14
            page.insert_textbox(fitz.Rect(215, ry, 565, ry + 45), exp.get("responsibilities", ""), fontsize=8.5, fontname="helv", color=(0.25, 0.25, 0.25))
            ry += 50

        ry += 10
        page.insert_text((215, ry), "EDUCATION", fontsize=11, fontname="helv", color=(0.05, 0.58, 0.53))
        ry += 18
        for edu in cv_data.get("education", []):
            page.insert_text((215, ry), f"{edu['degree']} in {edu['field']}", fontsize=9.5, fontname="helv", color=(0.12, 0.16, 0.23))
            page.insert_text((215, ry + 13), f"{edu['institution']} ({edu.get('end_year', '2019')})", fontsize=8.5, fontname="helv", color=(0.4, 0.45, 0.5))
            ry += 30

    else:
        # Minimal short / unreadable layout for edge case
        page.insert_text((50, 60), name, fontsize=14, fontname="helv", color=(0.2, 0.2, 0.2))
        page.insert_text((50, 85), cv_data.get("short_note", "Brief profile summary without clear structured dates."), fontsize=9, fontname="helv", color=(0.3, 0.3, 0.3))

    doc.save(str(output_path))
    doc.close()


def create_docx_cv(output_path: Path, cv_data: dict, table_layout: bool = False) -> None:
    """Generates a realistic DOCX CV using python-docx."""
    doc = docx.Document()

    # Title & Contact
    h = doc.add_heading(cv_data["name"], level=0)
    h.paragraph_format.space_after = Pt(2)

    contact_p = doc.add_paragraph()
    contact_p.add_run(f"Email: {cv_data['email']} | Phone: {cv_data['phone']} | Location: {cv_data['location']}").font.color.rgb = RGBColor(100, 116, 139)
    contact_p.paragraph_format.space_after = Pt(12)

    if cv_data.get("summary"):
        doc.add_heading("Professional Summary", level=2)
        doc.add_paragraph(cv_data["summary"])

    if table_layout:
        doc.add_heading("Work Experience & Track Record", level=2)
        table = doc.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = "Role & Employer"
        hdr_cells[1].text = "Dates"
        hdr_cells[2].text = "Key Responsibilities"

        for exp in cv_data.get("experience", []):
            row_cells = table.add_row().cells
            row_cells[0].text = f"{exp['title']}\n{exp['employer']}"
            row_cells[1].text = f"{exp['start']} to {exp['end']}"
            row_cells[2].text = exp.get("responsibilities", "")
    else:
        doc.add_heading("Work Experience", level=2)
        for exp in cv_data.get("experience", []):
            p = doc.add_paragraph()
            p.add_run(f"{exp['title']} — {exp['employer']}").bold = True
            p.add_run(f"  ({exp['start']} to {exp['end']})").italic = True
            doc.add_paragraph(exp.get("responsibilities", ""))

    doc.add_heading("Education", level=2)
    for edu in cv_data.get("education", []):
        p = doc.add_paragraph()
        p.add_run(f"{edu['degree']} in {edu['field']}").bold = True
        p.add_run(f" | {edu['institution']} ({edu.get('end_year', 2021)})")

    doc.add_heading("Skills", level=2)
    doc.add_paragraph(", ".join(cv_data.get("skills", [])))

    if cv_data.get("languages"):
        doc.add_heading("Languages", level=2)
        doc.add_paragraph(", ".join([f"{l['name']} ({l['level']})" for l in cv_data["languages"]]))

    doc.save(str(output_path))


# =====================================================================
# CANDIDATE DATA DEFINITIONS (30 Realistic Profiles + Edge Cases)
# =====================================================================

CANDIDATES = [
    # ---- JOB 1: Senior Python Backend Developer (12 candidates) ----
    {
        "id": "py_01",
        "name": "Alexander Hayes",
        "email": "alex.hayes@example.org",
        "phone": "+1 (555) 234-5678",
        "location": "Boston, MA",
        "format": "pdf",
        "layout": "standard",
        "summary": "Senior Python Backend Engineer with 7 years architecting microservices with FastAPI, PostgreSQL, and Docker.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "AWS", "Git", "REST APIs"],
        "education": [{"degree": "Bachelor", "field": "Computer Science", "institution": "Northeastern University", "end_year": 2017}],
        "experience": [
            {"title": "Senior Backend Developer", "employer": "CloudScale Systems", "start": "2020-03", "end": "present", "responsibilities": "Engineered high-throughput FastAPI microservices processing 2M daily API events with PostgreSQL and Redis caching."},
            {"title": "Software Engineer", "employer": "Apex Logistics", "start": "2017-06", "end": "2020-02", "responsibilities": "Maintained core Python REST services, Dockerized container deployment pipelines, and optimized complex SQL queries."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    {
        "id": "py_02",
        "name": "Sophia Zhang",
        "email": "sophia.zhang@techfirm.io",
        "phone": "+1 (555) 345-6789",
        "location": "Seattle, WA",
        "format": "docx",
        "layout": "standard",
        "summary": "Backend specialist with 5 years experience scaling Python web applications and automated CI/CD pipelines.",
        "skills": ["Python", "Django", "FastAPI", "PostgreSQL", "Docker", "Kubernetes", "Linux"],
        "education": [{"degree": "Master", "field": "Software Engineering", "institution": "University of Washington", "end_year": 2019}],
        "experience": [
            {"title": "Python Developer", "employer": "Nordic Data Tech", "start": "2019-08", "end": "present", "responsibilities": "Built scalable cloud services in Python and FastAPI. Managed multi-container Docker and Kubernetes deployments on AWS."}
        ],
        "languages": [{"name": "English", "level": "Native"}, {"name": "Mandarin", "level": "Conversational"}],
    },
    {
        "id": "py_03",
        "name": "Marcus Vance",
        "email": "m.vance@codelab.net",
        "phone": "+1 (555) 456-7890",
        "location": "Austin, TX",
        "format": "pdf",
        "layout": "sidebar",
        "summary": "Full stack Python and cloud infrastructure engineer with 6 years experience.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Redis", "Celery", "Kafka"],
        "education": [{"degree": "Bachelor", "field": "Computer Science", "institution": "UT Austin", "end_year": 2018}],
        "experience": [
            {"title": "Lead Python Engineer", "employer": "Streamline Tech", "start": "2021-01", "end": "present", "responsibilities": "Spearheaded async API development with FastAPI and Celery task queues. Reduced database query latency by 45% using PostgreSQL indexing."},
            {"title": "Junior Python Dev", "employer": "DataFlow Corp", "start": "2018-06", "end": "2020-12", "responsibilities": "Developed RESTful APIs and unit test suites with Pytest and Docker."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    {
        "id": "py_04",
        "name": "Elena Rostova",
        "email": "elena.rostova@devmail.org",
        "phone": "+1 (555) 567-8901",
        "location": "Chicago, IL",
        "format": "docx",
        "table_layout": True,
        "summary": "Python backend software engineer with solid database and containerization skills.",
        "skills": ["Python", "Flask", "FastAPI", "PostgreSQL", "Docker", "SQL", "Git"],
        "education": [{"degree": "Bachelor", "field": "Information Technology", "institution": "Illinois Tech", "end_year": 2020}],
        "experience": [
            {"title": "Backend Software Developer", "employer": "OmniSoft Solutions", "start": "2020-07", "end": "present", "responsibilities": "Implemented microservices in Python utilizing FastAPI and PostgreSQL database schemas with Dockerized CI environments."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}, {"name": "Russian", "level": "Native"}],
    },
    {
        "id": "py_05",
        "name": "Liam O'Connor",
        "email": "liam.oconnor@dublintech.ie",
        "phone": "+353 1 234 5678",
        "location": "San Francisco, CA",
        "format": "pdf",
        "layout": "standard",
        "summary": "Senior Software Architect with 9 years of distributed systems and Python development experience.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes", "AWS", "Redis", "GraphQL"],
        "education": [{"degree": "Bachelor", "field": "Computer Engineering", "institution": "Trinity College Dublin", "end_year": 2015}],
        "experience": [
            {"title": "Principal Backend Architect", "employer": "Zenith Cloud", "start": "2019-01", "end": "present", "responsibilities": "Architected distributed enterprise services in Python and Go. Orchestrated container workloads on Docker and Kubernetes."},
            {"title": "Senior Python Developer", "employer": "Fintech Global", "start": "2015-09", "end": "2018-12", "responsibilities": "Built secure transactional APIs using PostgreSQL and Python with automated Pytest pipelines."}
        ],
        "languages": [{"name": "English", "level": "Native"}],
    },
    {
        "id": "py_06",
        "name": "Priya Sharma",
        "email": "priya.sharma@innovate.co",
        "phone": "+1 (555) 678-9012",
        "location": "San Jose, CA",
        "format": "pdf",
        "layout": "sidebar",
        "summary": "Backend developer with 4 years building APIs and real-time backend integrations in Python.",
        "skills": ["Python", "FastAPI", "Docker", "PostgreSQL", "MongoDB", "RabbitMQ"],
        "education": [{"degree": "Master", "field": "Computer Science", "institution": "San Jose State University", "end_year": 2020}],
        "experience": [
            {"title": "Software Engineer II", "employer": "Bay Area Networks", "start": "2020-08", "end": "present", "responsibilities": "Developed async event-driven backend services with FastAPI, PostgreSQL, and RabbitMQ messaging."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}, {"name": "Hindi", "level": "Native"}],
    },
    {
        "id": "py_07",
        "name": "Carlos Mendez",
        "email": "carlos.mendez@solarnet.com",
        "phone": "+1 (555) 789-0123",
        "location": "Miami, FL",
        "format": "docx",
        "layout": "standard",
        "summary": "4 years experience building reliable web backends using Python and modern relational databases.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Linux", "Git"],
        "education": [{"degree": "Bachelor", "field": "Software Development", "institution": "Florida International University", "end_year": 2020}],
        "experience": [
            {"title": "Python Backend Engineer", "employer": "Oceanic Digital", "start": "2020-06", "end": "present", "responsibilities": "Maintained FastAPI microservices and PostgreSQL database migrations in Docker environments."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}, {"name": "Spanish", "level": "Native"}],
    },

    # --- Edge Cases for Job 1 ---
    # Edge Case 1: Exact Duplicate File of py_01 (Will copy byte-for-byte to trigger exact hash duplicate)
    {
        "id": "py_08_exact_dup",
        "is_exact_dup_of": "py_01",
        "format": "pdf",
    },
    # Edge Case 2: Fuzzy Duplicate of py_02 (Same email, slightly varied name "Sophia J. Zhang")
    {
        "id": "py_09_fuzzy_dup",
        "name": "Sophia J. Zhang",
        "email": "sophia.zhang@techfirm.io",  # Identical email!
        "phone": "+1 (555) 345-6789",          # Identical phone!
        "location": "Seattle, WA",
        "format": "docx",
        "layout": "standard",
        "summary": "Backend engineer specializing in Python and cloud services.",
        "skills": ["Python", "Django", "FastAPI", "PostgreSQL", "Docker"],
        "education": [{"degree": "Master", "field": "Software Engineering", "institution": "University of Washington", "end_year": 2019}],
        "experience": [
            {"title": "Software Developer", "employer": "Nordic Data Tech", "start": "2019-08", "end": "present", "responsibilities": "Cloud services in Python and FastAPI."}
        ],
        "languages": [{"name": "English", "level": "Native"}],
    },
    # Edge Case 3: Knockout - Missing Must-Have Skill (Has Java/C++, zero Python!)
    {
        "id": "py_10_knockout_skill",
        "name": "Julian Frost",
        "email": "julian.frost@legacycode.com",
        "phone": "+1 (555) 890-1234",
        "location": "Denver, CO",
        "format": "pdf",
        "layout": "standard",
        "summary": "Experienced Java enterprise backend engineer with 8 years of Spring Boot and Oracle database experience.",
        "skills": ["Java", "Spring Boot", "Oracle", "C++", "Docker", "Kubernetes", "Maven"],
        "education": [{"degree": "Bachelor", "field": "Computer Science", "institution": "Colorado State", "end_year": 2016}],
        "experience": [
            {"title": "Senior Java Developer", "employer": "Enterprise Systems", "start": "2016-07", "end": "present", "responsibilities": "Built Java Spring microservices with Oracle database schemas. Deployed on Docker and Kubernetes."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    # Edge Case 4: Knockout - Missing Education (High School only, Job requires Bachelor)
    {
        "id": "py_11_knockout_edu",
        "name": "Travis Cole",
        "email": "travis.cole@bootcampgrad.me",
        "phone": "+1 (555) 901-2345",
        "location": "Portland, OR",
        "format": "docx",
        "layout": "standard",
        "summary": "Self-taught Python coder and coding bootcamp graduate with 4 years building web apps.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "JavaScript", "HTML"],
        "education": [{"degree": "High School Diploma", "field": "General Studies", "institution": "West High School", "end_year": 2018}],
        "experience": [
            {"title": "Junior Python Developer", "employer": "Pixel Web", "start": "2020-01", "end": "present", "responsibilities": "Assisted in writing FastAPI endpoints and PostgreSQL database queries."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    # Edge Case 5: Messy / Very Short CV (< 200 chars) to trigger needs_review
    {
        "id": "py_12_needs_review",
        "name": "Sam Brief",
        "email": "sam.b@temp.org",
        "phone": "+1 555-0000",
        "location": "Remote",
        "format": "pdf",
        "layout": "short",
        "short_note": "Sam Brief. Python coder. Contact sam.b@temp.org for complete resume details.",
    },

    # ---- JOB 2: Data Scientist / Machine Learning Engineer (10 candidates) ----
    {
        "id": "ds_01",
        "name": "Dr. Maya Lin",
        "email": "maya.lin@datascience.ai",
        "phone": "+1 (555) 112-2334",
        "location": "New York, NY",
        "format": "pdf",
        "layout": "standard",
        "summary": "PhD in Machine Learning with 5 years applied deep learning experience using PyTorch, Scikit-learn, and Python.",
        "skills": ["Python", "PyTorch", "Machine Learning", "Scikit-learn", "Deep Learning", "NLP", "SQL"],
        "education": [{"degree": "PhD", "field": "Artificial Intelligence", "institution": "Columbia University", "end_year": 2019}],
        "experience": [
            {"title": "Staff Data Scientist", "employer": "NeuralWorks AI", "start": "2019-09", "end": "present", "responsibilities": "Trained transformer-based NLP and deep learning models with PyTorch. Built feature extraction pipelines in Python and Scikit-learn."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}, {"name": "French", "level": "Conversational"}],
    },
    {
        "id": "ds_02",
        "name": "Benjamin Kowalski",
        "email": "ben.kowalski@predictive.io",
        "phone": "+1 (555) 223-3445",
        "location": "Chicago, IL",
        "format": "docx",
        "layout": "standard",
        "summary": "Data Scientist with Master's degree and 4 years implementing predictive models with Python, Scikit-learn, and PyTorch.",
        "skills": ["Python", "Scikit-learn", "PyTorch", "Machine Learning", "Pandas", "SQL", "Docker"],
        "education": [{"degree": "Master", "field": "Data Science", "institution": "Northwestern University", "end_year": 2020}],
        "experience": [
            {"title": "Lead Data Scientist", "employer": "Apex Analytics", "start": "2020-06", "end": "present", "responsibilities": "Productionized machine learning classification and regression pipelines using Scikit-learn and PyTorch on AWS."}
        ],
        "languages": [{"name": "English", "level": "Native"}],
    },
    {
        "id": "ds_03",
        "name": "Fatima Al-Mansoor",
        "email": "fatima.m@ai-research.org",
        "phone": "+1 (555) 334-4556",
        "location": "Atlanta, GA",
        "format": "pdf",
        "layout": "sidebar",
        "summary": "ML Engineer with 6 years experience deploying deep learning models in production environments.",
        "skills": ["Python", "Machine Learning", "PyTorch", "TensorFlow", "Scikit-learn", "MLOps", "SQL"],
        "education": [{"degree": "Master", "field": "Computer Science", "institution": "Georgia Tech", "end_year": 2018}],
        "experience": [
            {"title": "Senior ML Engineer", "employer": "VisionTech Labs", "start": "2018-08", "end": "present", "responsibilities": "Architected PyTorch computer vision pipelines and ML feature stores using Python and Scikit-learn."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}, {"name": "Arabic", "level": "Native"}],
    },
    {
        "id": "ds_04",
        "name": "Gabriel Santos",
        "email": "gabriel.santos@quant.br",
        "phone": "+1 (555) 445-5667",
        "location": "Boston, MA",
        "format": "pdf",
        "layout": "standard",
        "summary": "Data Scientist specializing in statistical modeling and machine learning algorithms.",
        "skills": ["Python", "Machine Learning", "Scikit-learn", "PyTorch", "SQL", "R", "Git"],
        "education": [{"degree": "Master", "field": "Statistics", "institution": "Harvard University", "end_year": 2021}],
        "experience": [
            {"title": "Data Scientist", "employer": "Quant Financial", "start": "2021-05", "end": "present", "responsibilities": "Engineered predictive forecasting models with Python, Scikit-learn, and PyTorch deep neural networks."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}, {"name": "Portuguese", "level": "Native"}],
    },
    {
        "id": "ds_05",
        "name": "Aisha Bello",
        "email": "aisha.bello@insightdata.com",
        "phone": "+1 (555) 556-6778",
        "location": "San Francisco, CA",
        "format": "docx",
        "table_layout": True,
        "summary": "ML Researcher & Data Scientist with 4 years creating NLP and recommendation systems.",
        "skills": ["Python", "PyTorch", "Machine Learning", "Scikit-learn", "Transformers", "SQL"],
        "education": [{"degree": "Master", "field": "Computational Data Science", "institution": "Stanford University", "end_year": 2020}],
        "experience": [
            {"title": "Machine Learning Engineer", "employer": "Cognitive AI", "start": "2020-07", "end": "present", "responsibilities": "Designed sentiment analysis pipelines in Python with PyTorch and Scikit-learn."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },

    # --- Edge Cases for Job 2 ---
    # Edge Case 6: Exact Duplicate File of ds_01
    {
        "id": "ds_06_exact_dup",
        "is_exact_dup_of": "ds_01",
        "format": "pdf",
    },
    # Edge Case 7: Fuzzy Duplicate of ds_02 (Same phone number + similar name)
    {
        "id": "ds_07_fuzzy_dup",
        "name": "Ben Kowalski Jr.",
        "email": "ben.kowalski.jr@altmail.com",
        "phone": "+1 (555) 223-3445",          # Identical phone!
        "location": "Chicago, IL",
        "format": "docx",
        "layout": "standard",
        "summary": "Predictive modeling and Python data science specialist.",
        "skills": ["Python", "Scikit-learn", "PyTorch", "Machine Learning"],
        "education": [{"degree": "Master", "field": "Data Science", "institution": "Northwestern University", "end_year": 2020}],
        "experience": [
            {"title": "Data Scientist", "employer": "Apex Analytics", "start": "2020-06", "end": "present", "responsibilities": "Machine learning with Scikit-learn and PyTorch."}
        ],
        "languages": [{"name": "English", "level": "Native"}],
    },
    # Edge Case 8: Knockout - Missing PyTorch / Machine Learning (Pure Data Analyst: SQL/Excel/PowerBI)
    {
        "id": "ds_08_knockout_skill",
        "name": "Rachel Adams",
        "email": "rachel.adams@bi-reports.com",
        "phone": "+1 (555) 667-7889",
        "location": "Dallas, TX",
        "format": "pdf",
        "layout": "standard",
        "summary": "Business Intelligence analyst with 6 years creating dashboards and SQL reports. Zero deep learning experience.",
        "skills": ["SQL", "PowerBI", "Tableau", "Excel", "Data Analysis", "Reporting"],
        "education": [{"degree": "Master", "field": "Business Analytics", "institution": "UT Dallas", "end_year": 2018}],
        "experience": [
            {"title": "Lead BI Analyst", "employer": "Corporate Retail", "start": "2018-09", "end": "present", "responsibilities": "Authored executive reports and SQL dashboards. Managed business KPI data."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    # Edge Case 9: Suspicious / Inverted Dates triggering lower parse confidence
    {
        "id": "ds_09_weird_dates",
        "name": "Dmitri Volkov",
        "email": "dmitri.v@anomaly.net",
        "phone": "+1 (555) 778-8990",
        "location": "Minneapolis, MN",
        "format": "docx",
        "layout": "standard",
        "summary": "ML Engineer with mixed chronology.",
        "skills": ["Python", "PyTorch", "Machine Learning", "Scikit-learn", "SQL"],
        "education": [{"degree": "Master", "field": "Data Science", "institution": "Univ of Minnesota", "end_year": 2029}],  # Future date!
        "experience": [
            {"title": "Data Scientist", "employer": "Data Corp", "start": "2024-01", "end": "2021-01", "responsibilities": "Reversed dates to test parser robustness with PyTorch and Python."}  # Start > End!
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    # Edge Case 10: Candidate with short/incomplete text
    {
        "id": "ds_10_needs_review",
        "name": "Pat ML",
        "email": "pat.ml@scratch.io",
        "phone": "+1 555-1212",
        "location": "Seattle, WA",
        "format": "pdf",
        "layout": "short",
        "short_note": "Pat ML profile. Deep learning enthusiast with Python. Missing complete employment history records.",
    },

    # ---- JOB 3: Product Manager (8 candidates) ----
    {
        "id": "pm_01",
        "name": "Claire Dupont",
        "email": "claire.dupont@producthub.org",
        "phone": "+1 (555) 998-8776",
        "location": "San Francisco, CA",
        "format": "pdf",
        "layout": "standard",
        "summary": "Senior Product Manager with 5 years leading cross-functional teams with Agile, Scrum, and product roadmap execution.",
        "skills": ["Product Management", "Agile", "Scrum", "Product Roadmap", "User Stories", "Jira", "SQL"],
        "education": [{"degree": "Bachelor", "field": "Business Administration", "institution": "UC Berkeley", "end_year": 2018}],
        "experience": [
            {"title": "Senior Product Manager", "employer": "SaaS Platform Co", "start": "2020-03", "end": "present", "responsibilities": "Owned product roadmap strategy and prioritized sprint backlog using Agile and Scrum frameworks. Wrote detailed user stories and PRDs."},
            {"title": "Associate Product Manager", "employer": "Mobile Apps Inc", "start": "2018-06", "end": "2020-02", "responsibilities": "Facilitated daily Scrum standups, created user stories in Jira, and tracked feature release metrics."}
        ],
        "languages": [{"name": "English", "level": "Native"}, {"name": "French", "level": "Fluent"}],
    },
    {
        "id": "pm_02",
        "name": "Marcus Washington",
        "email": "m.washington@growthcorp.com",
        "phone": "+1 (555) 887-7665",
        "location": "Atlanta, GA",
        "format": "docx",
        "layout": "standard",
        "summary": "Growth Product Manager with 4 years experience leading Agile teams and defining customer-centric product roadmaps.",
        "skills": ["Product Management", "Agile", "Scrum", "Product Roadmap", "User Stories", "A/B Testing"],
        "education": [{"degree": "Bachelor", "field": "Economics", "institution": "Emory University", "end_year": 2019}],
        "experience": [
            {"title": "Product Manager", "employer": "GrowthScale Ltd", "start": "2019-09", "end": "present", "responsibilities": "Drove quarterly product roadmap definitions and authored user stories for engineering squads operating in Agile/Scrum."}
        ],
        "languages": [{"name": "English", "level": "Native"}],
    },
    {
        "id": "pm_03",
        "name": "Ananya Sen",
        "email": "ananya.sen@innovatepm.io",
        "phone": "+1 (555) 776-6554",
        "location": "Austin, TX",
        "format": "pdf",
        "layout": "sidebar",
        "summary": "Technical Product Manager with strong background translating technical specifications into clear user stories and roadmaps.",
        "skills": ["Product Management", "Agile", "Scrum", "User Stories", "Product Roadmap", "SQL", "APIs"],
        "education": [{"degree": "Master", "field": "Management Information Systems", "institution": "Texas A&M", "end_year": 2020}],
        "experience": [
            {"title": "Technical PM", "employer": "Fintech Direct", "start": "2020-07", "end": "present", "responsibilities": "Led 2 Agile Scrum squads delivering API integrations. Maintained product roadmap and backlog priorities."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    {
        "id": "pm_04",
        "name": "Daniel Kim",
        "email": "daniel.kim@nextgen.co",
        "phone": "+1 (555) 665-5443",
        "location": "Los Angeles, CA",
        "format": "docx",
        "table_layout": True,
        "summary": "Product leader with 6 years experience guiding digital products from discovery to launch.",
        "skills": ["Product Management", "Agile", "Scrum", "Product Roadmap", "User Stories", "Figma", "User Research"],
        "education": [{"degree": "Bachelor", "field": "Communications", "institution": "UCLA", "end_year": 2017}],
        "experience": [
            {"title": "Lead Product Manager", "employer": "Studio Digital", "start": "2018-01", "end": "present", "responsibilities": "Managed end-to-end product roadmap releases, sprint planning, and user story grooming in Agile Scrum."}
        ],
        "languages": [{"name": "English", "level": "Native"}, {"name": "Korean", "level": "Conversational"}],
    },
    {
        "id": "pm_05",
        "name": "Chloe Bennett",
        "email": "chloe.bennett@stratapm.com",
        "phone": "+1 (555) 554-4332",
        "location": "Boston, MA",
        "format": "pdf",
        "layout": "standard",
        "summary": "Product Manager with 3 years leading B2B SaaS features using Scrum methodologies.",
        "skills": ["Product Management", "Agile", "Scrum", "Product Roadmap", "User Stories", "Jira"],
        "education": [{"degree": "Bachelor", "field": "Business", "institution": "Boston University", "end_year": 2021}],
        "experience": [
            {"title": "Product Manager", "employer": "B2B SaaS Hub", "start": "2021-06", "end": "present", "responsibilities": "Formulated user stories and managed sprint deliverables within an Agile Scrum team."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },

    # --- Edge Cases for Job 3 ---
    # Edge Case 11: Knockout - Missing Must-Have Skill (Graphic designer with zero Agile/Scrum/Roadmap experience)
    {
        "id": "pm_06_knockout_skill",
        "name": "Victor Stone",
        "email": "victor.stone@artdesign.me",
        "phone": "+1 (555) 443-3221",
        "location": "Portland, OR",
        "format": "pdf",
        "layout": "standard",
        "summary": "Visual and Graphic Designer with 7 years creating marketing graphics, logos, and print layouts.",
        "skills": ["Photoshop", "Illustrator", "Graphic Design", "Typography", "Branding", "Print Design"],
        "education": [{"degree": "Bachelor", "field": "Fine Arts", "institution": "Oregon College of Art", "end_year": 2016}],
        "experience": [
            {"title": "Senior Graphic Designer", "employer": "Creative Agency", "start": "2016-09", "end": "present", "responsibilities": "Designed branding collateral, brochures, and visual marketing assets."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
    # Edge Case 12: Fuzzy Duplicate of pm_01 (Same email, slightly different name: Claire M. Dupont)
    {
        "id": "pm_07_fuzzy_dup",
        "name": "Claire M. Dupont",
        "email": "claire.dupont@producthub.org",  # Identical email!
        "phone": "+1 (555) 998-8776",            # Identical phone!
        "location": "San Francisco, CA",
        "format": "pdf",
        "layout": "standard",
        "summary": "Product Manager with experience in roadmap delivery and agile methodology.",
        "skills": ["Product Management", "Agile", "Scrum", "Product Roadmap", "User Stories"],
        "education": [{"degree": "Bachelor", "field": "Business Administration", "institution": "UC Berkeley", "end_year": 2018}],
        "experience": [
            {"title": "Product Lead", "employer": "SaaS Platform Co", "start": "2020-03", "end": "present", "responsibilities": "Roadmap execution with Agile and Scrum."}
        ],
        "languages": [{"name": "English", "level": "Native"}],
    },
    # Edge Case 13: Knockout - Education Level (High School only, Job requires Bachelor)
    {
        "id": "pm_08_knockout_edu",
        "name": "Kevin Sparks",
        "email": "kevin.sparks@bizdev.co",
        "phone": "+1 (555) 332-2110",
        "location": "Denver, CO",
        "format": "docx",
        "layout": "standard",
        "summary": "Associate Scrum Master and agile enthusiast with 3 years assisting development squads.",
        "skills": ["Agile", "Scrum", "User Stories", "Product Roadmap", "Jira"],
        "education": [{"degree": "High School Diploma", "field": "General", "institution": "East Denver High", "end_year": 2019}],
        "experience": [
            {"title": "Scrum Coordinator", "employer": "Agile Solutions", "start": "2021-02", "end": "present", "responsibilities": "Organized Scrum ceremonies and documented user stories in Jira."}
        ],
        "languages": [{"name": "English", "level": "Fluent"}],
    },
]


# =====================================================================
# JOB SPECIFICATIONS FOR DATABASE SEEDING
# =====================================================================

DEMO_JOBS = [
    {
        "title": "Senior Python Backend Developer",
        "description": "We are seeking a seasoned Senior Python Backend Developer to design, implement, and maintain scalable microservices. Must have deep expertise in Python, FastAPI, Docker, and PostgreSQL. Experience with Redis and AWS cloud services is highly desirable. Candidates must hold at least a Bachelor's degree and demonstrate strong English communication skills.",
        "must_have_skills": [
            {"name": "Python", "importance": 5},
            {"name": "FastAPI", "importance": 5},
            {"name": "PostgreSQL", "importance": 4},
            {"name": "Docker", "importance": 4},
        ],
        "nice_to_have_skills": [
            {"name": "Redis", "importance": 3},
            {"name": "AWS", "importance": 3},
            {"name": "Kubernetes", "importance": 3},
        ],
        "required_years": 4.0,
        "education_level": "bachelor",
        "required_languages": [{"name": "English", "min_level": "Fluent"}],
        "weights": {"skills": 0.45, "experience": 0.30, "education": 0.15, "language": 0.10},
        "blind_mode": True,
        "candidate_prefixes": ["py_"],
    },
    {
        "title": "Data Scientist / Machine Learning Engineer",
        "description": "Looking for an innovative Data Scientist / Machine Learning Engineer to design, train, and deploy predictive and deep learning models. Requires a Master's degree or higher, hands-on experience with PyTorch, Scikit-learn, Machine Learning, and Python. Experience with NLP and MLOps pipelines is a strong plus.",
        "must_have_skills": [
            {"name": "Python", "importance": 5},
            {"name": "PyTorch", "importance": 5},
            {"name": "Machine Learning", "importance": 5},
            {"name": "Scikit-learn", "importance": 4},
        ],
        "nice_to_have_skills": [
            {"name": "SQL", "importance": 3},
            {"name": "NLP", "importance": 3},
            {"name": "Docker", "importance": 2},
        ],
        "required_years": 3.0,
        "education_level": "master",
        "required_languages": [{"name": "English", "min_level": "Fluent"}],
        "weights": {"skills": 0.50, "experience": 0.25, "education": 0.15, "language": 0.10},
        "blind_mode": True,
        "candidate_prefixes": ["ds_"],
    },
    {
        "title": "Product Manager",
        "description": "Seeking an analytical, user-focused Product Manager to drive product roadmap vision and lead cross-functional sprint teams using Agile and Scrum. Candidates must be adept at authoring user stories, conducting customer discovery, and communicating feature requirements. Bachelor's degree required.",
        "must_have_skills": [
            {"name": "Product Management", "importance": 5},
            {"name": "Agile", "importance": 5},
            {"name": "Scrum", "importance": 5},
            {"name": "Product Roadmap", "importance": 4},
            {"name": "User Stories", "importance": 4},
        ],
        "nice_to_have_skills": [
            {"name": "Jira", "importance": 3},
            {"name": "SQL", "importance": 2},
            {"name": "A/B Testing", "importance": 2},
        ],
        "required_years": 3.0,
        "education_level": "bachelor",
        "required_languages": [{"name": "English", "min_level": "Fluent"}],
        "weights": {"skills": 0.40, "experience": 0.35, "education": 0.15, "language": 0.10},
        "blind_mode": True,
        "candidate_prefixes": ["pm_"],
    },
]


def generate_all_files(output_dir: Path) -> dict:
    """Generates all 30 PDF and DOCX CV files into the specified directory."""
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_map = {}

    print(f"Generating synthetic CVs in: {output_dir}")

    # Step 1: Generate non-duplicate files
    for cand in CANDIDATES:
        cand_id = cand["id"]
        if cand.get("is_exact_dup_of"):
            continue  # Handled in step 2

        file_fmt = cand["format"]
        filename = f"{cand_id}_{cand['name'].lower().replace(' ', '_').replace('.', '')}.{file_fmt}"
        file_path = output_dir / filename

        if file_fmt == "pdf":
            create_pdf_cv(file_path, cand, layout_style=cand.get("layout", "standard"))
        elif file_fmt == "docx":
            create_docx_cv(file_path, cand, table_layout=cand.get("table_layout", False))

        generated_map[cand_id] = file_path
        print(f"  [+] Created: {filename} ({cand['name']})")

    # Step 2: Handle exact duplicate files (byte-for-byte copy to guarantee identical SHA-256)
    for cand in CANDIDATES:
        if cand.get("is_exact_dup_of"):
            cand_id = cand["id"]
            orig_id = cand["is_exact_dup_of"]
            orig_path = generated_map[orig_id]
            dup_filename = f"{cand_id}_exact_dup_{orig_path.name}"
            dup_path = output_dir / dup_filename
            shutil.copyfile(orig_path, dup_path)
            generated_map[cand_id] = dup_path
            print(f"  [!] Created EXACT duplicate (identical SHA-256): {dup_filename} (copy of {orig_path.name})")

    print(f"\nSuccessfully generated {len(generated_map)} CV files.")
    return generated_map


def seed_database_with_demo_data(output_dir: Path, generated_map: dict) -> None:
    """Seeds the 3 jobs and candidates directly into the SQLite database and executes scoring."""
    from backend.app.core.config import settings
    from backend.app.db.session import SessionLocal
    from backend.app.models.user import User
    from backend.app.models.job import Job
    from backend.app.models.candidate import Candidate
    from backend.app.models.decision import Decision
    from backend.app.core.security import hash_password
    from backend.app.services.ingest.validator import validate_file_bytes
    from backend.app.services.normalize.duplicates import find_exact_duplicate_by_hash
    from backend.app.workers.job_runner import process_single_candidate
    from backend.app.services.scoring.engine import score_all_candidates_for_job

    db = SessionLocal()
    try:
        print("\n--- Seeding Database with Demo Jobs & Candidates ---")

        # 1. Ensure Admin User
        admin = db.query(User).filter(User.email == "hr_admin@company.com").first()
        if not admin:
            admin = User(
                email="hr_admin@company.com",
                hashed_password=hash_password("SecurePassword123!"),
                full_name="HR Administrator",
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.commit()
            db.refresh(admin)
            print("  Created default admin: hr_admin@company.com")

        # 2. Create Jobs
        created_jobs = []
        for job_def in DEMO_JOBS:
            job = db.query(Job).filter(Job.title == job_def["title"]).first()
            if not job:
                job = Job(
                    owner_id=admin.id,
                    title=job_def["title"],
                    description=job_def["description"],
                    must_have_skills=job_def["must_have_skills"],
                    nice_to_have_skills=job_def["nice_to_have_skills"],
                    required_years=job_def["required_years"],
                    education_level=job_def["education_level"],
                    required_languages=job_def["required_languages"],
                    weights=job_def["weights"],
                    blind_mode=job_def["blind_mode"],
                )
                db.add(job)
                db.commit()
                db.refresh(job)
                print(f"  Created Job #{job.id}: {job.title}")
            else:
                print(f"  Found existing Job #{job.id}: {job.title}")
            created_jobs.append((job, job_def["candidate_prefixes"]))

        # 3. Associate and Ingest Candidates
        total_ingested = 0
        for job, prefixes in created_jobs:
            job_upload_dir = settings.UPLOAD_DIR / str(job.id)
            job_upload_dir.mkdir(parents=True, exist_ok=True)

            # Find matching candidates for this job
            matching_cand_ids = [
                c["id"] for c in CANDIDATES
                if any(c["id"].startswith(p) for p in prefixes)
            ]

            print(f"\n  Processing {len(matching_cand_ids)} candidates for Job #{job.id} ({job.title})...")
            job_candidates = []

            for cand_id in matching_cand_ids:
                src_path = generated_map[cand_id]
                with open(src_path, "rb") as f:
                    content = f.read()

                _, file_hash = validate_file_bytes(content, src_path.name)
                dest_path = job_upload_dir / src_path.name
                shutil.copyfile(src_path, dest_path)

                # Check exact duplicate
                exact_dup_id = find_exact_duplicate_by_hash(db, job.id, file_hash)

                # Check if already in DB
                existing_cand = (
                    db.query(Candidate)
                    .filter(Candidate.job_id == job.id, Candidate.source_filename == src_path.name)
                    .first()
                )
                if not existing_cand:
                    candidate = Candidate(
                        job_id=job.id,
                        source_filename=src_path.name,
                        stored_path=str(dest_path),
                        file_hash=file_hash,
                        status="queued",
                        duplicate_of=exact_dup_id,
                    )
                    db.add(candidate)
                    db.commit()
                    db.refresh(candidate)
                    job_candidates.append(candidate)
                else:
                    job_candidates.append(existing_cand)

            # Synchronously process candidate pipelines
            for cand in job_candidates:
                print(f"    -> Running extraction & scoring for Candidate #{cand.id} ({cand.source_filename})...")
                process_single_candidate(cand.id)
                total_ingested += 1

            # Seed a couple sample HR decisions for demonstration
            # Shortlist the top candidate, invite second, mark one not_shortlisted
            processed_cands = (
                db.query(Candidate)
                .filter(Candidate.job_id == job.id, Candidate.status == "done")
                .all()
            )
            if len(processed_cands) >= 2:
                # Ensure decision for 1st candidate: shortlisted
                d1 = db.query(Decision).filter(Decision.candidate_id == processed_cands[0].id).first()
                if not d1:
                    db.add(Decision(
                        candidate_id=processed_cands[0].id,
                        status="shortlisted",
                        note="Exemplary skill alignment and strong verified project experience.",
                        decided_by=admin.id,
                    ))

                # Ensure decision for 2nd candidate: interview
                d2 = db.query(Decision).filter(Decision.candidate_id == processed_cands[1].id).first()
                if not d2:
                    db.add(Decision(
                        candidate_id=processed_cands[1].id,
                        status="interview",
                        note="Solid backend fundamentals, invited for technical panel interview.",
                        decided_by=admin.id,
                    ))

                db.commit()

            # Rescore job across all methods (A, B, C)
            score_all_candidates_for_job(db, job.id, methods=["A", "B", "C"])
            print(f"  [✓] Job #{job.id} scoring completed across Methods A, B, and C.")

        print(f"\n--- Seeding Complete! {total_ingested} candidate dossiers ready in database ---")

    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic CV Generator & Database Seeder")
    parser.add_argument(
        "--output-dir",
        type=str,
        default="./demo_cvs",
        help="Directory to save generated synthetic CV files (default: ./demo_cvs)",
    )
    parser.add_argument(
        "--seed-db",
        action="store_true",
        help="Seed jobs and candidates directly into the local SQLite database and execute scoring",
    )
    args = parser.parse_args()

    out_path = Path(args.output_dir).resolve()
    generated_map = generate_all_files(out_path)

    if args.seed_db:
        seed_database_with_demo_data(out_path, generated_map)

    print("\nAll done! You can now launch the web app and view the populated jobs and rankings.")


if __name__ == "__main__":
    main()
