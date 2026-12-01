
import sqlite3
from pathlib import Path

DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)


def initialize_storage():
    """Create the anomaly history table if it does not exist."""

    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS detected_anomalies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric TEXT NOT NULL,
                source_timestamp TEXT NOT NULL,
                detected_at TEXT DEFAULT CURRENT_TIMESTAMP,
                current_value REAL NOT NULL,
                baseline_mean REAL NOT NULL,
                z_score REAL,
                severity TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'OPEN',
                UNIQUE(metric, source_timestamp)
            )
            """
        )


def save_anomalies(anomalies):
    """Persist anomalies while avoiding duplicate observations."""

    saved_count = 0

    with sqlite3.connect(DATABASE_PATH) as conn:
        for anomaly in anomalies:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO detected_anomalies (
                    metric,
                    source_timestamp,
                    current_value,
                    baseline_mean,
                    z_score,
                    severity
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    anomaly["metric"],
                    anomaly["source_timestamp"],
                    anomaly["current_value"],
                    anomaly["baseline_mean"],
                    anomaly["z_score"],
                    anomaly["severity"]
                )
            )

            saved_count += cursor.rowcount

    return saved_count
