"""Where does resume analysis spend its time?  Run from the backend folder:
    python -m tools.profile_analyze
"""
import collections
import cProfile
import pstats
import time
from pathlib import Path

from app import db
from app.services import matcher

SAMPLE = Path(__file__).resolve().parents[1] / "data" / "sample_resume.txt"
JD = ("We are hiring a Backend Developer. You will build REST APIs in Python and Flask, design MySQL schemas, "
      "write SQL queries, containerize services with Docker, deploy on AWS and set up CI/CD pipelines. "
      "Experience with Git, Redis and testing is a plus.")

stats = {"connects": 0, "connect_s": 0.0, "queries": 0, "query_s": 0.0}
by_sql = collections.defaultdict(lambda: [0, 0.0])

_orig_get_connection = db.get_connection


def _timed_get_connection():
    t = time.perf_counter()
    conn = _orig_get_connection()
    stats["connects"] += 1
    stats["connect_s"] += time.perf_counter() - t
    return conn


_orig_fetch_all = db.fetch_all


def _timed_fetch_all(sql, params=None):
    t = time.perf_counter()
    rows = _orig_fetch_all(sql, params)
    dt = time.perf_counter() - t
    stats["queries"] += 1
    stats["query_s"] += dt
    key = " ".join(sql.split())[:100]
    by_sql[key][0] += 1
    by_sql[key][1] += dt
    return rows


db.get_connection = _timed_get_connection
db.fetch_all = _timed_fetch_all
matcher.fetch_all = _timed_fetch_all      # matcher imported fetch_all by name


def reset():
    stats.update(connects=0, connect_s=0.0, queries=0, query_s=0.0)
    by_sql.clear()


def timed(label, fn):
    reset()
    t = time.perf_counter()
    out = fn()
    total = time.perf_counter() - t
    print(f"\n=== {label} ===")
    print(f"total {total:6.2f}s | in SQL calls {stats['query_s']:6.2f}s "
          f"({stats['queries']} queries, {stats['connects']} connections, {stats['connect_s']:.2f}s spent connecting) "
          f"| outside SQL {total - stats['query_s']:5.2f}s")
    for sql, (n, s) in sorted(by_sql.items(), key=lambda kv: -kv[1][1])[:6]:
        print(f"   {s:6.2f}s  x{n:<3} {sql}")
    return out


def main():
    text = SAMPLE.read_text(encoding="utf-8")
    roles = matcher.list_roles()
    role = "Backend Developer" if "Backend Developer" in roles else roles[0]
    print(f"{len(roles)} roles: {roles}")

    reset()
    for _ in range(10):
        db.fetch_all("SELECT 1 AS x")
    print(f"\n10 x SELECT 1: {stats['query_s'] / 10 * 1000:.1f} ms per call, "
          f"of which {stats['connect_s'] / 10 * 1000:.1f} ms is connecting")

    timed("analyze(), COLD", lambda: matcher.analyze(text, role))
    timed("analyze(), WARM #1", lambda: matcher.analyze(text, role))
    timed("analyze(), WARM #2", lambda: matcher.analyze(text, role))
    timed("analyze_jd(), COLD", lambda: matcher.analyze_jd(text, JD))
    timed("analyze_jd(), WARM", lambda: matcher.analyze_jd(text, JD))

    pr = cProfile.Profile()
    pr.enable()
    matcher.analyze(text, role)
    pr.disable()
    print("\n=== cProfile of one WARM analyze(), top 12 by cumulative time ===")
    pstats.Stats(pr).sort_stats("cumulative").print_stats(12)


if __name__ == "__main__":
    main()