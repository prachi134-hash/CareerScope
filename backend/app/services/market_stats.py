from datetime import date

from app.db import fetch_all

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]



def daily(role=None):
    sql = """
        SELECT posted_date AS day, COUNT(*) AS job_count
        FROM jobs
        WHERE posted_date IS NOT NULL
    """
    params = []

    if role:
        sql += " AND role_category = %s"
        params.append(role)

    rows = fetch_all(
        sql + " GROUP BY posted_date ORDER BY posted_date",
        params
    )

    if not rows:
        return []

    counts = {
        r["day"]: r["job_count"]
        for r in rows
    }

    first_day = min(counts)
    last_day = max(counts)

    result = []
    current_day = first_day

    while current_day <= last_day:
        result.append({
            "day": current_day.isoformat(),
            "job_count": counts.get(current_day, 0)
        })

        current_day = date.fromordinal(
            current_day.toordinal() + 1
        )

    return result



def weekday_average(rows):
    """Average postings per weekday. The first and last day of the data may be partial, so they are skipped."""
    usable = rows[1:-1] if len(rows) > 14 else rows
    totals, counts = [0] * 7, [0] * 7
    for r in usable:
        d = date.fromisoformat(r["day"]).weekday()
        totals[d] += r["job_count"]
        counts[d] += 1
    return [
        {"day": WEEKDAYS[i], "avg_postings": round(totals[i] / counts[i]) if counts[i] else 0}
        for i in range(7)
    ]


def skill_pairs(role=None, pool=15, limit=6):
    """The pairs of skills that most often appear in the same posting,
    among the `pool` most common skills.
    """
    where, params = (
        ("WHERE j.role_category = %s", [role])
        if role else ("", [])
    )

    total = fetch_all(
        f"SELECT COUNT(*) AS n FROM jobs j {where}",
        params
    )[0]["n"]

    if role:
        top = fetch_all(
            f"""
            SELECT js.skill_id AS id, s.name AS name, COUNT(*) AS c
            FROM jobs j
            JOIN job_skills js ON js.job_id = j.id
            JOIN skills s ON s.id = js.skill_id
            {where}
            GROUP BY js.skill_id, s.name
            ORDER BY c DESC
            LIMIT %s
            """,
            params + [pool],
        )
    else:
        top = fetch_all(
            """
            SELECT js.skill_id AS id, s.name AS name, COUNT(*) AS c
            FROM job_skills js
            JOIN skills s ON s.id = js.skill_id
            GROUP BY js.skill_id, s.name
            ORDER BY c DESC
            LIMIT %s
            """,
            [pool],
        )

    if not total or len(top) < 2:
        return {"total_jobs": total, "pairs": []}

    ids = [t["id"] for t in top]
    names = {t["id"]: t["name"] for t in top}
    marks = ",".join(["%s"] * len(ids))

    if role:
        rows = fetch_all(
            f"""
            SELECT a.skill_id AS a, b.skill_id AS b, COUNT(*) AS c
            FROM job_skills a
            JOIN job_skills b
                ON b.job_id = a.job_id AND a.skill_id < b.skill_id
            JOIN jobs j ON j.id = a.job_id
            WHERE a.skill_id IN ({marks})
            AND b.skill_id IN ({marks})
            AND j.role_category = %s
            GROUP BY a.skill_id, b.skill_id
            ORDER BY c DESC
            LIMIT %s
            """,
            ids + ids + params + [limit],
        )
    else:
        rows = fetch_all(
            f"""
            SELECT a.skill_id AS a, b.skill_id AS b, COUNT(*) AS c
            FROM job_skills a
            JOIN job_skills b
                ON b.job_id = a.job_id AND a.skill_id < b.skill_id
            WHERE a.skill_id IN ({marks})
            AND b.skill_id IN ({marks})
            GROUP BY a.skill_id, b.skill_id
            ORDER BY c DESC
            LIMIT %s
            """,
            ids + ids + [limit],
        )

    return {
        "total_jobs": total,
        "pairs": [
            {
                "skills": [names[r["a"]], names[r["b"]]],
                "job_count": r["c"],
                "percent": round(100 * r["c"] / total, 1),
            }
            for r in rows
        ],
    }
