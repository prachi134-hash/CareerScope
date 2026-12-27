
import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "careerscope"),
    )


def fetch_all(sql, params=None):
    """Run a SELECT query and return rows as dictionaries."""
    conn = get_connection()

    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params or ())
        return cur.fetchall()

    finally:
        conn.close()

def execute(sql, params=None):
    """Run an INSERT/UPDATE/DELETE. Returns (last inserted id, rows affected)."""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(sql, params or ())
        conn.commit()
        return cur.lastrowid, cur.rowcount
    finally:
        conn.close()