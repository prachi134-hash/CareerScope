from app import create_app
from app.routes import resume


def test_mock_coaching_skips_ai_counters_but_keeps_analysis_limit(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDERS", "mock")

    consumed = []

    monkeypatch.setattr(
        resume,
        "try_consume",
        lambda key, limit: consumed.append(key) or True,
    )
    monkeypatch.setattr(resume, "visitor_key", lambda ip: "test-visitor")
    monkeypatch.setattr(resume, "list_roles", lambda: ["Backend Developer"])
    monkeypatch.setattr(resume, "get_resume_text", lambda file: "Test resume")
    monkeypatch.setattr(
        resume,
        "analyze",
        lambda text, role: {
            "matched_skills": [{"skill": "Python"}],
            "missing_skills": [],
            "skills_found": ["Python"],
        },
    )
    monkeypatch.setattr(resume, "run_checks", lambda text, count: {})
    monkeypatch.setattr(resume, "coverage_by_area", lambda matched, missing: {})

    def fake_coach(*args, allow_call=None, **kwargs):
        assert allow_call is not None
        assert allow_call() is True
        return {"source": "mock", "strengths": []}

    monkeypatch.setattr(resume, "get_coach", fake_coach)

    client = create_app().test_client()
    response = client.post(
        "/api/resume/analyze",
        data={"sample": "1", "role": "Backend Developer"},
    )

    assert response.status_code == 200
    assert consumed == ["req:test-visitor"]


def test_gemini_coaching_still_consumes_ai_counters(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDERS", "gemini")

    consumed = []

    monkeypatch.setattr(
        resume,
        "try_consume",
        lambda key, limit: consumed.append(key) or True,
    )
    monkeypatch.setattr(resume, "visitor_key", lambda ip: "test-visitor")
    monkeypatch.setattr(resume, "list_roles", lambda: ["Backend Developer"])
    monkeypatch.setattr(resume, "get_resume_text", lambda file: "Test resume")
    monkeypatch.setattr(
        resume,
        "analyze",
        lambda text, role: {
            "matched_skills": [{"skill": "Python"}],
            "missing_skills": [],
            "skills_found": ["Python"],
        },
    )
    monkeypatch.setattr(resume, "run_checks", lambda text, count: {})
    monkeypatch.setattr(resume, "coverage_by_area", lambda matched, missing: {})

    def fake_coach(*args, allow_call=None, **kwargs):
        assert allow_call is not None
        assert allow_call() is True
        return {"source": "mock", "strengths": []}

    monkeypatch.setattr(resume, "get_coach", fake_coach)

    client = create_app().test_client()
    response = client.post(
        "/api/resume/analyze",
        data={"sample": "1", "role": "Backend Developer"},
    )

    assert response.status_code == 200
    assert consumed == [
        "req:test-visitor",
        "ai:test-visitor",
        "ai:global",
    ]
