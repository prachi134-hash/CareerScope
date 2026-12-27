
from app.db import get_connection
from app.services.skill_extractor import all_skill_names, extract_skills

BATCH = 1000


def run():
    conn = get_connection()
    cur = conn.cursor()

    cur.executemany(
        "INSERT IGNORE INTO skills (name) VALUES (%s)",
        [(name,) for name in all_skill_names()],
    )
    conn.commit()

    cur.execute("SELECT id, name FROM skills")
    skill_id = {name: sid for sid, name in cur.fetchall()}

    last_id, jobs_done, links_total = 0, 0, 0

    while True:
        cur.execute(
            """
            SELECT id, description
            FROM jobs
            WHERE skills_done = 0 AND id > %s
            ORDER BY id
            LIMIT %s
            """,
            (last_id, BATCH),
        )
        batch = cur.fetchall()

        if not batch:
            break

        links = [
            (job_id, skill_id[name])
            for job_id, description in batch
            for name in extract_skills(description)
        ]

        if links:
            cur.executemany(
                """
                INSERT IGNORE INTO job_skills (job_id, skill_id)
                VALUES (%s, %s)
                """,
                links,
            )

        cur.executemany(
            "UPDATE jobs SET skills_done = 1 WHERE id = %s",
            [(jid,) for jid, _ in batch],
        )
        conn.commit()

        last_id = batch[-1][0]
        jobs_done += len(batch)
        links_total += len(links)

    print(f"Done. {jobs_done} new jobs, {links_total} links")

    cur.close()
    conn.close()


if __name__ == "__main__":
    run()

