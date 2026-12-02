
import sqlite3
from pathlib import Path
import statistics

from backend.anomaly_detection.storage import (
    initialize_storage,
    save_anomalies
)


DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)

# Number of previous observations used for the baseline.
BASELINE_WINDOW = 20

# Minimum historical observations required.
MIN_HISTORY = 5

# An observation beyond this many standard deviations
# from the baseline is considered anomalous.
Z_SCORE_THRESHOLD = 3.0

# Metrics where unusually low values are also concerning.
LOWER_IS_ABNORMAL = {
    "cache_hit_ratio"
}

MONITORED_METRICS = [
    "active_backends",
    "total_connections",
    "active_queries",
    "lock_waits",
    "cache_hit_ratio"
]


def fetch_metrics():
    """Fetch historical PostgreSQL metrics from SQLite."""

    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Metrics database not found: {DATABASE_PATH}"
        )

    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT *
            FROM postgres_metrics
            ORDER BY timestamp DESC
            LIMIT ?
            """,
            (BASELINE_WINDOW + 1,)
        ).fetchall()

    return [dict(row) for row in rows]


def calculate_z_score(value, historical_values):
    """Calculate the Z-score against historical observations."""

    mean = statistics.mean(historical_values)

    if len(historical_values) < 2:
        return 0.0, mean

    std_dev = statistics.stdev(historical_values)

    if std_dev == 0:
        if value == mean:
            return 0.0, mean

        return float("inf"), mean

    return abs(value - mean) / std_dev, mean


def detect_anomalies():
    """Detect unusual PostgreSQL metric values."""

    rows = fetch_metrics()

    if len(rows) < MIN_HISTORY + 1:
        print("\n========== DB SENTINEL ==========")
        print("Anomaly Detection Engine")
        print("================================")
        print(
            f"Insufficient data: {len(rows)} snapshots available."
        )
        print(
            f"At least {MIN_HISTORY + 1} snapshots are required."
        )
        print("Continue collecting metrics.")
        return []

    latest = rows[0]
    history = rows[1:]

    anomalies = []

    for metric in MONITORED_METRICS:

        if metric not in latest:
            continue

        historical_values = [
            float(row[metric])
            for row in history
            if row[metric] is not None
        ]

        if len(historical_values) < MIN_HISTORY:
            continue

        current_value = float(latest[metric])

        z_score, baseline_mean = calculate_z_score(
            current_value,
            historical_values
        )

        is_anomalous = z_score > Z_SCORE_THRESHOLD

        # For cache hit ratio, only unusually low values
        # are considered anomalous.
        if metric in LOWER_IS_ABNORMAL:
            is_anomalous = (
                current_value < baseline_mean
                and z_score > Z_SCORE_THRESHOLD
            )

        if is_anomalous:
            severity = (
                "HIGH" if z_score >= 4.0 else "MEDIUM"
            )

            anomalies.append({
                "metric": metric,
                "source_timestamp": latest["timestamp"],
                "current_value": current_value,
                "baseline_mean": baseline_mean,
                "z_score": z_score,
                "severity": severity
            })

    return anomalies


def print_report(anomalies):

    print("\n========== DB SENTINEL ==========")
    print("Anomaly Detection Engine")
    print("================================")

    if not anomalies:
        print("No statistical anomalies detected.")
    else:
        print(f"Anomalies detected: {len(anomalies)}")

        for anomaly in anomalies:
            print(f"\nMetric: {anomaly['metric']}")
            print(f"Severity: {anomaly['severity']}")
            print(
                f"Current value: "
                f"{anomaly['current_value']:.2f}"
            )
            print(
                f"Historical average: "
                f"{anomaly['baseline_mean']:.2f}"
            )
            print(
                f"Z-score: {anomaly['z_score']:.2f}"
            )

    print("================================")


def run_detection():
    initialize_storage()

    anomalies = detect_anomalies()

    if anomalies is not None:
        print_report(anomalies)

        saved_count = save_anomalies(anomalies)

        print(
            f"\nNew anomalies saved: {saved_count}"
        )

if __name__ == "__main__":
    run_detection()