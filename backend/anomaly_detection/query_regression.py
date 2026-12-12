
import sqlite3
import statistics
import re
from pathlib import Path
from collections import defaultdict

from backend.anomaly_detection.query_regression_storage import (
    initialize_storage,
    save_regressions,
    mark_recovered,
    get_active_regression_records,
)

DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)

MIN_INTERVAL_CALLS = 5
MIN_HISTORICAL_INTERVALS = 5
REGRESSION_MULTIPLIER = 2.0
ZSCORE_THRESHOLD = 3.0

RECOVERY_MULTIPLIER = 1.5
RECOVERY_CONFIRMATION_INTERVALS = 5

def fetch_query_snapshots():
    """Fetch stored query snapshots in collection order."""

    with sqlite3.connect(DATABASE_PATH) as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute(
            """
            SELECT
                dbid,
                userid,
                queryid,
                query,
                timestamp,
                calls,
                total_exec_time
            FROM query_performance_snapshots
            ORDER BY id ASC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def calculate_query_intervals(rows):
    """Calculate execution-time averages between consecutive snapshots."""

    grouped = defaultdict(list)

    for row in rows:
        identity = (
            row["dbid"],
            row["userid"],
            row["queryid"],
        )
        grouped[identity].append(row)

    intervals = {}

    for identity, snapshots in grouped.items():
        query_intervals = []

        for previous, current in zip(
            snapshots,
            snapshots[1:]
        ):
            delta_calls = current["calls"] - previous["calls"]
            delta_time = (
                current["total_exec_time"]
                - previous["total_exec_time"]
            )

            # Ignore resets and intervals without enough executions.
            if delta_calls < MIN_INTERVAL_CALLS or delta_time < 0:
                continue

            query_intervals.append({
                "timestamp": current["timestamp"],
                "query": current["query"],
                "calls": delta_calls,
                "average_ms": delta_time / delta_calls,
            })

        intervals[identity] = query_intervals

    return intervals



def is_ignored_query(query):
    """Identify transaction-control and internal monitoring queries."""

    if not query:
        return True

    normalized = query.strip().lower()

    transaction_commands = (
        "begin",
        "start transaction",
        "commit",
        "end",
        "rollback",
        "savepoint",
        "release",
        "prepare transaction",
        "commit prepared",
        "rollback prepared",
    )

    if re.match(
        r"^(?:" + "|".join(
            re.escape(command) for command in transaction_commands
        ) + r")\\b",
        normalized,
    ):
        return True

    internal_views = (
        "pg_stat_activity",
        "pg_stat_database",
        "pg_stat_statements",
        "pg_locks",
    )

    return any(view in normalized for view in internal_views)


def detect_query_regressions(rows):
    """Identify queries with statistically significant slowdowns."""

    intervals = calculate_query_intervals(rows)
    regressions = []

    for identity, observations in intervals.items():

        if len(observations) < MIN_HISTORICAL_INTERVALS + 1:
            continue

        historical = observations[
            -(MIN_HISTORICAL_INTERVALS + 1):-1
        ]
        current = observations[-1]

        # Ignore transaction-control and internal monitoring queries.
        if is_ignored_query(current["query"]):
            continue

        baseline_values = [
            item["average_ms"]
            for item in historical
        ]

        baseline_mean = statistics.mean(baseline_values)

        if baseline_mean <= 0:
            continue

        baseline_std = statistics.stdev(baseline_values)

        current_average = current["average_ms"]

        if current_average < (
            baseline_mean * REGRESSION_MULTIPLIER
        ):
            continue

        if baseline_std == 0:
            z_score = (
                float("inf")
                if current_average > baseline_mean
                else 0.0
            )
        else:
            z_score = (
                current_average - baseline_mean
            ) / baseline_std

        if z_score <= ZSCORE_THRESHOLD:
            continue

        regressions.append({
            "dbid": identity[0],
            "userid": identity[1],
            "queryid": identity[2],
            "query": current["query"],
            "source_timestamp": current["timestamp"],
            "current_average_ms": current_average,
            "baseline_mean_ms": baseline_mean,
            "z_score": z_score,
            "slowdown_factor": (
                current_average / baseline_mean
            ),
            "severity": (
                "HIGH" if z_score >= 4 else "MEDIUM"
            ),
        })

    return regressions



def detect_recovered_queries(rows):
    """
    Detect active incidents that have returned to normal
    for five consecutive performance intervals.
    """
    intervals = calculate_query_intervals(rows)
    active_records = get_active_regression_records()

    recovered = []

    for incident in active_records:
        identity = (
            incident["dbid"],
            incident["userid"],
            incident["queryid"],
        )

        baseline_mean = incident["baseline_mean_ms"]

        observations = intervals.get(identity, [])

        if len(observations) < RECOVERY_CONFIRMATION_INTERVALS:
            continue

        if baseline_mean <= 0:
            continue

        recent = observations[-RECOVERY_CONFIRMATION_INTERVALS:]

        consistently_normal = all(
            item["average_ms"] <= baseline_mean * RECOVERY_MULTIPLIER
            for item in recent
        )

        if consistently_normal:
            recovered.append(identity)

    return recovered


def print_report(regressions):
    """Print detected query regressions."""

    print("\n========== DB SENTINEL ==========")
    print("Query Performance Regression Analysis")
    print("================================")

    if not regressions:
        print("No query performance regressions detected.")
        print("================================")
        return

    print(f"Regressions detected: {len(regressions)}")

    for index, item in enumerate(regressions, start=1):
        query_text = " ".join(item["query"].split())

        if len(query_text) > 100:
            query_text = query_text[:97] + "..."

        print(f"\n{index}. {query_text}")
        print(f"   Query ID: {item['queryid']}")
        print(f"   Current average: {item['current_average_ms']:.3f} ms")
        print(f"   Historical average: {item['baseline_mean_ms']:.3f} ms")
        print(f"   Slowdown: {item['slowdown_factor']:.2f}x")
        print(f"   Z-score: {item['z_score']:.2f}")
        print(f"   Severity: {item['severity']}")

    print("\n================================")



def run_detection():

    initialize_storage()

    rows = fetch_query_snapshots()

    regressions = detect_query_regressions(rows)

    recovered = detect_recovered_queries(rows)

    print(f"\nSnapshots loaded: {len(rows)}")

    intervals = calculate_query_intervals(rows)

    eligible_queries = sum(
        1
        for observations in intervals.values()
        if len(observations) >= MIN_HISTORICAL_INTERVALS + 1
    )

    print(f"Queries with sufficient intervals: {eligible_queries}")

    print_report(regressions)

    saved_count = save_regressions(regressions)

    recovered_count = mark_recovered(
        recovered,
        rows[-1]["timestamp"] if rows else None
    ) if recovered else 0

    print(f"\nNew regression incidents: {saved_count}")
    print(f"Recovered incidents: {recovered_count}")


if __name__ == "__main__":
    run_detection()