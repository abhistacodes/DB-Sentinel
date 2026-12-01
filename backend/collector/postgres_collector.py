
import os
import sqlite3
from datetime import datetime, timezone

import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

SQLITE_PATH = "data/metrics.db"


def get_postgres_metrics():
    """Collect performance metrics from PostgreSQL."""

    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured in .env")

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:

            # Database-level statistics
            cur.execute("""
                SELECT
                    numbackends,
                    xact_commit,
                    xact_rollback,
                    blks_hit,
                    blks_read,
                    deadlocks,
                    tup_returned,
                    tup_fetched,
                    tup_inserted,
                    tup_updated,
                    tup_deleted
                FROM pg_stat_database
                WHERE datname = current_database();
            """)

            db_stats = cur.fetchone()

            # Active connections
            cur.execute("""
                SELECT COUNT(*)
                FROM pg_stat_activity
                WHERE datname = current_database();
            """)

            total_connections = cur.fetchone()[0]

            # Currently executing queries
            cur.execute("""
                SELECT COUNT(*)
                FROM pg_stat_activity
                WHERE datname = current_database()
                AND state = 'active'
                AND pid <> pg_backend_pid();
            """)

            active_queries = cur.fetchone()[0]

            # Queries waiting for locks
            cur.execute("""
                SELECT COUNT(*)
                FROM pg_stat_activity
                WHERE datname = current_database()
                AND wait_event_type = 'Lock';
            """)

            lock_waits = cur.fetchone()[0]

    (
        backends,
        commits,
        rollbacks,
        cache_hits,
        disk_reads,
        deadlocks,
        tuples_returned,
        tuples_fetched,
        tuples_inserted,
        tuples_updated,
        tuples_deleted
    ) = db_stats

    total_blocks = cache_hits + disk_reads

    cache_hit_ratio = (
        cache_hits / total_blocks * 100
        if total_blocks > 0 else 0
    )

    metrics = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "active_backends": backends,
        "total_connections": total_connections,
        "active_queries": active_queries,
        "lock_waits": lock_waits,
        "commits": commits,
        "rollbacks": rollbacks,
        "cache_hit_ratio": round(cache_hit_ratio, 2),
        "disk_reads": disk_reads,
        "cache_hits": cache_hits,
        "deadlocks": deadlocks,
        "tuples_returned": tuples_returned,
        "tuples_fetched": tuples_fetched,
        "tuples_inserted": tuples_inserted,
        "tuples_updated": tuples_updated,
        "tuples_deleted": tuples_deleted
    }

    return metrics


def initialize_storage():
    """Create SQLite storage for historical metrics."""

    os.makedirs("data", exist_ok=True)

    with sqlite3.connect(SQLITE_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS postgres_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                active_backends INTEGER,
                total_connections INTEGER,
                active_queries INTEGER,
                lock_waits INTEGER,
                commits INTEGER,
                rollbacks INTEGER,
                cache_hit_ratio REAL,
                disk_reads INTEGER,
                cache_hits INTEGER,
                deadlocks INTEGER,
                tuples_returned INTEGER,
                tuples_fetched INTEGER,
                tuples_inserted INTEGER,
                tuples_updated INTEGER,
                tuples_deleted INTEGER
            );
        """)


def save_metrics(metrics):
    """Persist one metrics snapshot."""

    columns = list(metrics.keys())

    query = f"""
        INSERT INTO postgres_metrics
        ({', '.join(columns)})
        VALUES ({', '.join(['?'] * len(columns))});
    """

    with sqlite3.connect(SQLITE_PATH) as conn:
        conn.execute(
            query,
            list(metrics.values())
        )


def collect_and_save():
    """Collect, persist and display metrics."""

    initialize_storage()

    metrics = get_postgres_metrics()

    save_metrics(metrics)

    print("\n========== DB SENTINEL ==========")
    print("PostgreSQL Metrics Collection")
    print("================================")

    for key, value in metrics.items():
        print(f"{key:22}: {value}")

    print("\nMetrics successfully saved.")
    print("================================\n")


if __name__ == "__main__":
    collect_and_save()
