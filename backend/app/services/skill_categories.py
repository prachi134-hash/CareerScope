import json
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).resolve().parents[2] / "data" / "skill_categories.json"


@lru_cache(maxsize=1)
def _load():
    # utf-8-sig handles both normal UTF-8 and PowerShell-created BOM files.
    with open(PATH, encoding="utf-8-sig") as f:
        groups = json.load(f)

    return groups, {
        skill: area
        for area, skills in groups.items()
        for skill in skills
    }


def coverage_by_area(matched, missing):
    """For each area the role asks about: how many required skills the resume has."""
    groups, lookup = _load()
    counts = {area: [0, 0] for area in groups}  # [have, total]

    for items, have in ((matched, 1), (missing, 0)):
        for item in items:
            area = lookup.get(item["skill"])
            if area:
                counts[area][1] += 1
                counts[area][0] += have

    return [
        {
            "area": area,
            "have": have,
            "total": total,
            "percent": round(100 * have / total),
        }
        for area, (have, total) in counts.items()
        if total
    ]
