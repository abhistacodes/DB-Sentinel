
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
SLOW_QUERY_THRESHOLD_MS = float(
    os.getenv("SLOW_QUERY_THRESHOLD_MS", "3.0")
)


def fetch_query_statistics(limit=20):
    """Fetch query-level performance statistics from PostgreSQL."""

    sql = """
        SELECT
            queryid,
            query,
            calls,
            total_exec_time,
            mean_exec_time,
            rows,
            shared_blks_hit,
            shared_blks_read,
            temp_blks_read,
            temp_blks_written
        FROM pg_stat_statements
        WHERE dbid = (
            SELECT oid
            FROM pg_database
            WHERE datname = current_database()
        )
        AND calls > 0
        ORDER BY total_exec_time DESC
        LIMIT %s;
    """

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(sql, (limit,))
            columns = [desc.name for desc in cur.description]
            return [
                dict(zip(columns, row))
                for row in cur.fetchall()
            ]


def analyze_queries(queries):
    """Classify and enrich query performance statistics."""

    results = []

    for query in queries:
        total_blocks = (
            query["shared_blks_hit"] +
            query["shared_blks_read"]
        )

        cache_hit_ratio = (
            query["shared_blks_hit"] / total_blocks * 100
            if total_blocks > 0 else None
        )

        query["cache_hit_ratio"] = cache_hit_ratio

        query["is_slow"] = (
            query["mean_exec_time"] > SLOW_QUERY_THRESHOLD_MS
        )

        query["disk_read_heavy"] = (
            query["shared_blks_read"] > 0
        )

        results.append(query)

    return results


def print_report(results):
    """Print a formatted query performance report."""

    print("\n========== DB SENTINEL ==========")
    print("SQL Query Performance Analysis")
    print("================================")

    if not results:
        print("No query statistics available.")
        return

    print(f"Queries analyzed: {len(results)}")
    print(
        f"Slow query threshold: "
        f"{SLOW_QUERY_THRESHOLD_MS:.2f} ms"
    )

    print("\n--- Top Queries by Total Execution Time ---")

    for index, query in enumerate(results, start=1):
        query_text = " ".join(query["query"].split())

        if len(query_text) > 90:
            query_text = query_text[:87] + "..."

        print(f"\n{index}. {query_text}")
        print(f"   Calls: {query['calls']}")
        print(
            f"   Total execution: "
            f"{query['total_exec_time']:.2f} ms"
        )
        print(
            f"   Average execution: "
            f"{query['mean_exec_time']:.2f} ms"
        )
        print(f"   Rows returned: {query['rows']}")

        if query["cache_hit_ratio"] is not None:
            print(
                f"   Cache hit ratio: "
                f"{query['cache_hit_ratio']:.2f}%"
            )

        print(
            f"   Disk blocks read: "
            f"{query['shared_blks_read']}"
        )

        if query["is_slow"]:
            print("   STATUS: SLOW QUERY")

        if query["disk_read_heavy"]:
            print("   WARNING: Disk reads detected")

    slow_count = sum(q["is_slow"] for q in results)

    print("\n--- Summary ---")
    print(f"Queries analyzed: {len(results)}")
    print(f"Slow queries detected: {slow_count}")
    print("================================")


def run_analysis():
    queries = fetch_query_statistics()
    results = analyze_queries(queries)
    print_report(results)


if __name__ == "__main__":
    run_analysis()
