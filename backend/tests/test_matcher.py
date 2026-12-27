from app.services.matcher import combine, fit_label, skill_overlap


REQUIRED = [
    {"skill": "Python", "percent": 80.0},
    {"skill": "SQL", "percent": 60.0},
    {"skill": "Docker", "percent": 40.0},
    {"skill": "AWS", "percent": 30.0},
]


def test_overlap_counts_matched_and_missing():
    score, matched, missing = skill_overlap({"Python", "SQL"}, REQUIRED)

    assert score == 50.0
    assert [m["skill"] for m in matched] == ["Python", "SQL"]
    assert [m["skill"] for m in missing] == ["Docker", "AWS"]


def test_overlap_with_no_required_skills():
    assert skill_overlap({"Python"}, [])[0] == 0.0


def test_combine_uses_weights():
    assert combine(100, 0) == 60.0
    assert combine(0, 100) == 40.0

def test_fit_label_thresholds():
    assert [fit_label(s) for s in (75, 60, 45, 10)] == [
        "Strong", "Good", "Partial", "Low"
    ]


def test_combine_with_custom_weight():
    assert combine(100, 0, weight=1.0) == 100.0
    assert combine(100, 0, weight=0.0) == 0.0
