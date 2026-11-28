"""Tests for file validation, extraction, upload endpoints, and progress tracking."""

import io
import os
import time
import zipfile
import docx
import fitz
import pytest
from backend.app.services.ingest.validator import (
    sanitize_filename,
    validate_file_bytes,
    safe_extract_zip,
)
from backend.app.services.ingest.extractor import extract_text
from backend.app.workers.job_runner import process_single_candidate
from backend.app.models.candidate import Candidate


def _create_sample_pdf(text: str) -> bytes:
    """Generates a valid in-memory PDF with the provided text."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def _create_sample_docx(text: str) -> bytes:
    """Generates a valid in-memory DOCX with the provided text."""
    doc = docx.Document()
    doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_sanitize_filename():
    """Validates filename sanitization against path traversal."""
    assert sanitize_filename("../../../etc/passwd.pdf") == "passwd.pdf"
    assert sanitize_filename("my resume (1).pdf") == "my resume _1_.pdf"


def test_validate_file_bytes_valid_pdf():
    """Validates magic bytes detection for PDF."""
    pdf_bytes = _create_sample_pdf("Sample CV content for test.")
    ftype, fhash = validate_file_bytes(pdf_bytes, "candidate.pdf")
    assert ftype == "pdf"
    assert len(fhash) == 64


def test_validate_file_bytes_invalid_format():
    """Rejects unsupported files and executables."""
    bad_bytes = b"#!/bin/bash\necho dangerous"
    with pytest.raises(ValueError):
        validate_file_bytes(bad_bytes, "script.sh")


def test_extract_text_pdf(tmp_path):
    """Extracts text from PDF file."""
    content = "Jane Doe\nEmail: jane@tech.com\nPython Developer with 5 years experience."
    pdf_bytes = _create_sample_pdf(content)
    pdf_file = tmp_path / "jane.pdf"
    pdf_file.write_bytes(pdf_bytes)

    text, reason = extract_text(pdf_file)
    assert "Python Developer" in text
    assert reason is not None  # Under 200 chars triggers review reason


def test_extract_text_docx(tmp_path):
    """Extracts text from DOCX file."""
    content = "Bob Smith\nEmail: bob@dev.com\n" + ("Software Engineer building scalable cloud applications. " * 5)
    docx_bytes = _create_sample_docx(content)
    docx_file = tmp_path / "bob.docx"
    docx_file.write_bytes(docx_bytes)

    text, reason = extract_text(docx_file)
    assert "Bob Smith" in text
    assert len(text) >= 200
    assert reason is None  # Sufficient length


def test_upload_and_progress_flow(client, auth_headers, tmp_path):
    """End-to-end API upload, background processing execution, and progress verification."""
    # 1. Create Job
    job_res = client.post(
        "/api/jobs",
        json={
            "title": "Platform Engineer",
            "description": "Kubernetes and Go specialist.",
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    job_id = job_res.json()["id"]

    # 2. Upload PDF
    pdf_content = (
        "Sarah Connor\n"
        "Email: sarah.connor@sky.net\n"
        "Phone: 555-0199\n"
        "EDUCATION\nBachelor of Science in Computer Science, MIT (2015 - 2019)\n"
        "EXPERIENCE\nDevOps Engineer at Cyberdyne (2019-01 to Present)\n"
        "Managed Kubernetes clusters and CI/CD pipelines.\n"
        "SKILLS\nDocker, Kubernetes, Go, Linux, Python, AWS\n"
        "LANGUAGES\nEnglish (Fluent)\n"
    )
    pdf_bytes = _create_sample_pdf(pdf_content)

    upload_res = client.post(
        f"/api/jobs/{job_id}/uploads",
        files=[("files", ("sarah_connor.pdf", io.BytesIO(pdf_bytes), "application/pdf"))],
        headers=auth_headers,
    )
    assert upload_res.status_code == 202
    cand_ids = upload_res.json()["candidate_ids"]
    assert len(cand_ids) == 1
    cand_id = cand_ids[0]

    # Allow worker thread pool to complete processing
    for _ in range(20):
        c_check = client.get(f"/api/candidates/{cand_id}", headers=auth_headers)
        if c_check.status_code == 200 and c_check.json()["status"] in ["done", "needs_review", "failed"]:
            break
        time.sleep(0.1)

    # 3. Check Progress Endpoint
    prog_res = client.get(f"/api/jobs/{job_id}/progress", headers=auth_headers)
    assert prog_res.status_code == 200
    prog_data = prog_res.json()
    assert prog_data["total_files"] == 1
    assert prog_data["counts"]["done"] == 1 or prog_data["counts"]["needs_review"] == 1

    # 4. Check Candidate Detail Endpoint
    cand_res = client.get(f"/api/candidates/{cand_id}", headers=auth_headers)
    assert cand_res.status_code == 200
    cand_data = cand_res.json()
    assert cand_data["identity"]["email"] == "sarah.connor@sky.net"
    assert len(cand_data["profile"]["skills"]) > 0

    # 5. HR Profile Update (Manual Verification)
    patch_res = client.patch(
        f"/api/candidates/{cand_id}/profile",
        json={
            "identity": {"name": "Sarah Connor Verified", "email": "sarah.connor@sky.net"},
            "profile": cand_data["profile"],
        },
        headers=auth_headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["profile"]["verified_by_hr"] is True

    # 6. Candidate File Download
    file_res = client.get(f"/api/candidates/{cand_id}/file", headers=auth_headers)
    assert file_res.status_code == 200
    assert file_res.headers["content-type"] == "application/pdf"

    # 7. Candidate Deletion
    del_res = client.delete(f"/api/candidates/{cand_id}", headers=auth_headers)
    assert del_res.status_code == 204

    # Verify deleted
    get_del = client.get(f"/api/candidates/{cand_id}", headers=auth_headers)
    assert get_del.status_code == 404


def test_upload_zip_archive_flow(client, auth_headers):
    """Uploading a ZIP containing multiple CVs extracts and processes all files."""
    # Create Job
    job_res = client.post(
        "/api/jobs",
        json={
            "title": "Batch Test Role",
            "description": "Testing zip unpack.",
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    job_id = job_res.json()["id"]

    # Build ZIP in-memory
    cv1_pdf = _create_sample_pdf("Alice Adams\nEmail: alice@test.com\nPython Software Engineer 2020-2023.")
    cv2_docx = _create_sample_docx("Bob Brown\nEmail: bob@test.com\nDocker Kubernetes DevOps 2019-2024.")

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as z:
        z.writestr("alice.pdf", cv1_pdf)
        z.writestr("bob.docx", cv2_docx)
    zip_bytes = zip_buf.getvalue()

    upload_res = client.post(
        f"/api/jobs/{job_id}/uploads",
        files=[("files", ("candidates_batch.zip", io.BytesIO(zip_bytes), "application/zip"))],
        headers=auth_headers,
    )
    assert upload_res.status_code == 202
    cand_ids = upload_res.json()["candidate_ids"]
    assert len(cand_ids) == 2

    # Verify progress reflects 2 files
    prog_res = client.get(f"/api/jobs/{job_id}/progress", headers=auth_headers)
    assert prog_res.status_code == 200
    assert prog_res.json()["total_files"] == 2


def test_candidate_list_blind_mode_and_filtering(client, auth_headers):
    """Candidate listing respects blind mode masking and skill filters."""
    # Create Job with blind_mode=True
    job_res = client.post(
        "/api/jobs",
        json={
            "title": "Blind Mode Role",
            "description": "Evaluate blind anonymization.",
            "blind_mode": True,
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    job_id = job_res.json()["id"]

    # Upload CV
    cv_pdf = _create_sample_pdf(
        "Clark Kent\nEmail: clark.kent@dailyplanet.com\nJournalist and Python Engineer.\n"
        "EDUCATION\nBachelor in Journalism, Metropolis University (2014-2018)\n"
        "EXPERIENCE\nReporter (2018-01 to Present)\n"
        "SKILLS\nPython, Docker, SQL\n"
    )
    upload_res = client.post(
        f"/api/jobs/{job_id}/uploads",
        files=[("files", ("clark_kent.pdf", io.BytesIO(cv_pdf), "application/pdf"))],
        headers=auth_headers,
    )
    cand_id = upload_res.json()["candidate_ids"][0]

    # Wait for processing
    for _ in range(20):
        c_check = client.get(f"/api/candidates/{cand_id}", headers=auth_headers)
        if c_check.status_code == 200 and c_check.json()["status"] in ["done", "needs_review", "failed"]:
            break
        time.sleep(0.1)

    # 1. Blind mode = True (default)
    blind_res = client.get(f"/api/jobs/{job_id}/candidates?blind=true", headers=auth_headers)
    assert blind_res.status_code == 200
    blind_list = blind_res.json()
    assert len(blind_list) == 1
    assert blind_list[0]["display_label"] == f"Candidate #{cand_id}"
    assert blind_list[0]["identity"] is None  # Identity redacted!

    # 2. Blind mode = False
    unmasked_res = client.get(f"/api/jobs/{job_id}/candidates?blind=false", headers=auth_headers)
    assert unmasked_res.status_code == 200
    unmasked_list = unmasked_res.json()
    assert len(unmasked_list) == 1
    assert unmasked_list[0]["display_label"] == "Clark Kent"
    assert unmasked_list[0]["identity"]["email"] == "clark.kent@dailyplanet.com"

    # 3. Filter by existing skill
    skill_res = client.get(f"/api/jobs/{job_id}/candidates?skill=python", headers=auth_headers)
    assert skill_res.status_code == 200
    assert len(skill_res.json()) == 1

    # 4. Filter by non-existing skill
    no_skill_res = client.get(f"/api/jobs/{job_id}/candidates?skill=ruby", headers=auth_headers)
    assert no_skill_res.status_code == 200
    assert len(no_skill_res.json()) == 0

    # 5. Test decision recording
    dec_res = client.post(
        f"/api/candidates/{cand_id}/decision",
        json={"status": "shortlisted", "note": "Strong Python candidate"},
        headers=auth_headers,
    )
    assert dec_res.status_code == 200
    assert dec_res.json()["status"] == "shortlisted"

    # 6. Test retry endpoint
    retry_res = client.post(f"/api/candidates/{cand_id}/retry", headers=auth_headers)
    assert retry_res.status_code == 200
    assert retry_res.json()["status"] == "queued"

    # 7. Test CSV export endpoint
    export_res = client.get(f"/api/jobs/{job_id}/export?format=csv&method=C", headers=auth_headers)
    assert export_res.status_code == 200
    assert "text/csv" in export_res.headers["content-type"]
    assert "Candidate_ID" in export_res.text
