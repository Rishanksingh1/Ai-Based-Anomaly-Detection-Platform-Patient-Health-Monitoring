"""Streamlit dashboard. Reads from the Flask API, falls back to the CSV file."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from common import config

st.set_page_config(page_title="Patient Health Monitoring", page_icon="🩺", layout="wide")
st.markdown(
    """
    <style>
    :root {
        --primary-color: #167f86;
    }
    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(ellipse at 92% 3%, rgba(80, 177, 174, .13), transparent 34%),
            linear-gradient(135deg, #eaf3f4 0%, #f4f7fb 52%, #eaf0f6 100%);
    }
    header[data-testid="stHeader"] {
        background: transparent;
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #e7f2f3 0%, #f0f5f8 100%);
        border-right: 1px solid #d2e2e5;
    }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
        color: #53647a;
    }
    .block-container {
        max-width: 1650px;
        padding-top: 1.5rem;
        padding-bottom: 3rem;
    }
    .page-hero {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 20px;
        padding: 24px 28px;
        margin: 0 0 22px;
        border: 1px solid rgba(255,255,255,.2);
        border-radius: 22px;
        color: #f7ffff;
        background: linear-gradient(115deg, #173b52 0%, #176d75 68%, #258f8d 100%);
        box-shadow: 0 14px 32px rgba(24, 76, 91, .18);
    }
    .hero-kicker {
        color: #a9e3df;
        font-size: 11px;
        font-weight: 750;
        letter-spacing: .14em;
        text-transform: uppercase;
        margin-bottom: 5px;
    }
    .hero-title {
        color: white;
        font-size: clamp(24px, 3vw, 36px);
        font-weight: 750;
        line-height: 1.15;
    }
    .hero-caption {
        color: #d3e6e9;
        font-size: 13px;
        margin-top: 8px;
    }
    .hero-badge {
        flex: 0 0 auto;
        padding: 8px 13px;
        border: 1px solid rgba(217, 245, 242, .28);
        border-radius: 999px;
        color: #dcf4f1;
        background: rgba(224, 255, 251, .1);
        font-size: 12px;
        font-weight: 700;
    }
    .section-heading {
        display: flex;
        align-items: center;
        gap: 10px;
        margin: 24px 0 12px;
        color: #233e50;
        font-size: 21px;
        font-weight: 700;
        line-height: 1.3;
    }
    .section-pill {
        padding: 5px 10px;
        border: 1px solid #cfe4e2;
        border-radius: 999px;
        color: #287c7d;
        background: #e8f4f2;
        font-size: 11px;
        font-weight: 650;
    }
    .brand-card {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 14px;
        margin: 4px 0 22px;
        border: 1px solid #d2e2e5;
        border-radius: 16px;
        background: rgba(255, 255, 255, 0.84);
        box-shadow: 0 5px 16px rgba(34, 79, 91, .06);
    }
    .brand-icon {
        display: grid;
        place-items: center;
        width: 42px;
        height: 42px;
        border-radius: 13px;
        color: white;
        background: linear-gradient(145deg, #277b9a, #2ca6a0);
        font-size: 22px;
    }
    .brand-name { color: #172b4d; font-weight: 750; font-size: 15px; }
    .brand-subtitle { color: #73839a; font-size: 11px; margin-top: 2px; }
    [data-testid="stBaseButton-primary"] {
        border: 0;
        color: #ffffff !important;
        background: linear-gradient(100deg, #167f86, #269b97);
        box-shadow: 0 5px 14px rgba(22, 127, 134, .2);
    }
    [data-testid="stBaseButton-primary"] * {
        color: #ffffff !important;
    }
    [data-testid="stBaseButton-primary"]:hover {
        border: 0;
        color: #ffffff !important;
        background: linear-gradient(100deg, #126c73, #208983);
        box-shadow: 0 7px 18px rgba(22, 127, 134, .27);
    }
    [data-testid="stCheckbox"] input,
    [data-baseweb="slider"] input {
        accent-color: #167f86;
    }
    [data-baseweb="slider"] [role="slider"] {
        background: #167f86 !important;
        border-color: #167f86 !important;
    }
    [data-testid="stMetric"] {
        background: rgba(255, 255, 255, .94);
        border: 1px solid #dce8eb;
        border-top: 3px solid #69b9b2;
        border-radius: 15px;
        padding: 14px 18px;
        box-shadow: 0 7px 20px rgba(30, 65, 80, .07);
    }
    [data-testid="stMetricLabel"] {
        color: #607487;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 18px;
        border-color: #dce8eb;
        background: rgba(255, 255, 255, .76);
        box-shadow: 0 7px 20px rgba(30, 65, 80, .045);
    }
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="page-hero">
      <div>
        <div class="hero-kicker">PulseWatch · Live care overview</div>
        <div class="hero-title">Patient Health Monitoring</div>
        <div class="hero-caption">Synthetic-data demonstration · Not a medical device or for clinical use</div>
      </div>
      <div class="hero-badge">● &nbsp; DEMO</div>
    </div>
    """,
    unsafe_allow_html=True,
)


def load_data(limit=1000):
    try:
        r = requests.get(f"{config.API_URL}/vitals/history", params={"limit": limit}, timeout=2)
        r.raise_for_status()
        return pd.DataFrame(r.json()), "Flask API"
    except Exception:
        if config.LIVE_CSV.exists() and config.LIVE_CSV.stat().st_size > 0:
            return pd.read_csv(config.LIVE_CSV).tail(limit), "CSV file"
        return pd.DataFrame(), "none"


with st.sidebar:
    st.markdown(
        """
        <div class="brand-card">
          <div class="brand-icon">+</div>
          <div><div class="brand-name">PulseWatch</div>
          <div class="brand-subtitle">Patient monitoring demo</div></div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("#### Dashboard controls")
    refresh = st.button(
        "Refresh readings",
        type="primary",
        help="Reload the latest patient readings.",
        width="stretch",
    )
    window = st.slider("History window", 50, 1000, 300, 50, help="Number of most recent readings to load.")
    highlight_alerts = st.checkbox("Highlight alert readings", value=True)

if refresh:
    st.rerun()

df, source = load_data(window)
if df.empty:
    st.info("No data yet. Start the producer + consumer, or run `python scripts/offline_demo.py`.")
else:
    df["is_alert"] = df["is_alert"].astype(str) == "True"
    df["reasons"] = df["reasons"].fillna("")
    patients = sorted(df["patient_id"].unique())
    with st.sidebar:
        pid = st.selectbox("Patient", ["All"] + [int(p) for p in patients])
        severity_filter = st.selectbox(
            "Recent-alert severity",
            ["All severities", "critical", "warning", "watch"],
        )
        st.markdown(
            f'<div class="brand-subtitle">● &nbsp; Data source: {source}</div>',
            unsafe_allow_html=True,
        )
    view = df if pid == "All" else df[df["patient_id"] == pid]
    with st.sidebar:
        st.divider()
        st.markdown("#### Export")
        st.download_button(
            "Download selected readings",
            data=view.to_csv(index=False).encode("utf-8"),
            file_name="patient_readings.csv",
            mime="text/csv",
            width="stretch",
        )

    st.markdown('<div class="section-heading">Monitoring summary</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    c1.metric("Readings", f"{len(view):,}")
    c2.metric("Alerts", int(view["is_alert"].sum()))
    c3, c4 = st.columns(2)
    c3.metric("Critical", int((view["severity"] == "critical").sum()))
    c4.metric("Alert rate", f"{100 * view['is_alert'].mean():.1f}%")

    latest = view.iloc[-1]
    st.markdown(
        f'<div class="section-heading">Latest vitals '
        f'<span class="section-pill">Patient {int(latest["patient_id"])}</span></div>',
        unsafe_allow_html=True,
    )
    a, b = st.columns(2)
    a.metric("Heart rate", f"{int(latest['heart_rate'])} bpm")
    b.metric("Oxygen saturation", f"{int(latest['spo2'])}%")
    c, d = st.columns(2)
    c.metric("Temperature", f"{float(latest['temperature']):.1f} °C")
    d.metric("Systolic pressure", f"{int(latest['blood_pressure'])} mmHg")
    if latest["is_alert"]:
        st.error(f"⚠ {str(latest['severity']).upper()}: {latest['reasons']}")
    else:
        st.success("Vitals within expected range")

    view = view.copy()
    view["reading_number"] = view.groupby("patient_id").cumcount() + 1
    cols = st.columns(2)
    chart_specs = [
        ("heart_rate", "Heart rate", "bpm"),
        ("spo2", "SpO₂", "%"),
        ("temperature", "Temperature", "°C"),
        ("blood_pressure", "Blood pressure", "mmHg"),
    ]
    for i, (col, label, unit) in enumerate(chart_specs):
        fig = px.line(
            view, x="reading_number", y=col,
            color="patient_id" if pid == "All" else None,
            title=label,
            labels={"reading_number": "Reading number", col: unit, "patient_id": "Patient"},
            color_discrete_sequence=["#247BA0", "#2A9D8F", "#E9C46A", "#7A77B9", "#F4A261"],
        )
        alerts = view[view["is_alert"]]
        if highlight_alerts:
            fig.add_scatter(
                x=alerts["reading_number"], y=alerts[col], mode="markers",
                name="Alert", showlegend=False,
                marker=dict(color="#d99a2b", size=8, line=dict(color="white", width=1)),
                hovertemplate="Alert<br>Reading %{x}<br>" + label + ": %{y}<extra></extra>",
            )
        fig.update_layout(
            height=330,
            margin=dict(l=20, r=20, t=55, b=35),
            title=dict(x=0.02, xanchor="left", font=dict(size=17)),
            hovermode="x unified",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#334155"),
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02,
                xanchor="left", x=0, title_text="",
            ),
        )
        fig.update_xaxes(showgrid=False, zeroline=False)
        fig.update_yaxes(gridcolor="#E9EDF2", zeroline=False)
        if i > 0 or pid != "All":
            fig.update_layout(showlegend=False)
        with cols[i % 2].container(border=True):
            st.plotly_chart(fig, width="stretch", config={"displaylogo": False})

    st.markdown('<div class="section-heading">Recent alerts</div>', unsafe_allow_html=True)
    alert_rows = view[view["is_alert"]]
    if severity_filter != "All severities":
        alert_rows = alert_rows[alert_rows["severity"] == severity_filter]
    alert_rows = alert_rows.tail(25).iloc[::-1]
    if alert_rows.empty:
        st.info("No alerts match the selected patient and severity.")
    else:
        alert_rows = alert_rows[
            ["timestamp", "patient_id", "severity", "reasons", "heart_rate", "spo2", "temperature", "blood_pressure"]
        ]
        st.dataframe(alert_rows, width="stretch", hide_index=True)
