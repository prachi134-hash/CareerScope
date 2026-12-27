from app.services.job_matcher import match_jobs

user_skills = ["Python", "SQL", "JavaScript", "Flask", "MySQL"]

results = match_jobs(
    role="Backend Developer",
    user_skills=user_skills,
    limit=5,
)

for job in results:
    print(job)