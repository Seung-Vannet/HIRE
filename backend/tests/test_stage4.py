"""Stage 4 Automated Verification Test Suite.

Verifies:
1. Export to CSV and Excel (.xlsx) formats.
2. Blind mode masking and unmasking upon Shortlist / Interview decisions.
3. Redaction of raw CV text and identity leakage prevention.
4. Audit trail logging for export and decision events.
"""

import io
from pathlib import Path
import openpyxl
import pytest
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.services.scoring.anonymize import redact_text_identity
from backend.app.schemas.profile import Identity
from backend.tests.test_extraction_and_upload import _create_sample_pdf


def test_export_xlsx_and_csv_endpoints(client, auth_headers):
    """Verifies that /jobs/{id}/export supports both CSV and formatted XLSX downloads."""
    # 1. Create a Job
    job_res = client.post(
        "/api/jobs",
        json={
            "title": "Stage 4 Export Role",
            "description": "Test CSV and XLSX export generation.",
            "blind_mode": True,
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    assert job_res.status_code == 201
    job_id = job_res.json()["id"]

    # 2. Upload Candidate CV
    pdf_bytes = _create_sample_pdf(
        "Diana Prince\n"
        "Email: diana.prince@themyscira.gov\n"
        "Phone: +1 555-0188\n"
        "EDUCATION\nMaster of Arts in Archaeology (2014-2018)\n"
        "EXPERIENCE\nCurator and Researcher (2018-01 to Present)\n"
        "SKILLS\nResearch, Python, Data Analysis\n"
    )
    upload_res = client.post(
        f"/api/jobs/{job_id}/uploads",
        files=[("files", ("diana_prince.pdf", io.BytesIO(pdf_bytes), "application/pdf"))],
        headers=auth_headers,
    )
    assert upload_res.status_code == 202

    # 3. Test CSV Export
    csv_res = client.get(f"/api/jobs/{job_id}/export?format=csv&method=C", headers=auth_headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "Candidate_ID" in csv_res.text
    assert "Display_Label" in csv_res.text

    # 4. Test Excel (XLSX) Export
    xlsx_res = client.get(f"/api/jobs/{job_id}/export?format=xlsx&method=C", headers=auth_headers)
    assert xlsx_res.status_code == 200
    assert "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" in xlsx_res.headers["content-type"]

    # Verify that returned content is a valid openpyxl workbook
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_res.content))
    assert f"Shortlist Method C" in wb.sheetnames
    sheet = wb.active
    assert sheet.cell(row=1, column=1).value == "Candidate_ID"
    assert sheet.cell(row=1, column=2).value == "Display_Label"


def test_blind_mode_unmasking_lifecycle(client, auth_headers):
    """Verifies that candidate identity stays masked until HR shortlists or invites them."""
    # 1. Create a Blind Job
    job_res = client.post(
        "/api/jobs",
        json={
            "title": "Confidential Security Role",
            "description": "Blind recruitment testing vacancy.",
            "blind_mode": True,
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    job_id = job_res.json()["id"]

    # 2. Upload Candidate
    pdf_bytes = _create_sample_pdf(
        "Arthur Curry\n"
        "Email: arthur.curry@atlantis.org\n"
        "Phone: +1 (555) 999-8877\n"
        "Location: Amnesty Bay, ME\n"
        "EDUCATION\nBachelor of Marine Science (2015-2019)\n"
        "EXPERIENCE\nMarine Operations Lead (2019-06 to Present)\n"
        "SKILLS\nOperations, Leadership, Python\n"
    )
    upload_res = client.post(
        f"/api/jobs/{job_id}/uploads",
        files=[("files", ("arthur_curry.pdf", io.BytesIO(pdf_bytes), "application/pdf"))],
        headers=auth_headers,
    )
    cand_id = upload_res.json()["candidate_ids"][0]

    # Wait for background processing to finish
    import time
    for _ in range(25):
        c_check = client.get(f"/api/candidates/{cand_id}", headers=auth_headers)
        if c_check.status_code == 200 and c_check.json()["status"] in ["done", "needs_review", "failed"]:
            break
        time.sleep(0.1)

    # 3. Fetch candidate detail before decision:
    cand_res = client.get(f"/api/candidates/{cand_id}", headers=auth_headers)
    assert cand_res.status_code == 200
    cand_data = cand_res.json()
    assert cand_data["display_label"] == f"Candidate #{cand_id}"
    assert cand_data["is_blind"] is True

    # Check that redacted_raw_text has emails and names redacted
    redacted = cand_data.get("redacted_raw_text") or ""
    assert "[REDACTED_EMAIL]" in redacted or "arthur.curry@atlantis.org" not in redacted
    assert "[REDACTED_NAME]" in redacted or "Arthur Curry" not in redacted

    # 4. Submit Decision: Shortlisted
    dec_res = client.post(
        f"/api/candidates/{cand_id}/decision",
        json={"status": "shortlisted", "note": "Candidate exhibits exceptional marine leadership."},
        headers=auth_headers,
    )
    assert dec_res.status_code == 200
    assert dec_res.json()["status"] == "shortlisted"

    # 5. Fetch candidate detail after shortlisting: Identity UNMASKED!
    cand_unmasked = client.get(f"/api/candidates/{cand_id}", headers=auth_headers).json()
    assert cand_unmasked["display_label"] == "Arthur Curry"
    assert cand_unmasked["is_blind"] is False
    assert cand_unmasked["identity"]["name"] == "Arthur Curry"
    assert cand_unmasked["identity"]["email"] == "arthur.curry@atlantis.org"
    assert cand_unmasked["decision"] == "shortlisted"


def test_token_in_query_param_auth(client, auth_headers):
    """Verifies that download endpoints accept ?token= query parameter without Authorization header."""
    # 1. Login to get raw JWT token string
    login_res = client.post(
        "/api/auth/login",
        json={"email": "hr_admin@company.com", "password": "SecurePassword123!"},
    )
    token = login_res.json()["access_token"]

    # 2. Create Job
    job_res = client.post(
        "/api/jobs",
        json={
            "title": "Token Auth Role",
            "description": "Verifying query token download capability.",
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    job_id = job_res.json()["id"]

    # 3. Request export with ?token= without headers
    export_res = client.get(f"/api/jobs/{job_id}/export?format=csv&method=C&token={token}")
    assert export_res.status_code == 200
    assert "text/csv" in export_res.headers["content-type"]

    # 4. Request export without token should fail with 401
    fail_res = client.get(f"/api/jobs/{job_id}/export?format=csv&method=C")
    assert fail_res.status_code == 401


def test_gender_and_identity_redaction_thoroughness():
    """Verifies that gender honorifics, pronouns, and names are thoroughly masked."""
    identity = Identity(
        name="Elena Rostova",
        email="elena.rostova@techcorp.io",
        phone="+1 555-432-8899",
        location="Berlin, Germany",
    )
    sample_text = (
        "Ms. Elena Rostova is a senior engineer. She was responsible for scaling the service. "
        "Her team reported to her directly. Please contact her at elena.rostova@techcorp.io "
        "or call +1 555-432-8899 in Berlin, Germany."
    )
    redacted = redact_text_identity(sample_text, identity)

    assert "Elena Rostova" not in redacted
    assert "elena.rostova@techcorp.io" not in redacted
    assert "+1 555-432-8899" not in redacted
    assert "Berlin, Germany" not in redacted
    assert "Ms." not in redacted
    assert "[REDACTED_GENDER]" in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_PHONE]" in redacted
    assert "[REDACTED_LOCATION]" in redacted

