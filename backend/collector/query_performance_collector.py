
import os
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

import psycopg
from dotenv import load_dotenv


load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

SQLITE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)


def initialize_query_storage():
    """Create the query-performance history table."""

    with sqlite3.connect(SQLITE_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS query_performance_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                dbid INTEGER NOT NULL,
                userid INTEGER NOT NULL,
                queryid INTEGER NOT NULL,
                query TEXT,
                calls INTEGER NOT NULL,
                total_exec_time REAL NOT NULL,
                mean_exec_time REAL,
                rows_returned INTEGER,
                shared_blks_hit INTEGER,
                shared_blks_read INTEGER,
                temp_blks_read INTEGER,
                temp_blks_written INTEGER,
                UNIQUE(timestamp, dbid, userid, queryid)
            )
            """
        )


def fetch_query_snapshots():
    """Fetch cumulative query statistics from PostgreSQL."""

    sql = """
        SELECT
            dbid,
            userid,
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
        AND queryid IS NOT NULL
        ORDER BY queryid;

        """

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            columns = [desc.name for desc in cur.description]

            return [
                dict(zip(columns, row))
                for row in cur.fetchall()
            ]


def collect_and_save():
    """Collect and persist one query-performance snapshot."""

    initialize_query_storage()

    queries = fetch_query_snapshots()

    if not queries:
        print("No query statistics available.")
        return 0

    snapshot_time = datetime.now(timezone.utc).isoformat()

    with sqlite3.connect(SQLITE_PATH) as conn:
        for query in queries:
            conn.execute(
            """
            INSERT OR IGNORE INTO query_performance_snapshots (
               timestamp,
                dbid,
                userid,
                queryid,
                query,
                calls,
                total_exec_time,
                mean_exec_time,
                rows_returned,
                shared_blks_hit,
                shared_blks_read,
                temp_blks_read,
                temp_blks_written
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                snapshot_time,
                query["dbid"],
                query["userid"],
                query["queryid"],
                query["query"],
                query["calls"],
                query["total_exec_time"],
                query["mean_exec_time"],
                query["rows"],
                query["shared_blks_hit"],
                query["shared_blks_read"],
                query["temp_blks_read"],
                query["temp_blks_written"],
            )
        )

    print("\n========== DB SENTINEL ==========")
    print("Query Performance Snapshot")
    print("================================")
    print(f"Timestamp: {snapshot_time}")
    print(f"Queries collected: {len(queries)}")
    print("Snapshot saved successfully.")
    print("================================")

    return len(queries)


if __name__ == "__main__":
    collect_and_save()
