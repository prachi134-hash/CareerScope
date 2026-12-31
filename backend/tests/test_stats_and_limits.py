from app.services.limits import visitor_key
from app.services.market_stats import weekday_average


def test_weekday_average_skips_partial_first_and_last_day():
    # 2024-03-24 is a Sunday. 16 days of data: the first and last are partial and are ignored.
    from datetime import date, timedelta

    start = date(2024, 3, 24)
    rows = [
        {
            "day": str(start + timedelta(days=i)),
            "job_count": 1000 if i not in (0, 15) else 5,
        }
        for i in range(16)
    ]

    avg = {r["day"]: r["avg_postings"] for r in weekday_average(rows)}
    assert avg["Mon"] == 1000 and avg["Sun"] == 1000


def test_visitor_key_hides_the_ip_and_is_stable():
    key = visitor_key("203.0.113.9")
    assert "203" not in key and len(key) == 64
    assert key == visitor_key("203.0.113.9")
    assert key != visitor_key("203.0.113.10")


def test_metering_is_off_with_only_the_mock(monkeypatch):
    from app.services.limits import ai_metering_enabled

    monkeypatch.setenv("LLM_PROVIDERS", "mock")
    assert not ai_metering_enabled()

    monkeypatch.setenv("LLM_PROVIDERS", "gemini")
    assert ai_metering_enabled()

    monkeypatch.setenv("LLM_PROVIDERS", "mock,gemini")
    assert ai_metering_enabled()

    monkeypatch.delenv("LLM_PROVIDERS", raising=False)
    assert ai_metering_enabled()
