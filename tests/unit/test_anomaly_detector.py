
import sqlite3
from pathlib import Path

DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)


def test_connection_spike():
    """Insert a synthetic connection spike."""

    with sqlite3.connect(DATABASE_PATH) as conn:

        cursor = conn.execute(
            """
            SELECT *
            FROM postgres_metrics
            ORDER BY timestamp DESC
            LIMIT 1
            """
        )

        all_columns = [
            description[0]
            for description in cursor.description
        ]

        latest = cursor.fetchone()

        if latest is None:
            raise RuntimeError("No metrics available.")

        # Build the record using all original columns.
        record = dict(zip(all_columns, latest))

        # Exclude the auto-generated primary key.
        columns = [
            column for column in all_columns
            if column != "id"
        ]

        # Create a synthetic latest observation.
        record["timestamp"] = "9999-12-31T23:59:59_TEST"
        record["total_connections"] = 1000

        placeholders = ", ".join(["?"] * len(columns))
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
