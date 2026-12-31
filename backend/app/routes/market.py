from datetime import datetime

from flask import Blueprint, abort, jsonify, request

from app.db import fetch_all
from app.services import market_stats as stats
from app.services.insights import get_insight
from app.services.response_cache import cached_json

bp = Blueprint("market", __name__, url_prefix="/api/market")


def valid_date(value):
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        abort(400, description="Dates must look like 2024-01-31")
    return value


def build_filters(args):
    """Build a WHERE clause from optional ?role=&from=&to= filters.
    Only fixed text goes into the SQL; the values are passed as parameters."""
    where, params = ["1=1"], []
    if args.get("role"):
        where.append("j.role_category = %s")
        params.append(args["role"])
    if args.get("from"):
        where.append("j.posted_date >= %s")
        params.append(valid_date(args["from"]))
    if args.get("to"):
        where.append("j.posted_date <= %s")
        params.append(valid_date(args["to"]))
    return " AND ".join(where), params


def get_limit(default=15):
    return min(max(request.args.get("limit", default, type=int), 1), 50)


@bp.get("/summary")
@cached_json
def summary():
    totals = fetch_all(
        "SELECT COUNT(*) AS n, COUNT(DISTINCT city) AS locations, "
        "MIN(posted_date) AS first_posted, MAX(posted_date) AS last_posted FROM jobs"
    )[0]
    return jsonify(
        total_jobs=totals["n"],
        locations=totals["locations"],
        skills_tracked=fetch_all(
            "SELECT COUNT(DISTINCT skill_id) AS n FROM job_skills"
        )[0]["n"],
        roles=fetch_all(
            "SELECT COUNT(DISTINCT role_category) AS n FROM jobs"
        )[0]["n"],
        posted_from=str(totals["first_posted"]) if totals["first_posted"] else None,
        posted_to=str(totals["last_posted"]) if totals["last_posted"] else None,
        sources=fetch_all(
            "SELECT source, COUNT(*) AS jobs FROM jobs GROUP BY source ORDER BY jobs DESC"
        ),
    )


@bp.get("/skills")
@cached_json
def top_skills():
    where, params = build_filters(request.args)

    total = fetch_all(
        f"SELECT COUNT(*) AS n FROM jobs j WHERE {where}", params
    )[0]["n"]

    has_filters = any(request.args.get(k) for k in ("role", "from", "to"))

    if has_filters:
        rows = fetch_all(
            f"""
            SELECT s.name AS skill, COUNT(*) AS job_count
            FROM jobs j
            JOIN job_skills js ON js.job_id = j.id
            JOIN skills s ON s.id = js.skill_id
            WHERE {where}
            GROUP BY s.id, s.name
            ORDER BY job_count DESC, s.name
            LIMIT %s
            """,
            params + [get_limit(8)],
        )
    else:
        rows = fetch_all(
            """
            SELECT s.name AS skill, COUNT(*) AS job_count
            FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
            GROUP BY s.id, s.name
            ORDER BY job_count DESC, s.name
            LIMIT %s
            """,
            [get_limit(8)],
        )

    for r in rows:
        r["percent"] = round(100 * r["job_count"] / total, 1) if total else 0

    return jsonify(total_jobs=total, skills=rows)


@bp.get("/cities")
@cached_json
def top_cities():
    where, params = build_filters(request.args)

    total = fetch_all(
        f"SELECT COUNT(*) AS n FROM jobs j WHERE {where}", params
    )[0]["n"]

    rows = fetch_all(
        f"""
        SELECT j.city, COUNT(*) AS job_count
        FROM jobs j
        WHERE {where}
        AND j.city IS NOT NULL
        AND TRIM(j.city) <> ''
        AND LOWER(TRIM(j.city)) <> 'united states'
        GROUP BY j.city
        ORDER BY job_count DESC, j.city
        LIMIT %s
        """,
        params + [get_limit(6)],
    )

    for r in rows:
        r["percent"] = round(
            100 * r["job_count"] / total, 1
        ) if total else 0

    return jsonify(total_jobs=total, cities=rows)



@bp.get("/companies")
@cached_json
def top_companies():
    where, params = build_filters(request.args)

    rows = fetch_all(
        f"""
        SELECT j.company, COUNT(*) AS job_count
        FROM jobs j
        WHERE {where} AND j.company IS NOT NULL AND j.company <> ''
        GROUP BY j.company
        ORDER BY job_count DESC, j.company
        LIMIT %s
        """,
        params + [get_limit(5)],
    )

    return jsonify(companies=rows)


@bp.get("/roles")
@cached_json
def roles():
    where, params = build_filters(request.args)

    rows = fetch_all(
        f"""
        SELECT j.role_category AS role, COUNT(*) AS job_count
        FROM jobs j
        WHERE {where}
        GROUP BY j.role_category
        ORDER BY job_count DESC
        """,
        params,
    )

    return jsonify(roles=rows)


@bp.get("/role-skill-matrix")
@cached_json
def role_skill_matrix():
    """For the heatmap: the biggest roles against the most common skills,
    as % of each role's postings."""
    role_rows = fetch_all(
        "SELECT role_category AS role, COUNT(*) AS n FROM jobs "
        "GROUP BY role_category ORDER BY n DESC LIMIT 6"
    )

    skill_rows = fetch_all(
        "SELECT s.id, s.name, COUNT(*) AS c FROM job_skills js "
        "JOIN skills s ON s.id = js.skill_id "
        "GROUP BY s.id, s.name ORDER BY c DESC LIMIT 6"
    )

    if not role_rows or not skill_rows:
        return jsonify(roles=[], skills=[])

    roles_list = [r["role"] for r in role_rows]
    totals = {r["role"]: r["n"] for r in role_rows}

    role_marks = ",".join(["%s"] * len(roles_list))
    skill_marks = ",".join(["%s"] * len(skill_rows))

    rows = fetch_all(
        f"""
        SELECT j.role_category AS role, js.skill_id AS sid, COUNT(*) AS c
        FROM jobs j
        JOIN job_skills js ON js.job_id = j.id
        WHERE j.role_category IN ({role_marks})
        AND js.skill_id IN ({skill_marks})
        GROUP BY j.role_category, js.skill_id
        """,
        roles_list + [s["id"] for s in skill_rows],
    )

    cell = {(r["role"], r["sid"]): r["c"] for r in rows}

    return jsonify(
        roles=roles_list,
        skills=[
            {
                "skill": s["name"],
                "values": [
                    round(
                        100 * cell.get((role, s["id"]), 0) / totals[role]
                    )
                    for role in roles_list
                ],
            }
            for s in skill_rows
        ],
    )


@bp.get("/daily")
@cached_json
def daily():
    return jsonify(days=stats.daily(request.args.get("role") or None))


@bp.get("/weekday")
@cached_json
def weekday():
    return jsonify(
        weekdays=stats.weekday_average(
            stats.daily(request.args.get("role") or None)
        )
    )


@bp.get("/skill-pairs")
@cached_json
def skill_pairs():
    return jsonify(stats.skill_pairs(request.args.get("role") or None))


@bp.get("/insight")
@cached_json
def insight():
    role = request.args.get("role") or None
    return jsonify(get_insight(role))