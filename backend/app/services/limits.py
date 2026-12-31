import hashlib
import os
import random

from app.db import execute, fetch_all

AI_DAILY_PER_VISITOR = int(os.getenv("AI_DAILY_PER_VISITOR", "5"))
AI_DAILY_GLOBAL = int(os.getenv("AI_DAILY_GLOBAL", "200"))
ANALYZE_DAILY_PER_VISITOR = int(os.getenv("ANALYZE_DAILY_PER_VISITOR", "40"))


def validate_security_config():
    """Require a strong visitor salt in production."""
    app_env = os.getenv("APP_ENV", "development").strip().lower()

    if app_env == "production":
        salt = os.getenv("VISITOR_SALT", "").strip()

        if len(salt) < 32 or salt == "dev-salt":
            raise RuntimeError(
                "Production requires a VISITOR_SALT of at least 32 characters."
            )


def visitor_key(ip):
    """A salted hash of the IP address, so we never store the address itself."""
    salt = os.getenv("VISITOR_SALT", "dev-salt")
    return hashlib.sha256(f"{salt}:{ip}".encode("utf-8")).hexdigest()


def try_consume(key, limit):
    """Add one to today's counter for this key. Return True while it is within the limit."""
    execute(
        "INSERT INTO usage_counts (day, visitor, calls) VALUES (CURDATE(), %s, 1) "
        "ON DUPLICATE KEY UPDATE calls = calls + 1",
        (key,),
    )
    calls = fetch_all(
        "SELECT calls FROM usage_counts WHERE day = CURDATE() AND visitor = %s", (key,)
    )[0]["calls"]

    if random.random() < 0.01:
        execute("DELETE FROM usage_counts WHERE day < CURDATE() - INTERVAL 7 DAY")

    return calls <= limit

def ai_metering_enabled():
    """Disable AI usage metering when only the free mock provider is configured."""
    configured = os.getenv("LLM_PROVIDERS", "gemini").strip() or "gemini"
    providers = [p.strip().lower() for p in configured.split(",") if p.strip()]
    return any(p != "mock" for p in providers)
