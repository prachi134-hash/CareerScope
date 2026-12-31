from app.services import matcher


def clear_caches():
    matcher._models.clear()
    matcher._requirements.clear()
    matcher._roles = None
    matcher._data_version = None


def test_role_requirements_queries_once_and_returns_copies(monkeypatch):
    clear_caches()
    calls = []

    def fake_fetch(sql, params=None):
        calls.append(sql)
        if "COUNT(*) AS n" in sql:
            return [{"n": 100}]
        return [{"skill": "Python", "job_count": 80}]

    monkeypatch.setattr(matcher, "fetch_all", fake_fetch)
    first = matcher.role_requirements("X")
    first[1][0]["skill"] = "CHANGED"
    second = matcher.role_requirements("X")

    assert len(calls) == 2
    assert second == (100, [{"skill": "Python", "job_count": 80, "percent": 80.0}])


def test_cache_is_cleared_only_when_the_data_version_changes(monkeypatch):
    clear_caches()
    version = {"v": 1}
    monkeypatch.setattr(matcher, "fetch_all", lambda sql, params=None: [{"v": version["v"]}])

    matcher._refresh_if_stale()
    matcher._requirements["X"] = (1, [])
    matcher._refresh_if_stale()
    assert "X" in matcher._requirements

    version["v"] = 2
    matcher._refresh_if_stale()
    assert matcher._requirements == {} and matcher._roles is None


def test_analyze_checks_the_version_once(monkeypatch):
    clear_caches()
    checks = []
    monkeypatch.setattr(matcher, "_refresh_if_stale", lambda: checks.append(1))
    monkeypatch.setattr(matcher, "list_roles", lambda: ["A", "B", "C"])
    monkeypatch.setattr(
        matcher, "score_role",
        lambda text, skills, role: {
            "role": role,
            "jobs_analyzed": 1,
            "final_score": 50.0,
            "breakdown": {},
            "matched_skills": [],
            "missing_skills": [],
        },
    )

    result = matcher.analyze("Python and SQL", "A")
    assert len(checks) == 1
    assert [f["role"] for f in result["role_fits"]] == ["A", "B", "C"]
