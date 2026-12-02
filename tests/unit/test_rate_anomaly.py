
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)


def test_rollback_spike():

    with sqlite3.connect(DATABASE_PATH) as conn:

        cursor = conn.execute(
            """
            SELECT *
            FROM postgres_metrics
            ORDER BY id DESC
            LIMIT 1
            """
        )

        columns = [
            description[0]
            for description in cursor.description
        ]

        latest = cursor.fetchone()

        if latest is None:
            raise RuntimeError("No metrics available.")

        record = dict(zip(columns, latest))

        # Exclude the auto-generated primary key.
        insert_columns = [
            column for column in columns
            if column != "id"
        ]

        # Create a new snapshot 5 seconds later.
        previous_time = datetime.fromisoformat(
            record["timestamp"]
        )

        record["timestamp"] = (
            previous_time + timedelta(seconds=5)
        ).isoformat()

        # Inject 50 additional rollbacks.
        record["rollbacks"] += 50

        placeholders = ", ".join(
            ["?"] * len(insert_columns)
        )

        column_names = ", ".join(
            f'"{column}"' for column in insert_columns
        )

        conn.execute(
            f"""
            INSERT INTO postgres_metrics ({column_names})
            VALUES ({placeholders})
            """,
            [record[column] for column in insert_columns]
        )

        print("Synthetic rollback spike inserted.")
        print("Test timestamp:", record["timestamp"])


if __name__ == "__main__":
    test_rollback_spike()
