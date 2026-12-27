from pathlib import Path

from app.services.skill_extractor import extract_skills


def test_java_is_not_javascript():
    assert extract_skills("We use JavaScript daily") == {"JavaScript"}


def test_case_insensitive_and_multiple():
    assert extract_skills("Experience with PYTHON, Flask and mysql required.") == {
        "Python", "Flask", "MySQL"
    }


def test_special_characters():
    assert extract_skills("Strong C++ and C# skills") == {"C++", "C#"}


def test_alias_maps_to_canonical_name():
    assert "JavaScript" in extract_skills("Proficient in JS")


def test_empty_input():
    assert extract_skills(None) == set()

def test_sample_resume_contains_expected_skills():
    text = (
        Path(__file__).resolve().parents[1] / "data" / "sample_resume.txt"
    ).read_text(encoding="utf-8")

    assert {"Python", "Flask", "MySQL", "React", "Git"} <= extract_skills(text)
