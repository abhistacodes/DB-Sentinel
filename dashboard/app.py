
import requests
import pandas as pd
import streamlit as st
import plotly.express as px

# ==========================================================
# CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="DB Sentinel | Database Observability",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "http://127.0.0.1:8000"

# ==========================================================
# CUSTOM THEME
# ==========================================================

st.markdown("""
<style>
    .stApp {
        background: #0b1120;
        color: #e5e7eb;
    }

    [data-testid="stSidebar"] {
        background: #111827;
        border-right: 1px solid #263247;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1500px;
    }

    h1, h2, h3 {
        color: #f8fafc !important;
        font-weight: 650 !important;
    }

    [data-testid="stMetric"] {
        background: #151f32;
        border: 1px solid #263650;
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"] {
        color: #9caec6 !important;
    }

    [data-testid="stMetricValue"] {
        color: #f8fafc !important;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-color: #263650 !important;
        border-radius: 12px;
    }

    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
        border: 1px solid #334b70;
    }

    div.stButton > button[kind="primary"] {
        background: #2563eb;
        color: white;
    }

    .hero {
        background: linear-gradient(120deg, #17243b, #111827);
        border: 1px solid #2b3d5b;
        padding: 25px 28px;
        border-radius: 14px;
        margin-bottom: 25px;
    }

    .hero-title {
        font-size: 30px;
        font-weight: 750;
        color: #f8fafc;
    }

    .hero-subtitle {
        color: #9caec6;
        font-size: 14px;
        margin-top: 6px;
    }

    .section-label {
        color: #94a3b8;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.5px;
        margin-bottom: 10px;
    }

    .status-ok {
        color: #34d399;
        font-weight: 650;
    }

    .status-error {
        color: #fb7185;
        font-weight: 650;
    }

    hr {
        border-color: #263247;
    }
</style>
""", unsafe_allow_html=True)


# ==========================================================
# API FUNCTIONS
# ==========================================================

@st.cache_data(ttl=5)
def api_get(endpoint):
    try:
        response = requests.get(
            f"{API_URL}{endpoint}",
            timeout=5
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as exc:
        return {"error": str(exc)}


def api_patch(endpoint, payload):
    try:
        response = requests.patch(
            f"{API_URL}{endpoint}",
            json=payload,
            timeout=5
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as exc:
        return {"error": str(exc)}


def has_error(data):
    if "error" in data:
        st.error(f"API request failed: {data['error']}")
        return True
    return False


def make_chart(fig, height=350):
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=55, b=10),
        font=dict(color="#cbd5e1"),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        hovermode="x unified"
    )

    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(
        gridcolor="#263247",
        zerolinecolor="#263247"
    )

    st.plotly_chart(fig, use_container_width=True)


# ==========================================================
# SIDEBAR
# ==========================================================

with st.sidebar:

    st.markdown("## 🛡️ DB SENTINEL")
    st.caption("DATABASE OBSERVABILITY PLATFORM")

    st.divider()

    page = st.radio(
        "NAVIGATION",
        [
            "System Overview",
            "Performance Analytics",
            "Anomaly Detection",
            "Query Regressions"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    if st.button("↻ Refresh Dashboard", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.caption("Backend: FastAPI")
    st.caption("Database: PostgreSQL")
    st.caption("Storage: SQLite")
    st.caption("Interface: Streamlit")

    st.divider()
    st.caption("DB Sentinel | Version 1.0")


# ==========================================================
# HEADER
# ==========================================================

st.markdown("""
<div class="hero">
    <div class="hero-title">🛡️ DB Sentinel</div>
    <div class="hero-subtitle">
        Database Performance Monitoring &nbsp;·&nbsp;
        Statistical Anomaly Detection &nbsp;·&nbsp;
        Query Regression Analysis
    </div>
</div>
""", unsafe_allow_html=True)

# API health indicator
health = api_get("/health")

if "error" in health:
    st.markdown(
        '<p class="status-error">● API Disconnected</p>',
        unsafe_allow_html=True
    )
else:
    st.markdown(
        '<p class="status-ok">● API Connected</p>',
        unsafe_allow_html=True
    )


# ==========================================================
# SYSTEM OVERVIEW
# ==========================================================

if page == "System Overview":

    st.title("System Overview")
    st.caption("Real-time visibility into your PostgreSQL database.")

    response = api_get("/metrics/latest")

    if not has_error(response):

        metrics = response.get("data")

        if metrics is None:
            st.warning("No metrics available. Start the metrics collector.")

        else:

            st.markdown('<div class="section-label">DATABASE HEALTH</div>',
                        unsafe_allow_html=True)

            st.caption(f"Last collected: {metrics['timestamp']}")

            c1, c2, c3, c4 = st.columns(4)

            c1.metric(
                "Active Connections",
                metrics["total_connections"]
            )

            c2.metric(
                "Active Queries",
                metrics["active_queries"]
            )

            c3.metric(
                "Cache Hit Ratio",
                f"{metrics['cache_hit_ratio']:.2f}%"
            )

            c4.metric(
                "Lock Waits",
                metrics["lock_waits"]
            )

            st.write("")

            c5, c6, c7, c8 = st.columns(4)

            c5.metric("Active Backends", metrics["active_backends"])
            c6.metric("Total Commits", metrics["commits"])
            c7.metric("Total Rollbacks", metrics["rollbacks"])
            c8.metric("Deadlocks", metrics["deadlocks"])

    st.divider()

    st.markdown('<div class="section-label">PERFORMANCE TRENDS</div>',
                unsafe_allow_html=True)

    history_response = api_get("/metrics/history?limit=100")

    if not has_error(history_response):

        history = history_response.get("data", [])

        if history:

            df = pd.DataFrame(history)
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            selected_metric = st.selectbox(
                "Metric to visualize",
                [
                    "total_connections",
                    "active_queries",
                    "active_backends",
                    "cache_hit_ratio",
                    "lock_waits",
                    "commits",
                    "rollbacks",
                    "deadlocks"
                ]
            )

            fig = px.area(
                df,
                x="timestamp",
                y=selected_metric,
                title=selected_metric.replace("_", " ").title()
            )

            make_chart(fig)

        else:
            st.info("No historical metrics found.")


# ==========================================================
# PERFORMANCE ANALYTICS
# ==========================================================

elif page == "Performance Analytics":

    st.title("Performance Analytics")
    st.caption("Explore PostgreSQL performance patterns over time.")

    response = api_get("/metrics/history?limit=200")

    if not has_error(response):

        records = response.get("data", [])

        if records:

            df = pd.DataFrame(records)
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            df = df.sort_values("timestamp")

            elapsed = df["timestamp"].diff().dt.total_seconds()

            df["transactions_per_second"] = (
                df["commits"].diff() + df["rollbacks"].diff()
            ) / elapsed

            df["rollbacks_per_second"] = (
                df["rollbacks"].diff()
            ) / elapsed

            options = {
                "Transactions Per Second": "transactions_per_second",
                "Rollbacks Per Second": "rollbacks_per_second",
                "Cache Hit Ratio": "cache_hit_ratio",
                "Disk Reads": "disk_reads",
                "Deadlocks": "deadlocks",
                "Active Queries": "active_queries",
                "Connections": "total_connections"
            }

            selected = st.selectbox(
                "Select performance metric",
                list(options.keys())
            )

            column = options[selected]

            fig = px.line(
                df,
                x="timestamp",
                y=column,
                title=selected,
                markers=True
            )

            make_chart(fig, 420)

            st.divider()

            st.subheader("Historical Metrics")

            st.dataframe(
                df.sort_values("timestamp", ascending=False),
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No performance data available.")


# ==========================================================
# ANOMALY DETECTION
# ==========================================================

elif page == "Anomaly Detection":

    st.title("Anomaly Detection")
    st.caption("Monitor unusual PostgreSQL behaviour.")

    response = api_get("/anomalies?limit=100")

    if not has_error(response):

        anomalies = response.get("data", [])

        if anomalies:

            df = pd.DataFrame(anomalies)

            total = len(df)
            high = len(df[df["severity"] == "HIGH"])
            medium = len(df[df["severity"] == "MEDIUM"])

            c1, c2, c3 = st.columns(3)

            c1.metric("Total Alerts", total)
            c2.metric("High Severity", high)
            c3.metric("Medium Severity", medium)

            st.divider()

            st.subheader("Detected Anomalies")

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            st.subheader("Alert Management")

            selected_id = st.selectbox(
                "Select anomaly",
                df["id"].tolist()
            )

            new_status = st.selectbox(
                "Set alert status",
                ["OPEN", "ACKNOWLEDGED", "RESOLVED"]
            )

            if st.button("Update Anomaly", type="primary"):

                result = api_patch(
                    f"/anomalies/{selected_id}/status",
                    {"status": new_status}
                )

                if "error" in result:
                    st.error(result["error"])
                else:
                    st.success("Anomaly status updated.")
                    st.cache_data.clear()
                    st.rerun()

        else:
            st.success("No anomaly alerts currently recorded.")
            st.caption(
                "New alerts will appear here when the anomaly detector "
                "identifies unusual database behaviour."
            )


# ==========================================================
# QUERY REGRESSIONS
# ==========================================================

elif page == "Query Regressions":

    st.title("Query Performance Regressions")
    st.caption("Identify SQL queries experiencing performance degradation.")

    response = api_get("/regressions?limit=100")

    if not has_error(response):

        regressions = response.get("data", [])

        if regressions:

            df = pd.DataFrame(regressions)

            high = len(df[df["severity"] == "HIGH"])
            open_count = len(df[df["status"] == "OPEN"])

            c1, c2, c3 = st.columns(3)

            c1.metric("Total Regressions", len(df))
            c2.metric("High Severity", high)
            c3.metric("Open Alerts", open_count)

            st.divider()

            st.subheader("Regression Records")

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            st.divider()

            st.subheader("Regression Investigation")

            selected_id = st.selectbox(
                "Choose regression alert",
                df["id"].tolist()
            )

            selected = df[df["id"] == selected_id].iloc[0]

            a, b, c = st.columns(3)

            a.metric(
                "Current Average",
                f"{selected['current_average_ms']:.3f} ms"
            )

            b.metric(
                "Historical Average",
                f"{selected['baseline_mean_ms']:.3f} ms"
            )

            c.metric(
                "Slowdown",
                f"{selected['slowdown_factor']:.2f}x"
            )

            st.markdown("#### SQL Query")

            st.code(selected["query"], language="sql")

            st.markdown("#### Alert Status")

            new_status = st.selectbox(
                "Update status",
                ["OPEN", "ACKNOWLEDGED", "RESOLVED"]
            )

            if st.button("Update Regression", type="primary"):

                result = api_patch(
                    f"/regressions/{selected_id}/status",
                    {"status": new_status}
                )

                if "error" in result:
                    st.error(result["error"])
                else:
                    st.success("Regression status updated.")
                    st.cache_data.clear()
                    st.rerun()

        else:
            st.success("No query regressions currently recorded.")


# ==========================================================
# FOOTER
# ==========================================================

st.divider()

st.caption(
    "DB Sentinel | Database Performance Monitoring and Anomaly Detection"
)
