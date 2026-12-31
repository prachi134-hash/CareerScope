
import json
import os

import requests
from dotenv import load_dotenv

load_dotenv()


class LLMError(Exception):
    """Any failure talking to the LLM."""


class LLMRateLimited(LLMError):
    """The provider quota has been exhausted."""


# ---------- Provider: mock ----------
def _mock(prompt, timeout):
    import json
    import re

    # Market Insights mock response.
    if "job-market analytics dashboard" in prompt:
        skills = re.findall(
            r"- (.+?) appears in (\d+(?:\.\d+)?)% of postings\.",
            prompt,
        )
        city = re.search(
            r"- (.+?) has (\d+(?:\.\d+)?)% of postings\.",
            prompt,
        )

        parts = []
        if len(skills) >= 2:
            parts.append(
                f"{skills[0][0]} and {skills[1][0]} appear in "
                f"{skills[0][1]}% and {skills[1][1]}% of postings"
            )
        elif skills:
            parts.append(
                f"{skills[0][0]} appears in {skills[0][1]}% of postings"
            )

        if city:
            parts.append(
                f"{city[1]} has the largest share of postings "
                f"({city[2]}%)"
            )

        return json.dumps({"insight": "; ".join(parts) + "."})

    resume_match = re.search(r"<resume>\s*(.*?)\s*</resume>", prompt, re.S)
    resume = resume_match.group(1).strip() if resume_match else ""

    matched_match = re.search(
        r"Skills matching this target:\s*(.*)",
        prompt
    )
    matched = [
        item.strip() for item in matched_match.group(1).split(",")
        if item.strip() and item.strip().lower() != "none"
    ] if matched_match else []

    strengths = [
        {
            "title": f"Relevant experience with {skill}",
            "detail": f"Your resume lists {skill} among your technical skills."
        }
        for skill in matched[:3]
    ]

    lines = [line.strip() for line in resume.splitlines()]
    project_start = next(
        (i for i, line in enumerate(lines) if line.lower() == "projects"),
        None
    )

    project_lines = []
    if project_start is not None:
        for line in lines[project_start + 1:]:
            if line.lower() in {
                "work", "work experience", "education", "educations",
                "certifications", "technical skills", "skills"
            }:
                break
            if line:
                project_lines.append(line)

    ignored_tech = re.compile(
        r"\b(react|javascript|node|express|mongodb|mysql|python|"
        r"flask|java|html|css|sqlite|sql|github)\b",
        re.I
    )

    projects = []
    for line in project_lines:
        if (
            3 <= len(line) <= 85
            and "," not in line
            and not line.endswith((".", ":", ";"))
            and not ignored_tech.search(line)
            and line not in projects
        ):
            projects.append(line)

    project_text = "\n".join(project_lines)
    sentences = re.split(r"(?<=[.!?])\s+|\n+", project_text)

    replacements = {
        "developed": "Implemented",
        "built": "Implemented",
        "designed": "Created",
        "integrated": "Connected",
        "worked": "Contributed",
        "created": "Developed",
        "made": "Developed",
    }

    rewrites = []
    for sentence in sentences:
        sentence = sentence.strip()
        if len(sentence) < 35 or len(rewrites) >= 3:
            continue

        match = re.match(
            r"^(Developed|Built|Designed|Integrated|Worked|Created|Made)\b",
            sentence,
            re.I
        )
        if not match:
            continue

        improved = replacements[match.group(1).lower()] + sentence[match.end():]
        rewrites.append({
            "original": sentence,
            "improved": improved
        })

    project_ideas = [
        {
            "project": project,
            "actions": [
                "Add automated tests for the main user flows.",
                "Document the setup and important features in the README."
            ]
        }
        for project in projects[:3]
    ]

    return json.dumps({
        "strengths": strengths,
        "bullet_rewrites": rewrites,
        "project_ideas": project_ideas
    })

def _gemini(prompt, timeout):
    key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL")

    if not key or not model:
        raise LLMError("GEMINI_API_KEY / GEMINI_MODEL are not set")

    # Remove models/ if it is already included in the model ID.
    model_name = model.removeprefix("models/")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/"
        f"models/{model_name}:generateContent"
    )

    try:
        resp = requests.post(
            url,
            headers={"x-goog-api-key": key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "temperature": 0.4,
                    "maxOutputTokens": 3072,
                },
            },
            timeout=timeout,
        )
    except requests.RequestException as e:
        raise LLMError(f"Gemini network error: {e}") from e

    if resp.status_code == 429:
        raise LLMRateLimited("Gemini rate limit reached")

    if resp.status_code in (500, 502, 503, 504):
        raise LLMError(
            f"Gemini temporarily unavailable (HTTP {resp.status_code})"
        )

    try:
        resp.raise_for_status()
        candidate = resp.json()["candidates"][0]

        if candidate.get("finishReason") == "MAX_TOKENS":
            raise LLMError("Gemini reply was cut off")

        parts = candidate["content"]["parts"]

        return "".join(
            p.get("text", "")
            for p in parts
            if not p.get("thought")
        )

    except LLMError:
        raise
    except (requests.HTTPError, KeyError, IndexError, ValueError) as e:
        raise LLMError(
            f"Unexpected Gemini response (status {resp.status_code}): {e}"
        ) from e


# ---------- Provider: OpenAI-compatible API ----------
def _openai_compat(prompt, timeout):
    base = os.getenv("OPENAI_COMPAT_BASE_URL")
    key = os.getenv("OPENAI_COMPAT_API_KEY")
    model = os.getenv("OPENAI_COMPAT_MODEL")

    if not base or not key or not model:
        raise LLMError("OPENAI_COMPAT_* settings are not set")

    try:
        resp = requests.post(
            base.rstrip("/") + "/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.4,
                "max_tokens": 3072,
                "response_format": {"type": "json_object"},
            },
            timeout=timeout,
        )
    except requests.RequestException as e:
        raise LLMError(f"Network error: {e}") from e

    if resp.status_code == 429:
        raise LLMRateLimited("Rate limit reached")

    try:
        resp.raise_for_status()
        choice = resp.json()["choices"][0]

        if choice.get("finish_reason") == "length":
            raise LLMError("Reply was cut off")

        return choice["message"]["content"]

    except LLMError:
        raise
    except (requests.HTTPError, KeyError, IndexError, ValueError) as e:
        raise LLMError(
            f"Unexpected response (status {resp.status_code}): {e}"
        ) from e


# ---------- Provider registry ----------
PROVIDERS = {
    "mock": _mock,
    "gemini": _gemini,
    "openai_compat": _openai_compat,
}


# ---------- Public functions ----------
def generate_json_with_provider(prompt, timeout=20):
    """Try providers in order and return content with the provider name."""

    names = [
        name.strip()
        for name in os.getenv("LLM_PROVIDERS", "gemini").split(",")
        if name.strip()
    ]

    last_error = None

    for name in names:
        func = PROVIDERS.get(name)

        if func is None:
            last_error = LLMError(f"Unknown provider '{name}'")
            continue

        try:
            return func(prompt, timeout), name

        except LLMError as e:
            last_error = e

    raise last_error or LLMError("No LLM provider configured")


def generate_json(prompt, timeout=20):
    """Preserve the original return format."""

    content, _ = generate_json_with_provider(prompt, timeout)
    return content
