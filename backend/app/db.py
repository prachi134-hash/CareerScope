import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    config = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("DB_NAME", "careerscope"),
    }

    if os.getenv("DB_SSL_CA"):
        config.update({
            "ssl_ca": os.getenv("DB_SSL_CA"),
            "ssl_verify_cert": True,
            "ssl_verify_identity": True,
        })
    elif os.getenv("APP_ENV") == "production":
        raise RuntimeError("Production database TLS is not configured.")

    return mysql.connector.connect(**config)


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
