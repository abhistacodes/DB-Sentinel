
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
    """Create and safely migrate the regression alert table."""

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
                incident_active INTEGER NOT NULL DEFAULT 1,
                last_observed_at TEXT,
                recovered_at TEXT,
                UNIQUE (
                    dbid,
                    userid,
                    queryid,
                    source_timestamp
                )
            )
        """)

        existing_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(query_performance_regressions)"
            )
        }

        migrations = {
            "incident_active": (
                "ALTER TABLE query_performance_regressions "
                "ADD COLUMN incident_active INTEGER NOT NULL DEFAULT 1"
            ),
            "last_observed_at": (
                "ALTER TABLE query_performance_regressions "
                "ADD COLUMN last_observed_at TEXT"
            ),
            "recovered_at": (
                "ALTER TABLE query_performance_regressions "
                "ADD COLUMN recovered_at TEXT"
            ),
        }

        for column, sql in migrations.items():
            if column not in existing_columns:
                conn.execute(sql)

        conn.execute("""
            UPDATE query_performance_regressions
            SET last_observed_at = source_timestamp
            WHERE last_observed_at IS NULL
        """)

        conn.commit()


def save_regressions(regressions):
    """
    Update an existing active incident or create a new incident.
    Existing manual statuses are preserved.
    """

    if not regressions:
        return 0

    inserted_count = 0

    with get_connection() as conn:
        for regression in regressions:

            identity = (
                regression["dbid"],
                regression["userid"],
                regression["queryid"],
            )

            existing = conn.execute("""
                SELECT id
                FROM query_performance_regressions
                WHERE dbid = ?
                  AND userid = ?
                  AND queryid = ?
                  AND incident_active = 1
                ORDER BY id DESC
                LIMIT 1
            """, identity).fetchone()

            if existing:
                conn.execute("""
                    UPDATE query_performance_regressions
                    SET query = ?,
                        current_average_ms = ?,
                        baseline_mean_ms = ?,
                        slowdown_factor = ?,
                        z_score = ?,
                        severity = ?,
                        last_observed_at = ?
                    WHERE id = ?
                """, (
                    regression.get("query"),
                    regression["current_average_ms"],
                    regression["baseline_mean_ms"],
                    regression["slowdown_factor"],
                    regression.get("z_score"),
                    regression["severity"],
                    regression["source_timestamp"],
                    existing["id"],
                ))

            else:
                cursor = conn.execute("""
                    INSERT INTO query_performance_regressions (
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
                        status,
                        incident_active,
                        last_observed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', 1, ?)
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
                    regression["source_timestamp"],
                ))

                inserted_count += cursor.rowcount

        conn.commit()

    return inserted_count


def mark_recovered(identities, recovered_at):
    """Close active incidents whose queries have returned to normal."""

    recovered_count = 0

    with get_connection() as conn:
        for dbid, userid, queryid in identities:

            cursor = conn.execute("""
                UPDATE query_performance_regressions
                SET incident_active = 0,
                    recovered_at = ?,
                    last_observed_at = ?,
                    status = CASE
                        WHEN status = 'RESOLVED' THEN 'RESOLVED'
                        ELSE 'RECOVERED'
                    END
                WHERE dbid = ?
                  AND userid = ?
                  AND queryid = ?
                  AND incident_active = 1
            """, (
                recovered_at,
                recovered_at,
                dbid,
                userid,
                queryid,
            ))

            recovered_count += cursor.rowcount

        conn.commit()

    return recovered_count


def fetch_regressions(status=None, limit=50):
    """Retrieve stored regression incidents."""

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
    """Update a regression's manual lifecycle status."""

    allowed_statuses = {
        "OPEN",
        "ACKNOWLEDGED",
        "RESOLVED",
    }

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


def get_active_regression_records():
    """Return active incidents with their original baseline."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                dbid,
                userid,
                queryid,
                baseline_mean_ms
            FROM query_performance_regressions
            WHERE incident_active = 1
        """).fetchall()

    return [dict(row) for row in rows]