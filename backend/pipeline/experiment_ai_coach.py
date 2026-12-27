
from app.services.ai_coach import get_coach

matched = ["Python", "SQL", "JavaScript"]

missing = [
    {"skill": "AWS", "percent": 39.5},
    {"skill": "Docker", "percent": 23.7},
]

resume_text = """
Computer Engineering student.
Skills: Python, SQL, JavaScript.
Built a web application using Flask and MySQL.
"""

result = get_coach(
    role="Backend Developer",
    matched=matched,
    missing=missing,
    resume_text=resume_text,
)

print("First call:", result)

result2 = get_coach(
    role="Backend Developer",
    matched=matched,
    missing=missing,
    resume_text=resume_text,
)

print("Second call:", result2)
