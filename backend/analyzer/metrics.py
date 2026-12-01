
import sqlite3
from datetime import datetime

SQLITE_PATH = "data/metrics.db"


def get_latest_rate_metrics():
    """
    Calculate performance rates from the two latest
    PostgreSQL metric snapshots.
    """

    with sqlite3.connect(SQLITE_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT *
            FROM postgres_metrics
            ORDER BY id DESC
            LIMIT 2
        """).fetchall()

    if len(rows) < 2:
        return {
            "status": "Insufficient data",
            "message": "At least two snapshots are required."
        }

    current = rows[0]
    previous = rows[1]

    current_time = datetime.fromisoformat(current["timestamp"])
    previous_time = datetime.fromisoformat(previous["timestamp"])

    elapsed = (current_time - previous_time).total_seconds()

    if elapsed <= 0:
        return {
            "status": "Invalid timestamps",
            "message": "Snapshot timestamps must be increasing."
        }

    def calculate_rate(column):
        difference = current[column] - previous[column]

        # PostgreSQL statistics may reset.
        if difference < 0:
            return None

        return round(difference / elapsed, 3)

    commits_rate = calculate_rate("commits")
    rollbacks_rate = calculate_rate("rollbacks")
    disk_reads_rate = calculate_rate("disk_reads")
    deadlocks_rate = calculate_rate("deadlocks")

    cache_hits_delta = current["cache_hits"] - previous["cache_hits"]
    disk_reads_delta = current["disk_reads"] - previous["disk_reads"]

    if cache_hits_delta < 0 or disk_reads_delta < 0:
        interval_cache_hit_ratio = None
    else:
        total_blocks = cache_hits_delta + disk_reads_delta

        interval_cache_hit_ratio = (
            round(cache_hits_delta / total_blocks * 100, 2)
            if total_blocks > 0 else None
        )

    return {
        "status": "Success",
        "elapsed_seconds": round(elapsed, 3),
        "transactions_per_second": (
            round(commits_rate + rollbacks_rate, 3)
            if commits_rate is not None and rollbacks_rate is not None
            else None
        ),
        "commits_per_second": commits_rate,
        "rollbacks_per_second": rollbacks_rate,
        "disk_reads_per_second": disk_reads_rate,
        "deadlocks_per_second": deadlocks_rate,
        "interval_cache_hit_ratio": interval_cache_hit_ratio
    }


if __name__ == "__main__":
    results = get_latest_rate_metrics()

    print("\n========== DB SENTINEL ==========")
    print("Interval Performance Analysis")
    print("================================")

    for key, value in results.items():
        print(f"{key:32}: {value}")

    print("================================\n")
