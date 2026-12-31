
import json
import re
import time

from app.db import fetch_all
from app.services.ai_coach import parse_json
from app.services.limits import AI_DAILY_GLOBAL, ai_metering_enabled, try_consume
from app.services.llm_client import LLMError, generate_json_with_provider

_cache = {}


def build_facts(role=None):
    """Build market facts for all roles or one selected role."""
    where = ""
    params = []

    if role:
        where = " WHERE j.role_category = %s"
        params.append(role)

    total = fetch_all(
        f"SELECT COUNT(*) AS n FROM jobs j{where}", params
    )[0]["n"]

    if not total:
        return None

    skills = fetch_all(
        f"""
        SELECT s.name AS skill, COUNT(*) AS c
        FROM jobs j
        JOIN job_skills js ON js.job_id = j.id
        JOIN skills s ON s.id = js.skill_id
        {where}
        GROUP BY s.id, s.name
        ORDER BY c DESC, s.name
        LIMIT 2
        """,
        params,
    )

    city = fetch_all(
        f"""
        SELECT j.city, COUNT(*) AS c
        FROM jobs j
        {where}
        {"AND" if where else "WHERE"} j.city IS NOT NULL
        AND TRIM(j.city) <> ''
        AND LOWER(TRIM(j.city)) <> 'united states'
        GROUP BY j.city
        ORDER BY c DESC, j.city
        LIMIT 1
        """,
        params,
    )

    return {
        "skills": [
            {
                "skill": s["skill"],
                "percent": round(100 * s["c"] / total),
            }
            for s in skills
        ],
        "city": {
            "name": city[0]["city"],
            "percent": round(100 * city[0]["c"] / total),
        } if city else None,
    }


def allowed_numbers(facts):
    nums = {str(s["percent"]) for s in facts["skills"]}
    if facts["city"]:
        nums.add(str(facts["city"]["percent"]))
    return nums


def fallback_sentence(facts):
    s, parts = facts["skills"], []

    if len(s) >= 2:
        parts.append(
            f"{s[0]['skill']} and {s[1]['skill']} appear in "
            f"{s[0]['percent']}% and {s[1]['percent']}% of postings"
        )
    elif s:
        parts.append(
            f"{s[0]['skill']} appears in {s[0]['percent']}% of postings"
        )

    if facts["city"]:
        parts.append(
            f"{facts['city']['name']} has the largest share of postings "
            f"({facts['city']['percent']}%)"
        )

    return "; ".join(parts) + "." if parts else ""


def validate_sentence(text, allowed):
    """Accept the sentence only if every number was provided to the model."""
    if not isinstance(text, str):
        raise ValueError("insight is not text")

    text = " ".join(text.split())

    if not 20 <= len(text) <= 300:
        raise ValueError("insight has a bad length")

    for number in re.findall(r"\d+(?:\.\d+)?", text):
        if number not in allowed:
            raise ValueError(f"unexpected number {number}")

    return text


def build_prompt(facts, role=None):
    lines = [
        f"- {s['skill']} appears in {s['percent']}% of postings."
        for s in facts["skills"]
    ]

    if facts["city"]:
        lines.append(
            f"- {facts['city']['name']} has {facts['city']['percent']}% of postings."
        )

    scope = f"for the {role} role" if role else "across all roles"

    return (
        "You write one sentence for a job-market analytics dashboard.\n"
        f"The insight is {scope}.\n"
        "Use only the facts below. Copy every number exactly as given. "
        "Do not add any other number, date or claim, and do not say the data is current.\n\n"
        "Facts:\n"
        + "\n".join(lines)
        + '\n\nReturn ONLY JSON: {"insight": "<one sentence, under 200 characters>"}'
    )


def get_insight(role=None):
    facts = build_facts(role)

    if facts is None:
        return {"text": None, "source": "none"}

    key = json.dumps(
        {"role": role, "facts": facts},
        sort_keys=True,
    )

    hit = _cache.get(key)

    if hit and hit[0] > time.time():
        return hit[1]

    result = {
        "text": fallback_sentence(facts),
        "source": "computed",
    }
    ttl = 3600

    if not ai_metering_enabled() or try_consume(
        "ai:global", AI_DAILY_GLOBAL
    ):
        try:
            raw_response, provider = generate_json_with_provider(
                build_prompt(facts, role)
            )
            data = parse_json(raw_response)

            result = {
                "text": validate_sentence(
                    data.get("insight"),
                    allowed_numbers(facts),
                ),
                "source": "mock" if provider == "mock" else "ai",
            }
            ttl = 24 * 3600

        except (LLMError, ValueError, AttributeError):
            pass

    _cache[key] = (time.time() + ttl, result)

    return result
