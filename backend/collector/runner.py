
import time

from backend.collector.postgres_collector import collect_and_save

COLLECTION_INTERVAL = 5


def start_monitoring():
    print("\n===================================")
    print("       DB SENTINEL MONITOR")
    print("===================================")
    print(f"Collection interval: {COLLECTION_INTERVAL} seconds")
    print("Press Ctrl+C to stop monitoring.\n")

    try:
        while True:
            start_time = time.monotonic()

            try:
                collect_and_save()
            except Exception as error:
                print(f"Collection error: {error}")

            elapsed = time.monotonic() - start_time
            sleep_time = max(0, COLLECTION_INTERVAL - elapsed)

            time.sleep(sleep_time)

    except KeyboardInterrupt:
        print("\nMonitoring stopped.")
        print("DB Sentinel collector shut down safely.")


if __name__ == "__main__":
    start_monitoring()
