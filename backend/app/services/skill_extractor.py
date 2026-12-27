
import json
import re
from functools import lru_cache
from pathlib import Path

# Locate skills.json from the backend directory
SKILLS_PATH = Path(__file__).resolve().parents[2] / "data" / "skills.json"


def _build_pattern(alias_to_skill):
    # Try longer aliases before shorter aliases
    aliases = sorted(alias_to_skill, key=len, reverse=True)

    body = "|".join(re.escape(a) for a in aliases)

    # Prevent partial matches inside other words
    return re.compile(
        r"(?<![A-Za-z0-9+#])(?:" + body + r")(?![A-Za-z0-9+#])",
        re.IGNORECASE,
    )


@lru_cache(maxsize=1)
def _load():
    with open(SKILLS_PATH, encoding="utf-8") as f:
        skills = json.load(f)

    alias_to_skill = {}

    for canonical, aliases in skills.items():
        alias_to_skill[canonical.lower()] = canonical

        for alias in aliases:
            alias_to_skill[alias.lower()] = canonical

    return list(skills), alias_to_skill, _build_pattern(alias_to_skill)


def all_skill_names():
    return _load()[0]


def extract_skills(text):
    """Return the set of canonical skill names found in the text."""

    if not text:
        return set()

    _, alias_to_skill, pattern = _load()

    return {
        alias_to_skill[m.group(0).lower()]
        for m in pattern.finditer(text)
    }
