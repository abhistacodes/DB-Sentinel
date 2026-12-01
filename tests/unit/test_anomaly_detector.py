
import sqlite3
from pathlib import Path

from streamlit import columns

DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)


def test_connection_spike():
    """Inject a synthetic connection spike."""

    with sqlite3.connect(DATABASE_PATH) as conn:

        # Read the most recent snapshot.
        latest = conn.execute(
            """
            SELECT *
            FROM postgres_metrics
            ORDER BY timestamp DESC
            LIMIT 1
            """
        ).fetchone()

        columns = [
            description[0]
            for description in conn.execute(
            "SELECT * FROM postgres_metrics LIMIT 0"
            ).description
        ]

        # Exclude the auto-generated primary key.
        columns.remove("id")

        if latest is None:
            raise RuntimeError("No metrics available.")

        record = dict(zip(columns, latest))

        # Preserve the latest timestamp format.
        record["timestamp"] = "9999-12-31T23:59:59_TEST"

        # Inject an artificial connection spike.
        record["total_connections"] = 1000

        placeholders = ", ".join(
            ["?"] * len(columns)
        )

        column_names = ", ".join(
            f'"{column}"' for column in columns
        )

        conn.execute(
            f"""
            INSERT INTO postgres_metrics ({column_names})
            VALUES ({placeholders})
            """,
            [record[column] for column in columns]
        )

    print("Synthetic connection spike inserted.")
    print("Run the anomaly detector now.")


if __name__ == "__main__":
    test_connection_spike()

