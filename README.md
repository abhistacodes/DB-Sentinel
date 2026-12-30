# 🛡️ DB-Sentinel

**Database Performance Monitoring and Anomaly Detection System**

DB-Sentinel is a database observability platform designed to monitor PostgreSQL performance, detect statistical anomalies, identify query performance regressions, and provide actionable optimization insights through an interactive dashboard.

## 🚀 Features

- **Real-Time Monitoring:** Tracks database connections, active queries, transaction rates, cache hit ratio, and lock waits.
- **Anomaly Detection:** Uses statistical analysis and Z-scores to identify unusual database activity.
- **Query Performance Analysis:** Monitors SQL execution statistics and identifies slow queries.
- **Regression Detection:** Detects significant query slowdowns by comparing historical and current execution performance.
- **Incident Management:** Supports alert acknowledgement, resolution, and automatic recovery detection.
- **Index Recommendations:** Analyzes query execution plans to suggest potential indexing improvements.
- **Interactive Dashboard:** Visualizes database health, performance trends, anomalies, and query regressions.

## 🛠️ Tech Stack

- **Backend:** Python, FastAPI
- **Database:** PostgreSQL, SQLite
- **Monitoring:** `pg_stat_statements`
- **Dashboard:** Streamlit
- **Analysis:** Pandas, NumPy, Scikit-learn, SQL

## 🏗️ Architecture

PostgreSQL → Metrics Collection → Performance Analysis → Anomaly & Regression Detection → FastAPI → Streamlit Dashboard

SQLite stores historical metrics, query snapshots, and detected incidents.

## ⚙️ Getting Started

**1. Clone the repository**

```bash
git clone https://github.com/abhistacodes/DB-Sentinel.git
cd DB-Sentinel
```

**2. Create and activate a virtual environment**

```bash
python -m venv .venv
source .venv/bin/activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure PostgreSQL**

Set up PostgreSQL 16, enable `pg_stat_statements`, create the required database, and configure your database connection in `.env` using `.env.example` as a reference.

**5. Start the services**

Run the following in separate terminals:

```bash
# FastAPI
uvicorn backend.api.main:app --reload

# Streamlit Dashboard
streamlit run dashboard/app.py

# Automated Monitoring
python -m backend.automation_runner
```

## 📊 Dashboard Modules

- System Overview
- Performance Analytics
- Anomaly Detection
- Query Regressions

Access the dashboard at `http://localhost:8501` and the API documentation at `http://127.0.0.1:8000/docs`.

## 🎯 Project Objective

DB-Sentinel demonstrates the application of database observability, statistical anomaly detection, query performance analysis, and automated incident monitoring to build a practical database performance management system.

---

**Developed as a hands-on project in Database Systems, Backend Engineering, and Performance Monitoring.**