
from backend.anomaly_detection.query_regression_storage import (
    initialize_storage,
    fetch_regressions,
    update_regression_status,
)


def test_alert_lifecycle():
    initialize_storage()

    alerts = fetch_regressions(status="OPEN")

    assert len(alerts) > 0, "No OPEN regression alerts found."

    alert_id = alerts[0]["id"]

    print(f"\nTesting alert ID: {alert_id}")

    updated = update_regression_status(
        alert_id,
        "ACKNOWLEDGED"
    )

    assert updated == 1
    print("OPEN -> ACKNOWLEDGED: PASSED")

    acknowledged = fetch_regressions(
        status="ACKNOWLEDGED"
    )

    assert any(alert["id"] == alert_id for alert in acknowledged)

    updated = update_regression_status(
        alert_id,
        "RESOLVED"
    )

    assert updated == 1
    print("ACKNOWLEDGED -> RESOLVED: PASSED")

    resolved = fetch_regressions(status="RESOLVED")

    assert any(alert["id"] == alert_id for alert in resolved)

    print("\nAlert lifecycle test passed.")


if __name__ == "__main__":
    test_alert_lifecycle()
