import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(
    page_title="DB Sentinel",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ DB Sentinel")
st.subheader("Database Performance Monitoring & Anomaly Detection")

st.markdown("---")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Database Status", "Initializing")
col2.metric("Active Connections", "0")
col3.metric("Average Query Latency", "0 ms")
col4.metric("Detected Anomalies", "0")

st.markdown("### System Overview")

st.info(
    "DB Sentinel is initialized. "
    "PostgreSQL metrics collection will be integrated next."
)

st.markdown("### Project Modules")

modules = pd.DataFrame({
    "Module": [
        "Metrics Collector",
        "Query Analyzer",
        "Anomaly Detection",
        "Recommendation Engine"
    ],
    "Status": [
        "Pending",
        "Pending",
        "Pending",
        "Pending"
    ]
})

st.dataframe(modules, use_container_width=True, hide_index=True)

st.caption("DB Sentinel | Local Development Environment")
