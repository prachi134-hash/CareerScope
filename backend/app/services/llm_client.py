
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
    return json.dumps({
        "strengths": [
            {"title": "Your backend stack matches the role",
             "detail": "Python, Flask, MySQL and REST APIs appear in most backend postings."},
            {"title": "You show full-stack range",
             "detail": "React, Node.js and MongoDB also support full-stack roles."},
            {"title": "You use a standard workflow",
             "detail": "Git and GitHub show normal team practice."},
        ],
        "bullet_rewrites": [
            {"original": "Built a Flask REST API with MySQL that stores and filters job postings",
             "improved": "Built a Flask REST API with MySQL that stores and filters [X] job postings, with pagination and input validation"},
            {"original": "Worked on a full-stack MERN app using React, Node.js, Express and MongoDB",
             "improved": "Built a full-stack MERN app with React, Node.js, Express and MongoDB, supporting [X] uploads and search"},
            {"original": "Made a Python and SQL tool that calculates group balances and settlements",
             "improved": "Developed a Python and SQL tool that settles group balances in [X] fewer transfers"},
        ],
        "project_ideas": [
            {"project": "Job Data Tracker",
             "actions": ["Containerize it with Docker and add tests that run on every push.", "Deploy it and put the live link on your resume."]},
            {"project": "Campus Notes Portal",
             "actions": ["Deploy it on AWS and name the service you used.", "Add pagination and an index on the search field."]},
            {"project": "Expense Splitter",
             "actions": ["Add unit tests for the settlement logic.", "Explain the algorithm in the README."]},
        ],
    })


# ---------- Provider: Gemini ----------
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


# ---------- Public function ----------
def generate_json(prompt, timeout=30):
    """Try providers in the configured order until one succeeds."""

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
            return func(prompt, timeout)

        except LLMError as e:
            last_error = e

    raise last_error or LLMError("No LLM provider configured")
