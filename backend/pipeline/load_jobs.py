SOURCE = "kaggle"
import re
import pandas as pd

from app.db import get_connection


# Actual dataset location
CSV_PATH = "data/postings.csv"


# Dataset column names -> our MySQL column names
COLUMN_MAP = {
    "source_id": "job_id",
    "title": "title",
    "company": "company_name",
    "city": "location",
    "description": "description",
    "posted_date": "listed_time",
}


ROLE_KEYWORDS = {
    "Full-Stack Developer": [
        "full stack", "full-stack", "fullstack"
    ],
    "Backend Developer": [
        "backend", "back-end", "back end",
        "python developer", "java developer"
    ],
    "Frontend Developer": [
        "frontend", "front-end", "front end", "react developer"
    ],
    "Data Engineer": [
        "data engineer", "etl"
    ],
    "Data Analyst": [
        "data analyst", "business analyst"
    ],
    "DevOps Engineer": [
        "devops", "cloud engineer", "site reliability"
    ],
    "AI Engineer": [
        "generative ai", "genai", "llm", "ai engineer"
    ],
}


def assign_role(title):
    title = title.lower()

    for role, keywords in ROLE_KEYWORDS.items():
        if any(keyword in title for keyword in keywords):
            return role

    return "Other"


def clean_text(value):
    if pd.isna(value):
        return None

    value = re.sub(r"<[^>]+>", " ", str(value))
    return re.sub(r"\s+", " ", value).strip()


def load_and_clean():

    print("Reading CSV dataset...")

    raw = pd.read_csv(CSV_PATH)

    print("Original records:", len(raw))

    # Select and rename required columns
    df = pd.DataFrame({
        our_column: raw[dataset_column]
        for our_column, dataset_column in COLUMN_MAP.items()
    })

    # Prefer application_url, otherwise use job_posting_url
    df["apply_url"] = (
        raw["application_url"]
        .combine_first(raw["job_posting_url"])
    )

    # Remove records without essential information
    df = df.dropna(
        subset=["source_id", "title", "description"]
    )

    # Convert job IDs to strings
    df["source_id"] = df["source_id"].astype("string")

    # Remove duplicate job IDs
    df = df.drop_duplicates(subset="source_id")

    # Clean text fields
    df["title"] = df["title"].map(clean_text)
    df["description"] = df["description"].map(clean_text)
    df["company"] = df["company"].map(clean_text)

    # Extract city from location
    df["city"] = (
        df["city"]
        .astype("string")
        .str.split(",")
        .str[0]
        .str.strip()
    )

    # Convert Unix timestamp (milliseconds) to DATE
    df["posted_date"] = pd.to_datetime(
        df["posted_date"],
        unit="ms",
        errors="coerce"
    ).dt.date

    # Assign job role
    df["role_category"] = df["title"].map(assign_role)

    # Clean application URLs
    df["apply_url"] = df["apply_url"].map(clean_text)

    # Convert Pandas missing values to Python None
    df = df.astype(object).where(pd.notnull(df), None)

    print("Cleaned records:", len(df))

    return df


INSERT_SQL = """
INSERT IGNORE INTO jobs
  (source, source_id, title, company, city, role_category, description, posted_date, apply_url)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""



def run():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO pipeline_runs (source, status) VALUES (%s, 'running')",
        (SOURCE,)
    )
    run_id = cur.lastrowid
    conn.commit()

    try:
        df = load_and_clean()

        cur.execute("SELECT COUNT(*) FROM jobs WHERE source = %s", (SOURCE,))
        before = cur.fetchone()[0]

        cols = [
            "source_id", "title", "company", "city", "role_category",
            "description", "posted_date", "apply_url"
        ]
        rows = [
            (SOURCE, *r)
            for r in df[cols].itertuples(index=False, name=None)
        ]

        for i in range(0, len(rows), 1000):
            cur.executemany(INSERT_SQL, rows[i:i + 1000])
            conn.commit()

        cur.execute("SELECT COUNT(*) FROM jobs WHERE source = %s", (SOURCE,))
        inserted = cur.fetchone()[0] - before

        cur.execute(
            "UPDATE pipeline_runs SET finished_at=NOW(), fetched=%s, inserted=%s, "
            "skipped=%s, status='success' WHERE id=%s",
            (len(rows), inserted, len(rows) - inserted, run_id),
        )
        conn.commit()

        print(
            f"[{SOURCE}] fetched {len(rows)}, inserted {inserted}, "
            f"skipped {len(rows) - inserted}"
        )

    except Exception as e:
        cur.execute(
            "UPDATE pipeline_runs SET finished_at=NOW(), status='failed' WHERE id=%s",
            (run_id,)
        )
        conn.commit()
        print("Pipeline failed:", e)
        raise

    finally:
        cur.close()
        conn.close()



if __name__ == "__main__":
    run()
