from pathlib import Path

from flask import Blueprint, abort, current_app, jsonify, request

from app.services.ai_coach import get_coach
from app.services.limits import (
    AI_DAILY_GLOBAL,
    AI_DAILY_PER_VISITOR,
    ANALYZE_DAILY_PER_VISITOR,
    ai_metering_enabled,
    try_consume,
    visitor_key,
)
from app.services.matcher import analyze, analyze_jd, list_roles
from app.services.resume_checks import run_checks
from app.services.resume_parser import ResumeError, extract_text
from app.services.skill_categories import coverage_by_area

bp = Blueprint("resume", __name__, url_prefix="/api/resume")

MIN_JD_CHARS = 100
SAMPLE_PATH = Path(__file__).resolve().parents[2] / "data" / "sample_resume.txt"


def validate_resume_upload():
    """Validate the sample selection or uploaded PDF without parsing it."""
    if request.form.get("sample") == "1":
        return None

    file = request.files.get("resume")
    if file is None or file.filename == "":
        abort(400, description="Upload a PDF in the 'resume' field, or use the sample resume.")

    if not file.filename.lower().endswith(".pdf"):
        abort(400, description="Only PDF files are supported.")

    header = file.stream.read(5)
    file.stream.seek(0)

    if header != b"%PDF-":
        abort(400, description="This file is not a valid PDF.")

    return file


def get_resume_text(file):
    """Read the built-in sample or extract text from a validated PDF."""
    if file is None:
        return SAMPLE_PATH.read_text(encoding="utf-8")

    try:
        return extract_text(file.stream)
    except ResumeError as e:
        abort(422, description=str(e))
    except Exception:
        current_app.logger.exception("PDF parsing failed")
        abort(422, description="Could not read this PDF.")

@bp.post("/analyze")
def analyze_resume():
    visitor = visitor_key(request.remote_addr)
    jd = (request.form.get("job_description") or "").strip()
    role = request.form.get("role", "").strip()

    # 1. Validate the target before doing any work
    if jd:
        if len(jd) < MIN_JD_CHARS:
            abort(
                400,
                description=f"Paste the full job description (at least {MIN_JD_CHARS} characters).",
            )
    elif role not in list_roles():
        abort(
            400,
            description=f"Unknown role. Choose one of: {', '.join(list_roles())}",
        )

    # 2. Validate the upload before consuming quota.
    resume_file = validate_resume_upload()

    # 3. Count every analysis, including sample analyses.
    if not try_consume(f"req:{visitor}", ANALYZE_DAILY_PER_VISITOR):
        abort(429, description="Daily analysis limit reached. Please try again tomorrow.")

    # 4. Extract text only after quota is consumed.
    text = get_resume_text(resume_file)

    # 5. Computed results
    if jd:
        result = analyze_jd(text, jd)

        if not result["matched_skills"] and not result["missing_skills"]:
            abort(422, description="No known skills were found in this job description. Paste the full text.")

        target = "the pasted job description"
    else:
        result = analyze(text, role)
        target = role

    result["checks"] = run_checks(text, len(result["skills_found"]))
    result["coverage"] = coverage_by_area(
        result["matched_skills"],
        result["missing_skills"],
    )

    # 4. AI advice, metered per visitor and globally (a cached answer is free)
    if request.form.get("coach", "1") != "0":

        def allow_ai():
            if not ai_metering_enabled():
                return True
            return (
                try_consume(f"ai:{visitor}", AI_DAILY_PER_VISITOR)
                and try_consume("ai:global", AI_DAILY_GLOBAL)
            )

        result["coach"] = get_coach(
            target,
            [m["skill"] for m in result["matched_skills"]],
            result["missing_skills"],
            text,
            set(result["skills_found"]),
            allow_call=allow_ai,
        )

    return jsonify(result)