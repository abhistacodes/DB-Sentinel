import sqlite3
import tempfile
from pathlib import Path

from backend.anomaly_detection import query_regression as detector
from backend.anomaly_detection import query_regression_storage as storage


def main():
    original_detector_path = detector.DATABASE_PATH
    original_storage_path = storage.DATABASE_PATH

    with tempfile.TemporaryDirectory() as temp_dir:
        test_db = Path(temp_dir) / "recovery_test.db"

        detector.DATABASE_PATH = test_db
        storage.DATABASE_PATH = test_db

        try:
            storage.initialize_storage()

            identity = (16384, 16385, 987654321)
            dbid, userid, queryid = identity

            # Create an active regression incident.
            storage.save_regressions([{
                "dbid": dbid,
                "userid": userid,
                "queryid": queryid,
                "query": "SELECT * FROM recovery_test",
                "source_timestamp": "2026-12-10T10:00:00+00:00",
                "current_average_ms": 2.0,
                "baseline_mean_ms": 1.0,
                "slowdown_factor": 2.0,
                "z_score": 5.0,
                "severity": "HIGH",
            }])

            rows = []

            # Five historical normal intervals.
            # Then one slow interval representing the regression.
            # Then five consecutive normal intervals.
            averages = [1.0] * 5 + [2.0] + [1.1] * 5

            cumulative_calls = 0
            cumulative_time = 0.0

            for index, average in enumerate(averages):
                cumulative_calls += 10
                cumulative_time += average * 10

                rows.append({
                    "dbid": dbid,
                    "userid": userid,
                    "queryid": queryid,
                    "query": "SELECT * FROM recovery_test",
                    "timestamp": (
                        f"2026-12-10T10:{index:02d}:00+00:00"
                    ),
                    "calls": cumulative_calls,
                    "total_exec_time": cumulative_time,
                })

            recovered = detector.detect_recovered_queries(rows)

            print("===== RECOVERY TEST =====")
            print("Expected recovered identities:", [identity])
            print("Actual recovered identities:", recovered)

            assert identity in recovered, (
                "The five normal intervals were not recognized."
            )

            recovered_count = storage.mark_recovered(
                recovered,
                rows[-1]["timestamp"],
            )

            alerts = storage.fetch_regressions()

            assert recovered_count == 1
            assert len(alerts) == 1
            assert alerts[0]["status"] == "RECOVERED"
            assert alerts[0]["incident_active"] == 0

            print("Recovery transition: PASSED")
            print("Status:", alerts[0]["status"])
            print("Incident active:", alerts[0]["incident_active"])

            # A later regression must create a new incident.
            new_count = storage.save_regressions([{
                "dbid": dbid,
                "userid": userid,
                "queryid": queryid,
                "query": "SELECT * FROM recovery_test",
                "source_timestamp": "2026-12-10T12:00:00+00:00",
                "current_average_ms": 2.5,
                "baseline_mean_ms": 1.0,
                "slowdown_factor": 2.5,
                "z_score": 6.0,
                "severity": "HIGH",
            }])

            alerts = storage.fetch_regressions()

            assert new_count == 1
            assert len(alerts) == 2
            assert alerts[0]["status"] == "OPEN"
            assert alerts[0]["incident_active"] == 1
            assert alerts[1]["status"] == "RECOVERED"
            assert alerts[1]["incident_active"] == 0

            print("New incident after recovery: PASSED")
            print("Total incident records:", len(alerts))
            print("===== ALL TESTS PASSED =====")

        finally:
            detector.DATABASE_PATH = original_detector_path
            storage.DATABASE_PATH = original_storage_path


if __name__ == "__main__":
    main()
