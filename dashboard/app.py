
import requests
import pandas as pd
import streamlit as st
import plotly.express as px

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="DB Sentinel",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = "http://127.0.0.1:8000"

# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown("""
<style>
    .main {
        background-color: #0e1117;
    }

    div[data-testid="stMetric"] {
        background-color: #1c2333;
        border: 1px solid #303b50;
        padding: 18px;
        border-radius: 10px;
    }

    .block-container {
        padding-top: 2rem;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# API HELPERS
# --------------------------------------------------

@st.cache_data(ttl=5)
def get_api_data(endpoint):
    try:
        response = requests.get(
            f"{API_URL}{endpoint}",
            timeout=5
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as exc:
        return {"error": str(exc)}


def display_api_error(data):
    if "error" in data:
        st.error(f"API connection failed: {data['error']}")
        return True
    return False


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("🛡️ DB Sentinel")
st.sidebar.caption("Database Performance Monitoring")

page = st.sidebar.radio(
    "Navigation",
    [
        "System Overview",
        "Performance Analytics",
        "Anomaly Detection",
        "Query Regressions"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Powered by PostgreSQL, FastAPI and Streamlit")


# --------------------------------------------------
# SYSTEM OVERVIEW
# --------------------------------------------------

if page == "System Overview":

    st.title("🛡️ DB Sentinel")
    st.subheader("Database Performance Overview")

    latest_response = get_api_data("/metrics/latest")

    if not display_api_error(latest_response):

        metrics = latest_response.get("data")

        if metrics is None:
            st.warning("No metrics available. Start the PostgreSQL collector.")
        else:
            st.caption(f"Last collected: {metrics['timestamp']}")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Active Connections",
                metrics["total_connections"]
            )

            col2.metric(
                "Active Queries",
                metrics["active_queries"]
            )

            col3.metric(
                "Cache Hit Ratio",
                f"{metrics['cache_hit_ratio']:.2f}%"
            )

            col4.metric(
                "Lock Waits",
                metrics["lock_waits"]
            )

            st.divider()

            col5, col6, col7, col8 = st.columns(4)

            col5.metric("Active Backends", metrics["active_backends"])
            col6.metric("Commits", metrics["commits"])
            col7.metric("Rollbacks", metrics["rollbacks"])
            col8.metric("Deadlocks", metrics["deadlocks"])

    st.divider()

    st.subheader("Recent Performance History")

    history_response = get_api_data("/metrics/history?limit=50")

    if not display_api_error(history_response):

        history = history_response.get("data", [])

        if history:
            df = pd.DataFrame(history)
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            metric_options = [
                "total_connections",
                "active_queries",
                "cache_hit_ratio",
                "lock_waits",
                "commits",
                "rollbacks"
            ]

            selected_metric = st.selectbox(
                "Select metric",
                metric_options
            )

            fig = px.line(
                df,
                x="timestamp",
                y=selected_metric,
                title=f"{selected_metric.replace('_', ' ').title()} Over Time",
                markers=True
            )

            fig.update_layout(
                template="plotly_dark",
                xaxis_title="Time",
                yaxis_title=selected_metric.replace("_", " ").title()
            )

            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No historical metrics available.")


# --------------------------------------------------
# PERFORMANCE ANALYTICS
# --------------------------------------------------

elif page == "Performance Analytics":

    st.title("📈 Performance Analytics")

    response = get_api_data("/metrics/history?limit=100")

    if not display_api_error(response):

        records = response.get("data", [])

        if records:
            df = pd.DataFrame(records)
            df["timestamp"] = pd.to_datetime(df["timestamp"])

            available_metrics = [
                "transactions_per_second",
                "rollbacks",
                "disk_reads",
                "deadlocks",
                "cache_hit_ratio"
            ]

            # Derive interval transaction rate from cumulative counters.
            df["transactions_per_second"] = (
                df["commits"].diff() + df["rollbacks"].diff()
            ) / df["timestamp"].diff().dt.total_seconds()

            selected = st.selectbox(
                "Choose performance metric",
                available_metrics
            )

            fig = px.line(
                df,
                x="timestamp",
                y=selected,
                markers=True,
                title=selected.replace("_", " ").title()
            )

            fig.update_layout(template="plotly_dark")
            st.plotly_chart(fig, use_container_width=True)

            st.subheader("Metrics History")
            st.dataframe(df, use_container_width=True, hide_index=True)

        else:
            st.info("No performance history available.")


# --------------------------------------------------
# ANOMALY DETECTION
# --------------------------------------------------

elif page == "Anomaly Detection":

    st.title("🚨 Anomaly Detection")
    st.caption("Statistical anomalies detected in PostgreSQL metrics")

    response = get_api_data("/anomalies?limit=100")

    if not display_api_error(response):

        anomalies = response.get("data", [])

        if anomalies:
            df = pd.DataFrame(anomalies)

            st.metric("Total Anomaly Alerts", len(df))

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Manage Anomaly Status")

            alert_ids = df["id"].tolist()

            selected_id = st.selectbox(
                "Select alert ID",
                alert_ids
            )

            new_status = st.selectbox(
                "New status",
                ["ACKNOWLEDGED", "RESOLVED", "OPEN"]
            )

            if st.button("Update Anomaly Status"):
                result = requests.patch(
                    f"{API_URL}/anomalies/{selected_id}/status",
                    json={"status": new_status},
                    timeout=5
                )

                if result.ok:
                    st.success("Anomaly status updated successfully.")
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(result.text)

        else:
            st.success("No anomaly alerts currently recorded.")


# --------------------------------------------------
# QUERY REGRESSIONS
# --------------------------------------------------

elif page == "Query Regressions":

    st.title("🐌 Query Performance Regressions")
    st.caption("Identify SQL queries experiencing performance degradation")

    response = get_api_data("/regressions?limit=100")

    if not display_api_error(response):

        regressions = response.get("data", [])

        if regressions:
            df = pd.DataFrame(regressions)

            st.metric("Total Regression Alerts", len(df))

            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Regression Details")

            selected_id = st.selectbox(
                "Select regression alert",
                df["id"].tolist()
            )

            selected = df[df["id"] == selected_id].iloc[0]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Current Average",
                f"{selected['current_average_ms']:.3f} ms"
            )

            col2.metric(
                "Historical Average",
                f"{selected['baseline_mean_ms']:.3f} ms"
            )

            col3.metric(
                "Slowdown",
                f"{selected['slowdown_factor']:.2f}x"
            )

            st.code(selected["query"], language="sql")

            new_status = st.selectbox(
                "Update regression status",
                ["OPEN", "ACKNOWLEDGED", "RESOLVED"]
            )

            if st.button("Update Regression Status"):
                result = requests.patch(
                    f"{API_URL}/regressions/{selected_id}/status",
                    json={"status": new_status},
                    timeout=5
                )

                if result.ok:
                    st.success("Regression status updated successfully.")
                    st.cache_data.clear()
                    st.rerun()
                else:
                    st.error(result.text)

        else:
            st.success("No query regressions currently recorded.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()
st.caption("DB Sentinel | Database Performance Monitoring and Anomaly Detection")
