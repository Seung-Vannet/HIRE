"""Job management tests: CRUD, weights validation, requirements proposal."""

import pytest


def test_create_job_success(client, auth_headers):
    """Creating a job with weights summing to 1.0 succeeds."""
    payload = {
        "title": "Senior Backend Engineer",
        "description": "Looking for a Senior Python Developer with 5+ years of experience in FastAPI and Docker.",
        "must_have_skills": [{"name": "Python", "importance": 5}, {"name": "FastAPI", "importance": 4}],
        "nice_to_have_skills": [{"name": "Docker", "importance": 3}],
        "required_years": 4.0,
        "education_level": "bachelor",
        "required_languages": [{"name": "English", "min_level": "fluent"}],
        "weights": {
            "skills": 0.45,
            "experience": 0.30,
            "education": 0.15,
            "language": 0.10,
        },
        "blind_mode": True,
    }
    res = client.post("/api/jobs", json=payload, headers=auth_headers)
    assert res.status_code == 201
    data = res.json()
    assert data["title"] == "Senior Backend Engineer"
    assert data["blind_mode"] is True
    assert data["candidate_count"] == 0
    assert "id" in data


def test_create_job_invalid_weights_sum(client, auth_headers):
    """Validation fails when weights do not sum to 1.0."""
    payload = {
        "title": "Invalid Weights Role",
        "description": "Test job",
        "weights": {
            "skills": 0.50,
            "experience": 0.50,
            "education": 0.20,
            "language": 0.10,  # Sum = 1.30 != 1.0
        },
    }
    res = client.post("/api/jobs", json=payload, headers=auth_headers)
    assert res.status_code == 422


def test_list_and_get_jobs(client, auth_headers):
    """Lists jobs and retrieves individual job by ID."""
    # Create job
    create_res = client.post(
        "/api/jobs",
        json={
            "title": "Data Scientist",
            "description": "Machine learning and Python expertise required.",
            "weights": {"skills": 0.50, "experience": 0.30, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    job_id = create_res.json()["id"]

    # List jobs
    list_res = client.get("/api/jobs", headers=auth_headers)
    assert list_res.status_code == 200
    jobs = list_res.json()
    assert any(j["id"] == job_id for j in jobs)

    # Get single job
    get_res = client.get(f"/api/jobs/{job_id}", headers=auth_headers)
    assert get_res.status_code == 200
    assert get_res.json()["title"] == "Data Scientist"


def test_update_and_delete_job(client, auth_headers):
    """Updates job parameters and deletes job cleanly."""
    create_res = client.post(
        "/api/jobs",
        json={
            "title": "Temporary Job",
            "description": "Will be deleted.",
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )
    job_id = create_res.json()["id"]

    # Patch job
    patch_res = client.patch(
        f"/api/jobs/{job_id}",
        json={"title": "Updated Temporary Job", "blind_mode": False},
        headers=auth_headers,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["title"] == "Updated Temporary Job"
    assert patch_res.json()["blind_mode"] is False

    # Delete job
    del_res = client.delete(f"/api/jobs/{job_id}", headers=auth_headers)
    assert del_res.status_code == 204

    # Verify not found
    get_res = client.get(f"/api/jobs/{job_id}", headers=auth_headers)
    assert get_res.status_code == 404


def test_parse_job_description(client, auth_headers):
    """POST /api/jobs/parse-description proposes requirements from description."""
    desc = """
    We are seeking a Senior Machine Learning Engineer with 3+ years of experience.
    Must have deep expertise in Python, PyTorch, and SQL. Docker is nice to have.
    Requires at least a Bachelor's degree and fluent English.
    """
    res = client.post(
        "/api/jobs/parse-description",
        json={"description": desc},
        headers=auth_headers,
    )
    assert res.status_code == 200
    data = res.json()
    assert data["required_years"] >= 2.0
    assert len(data["must_have_skills"]) > 0
    assert any("python" in s["name"].lower() for s in data["must_have_skills"])
