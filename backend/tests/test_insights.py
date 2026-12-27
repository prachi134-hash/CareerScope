import pytest

from app.services.insights import allowed_numbers, fallback_sentence, validate_sentence
FACTS = {
    "skills": [{"skill": "Python", "percent": 43}, {"skill": "SQL", "percent": 39}],
    "city": {"name": "Pune", "percent": 21},
}


def test_allowed_numbers():
    assert allowed_numbers(FACTS) == {"43", "39", "21"}


def test_sentence_with_given_numbers_is_accepted():
    text = "Python appears in 43% of postings and SQL in 39%, with Pune leading at 21%."
    assert validate_sentence(text, allowed_numbers(FACTS)) == text


def test_sentence_with_invented_number_is_rejected():
    with pytest.raises(ValueError):
        validate_sentence("Python appears in 99% of postings across the whole market.", allowed_numbers(FACTS))


def test_fallback_uses_the_facts():
    s = fallback_sentence(FACTS)
    assert "Python" in s and "43%" in s and "Pune" in s


def test_fallback_without_city_or_growth():
    s = fallback_sentence({"skills": [{"skill": "Python", "percent": 43}], "city": None})
    assert s == "Python appears in 43% of postings."