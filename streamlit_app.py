"""
streamlit_app.py  –  AIoT Real-time Dashboard
===============================================
Reads from aiotdb.db  →  sensors table.
Displays:
  • 4 KPI metric cards  (latest temp, humidity, total readings, last seen)
  • Raw data table      (last 50 rows)
  • Temperature chart   (line – last 50 readings)
  • Humidity chart      (line – last 50 readings)

Run:  streamlit run streamlit_app.py
"""

import sqlite3
import time
from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

# ── Config ──────────────────────────────────────────────────────
DB_VIRTUAL    = "aiot.db"
DB_REAL       = "aiotdb.db"
REFRESH_MS    = 2000       # fixed 2-second auto-refresh (milliseconds)
MAX_ROWS      = 50
# ───────────────────────────────────────────────────────────────


# ── Page setup ──────────────────────────────────────────────────
st.set_page_config(
    page_title="AIoT Dashboard",
    page_icon="🌡️",
    layout="wide",
)

# ── Custom CSS (dark premium look) ──────────────────────────────
st.markdown("""
<style>
    /* Main background */
    .stApp { background-color: #0f172a; color: #f8fafc; }
    /* Sidebar */
    section[data-testid="stSidebar"] { background-color: #1e293b; }
    /* Metric cards */
    div[data-testid="stMetric"] {
        background: #1e293b;
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 1rem 1.5rem;
    }
    div[data-testid="stMetricValue"] { font-size: 2.4rem !important; font-weight: 800; }
    /* Shrink Last Seen value so full datetime (to second) fits */
    div[data-testid="stMetric"]:nth-child(4) div[data-testid="stMetricValue"] {
        font-size: 0.82rem !important;
        font-weight: 600;
        letter-spacing: 0.01em;
        line-height: 1.4;
        word-break: break-all;
    }
    /* Dataframe */
    div[data-testid="stDataFrame"] > div { background: #1e293b !important; }
    /* Reduce top padding */
    .block-container { padding-top: 1.5rem !important; }
    /* Quick-preset buttons */
    div[data-testid="stHorizontalBlock"] button {
        width: 100%;
        font-size: 0.82rem;
    }
</style>
""", unsafe_allow_html=True)


# ── DB helpers ──────────────────────────────────────────────────
def load_data(db_path: str, table: str, ts_col: str) -> pd.DataFrame:
    """Load the latest MAX_ROWS rows from specified db and table."""
    try:
        conn = sqlite3.connect(db_path)
        df = pd.read_sql_query(
            f"SELECT * FROM {table} ORDER BY id DESC LIMIT {MAX_ROWS}",
            conn,
            parse_dates=[ts_col]
        )
        conn.close()
        return df.sort_values("id")   # oldest first for charts
    except Exception as exc:
        st.error(f"DB error: {exc}")
        return pd.DataFrame()


def count_total(db_path: str, table: str) -> int:
    """Return the total number of rows ever inserted."""
    try:
        conn = sqlite3.connect(db_path)
        n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        conn.close()
        return n
    except Exception:
        return 0


def clear_db(db_path: str, table: str) -> bool:
    """Clear all records from table and reset auto-increment ID."""
    try:
        conn = sqlite3.connect(db_path)
        conn.execute(f"DELETE FROM {table}")
        # Reset auto_increment counter so the next ID starts at 1
        conn.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")
        conn.commit()
        conn.close()
        return True
    except Exception as exc:
        st.error(f"Error clearing DB: {exc}")
        return False


# ── Sidebar ──────────────────────────────────────────────────────
# Initialise session_state for refresh rate (persists across reruns)
if "refresh_rate" not in st.session_state:
    st.session_state.refresh_rate = REFRESH_MS // 1000

with st.sidebar:
    st.markdown("### ⚙️ 控制面板")

    auto_refresh = st.toggle("🔄 Auto-refresh", value=True)

    st.markdown("**Refresh interval (s)**")

    # ── Quick preset buttons ─────────────────────────────────────
    b1, b2, b3 = st.columns(3)
    if b1.button("⚡ 2s",  use_container_width=True):
        st.session_state.refresh_rate = 2
    if b2.button("🕙 10s", use_container_width=True):
        st.session_state.refresh_rate = 10
    if b3.button("🕐 60s", use_container_width=True):
        st.session_state.refresh_rate = 60

    # ── Slider (reads & writes session_state via key=) ────────────
    col_sl, col_num = st.columns([3, 1])
    with col_sl:
        st.slider(
            "Interval slider", 1, 120,
            key="refresh_rate",          # ← binds directly to session_state
            label_visibility="collapsed"
        )
    with col_num:
        # number_input doesn't support key= binding to an existing state easily,
        # so we read the current value and sync manually on change
        typed = st.number_input(
            "Interval input",
            min_value=1, max_value=120,
            value=st.session_state.refresh_rate,
            step=1,
            label_visibility="collapsed"
        )
        if typed != st.session_state.refresh_rate:
            st.session_state.refresh_rate = typed
            st.rerun()

    refresh_rate = st.session_state.refresh_rate
    st.caption(f"⏱ 目前更新頻率：**{refresh_rate} 秒**")

    st.markdown("---")
    st.markdown("### ℹ️ About")
    st.markdown("""
**AIoT Local Demo**

| Component | Details |
|-----------|---------|
| Simulator | `esp32_sim.py` |
| APIs | Port 5000 (Real) / Port 5001 (Virtual) |
| Virtual DB| `aiot.db` (Table: `sensor`) |
| Real DB  | `aiotreal.db` (Table: `sensors`) |
""")
    if st.button("🔄 Refresh now", use_container_width=True):
        st.rerun()

    st.markdown("---")
    
    # ── Data Management ──────────────────────────────────────────
    st.markdown("### 🗄️ 資料庫管理")
    st.caption("請在各自分頁內進行資料庫清理。")

    st.markdown("---")
    st.caption("Auto-refreshes every few seconds.")


# ── Dashboard Reusable Renderer ─────────────────────────────────
def render_dashboard(db_path: str, table: str, ts_col: str, title: str):
    st.caption(f"Database: `{db_path}`  |  Table: `{table}`  |  Showing last {MAX_ROWS} readings")
    
    col_btn, _ = st.columns([1, 4])
    with col_btn:
        if st.button(f"🗑️ 清除 {title} 數據", key=f"clear_{table}", use_container_width=True):
            if clear_db(db_path, table):
                st.success(f"{title}資料庫已清空！")
                time.sleep(1)
                st.rerun()
                
    st.divider()

    df = load_data(db_path, table, ts_col)

    # ── KPI Metrics ─────────────────────────────────────────────────
    k1, k2 = st.columns(2)
    k3, k4 = st.columns(2)

    total_count = count_total(db_path, table)

    if df.empty:
        k1.metric("🌡️ Latest Temp", "— °C")
        k2.metric("💧 Latest Humidity", "—%")
        k3.metric("📊 Total Readings", total_count)
        k4.metric("🕒 Last Seen", "No data yet")
    else:
        latest = df.iloc[-1]
        k1.metric("🌡️ Latest Temp",     f"{latest['temp']:.1f} °C")
        k2.metric("💧 Latest Humidity", f"{latest['humidity']:.1f} %")
        k3.metric("📊 Total Readings",  total_count)
        raw_ts = str(latest.get(ts_col, ""))[:19]
        try:
            utc_dt  = datetime.strptime(raw_ts, "%Y-%m-%d %H:%M:%S")
            tw_dt   = utc_dt + timedelta(hours=8)
            last_ts = tw_dt.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            last_ts = raw_ts
        k4.metric("🕒 Last Seen (GMT+8)", last_ts)

    st.divider()

    # ── Charts ──────────────────────────────────────────────────────
    if not df.empty:
        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("🌡️ Temperature (°C)")
            chart_df = df[["id", "temp"]].set_index("id")
            st.line_chart(chart_df, color="#fb7185", use_container_width=True)

        with col_right:
            st.subheader("💧 Humidity (%)")
            chart_df2 = df[["id", "humidity"]].set_index("id")
            st.line_chart(chart_df2, color="#38bdf8", use_container_width=True)
    else:
        st.info(f"⏳ Waiting for {title} sensor data…")

    st.divider()

    # ── Data table ──────────────────────────────────────────────────
    st.subheader("📋 Recent Sensor Readings")
    if not df.empty:
        # only display columns that exist in the dataframe
        cols_to_display = [c for c in ["id", ts_col, "temp", "humidity", "device_id", "wifi_ssid", "wifi_rssi", "ip_address", "uptime_s"] if c in df.columns]
        display_df = df[cols_to_display].copy()
        display_df = display_df.sort_values("id", ascending=False).reset_index(drop=True)
        st.dataframe(display_df, use_container_width=True, height=400)
    else:
        st.dataframe(pd.DataFrame(), use_container_width=True)


# ── Header ──────────────────────────────────────────────────────
st.title("🚀 AIoT DHT11 · ESP32 Dashboard")

tab_virtual, tab_real = st.tabs(["🎮 虛擬數據 (Virtual ESP32)", "📡 真實數據 (Real ESP32)"])

with tab_virtual:
    render_dashboard(DB_VIRTUAL, "sensor", "time", "Virtual Data")

with tab_real:
    render_dashboard(DB_REAL, "sensors", "timestamp", "Real Data")

# ── Auto-refresh (JavaScript timer – no Python sleep, no drift) ──
# Placed at bottom so UI renders fully before counting 2 s
if auto_refresh:
    st_autorefresh(interval=REFRESH_MS, key="aiot_autorefresh")
