from app.services.resume_checks import run_checks

FILLER = " ".join(["word"] * 300)


def by_key(text, skills=5):
    return {c["key"]: c for c in run_checks(text, skills)}


def test_no_links_warns():
    assert by_key("Name\n" + FILLER)["links"]["status"] == "warn"


def test_only_social_links_warns_about_live_links():
    c = by_key("github.com/someone\n" + FILLER)["links"]
    assert c["status"] == "warn" and "live" in c["detail"]


def test_project_link_passes():
    assert by_key("https://myapp.example.com\n" + FILLER)["links"]["status"] == "pass"


def test_results_in_bullets():
    text = "- Built an API for 5000 users\n- Cut latency by 40%\n- Wrote docs\n- Added tests\n" + FILLER
    c = by_key(text)["results"]
    assert c["status"] == "pass" and "2 of 4" in c["detail"]


def test_few_numbers_warns():
    text = "- Built an API\n- Wrote docs\n- Added tests\n- Cut latency by 40%\n" + FILLER
    assert by_key(text)["results"]["status"] == "warn"


def test_weak_openers_are_found():
    text = "- Worked on an API\n- Responsible for testing\n- Built a parser\n" + FILLER
    c = by_key(text)["verbs"]
    assert c["status"] == "warn" and c["detail"].startswith("2 bullets")


def test_bullet_checks_are_skipped_without_bullets():
    keys = by_key("Just a paragraph of text. " + FILLER)
    assert "results" not in keys and "verbs" not in keys


def test_skills_section_and_count():
    c = by_key("SKILLS\nPython, SQL\n" + FILLER, skills=7)["skills"]
    assert c["status"] == "pass" and "7 skills" in c["detail"]


def test_length_thresholds():
    assert by_key("short resume")["length"]["status"] == "warn"
    assert by_key(FILLER)["length"]["status"] == "pass"
    assert by_key(" ".join(["w"] * 1000))["length"]["status"] == "warn"