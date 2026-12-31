import pytest

from app import create_app


@pytest.fixture
def client():
    return create_app().test_client()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "connected"}


def test_accounts_and_tracker_are_gone(client):
    assert client.post("/api/auth/login", json={}).status_code == 404
    assert client.get("/api/applications").status_code == 404
    assert client.post("/api/jobs/matches").status_code == 404


def test_short_job_description_is_rejected(client):
    r = client.post("/api/resume/analyze", data={"job_description": "too short"})
    assert r.status_code == 400


def test_missing_resume_is_rejected(client):
    r = client.post("/api/resume/analyze", data={"job_description": "x" * 150})
    assert r.status_code == 400
    assert "resume" in r.get_json()["error"].lower()