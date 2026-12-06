
from fastapi import FastAPI

app = FastAPI(
    title="DB Sentinel API",
    description="Database Performance Monitoring and Anomaly Detection System",
    version="1.0.0",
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
