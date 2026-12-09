import time
import logging
from datetime import datetime, timezone

from backend.collector.query_performance_collector import (
    collect_and_save
)

from backend.anomaly_detection.detector import (
    run_detection as run_anomaly_detection
)

from backend.anomaly_detection.query_regression import (
    run_detection as run_query_regression_detection
)


# ==========================================================
# CONFIGURATION
# ==========================================================

QUERY_SNAPSHOT_INTERVAL = 30
ANOMALY_DETECTION_INTERVAL = 30
QUERY_REGRESSION_INTERVAL = 60


# ==========================================================
# LOGGING
# ==========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("DB-Sentinel-Automation")


# ==========================================================
# TASK EXECUTION
# ==========================================================

def execute_task(task_name, task_function):

    logger.info("Starting: %s", task_name)

    try:
        task_function()
        logger.info("Completed: %s", task_name)

    except Exception:
        logger.exception("Task failed: %s", task_name)


# ==========================================================
# AUTOMATION LOOP
# ==========================================================

def run_automation():

    logger.info("========================================")
    logger.info("DB SENTINEL AUTOMATION ENGINE")
    logger.info("========================================")
    logger.info("Query snapshots: every %s seconds",
                QUERY_SNAPSHOT_INTERVAL)
    logger.info("Anomaly detection: every %s seconds",
                ANOMALY_DETECTION_INTERVAL)
    logger.info("Query regression detection: every %s seconds",
                QUERY_REGRESSION_INTERVAL)
    logger.info("Press Ctrl+C to stop.")
    logger.info("========================================")

    intervals = {
        "query_snapshots": (
            QUERY_SNAPSHOT_INTERVAL,
            collect_and_save
        ),
        "anomaly_detection": (
            ANOMALY_DETECTION_INTERVAL,
            run_anomaly_detection
        ),
        "query_regression": (
            QUERY_REGRESSION_INTERVAL,
            run_query_regression_detection
        )
    }

    now = time.monotonic()

    next_runs = {
        name: now
        for name in intervals
    }

    try:
        while True:

            now = time.monotonic()

            for name, (interval, task_function) in intervals.items():

                if now >= next_runs[name]:

                    execute_task(name, task_function)

                    next_runs[name] = (
                        time.monotonic() + interval
                    )

            time.sleep(1)

    except KeyboardInterrupt:
        logger.info("Automation engine stopped by user.")


if __name__ == "__main__":
    run_automation()
