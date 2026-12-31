"""Profile all dashboard endpoints and their SQL execution times.

Run from the backend folder:
    python -m tools.profile_dashboard
"""

import collections
import importlib
import time

from app import create_app, db

PATHS = [
    "/api/market/summary",
    "/api/market/roles",
    "/api/market/skills",
    "/api/market/cities",
    "/api/market/companies",
    "/api/market/daily",
    "/api/market/weekday",
    "/api/market/skill-pairs",
    "/api/market/role-skill-matrix",
    "/api/market/insight",
]

by_sql = collections.defaultdict(lambda: [0, 0.0])
original_fetch_all = db.fetch_all


def timed_fetch_all(sql, params=None):
    start = time.perf_counter()
    try:
        return original_fetch_all(sql, params)
    finally:
        key = " ".join(sql.split())
        by_sql[key][0] += 1
        by_sql[key][1] += time.perf_counter() - start


MODULES = [
    "app.db",
    "app.routes.market",
    "app.services.market_stats",
    "app.services.insights",
]

for name in MODULES:
    module = importlib.import_module(name)
    if hasattr(module, "fetch_all"):
        module.fetch_all = timed_fetch_all

db.fetch_all = timed_fetch_all


def main():
    client = create_app().test_client()

    print(f"{'ENDPOINT':32} {'FIRST':>10} {'SECOND':>10} {'SIZE':>10} STATUS")

    first_total = 0.0
    second_total = 0.0

    for path in PATHS:
        start = time.perf_counter()
        response = client.get(path)
        first = time.perf_counter() - start

        start = time.perf_counter()
        second_response = client.get(path)
        second = time.perf_counter() - start

        first_total += first
        second_total += second

        print(
            f"{path:32} {first:9.3f}s {second:9.3f}s "
            f"{len(response.data):9} B {response.status_code}"
        )

        if second_response.status_code != 200:
            print("WARNING: Second request returned", second_response.status_code)

    print(f"\n{'TOTAL':32} {first_total:9.3f}s {second_total:9.3f}s")

    print("\nSQL SUMMARY:")
    print("Total SQL calls:", sum(v[0] for v in by_sql.values()))

    print("\nSLOWEST SQL STATEMENTS:")
    for sql, (count, elapsed) in sorted(
        by_sql.items(), key=lambda item: -item[1][1]
    )[:8]:
        print(f"\n{elapsed:7.3f}s | {count} calls")
        print(sql[:250])


if __name__ == "__main__":
    main()
