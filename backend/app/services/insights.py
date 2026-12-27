import json
import re
import time

from app.db import fetch_all
from app.services.ai_coach import parse_json
from app.services.limits import AI_DAILY_GLOBAL, try_consume
from app.services.llm_client import LLMError, generate_json

_cache = {}


def build_facts():
    """The numbers the sentence may use. Everything comes from SQL."""
    total = fetch_all("SELECT COUNT(*) AS n FROM jobs")[0]["n"]
    if not total:
        return None
    skills = fetch_all(
        "SELECT s.name AS skill, COUNT(*) AS c FROM job_skills js "
        "JOIN skills s ON s.id = js.skill_id GROUP BY s.id, s.name ORDER BY c DESC, s.name LIMIT 2"
    )
    with_city = fetch_all("SELECT COUNT(*) AS n FROM jobs WHERE city IS NOT NULL")[0]["n"]
    city = fetch_all(
        "SELECT city, COUNT(*) AS c FROM jobs WHERE city IS NOT NULL GROUP BY city ORDER BY c DESC LIMIT 1"
    )
    return {
        "skills": [{"skill": s["skill"], "percent": round(100 * s["c"] / total)} for s in skills],
        "city": {"name": city[0]["city"], "percent": round(100 * city[0]["c"] / with_city)} if city and with_city else None,
    }


def allowed_numbers(facts):
    nums = {str(s["percent"]) for s in facts["skills"]}
    if facts["city"]:
        nums.add(str(facts["city"]["percent"]))
    return nums


def fallback_sentence(facts):
    s, parts = facts["skills"], []
    if len(s) >= 2:
        parts.append(f"{s[0]['skill']} and {s[1]['skill']} appear in {s[0]['percent']}% and {s[1]['percent']}% of postings")
    elif s:
        parts.append(f"{s[0]['skill']} appears in {s[0]['percent']}% of postings")
    if facts["city"]:
        parts.append(f"{facts['city']['name']} has the largest share of postings ({facts['city']['percent']}%)")
    return "; ".join(parts) + "." if parts else ""


def validate_sentence(text, allowed):
    """Accept the sentence only if every number in it was given to the model."""
    if not isinstance(text, str):
        raise ValueError("insight is not text")
    text = " ".join(text.split())
    if not 20 <= len(text) <= 300:
        raise ValueError("insight has a bad length")
    for number in re.findall(r"\d+(?:\.\d+)?", text):
        if number not in allowed:
            raise ValueError(f"unexpected number {number}")
    return text


def build_prompt(facts):
    lines = [f"- {s['skill']} appears in {s['percent']}% of postings." for s in facts["skills"]]
    if facts["city"]:
        lines.append(f"- {facts['city']['name']} has {facts['city']['percent']}% of postings.")
    return (
        "You write one sentence for the header of a job-market analytics dashboard.\n"
        "Use only the facts below. Copy every number exactly as given. "
        "Do not add any other number, date or claim, and do not say the data is current.\n\nFacts:\n"
        + "\n".join(lines) + '\n\nReturn ONLY JSON: {"insight": "<one sentence, under 200 characters>"}'
    )


def get_insight():
    facts = build_facts()
    if facts is None:
        return {"text": None, "source": "none"}

    key = json.dumps(facts, sort_keys=True)
    hit = _cache.get(key)
    if hit and hit[0] > time.time():
        return hit[1]

    result, ttl = {"text": fallback_sentence(facts), "source": "computed"}, 3600
    if try_consume("ai:global", AI_DAILY_GLOBAL):
        try:
            data = parse_json(generate_json(build_prompt(facts)))
            result = {"text": validate_sentence(data.get("insight"), allowed_numbers(facts)), "source": "ai"}
            ttl = 24 * 3600
        except (LLMError, ValueError, AttributeError):
            pass

    _cache[key] = (time.time() + ttl, result)
    return result