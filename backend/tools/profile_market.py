import collections
import time

from app import create_app, db
from app.routes import market

app = create_app()

stats = {
    "connections": 0,
    "connect_s": 0.0,
    "queries": 0,
    "query_s": 0.0,
}
by_sql = collections.defaultdict(lambda: [0, 0.0])

original_connection = db.get_connection
original_fetch_all = market.fetch_all


def timed_connection():
    start = time.perf_counter()
    conn = original_connection()
    stats["connections"] += 1
    stats["connect_s"] += time.perf_counter() - start
    return conn


def timed_fetch_all(sql, params=None):
    start = time.perf_counter()
    rows = original_fetch_all(sql, params)
    elapsed = time.perf_counter() - start

    stats["queries"] += 1
    stats["query_s"] += elapsed

    key = " ".join(sql.split())
    by_sql[key][0] += 1
    by_sql[key][1] += elapsed

    return rows


db.get_connection = timed_connection
market.fetch_all = timed_fetch_all


def reset():
    stats.update(
        connections=0,
        connect_s=0.0,
        queries=0,
        query_s=0.0,
    )
    by_sql.clear()


def profile_endpoint(client, path):
    print("\n" + "=" * 75)
    print(f"ENDPOINT: {path}")
    print("=" * 75)

    previous_result = None

    for run in range(1, 4):
        reset()
        start = time.perf_counter()

        response = client.get(path)

        elapsed = time.perf_counter() - start
        data = response.get_json()

        print(f"\nRun #{run}")
        print(f"HTTP status:       {response.status_code}")
        print(f"Total response:    {elapsed:.3f}s")
        print(f"SQL time:          {stats['query_s']:.3f}s")
        print(f"Outside SQL:       {elapsed - stats['query_s']:.3f}s")
        print(f"SQL queries:       {stats['queries']}")
        print(f"Connections:       {stats['connections']}")
        print(f"Connection time:   {stats['connect_s']:.3f}s")
        print(f"Response size:     {len(response.data):,} bytes")

        if response.status_code != 200:
            print("ERROR RESPONSE:", data)
            continue

        if path.endswith("/skills"):
            print("Total jobs:", data.get("total_jobs"))
            print("Skills returned:", len(data.get("skills", [])))
        else:
            print("Roles returned:", len(data.get("roles", [])))
            print("Skills returned:", len(data.get("skills", [])))

        if previous_result is not None:
            print("Same result as previous run:", data == previous_result)

        previous_result = data

        print("\nIndividual SQL queries:")
        for sql, (count, seconds) in sorted(
            by_sql.items(), key=lambda item: -item[1][1]
        ):
            print(f"  {seconds:.3f}s | {count} call(s)")
            print(" ", sql[:220])


def main():
    with app.test_client() as client:
        profile_endpoint(client, "/api/market/skills")
        profile_endpoint(client, "/api/market/role-skill-matrix")


if __name__ == "__main__":
    main()
