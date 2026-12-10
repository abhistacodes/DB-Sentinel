
from pathlib import Path
import sqlite3

from fastapi import FastAPI, HTTPException, Query

from typing import Literal
from pydantic import BaseModel

DATABASE_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "metrics.db"
)

app = FastAPI(
    title="DB Sentinel API",
    description="Database Performance Monitoring and Anomaly Detection System",
    version="1.0.0",
)

class AlertStatusUpdate(BaseModel):
    status: Literal["OPEN", "ACKNOWLEDGED", "RESOLVED"]

def get_connection():
    if not DATABASE_PATH.exists():
        raise HTTPException(
            status_code=503,
            detail="Monitoring database does not exist.",
        )

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def fetch_all(query, parameters=()):
    try:
        with get_connection() as conn:
            rows = conn.execute(query, parameters).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database query failed: {exc}",
        )


@app.get("/")
def root():
    return {
        "project": "DB Sentinel",
        "message": "Database Monitoring API is running",
        "status": "online",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "DB Sentinel API",
    }


@app.get("/metrics/latest")
def latest_metrics():
    rows = fetch_all("""
        SELECT *
        FROM postgres_metrics
        ORDER BY id DESC
        LIMIT 1
    """)

    if not rows:
        return {"message": "No metrics collected yet", "data": None}

    return {"data": rows[0]}


@app.get("/metrics/history")
def metrics_history(
    limit: int = Query(default=50, ge=1, le=1000)
):
    rows = fetch_all("""
        SELECT *
        FROM postgres_metrics
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    return {
        "count": len(rows),
        "data": list(reversed(rows)),
    }


@app.get("/anomalies")
def get_anomalies(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=1000),
):
    if status and status.upper() not in {
        "OPEN", "ACKNOWLEDGED", "RESOLVED"
    }:
        raise HTTPException(
            status_code=400,
            detail="Invalid status. Use OPEN, ACKNOWLEDGED or RESOLVED.",
        )

    if status:
        rows = fetch_all("""
            SELECT *
            FROM detected_anomalies
            WHERE status = ?
            ORDER BY id DESC
            LIMIT ?
        """, (status.upper(), limit))
    else:
        rows = fetch_all("""
            SELECT *
            FROM detected_anomalies
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))

    return {
        "count": len(rows),
        "data": rows,
    }


@app.get("/regressions")
def get_regressions(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=1000),
):
    if status and status.upper() not in {
        "OPEN", "ACKNOWLEDGED", "RESOLVED", "RECOVERED"
    }:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid status. Use OPEN, ACKNOWLEDGED, "
                "RESOLVED or RECOVERED."
            ),
        )

    if status:
        rows = fetch_all("""
            SELECT *
            FROM query_performance_regressions
            WHERE status = ?
            ORDER BY id DESC
            LIMIT ?
        """, (status.upper(), limit))
    else:
        rows = fetch_all("""
            SELECT *
            FROM query_performance_regressions
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))

    return {
        "count": len(rows),
        "data": rows,
    }


@app.patch("/regressions/{alert_id}/status")
def update_regression_status(
    alert_id: int,
    payload: AlertStatusUpdate
):
    try:
        with get_connection() as conn:
            cursor = conn.execute("""
                UPDATE query_performance_regressions
                SET status = ?
                WHERE id = ?
            """, (payload.status, alert_id))

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail=f"Regression alert {alert_id} not found."
                )

            conn.commit()

            updated = conn.execute("""
                SELECT id, queryid, severity, status
                FROM query_performance_regressions
                WHERE id = ?
            """, (alert_id,)).fetchone()

            return {
                "message": "Regression alert status updated successfully.",
                "data": dict(updated)
            }

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database update failed: {exc}"
        )



@app.patch("/anomalies/{alert_id}/status")
def update_anomaly_status(
    alert_id: int,
    payload: AlertStatusUpdate
):
    try:
        with get_connection() as conn:
            cursor = conn.execute("""
                UPDATE detected_anomalies
                SET status = ?
                WHERE id = ?
            """, (payload.status, alert_id))

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail=f"Anomaly alert {alert_id} not found."
                )

            conn.commit()

            updated = conn.execute("""
                SELECT id, metric, severity, status
                FROM detected_anomalies
                WHERE id = ?
            """, (alert_id,)).fetchone()

            return {
                "message": "Anomaly alert status updated successfully.",
                "data": dict(updated)
            }

    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Database update failed: {exc}"
        )
