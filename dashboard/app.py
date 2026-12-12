
import requests
import pandas as pd
import streamlit as st
import plotly.express as px

from streamlit_autorefresh import st_autorefresh

# ==========================================================
# CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="DB Sentinel | Database Observability",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================================
# AUTOMATIC DASHBOARD REFRESH
# ==========================================================

refresh_count = st_autorefresh(
    interval=10_000,  # 10 seconds
    limit=None,
    key="db_sentinel_autorefresh"
)

API_URL = "http://127.0.0.1:8000"

# ==========================================================
# CUSTOM THEME
# ==========================================================

st.markdown("""

<style>
    /* Main application */
    .stApp {
        background-color: var(--background-color);
        color: var(--text-color);
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background-color: var(--secondary-background-color);
        border-right: 1px solid var(--primary-color);
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    /* Layout */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1500px;
    }

    /* Headings */
    h1, h2, h3, h4 {
        color: var(--text-color) !important;
        font-weight: 650 !important;
    }

    /* Metric cards */
    [data-testid="stMetric"] {
        background-color: var(--secondary-background-color);
        border: 1px solid var(--primary-color);
        padding: 18px;
        border-radius: 12px;
    }

    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"] {
        color: var(--text-color) !important;
    }

    /* Containers */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--primary-color) !important;
        border-radius: 12px;
    }

    /* Buttons */
    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
    }

    /* Hero section */
    .hero {
        background: var(--secondary-background-color);
        border: 1px solid var(--primary-color);
        padding: 25px 28px;
        border-radius: 14px;
        margin-bottom: 25px;
    }

    .hero-title {
        font-size: 30px;
        font-weight: 750;
        color: var(--text-color);
    }

    .hero-subtitle {
        color: var(--text-color);
        opacity: 0.75;
        font-size: 14px;
        margin-top: 6px;
    }

    /* Section labels */
    .section-label {
        color: var(--text-color);
        opacity: 0.7;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.5px;
        margin-bottom: 10px;
    }

    /* Status indicators */
    .status-ok {
        color: #059669;
        font-weight: 650;
    }

    .status-error {
        color: #dc2626;
        font-weight: 650;
    }

    hr {
        border-color: var(--primary-color);
        opacity: 0.35;
    }


    /* ==========================================
    TABLES AND DATAFRAMES
    ========================================== */

    /* Table and dataframe containers */

    [data-testid="stDataFrame"],
    [data-testid="stTable"] {
    border: 1px solid var(--primary-color);
    border-radius: 10px;
    overflow: hidden;
    }

    /* Table wrapper */

    [data-testid="stDataFrame"] > div,
    [data-testid="stTable"] > div {
    border-radius: 10px;
    }

    /* Dataframe toolbar */
    
    [data-testid="stDataFrame"] button {
    color: var(--text-color);
    }


    /* ==========================================
    BUTTONS
    ========================================== */

    /* General buttons */

    .stButton > button {
    background-color: var(--secondary-background-color);
    color: var(--text-color) !important;
    border: 1px solid var(--primary-color);
    border-radius: 8px;
    font-weight: 600;
    transition: all 0.2s ease;
    }

    /* Button hover */

    .stButton > button:hover {
    border-color: var(--primary-color);
    filter: brightness(0.94);
    }

    /* Primary buttons */

    .stButton > button[kind="primary"] {
    background-color: var(--primary-color);
    color: white !important;
    border: 1px solid var(--primary-color);
    }


    /* Primary button hover */

    .stButton > button[kind="primary"]:hover {
    filter: brightness(1.12);
    }

    /* Keyboard focus */

    .stButton > button:focus-visible {
    outline: 2px solid var(--primary-color);
    outline-offset: 3px;
    }

    
    /* ==========================================
   SIDEBAR NAVIGATION
   ========================================== */

    /* Navigation labels */

    [data-testid="stSidebar"] [data-testid="stRadio"] label {
        color: var(--text-color) !important;
        border-radius: 8px;
        padding: 7px 10px;
        transition: background-color 0.2s ease;
    }

    /* Navigation hover */

    [data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
        background-color: var(--background-color);
    }

    /* Selected navigation item */

    [data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
        background-color: color-mix(
            in srgb,
            var(--primary-color) 14%,
            var(--secondary-background-color)
        );
        font-weight: 700;
    }

    /* Radio indicator */

    [data-testid="stSidebar"] [data-testid="stRadio"] input {
        accent-color: var(--primary-color);
    }

    /* Sidebar captions */

    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: var(--text-color);
        opacity: 0.75;
    }

    /* ==========================================
   SELECTBOXES AND INPUTS
   ========================================== */

    .stSelectbox label,
    .stTextInput label,
    .stRadio label {
        color: var(--text-color) !important;
    }

    [data-baseweb="select"] > div {
        background-color: var(--secondary-background-color);
        border-color: var(--primary-color);
        color: var(--text-color);
    }

    /* Input focus */

    [data-baseweb="select"]:focus-within {
        outline: 2px solid var(--primary-color);
        outline-offset: 2px;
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

    # Detect the configured Streamlit theme
    theme = st.get_option("theme.base")

    if theme == "light":
        plotly_template = "plotly_white"
        grid_color = "#e5e7eb"
    else:
        plotly_template = "plotly_dark"
        grid_color = "#263247"

    fig.update_layout(
        template=plotly_template,
        height=height,
        margin=dict(l=10, r=10, t=55, b=10),
        hovermode="x unified"
    )

    fig.update_xaxes(showgrid=False)

    fig.update_yaxes(
        gridcolor=grid_color,
        zerolinecolor=grid_color
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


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


# ==========================================================
# HEADER
# ==========================================================

st.markdown(
    """
    <div class="hero">
        <div class="hero-title">🛡️ DB Sentinel</div>
        <div class="hero-subtitle">
            Database Performance Monitoring
            &nbsp;·&nbsp;
            Statistical Anomaly Detection
            &nbsp;·&nbsp;
            Query Regression Analysis
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# API health indicator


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
            recovered_count = len(df[df["status"] == "RECOVERED"])

            c1, c2, c3, c4 = st.columns(4)

            c1.metric("Total Incidents", len(df))
            c2.metric("High Severity", high)
            c3.metric("Open Alerts", open_count)
            c4.metric("Recovered", recovered_count)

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
