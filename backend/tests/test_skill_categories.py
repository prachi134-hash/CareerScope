import json
from pathlib import Path

from app.services.skill_categories import coverage_by_area

DATA = Path(__file__).resolve().parents[1] / "data"


def test_every_skill_has_exactly_one_category():
    skills = set(json.loads((DATA / "skills.json").read_text(encoding="utf-8")))
    groups = json.loads((DATA / "skill_categories.json").read_text(encoding="utf-8-sig"))
    listed = [s for items in groups.values() for s in items]
    assert len(listed) == len(set(listed))
    assert set(listed) == skills


def test_coverage_counts_per_area():
    matched = [{"skill": "Python"}, {"skill": "SQL"}]
    missing = [{"skill": "Docker"}, {"skill": "AWS"}]
    cov = {c["area"]: c for c in coverage_by_area(matched, missing)}
    assert cov["Languages"] == {"area": "Languages", "have": 1, "total": 1, "percent": 100}
    assert cov["Cloud & DevOps"]["have"] == 0 and cov["Cloud & DevOps"]["total"] == 2
    assert "Data & AI" not in cov