import re

BULLET = re.compile(r"^\s*[•●▪◦·\-–*]\s+(.*\S)")
LINK = re.compile(
    r"(?:https?://|www\.)\S+|\b(?:github|linkedin|gitlab)\.com/\S+",
    re.I,
)
SOCIAL = re.compile(r"github\.com|linkedin\.com|gitlab\.com", re.I)
SKILLS_HEADING = re.compile(
    r"^\s*(?:technical\s+|key\s+|core\s+)?skills\b",
    re.I | re.M,
)

WEAK_OPENERS = (
    "worked on",
    "responsible for",
    "helped",
    "assisted",
    "involved in",
    "participated in",
    "tasked with",
)


def bullet_lines(text):
    out = []

    for line in text.splitlines():
        match = BULLET.match(line)
        if match:
            out.append(match.group(1))

    return out


def check(key, title, ok, detail):
    return {
        "key": key,
        "title": title,
        "status": "pass" if ok else "warn",
        "detail": detail,
    }


def run_checks(text, skills_count):
    """Quick, approximate checks on how the resume reads."""
    checks = []

    # 1. Links to work
    links = LINK.findall(text)
    project_links = [link for link in links if not SOCIAL.search(link)]

    if project_links:
        checks.append(
            check(
                "links",
                "Links to your work",
                True,
                "Links to your projects were found.",
            )
        )
    elif links:
        checks.append(
            check(
                "links",
                "Links to your work",
                False,
                "A GitHub or LinkedIn link was found, but no live project "
                "links. Add a deployed link to each project.",
            )
        )
    else:
        checks.append(
            check(
                "links",
                "Links to your work",
                False,
                "No links found. Add your GitHub and a live link for each project.",
            )
        )

    # 2. Results in bullets and 3. Action verbs
    bullets = bullet_lines(text)

    if len(bullets) >= 3:
        with_results = sum(bool(re.search(r"\d|%", bullet)) for bullet in bullets)

        checks.append(
            check(
                "results",
                "Results in bullets",
                with_results / len(bullets) >= 0.3,
                f"{with_results} of {len(bullets)} bullet lines include a number or result.",
            )
        )

        weak = [
            next(w for w in WEAK_OPENERS if bullet.lower().startswith(w))
            for bullet in bullets
            if bullet.lower().startswith(WEAK_OPENERS)
        ]

        if weak:
            shown = ", ".join(
                f'"{word}"' for word in sorted(set(weak))[:2]
            )
            noun = "bullet starts" if len(weak) == 1 else "bullets start"

            checks.append(
                check(
                    "verbs",
                    "Action verbs",
                    False,
                    f"{len(weak)} {noun} with a weak opener ({shown}).",
                )
            )
        else:
            checks.append(
                check(
                    "verbs",
                    "Action verbs",
                    True,
                    'Bullets do not open with weak phrases like "worked on".',
                )
            )

    # 4. Skills section
    if SKILLS_HEADING.search(text):
        checks.append(
            check(
                "skills",
                "Skills section",
                True,
                f"Found. {skills_count} skills detected in your resume.",
            )
        )
    else:
        checks.append(
            check(
                "skills",
                "Skills section",
                False,
                "No skills section found. Add one so your skills are easy to spot.",
            )
        )

    # 5. Resume length
    words = len(text.split())

    if words < 250:
        checks.append(
            check(
                "length",
                "Length",
                False,
                f"Only about {words} words. Add detail to your projects.",
            )
        )
    elif words > 900:
        checks.append(
            check(
                "length",
                "Length",
                False,
                f"About {words} words. Consider trimming to one or two pages.",
            )
        )
    else:
        checks.append(
            check(
                "length",
                "Length",
                True,
                f"About {words} words. Fits one or two pages.",
            )
        )

    return checks
