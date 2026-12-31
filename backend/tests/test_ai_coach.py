import json

import pytest

from app.services import ai_coach, llm_client
from app.services.ai_coach import fallback_coach, get_coach, norm, parse_json, redact, validate
from app.services.llm_client import LLMError, LLMRateLimited

RESUME = """Job Data Tracker
- Built a Flask REST API with MySQL that stores and filters job postings.
- Worked on a notes portal using React and Node.js.
SKILLS
Python, Flask, MySQL, REST APIs, React, Node.js, Git"""
SKILLS = {"Python", "Flask", "MySQL", "REST APIs", "React", "Node.js", "Git"}
MISSING = ["Docker", "AWS"]
MISSING_ITEMS = [{"skill": "Docker", "percent": 61.0}, {"skill": "AWS", "percent": 47.0}]

GOOD = {
    "strengths": [{"title": "Solid backend stack", "detail": "Python, Flask and MySQL match what this role asks for."}],
    "bullet_rewrites": [{
        "original": "Built a Flask REST API with MySQL that stores and filters job postings",
        "improved": "Implemented a Flask REST API with MySQL that stores and filters job postings",
    }],
    "project_ideas": [{"project": "Job Data Tracker", "actions": ["Containerize it with Docker.", "Deploy it and add the live link."]}],
}


def with_rewrite(original, improved):
    return {**GOOD, "bullet_rewrites": [{"original": original, "improved": improved}]}


def test_parse_json_strips_code_fences():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_parse_json_rejects_garbage():
    with pytest.raises(ValueError):
        parse_json("Sure! Here is some advice")


def test_norm_ignores_bullets_and_case():
    assert norm("- Built a Flask API") == norm("built  a flask api")


def test_redact_removes_email_and_phone():
    out = redact("Mail me at a.b@gmail.com or +91 98765 43210")
    assert "@" not in out and "98765" not in out


def test_good_reply_is_accepted_and_helps_with_is_computed():
    out = validate(GOOD, RESUME, SKILLS, MISSING)
    assert len(out["bullet_rewrites"]) == 1
    assert out["project_ideas"][0]["helps_with"] == ["Docker"]


def test_rewrite_that_does_not_quote_the_resume_is_dropped():
    data = with_rewrite("Built a rocket", "Built a rocket with [X] engines")
    assert validate(data, RESUME, SKILLS, MISSING)["bullet_rewrites"] == []


def test_rewrite_with_invented_number_is_dropped():
    data = with_rewrite("Built a Flask REST API with MySQL that stores and filters job postings",
                        "Built a Flask REST API with MySQL that stores and filters 5000 job postings")
    assert validate(data, RESUME, SKILLS, MISSING)["bullet_rewrites"] == []


def test_rewrite_adding_a_skill_the_resume_lacks_is_dropped():
    data = with_rewrite("Built a Flask REST API with MySQL that stores and filters job postings",
                        "Built a Flask REST API with MySQL and Docker that stores and filters job postings")
    assert validate(data, RESUME, SKILLS, MISSING)["bullet_rewrites"] == []


def test_project_not_in_resume_is_dropped():
    data = {**GOOD, "project_ideas": [{"project": "Space Game", "actions": ["Add tests."]}]}
    assert validate(data, RESUME, SKILLS, MISSING)["project_ideas"] == []


def test_strengths_must_name_a_skill_the_resume_shows():
    data = {**GOOD, "strengths": [{"title": "Great communicator", "detail": "You write clearly."}]}
    with pytest.raises(ValueError):
        validate(data, RESUME, SKILLS, MISSING)


def test_fallback_has_the_same_shape_and_no_ai_sections():
    out = fallback_coach(["Python", "Flask"], "limited")
    assert out["source"] == "fallback" and out["reason"] == "limited"
    assert out["bullet_rewrites"] == [] and out["project_ideas"] == []


def test_rate_limit_goes_straight_to_fallback(monkeypatch):
    calls = []

    def fake(prompt):
        calls.append(1)
        raise LLMRateLimited("limit")

    ai_coach._cache.clear()
    monkeypatch.setattr(ai_coach, "generate_json", fake)
    out = get_coach("Backend Developer", ["Python"], MISSING_ITEMS, RESUME, SKILLS)
    assert out["source"] == "fallback" and out["reason"] == "error"
    assert len(calls) == 1          # no retry after a rate limit


def test_daily_limit_skips_the_ai(monkeypatch):
    ai_coach._cache.clear()
    monkeypatch.setattr(ai_coach, "generate_json", lambda p: pytest.fail("must not be called"))
    out = get_coach("Backend Developer", ["Python"], MISSING_ITEMS, RESUME, SKILLS, allow_call=lambda: False)
    assert out["reason"] == "limited"


def test_second_identical_request_uses_cache(monkeypatch):
    calls = []

    def fake(prompt):
        calls.append(1)
        return json.dumps(GOOD)

    ai_coach._cache.clear()
    monkeypatch.setattr(ai_coach, "generate_json", fake)
    first = get_coach("Backend Developer", ["Python"], MISSING_ITEMS, RESUME, SKILLS)
    second = get_coach("Backend Developer", ["Python"], MISSING_ITEMS, RESUME, SKILLS)
    assert first["source"] == "ai" and first["cached"] is False
    assert second["cached"] is True and len(calls) == 1


def test_provider_failover(monkeypatch):
    def limited(prompt, timeout):
        raise LLMRateLimited("limit")

    monkeypatch.setenv("LLM_PROVIDERS", "first,second")
    monkeypatch.setitem(llm_client.PROVIDERS, "first", limited)
    monkeypatch.setitem(llm_client.PROVIDERS, "second", lambda prompt, timeout: "from second provider")
    assert llm_client.generate_json("hi") == "from second provider"


def test_unknown_provider_raises(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDERS", "nonexistent")
    with pytest.raises(LLMError):
        llm_client.generate_json("hi")

def test_rewrite_with_unsupported_performance_claim_is_dropped():
    data = with_rewrite(
        "Built a Flask REST API with MySQL that stores and filters job postings",
        "Engineered a scalable Flask REST API with MySQL that stores and filters job postings"
    )
    assert validate(data, RESUME, SKILLS, MISSING)["bullet_rewrites"] == []


def test_rewrite_with_invented_metric_placeholder_is_dropped():
    data = with_rewrite(
        "Built a Flask REST API with MySQL that stores and filters job postings",
        "Developed a Flask REST API with MySQL that stores and filters [X] job postings"
    )
    assert validate(data, RESUME, SKILLS, MISSING)["bullet_rewrites"] == []


def test_rewrite_with_supported_action_verb_is_accepted():
    data = with_rewrite(
        "Built a Flask REST API with MySQL that stores and filters job postings",
        "Developed a Flask REST API with MySQL that stores and filters job postings"
    )
    assert len(validate(data, RESUME, SKILLS, MISSING)["bullet_rewrites"]) == 1



def test_valid_coaching_is_kept_when_no_bullet_rewrites_pass(monkeypatch):
    data = {
        **GOOD,
        "bullet_rewrites": [{
            "original": "Built a rocket",
            "improved": "Built a rocket with 5000 engines"
        }]
    }

    ai_coach._cache.clear()
    monkeypatch.setattr(
        ai_coach,
        "generate_json",
        lambda prompt: json.dumps(data)
    )

    out = get_coach(
        "Backend Developer",
        ["Python"],
        MISSING_ITEMS,
        RESUME,
        SKILLS
    )

    assert out["source"] == "ai"
    assert len(out["strengths"]) > 0
    assert out["bullet_rewrites"] == []
    assert len(out["project_ideas"]) > 0
