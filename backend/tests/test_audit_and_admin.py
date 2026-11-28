"""Tests for audit log querying, health check, and public configuration."""

def test_health_check(client):
    """GET /api/health returns healthy status."""
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert "timestamp" in data


def test_public_config(client):
    """GET /api/config returns non-secret public settings."""
    res = client.get("/api/config")
    assert res.status_code == 200
    data = res.json()
    assert data["project_name"] == "HIRE"
    assert data["llm_provider"] == "mock"
    assert data["is_external_llm"] is False
    assert "api_key" not in data  # Never expose secrets
    assert "secret_key" not in data


def test_audit_logs_endpoint(client, auth_headers):
    """Actions generate audit log records accessible via GET /api/audit."""
    # Create a job to trigger an audit log
    client.post(
        "/api/jobs",
        json={
            "title": "Audit Test Job",
            "description": "Testing audit log trail.",
            "weights": {"skills": 0.40, "experience": 0.40, "education": 0.10, "language": 0.10},
        },
        headers=auth_headers,
    )

    res = client.get("/api/audit", headers=auth_headers)
    assert res.status_code == 200
    logs = res.json()
    assert len(logs) > 0
    assert any(log["action"] == "CREATE_JOB" for log in logs)
    assert any(log["entity_type"] == "job" for log in logs)
