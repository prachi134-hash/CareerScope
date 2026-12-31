
import math

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.db import fetch_all
from app.services.skill_extractor import extract_skills

# --- Tunable settings (we calibrate these by testing) ---
MIN_PERCENT = 10        # a skill is "required" if it appears in >= 10% of the role's jobs
MAX_REQUIRED = 25       # keep only the 25 most demanded skills
SAMPLE_JOBS = 500       # job descriptions used to fit the TF-IDF model
TOP_K = 10              # role mode: average the similarity of the 10 closest jobs
SIM_SCALE = 0.30        # role mode: raw similarity treated as a "perfect" 100
JD_SIM_SCALE = 0.30     # job-description mode: same idea, tuned separately
OVERLAP_WEIGHT = 0.6    # final = 60% skill overlap + 40% text similarity
MAX_JD_CHARS = 6000


def fit_label(score):
    if score >= 70:
        return "Strong"
    if score >= 55:
        return "Good"
    if score >= 40:
        return "Partial"
    return "Low"


def list_roles():
    global _roles
    if _roles is None:
        _roles = sorted(r["role_category"] for r in fetch_all("SELECT DISTINCT role_category FROM jobs"))
    return list(_roles)


# ---------- skills the market requires ----------
def _compute_requirements(role):
    """Return (number of jobs for the role, its most demanded skills with percent)."""
    total = fetch_all("SELECT COUNT(*) AS n FROM jobs WHERE role_category = %s", (role,))[0]["n"]
    if total == 0:
        return 0, []
    min_jobs = max(1, math.ceil(total * MIN_PERCENT / 100))
    rows = fetch_all(
        """
        SELECT s.name AS skill, COUNT(*) AS job_count
        FROM jobs j
        STRAIGHT_JOIN job_skills js ON js.job_id = j.id
        STRAIGHT_JOIN skills s ON s.id = js.skill_id
        WHERE j.role_category = %s
        GROUP BY s.id, s.name
        HAVING COUNT(*) >= %s
        ORDER BY job_count DESC, s.name
        LIMIT %s
        """,
        (role, min_jobs, MAX_REQUIRED),
    )
    for r in rows:
        r["percent"] = round(100 * r["job_count"] / total, 1)
    return total, rows


def role_requirements(role):
    """Cached per data version. Returns copies, so callers cannot change the cache."""
    if role not in _requirements:
        _requirements[role] = _compute_requirements(role)
    total, required = _requirements[role]
    return total, [dict(r) for r in required]

def _load_all_requirements():
    """Load requirements for all roles using two grouped database queries."""
    missing_roles = [role for role in list_roles() if role not in _requirements]
    if not missing_roles:
        return

    totals = fetch_all(
        """
        SELECT role_category, COUNT(*) AS total
        FROM jobs
        GROUP BY role_category
        """
    )

    skill_rows = fetch_all(
        """
        SELECT j.role_category, s.name AS skill, COUNT(*) AS job_count
        FROM jobs j
        STRAIGHT_JOIN job_skills js ON js.job_id = j.id
        STRAIGHT_JOIN skills s ON s.id = js.skill_id
        GROUP BY j.role_category, s.id, s.name
        """
    )

    totals_by_role = {r["role_category"]: r["total"] for r in totals}
    skills_by_role = {}

    for row in skill_rows:
        skills_by_role.setdefault(row["role_category"], []).append(row)

    for role in missing_roles:
        total = totals_by_role.get(role, 0)

        if total == 0:
            _requirements[role] = (0, [])
            continue

        min_jobs = max(1, math.ceil(total * MIN_PERCENT / 100))
        rows = [
            {
                "skill": r["skill"],
                "job_count": r["job_count"],
                "percent": round(100 * r["job_count"] / total, 1),
            }
            for r in skills_by_role.get(role, [])
            if r["job_count"] >= min_jobs
        ]

        rows.sort(key=lambda r: (-r["job_count"], r["skill"]))
        _requirements[role] = (total, rows[:MAX_REQUIRED])


def market_demand(skill_names):
    """Percent of ALL postings that mention each skill (used for pasted job descriptions)."""
    names = sorted(skill_names)
    if not names:
        return {}
    total = fetch_all("SELECT COUNT(*) AS n FROM jobs")[0]["n"] or 1
    placeholders = ",".join(["%s"] * len(names))
    rows = fetch_all(
        f"""
        SELECT s.name AS skill, COUNT(*) AS c
        FROM job_skills js JOIN skills s ON s.id = js.skill_id
        WHERE s.name IN ({placeholders})
        GROUP BY s.id, s.name
        """,
        names,
    )
    found = {r["skill"]: round(100 * r["c"] / total, 1) for r in rows}
    return {n: found.get(n, 0.0) for n in names}


def skill_overlap(resume_skills, required):
    """Score = matched required skills / all required skills."""
    matched = [r for r in required if r["skill"] in resume_skills]
    missing = [r for r in required if r["skill"] not in resume_skills]
    score = round(100 * len(matched) / len(required), 1) if required else 0.0
    return score, matched, missing


# ---------- TF-IDF similarity ----------
_models = {}            # key -> (fitted vectorizer, matrix of job vectors)
_data_version = None    # id of the latest successful pipeline run we built the models from


_requirements = {}   # role -> (number of jobs, required skills), valid for one data version
_roles = None        # cached list of role names, valid for one data version


def _refresh_if_stale():
    """Drop cached results when the pipeline has loaded new data."""
    global _data_version, _roles
    v = fetch_all("SELECT COALESCE(MAX(id), 0) AS v FROM pipeline_runs WHERE status = 'success'")[0]["v"]
    if v != _data_version:
        _models.clear()
        _requirements.clear()
        _roles = None
        _data_version = v


def _fit(docs):
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=5000, sublinear_tf=True)
    return vectorizer, vectorizer.fit_transform(docs)


def _role_model(role):
    if role not in _models:
        rows = fetch_all(
            "SELECT description FROM jobs WHERE role_category = %s AND description IS NOT NULL "
            "ORDER BY id LIMIT %s",
            (role, SAMPLE_JOBS),
        )
        if not rows:
            return None
        _models[role] = _fit([r["description"] for r in rows])
    return _models[role]


def _global_model():
    """A model fitted on a spread of postings from every role (CRC32 gives a stable pseudo-random order)."""
    if "__all__" not in _models:
        rows = fetch_all(
            "SELECT description FROM jobs WHERE description IS NOT NULL ORDER BY CRC32(id) LIMIT %s",
            (SAMPLE_JOBS * 2,),
        )
        if not rows:
            return None
        _models["__all__"] = _fit([r["description"] for r in rows])
    return _models["__all__"]


def tfidf_similarity(resume_text, role):
    """Role mode: average similarity to the TOP_K closest postings. Returns (score 0-100, raw)."""
    model = _role_model(role)
    if model is None:
        return 0.0, 0.0
    vectorizer, matrix = model
    sims = cosine_similarity(vectorizer.transform([resume_text]), matrix).ravel()
    raw = float(np.sort(sims)[-TOP_K:].mean())
    return round(min(raw / SIM_SCALE, 1.0) * 100, 1), round(raw, 3)


def jd_similarity(resume_text, jd_text):
    """Job-description mode: similarity between the resume and that one description."""
    model = _global_model()
    if model is None:
        return 0.0, 0.0
    vectorizer, _ = model
    vecs = vectorizer.transform([resume_text, jd_text])
    raw = float(cosine_similarity(vecs[0], vecs[1])[0][0])
    return round(min(raw / JD_SIM_SCALE, 1.0) * 100, 1), round(raw, 3)


def combine(overlap, similarity, weight=OVERLAP_WEIGHT):
    return round(weight * overlap + (1 - weight) * similarity, 1)


def _breakdown(overlap, similarity, raw):
    return {
        "skill_overlap": overlap,
        "text_similarity": similarity,
        "raw_similarity": raw,
        "weights": {"skill_overlap": OVERLAP_WEIGHT, "text_similarity": round(1 - OVERLAP_WEIGHT, 2)},
    }


# ---------- the two ways to analyze ----------
def score_role(resume_text, resume_skills, role):
    total, required = role_requirements(role)
    overlap, matched, missing = skill_overlap(resume_skills, required)
    similarity, raw = tfidf_similarity(resume_text, role)
    return {
        "role": role,
        "jobs_analyzed": total,
        "final_score": combine(overlap, similarity),
        "breakdown": _breakdown(overlap, similarity, raw),
        "matched_skills": matched,
        "missing_skills": missing,   # already ordered by demand
    }


def analyze(resume_text, role):
    """Score the resume against one role, and against every role to rank the best fits."""
    _refresh_if_stale()
    _load_all_requirements()
    resume_skills = extract_skills(resume_text)
    scored = {r: score_role(resume_text, resume_skills, r) for r in list_roles()}
    fits = sorted(
        ({"role": r, "score": s["final_score"], "label": fit_label(s["final_score"])} for r, s in scored.items()),
        key=lambda f: -f["score"],
    )
    result = dict(scored[role])
    result.update(mode="role", skills_found=sorted(resume_skills), role_fits=fits)
    return result


def jd_components(resume_text, jd_text):
    """Everything needed to score a resume against one pasted job description."""
    _refresh_if_stale()
    jd_text = jd_text[:MAX_JD_CHARS]
    resume_skills = extract_skills(resume_text)
    jd_skills = extract_skills(jd_text)
    demand = market_demand(jd_skills)
    required = sorted(
        ({"skill": s, "percent": demand[s]} for s in jd_skills),
        key=lambda r: (-r["percent"], r["skill"]),
    )
    overlap, matched, missing = skill_overlap(resume_skills, required)
    similarity, raw = jd_similarity(resume_text, jd_text)
    return overlap, similarity, raw, resume_skills, matched, missing


def analyze_jd(resume_text, jd_text):
    overlap, similarity, raw, resume_skills, matched, missing = jd_components(resume_text, jd_text)
    return {
        "mode": "job_description",
        "role": "Pasted job description",
        "jobs_analyzed": 1,
        "final_score": combine(overlap, similarity),
        "breakdown": _breakdown(overlap, similarity, raw),
        "skills_found": sorted(resume_skills),
        "matched_skills": matched,
        "missing_skills": missing,
        "role_fits": [],
    }


def warm_up():
    """Build every cached model and requirement list now, so the first visitor does not wait."""
    _refresh_if_stale()
    for role in list_roles():
        role_requirements(role)
        _role_model(role)
    _global_model()
