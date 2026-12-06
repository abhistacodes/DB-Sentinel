
from pathlib import Path
import sqlite3


DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)


def get_connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_storage():
    """Create the query regression alerts table if it does not exist."""

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS query_performance_regressions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dbid INTEGER NOT NULL,
                userid INTEGER NOT NULL,
                queryid INTEGER NOT NULL,
                query TEXT,
                source_timestamp TEXT NOT NULL,
                detected_at TEXT DEFAULT CURRENT_TIMESTAMP,
                current_average_ms REAL NOT NULL,
                baseline_mean_ms REAL NOT NULL,
                slowdown_factor REAL NOT NULL,
                z_score REAL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',

                UNIQUE (
                    dbid,
                    userid,
                    queryid,
                    source_timestamp
                )
            )
        """)

        conn.commit()


def save_regressions(regressions):
    """Save regression alerts without creating duplicates."""

    if not regressions:
        return 0

    inserted_count = 0

    with get_connection() as conn:
        for regression in regressions:
            cursor = conn.execute("""
                INSERT OR IGNORE INTO query_performance_regressions (
                    dbid,
                    userid,
                    queryid,
                    query,
                    source_timestamp,
                    current_average_ms,
                    baseline_mean_ms,
                    slowdown_factor,
                    z_score,
                    severity,
                    status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN')
            """, (
                regression["dbid"],
                regression["userid"],
                regression["queryid"],
                regression.get("query"),
                regression["source_timestamp"],
                regression["current_average_ms"],
                regression["baseline_mean_ms"],
                regression["slowdown_factor"],
                regression.get("z_score"),
                regression["severity"],
            ))

            inserted_count += cursor.rowcount

        conn.commit()

    return inserted_count


def fetch_regressions(status=None, limit=50):
    """Retrieve stored regression alerts, optionally filtered by status."""

    with get_connection() as conn:
        if status:
            rows = conn.execute("""
                SELECT *
                FROM query_performance_regressions
                WHERE status = ?
                ORDER BY id DESC
                LIMIT ?
            """, (status.upper(), limit)).fetchall()
        else:
            rows = conn.execute("""
                SELECT *
                FROM query_performance_regressions
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

    return [dict(row) for row in rows]


def update_regression_status(alert_id, new_status):
    """Update an alert's lifecycle status."""

    allowed_statuses = {"OPEN", "ACKNOWLEDGED", "RESOLVED"}
    new_status = new_status.upper()

    if new_status not in allowed_statuses:
        raise ValueError(
            f"Invalid status: {new_status}. "
            f"Allowed statuses: {sorted(allowed_statuses)}"
        )

    with get_connection() as conn:
        cursor = conn.execute("""
            UPDATE query_performance_regressions
            SET status = ?
            WHERE id = ?
        """, (new_status, alert_id))

        conn.commit()

    return cursor.rowcount
