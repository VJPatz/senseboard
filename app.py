from __future__ import annotations

import io
import json as _json
import os
import time
from datetime import datetime
from typing import Optional

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import streamlit as st

from config import (
    DEFAULT_SENSORS, DEFAULT_WINDOW, DEFAULT_UPDATE_RATE,
    CHART_BG, CHART_GRID, CHART_TEXT, PLOTLY_TEMPLATE,
    ANOMALY_LOG_LIMIT, MAX_ALERT_DISPLAY, COLS_PER_ROW, FORECAST_STEPS,
)
from sensor_registry import SENSOR_REGISTRY, CATEGORIES, sensors_by_category
from simulator import SimulationEngine
from ml_engine import (
    AnomalyDetector, CorrelationEngine, TrendForecaster,
    compute_stats, zscore_alert,
)
from mqtt_client import ESP32_SKETCH_TEMPLATE

__version__ = "1.0.0"

def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},{alpha})"


st.set_page_config(
    page_title="SenseBoard",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "Get Help":     "https://github.com/senseboard/senseboard",
        "Report a bug": "https://github.com/senseboard/senseboard/issues",
        "About":        f"SenseBoard v{__version__} — Universal IoT Sensor Platform — MIT License",
    },
)

st.markdown("""
<style>
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.main { background: #0b0e18; }
.metric-card {
  background: #141828; border: 1px solid #1e2235; border-radius: 12px;
  padding: 16px 18px 14px; margin-bottom: 10px; position: relative; overflow: hidden;
}
.metric-card::before {
  content: ''; position: absolute; top: 0; left: 0;
  width: 3px; height: 100%; background: var(--accent, #6366f1); border-radius: 3px 0 0 3px;
}
.metric-label  { font-size: 10px; letter-spacing: 1.8px; text-transform: uppercase; color: #4b5563; margin-bottom: 6px; }
.metric-value  { font-size: 28px; font-weight: 700; color: #f1f5f9; line-height: 1; }
.metric-unit   { font-size: 13px; color: #6b7280; margin-left: 3px; }
.metric-delta  { font-size: 11px; margin-top: 5px; color: #6b7280; }
.metric-status { font-size: 10px; font-weight: 600; letter-spacing: 1px; margin-top: 3px; }
.s-ok    { color: #34d399; }
.s-warn  { color: #fbbf24; }
.s-alert { color: #f87171; }
.s-idle  { color: #374151; }
.alert-box { border-radius: 8px; padding: 9px 14px; margin: 4px 0; font-size: 13px; font-weight: 500; }
.alert-critical { background: #200f0f; border: 1px solid #ef4444; color: #fca5a5; }
.alert-warn     { background: #1e1700; border: 1px solid #ca8a04; color: #fde68a; }
.alert-ok       { background: #0c1a12; border: 1px solid #16a34a; color: #86efac; }
.alert-info     { background: #0d1224; border: 1px solid #3b82f6; color: #93c5fd; }
.sec { font-size: 10px; letter-spacing: 2.5px; text-transform: uppercase;
       color: #374151; border-bottom: 1px solid #1e2235; padding-bottom: 5px; margin: 24px 0 12px 0; }
.trend-up   { color: #f87171; font-weight: 600; }
.trend-down { color: #34d399; font-weight: 600; }
.trend-flat { color: #6b7280; font-weight: 600; }
.ml-high { background: #2d0f0f; color: #f87171; border: 1px solid #7f1d1d;
           display:inline-block; font-size:10px; font-weight:600; letter-spacing:1px;
           padding:2px 8px; border-radius:20px; margin-right:5px; }
.ml-med  { background: #1e1800; color: #fbbf24; border: 1px solid #78350f;
           display:inline-block; font-size:10px; font-weight:600; letter-spacing:1px;
           padding:2px 8px; border-radius:20px; margin-right:5px; }
.ml-low  { background: #0c1a12; color: #34d399; border: 1px solid #064e3b;
           display:inline-block; font-size:10px; font-weight:600; letter-spacing:1px;
           padding:2px 8px; border-radius:20px; margin-right:5px; }
#MainMenu, footer, .stDeployButton { display: none !important; }
</style>
""", unsafe_allow_html=True)


def _init():
    if "engine"      not in st.session_state: st.session_state.engine      = SimulationEngine(DEFAULT_SENSORS, DEFAULT_WINDOW)
    if "detector"    not in st.session_state: st.session_state.detector    = AnomalyDetector()
    if "corr_engine" not in st.session_state: st.session_state.corr_engine = CorrelationEngine()
    if "forecaster"  not in st.session_state: st.session_state.forecaster  = TrendForecaster()
    if "running"     not in st.session_state: st.session_state.running     = False
    if "tick"        not in st.session_state: st.session_state.tick        = 0
    if "anomaly_log" not in st.session_state: st.session_state.anomaly_log = []
    if "active_sensors" not in st.session_state: st.session_state.active_sensors = list(DEFAULT_SENSORS)
    if "update_rate" not in st.session_state: st.session_state.update_rate = DEFAULT_UPDATE_RATE
    if "data_source" not in st.session_state: st.session_state.data_source = "Simulator"
    if "thresholds"  not in st.session_state: st.session_state.thresholds  = {}

_init()
eng        = st.session_state.engine
det        = st.session_state.detector
corr_eng   = st.session_state.corr_engine
forecaster = st.session_state.forecaster


def _get_thr(sensor: str, key: str) -> Optional[float]:
    v = st.session_state.thresholds.get(sensor, {}).get(key)
    return v if v is not None else getattr(SENSOR_REGISTRY[sensor], key, None)

def _set_thr(sensor: str, key: str, val: float):
    st.session_state.thresholds.setdefault(sensor, {})[key] = val

def get_status(val: float, name: str) -> str:
    al = _get_thr(name, "alert_low");  ah = _get_thr(name, "alert_high")
    wl = _get_thr(name, "warn_low");   wh = _get_thr(name, "warn_high")
    if (al is not None and val <= al) or (ah is not None and val >= ah): return "ALERT"
    if (wl is not None and val <= wl) or (wh is not None and val >= wh): return "WARN"
    return "OK"


def build_timeseries(sensors: list[str]) -> go.Figure:
    n    = len(sensors)
    cols = min(n, 2)
    rows = (n + cols - 1) // cols
    fig  = make_subplots(rows=rows, cols=cols,
                         subplot_titles=(sensors + [""] * (rows * cols - n)),
                         vertical_spacing=0.12, horizontal_spacing=0.06)
    for idx, name in enumerate(sensors):
        r, c  = idx // cols + 1, idx % cols + 1
        spec  = SENSOR_REGISTRY[name]
        vals, times = eng.states[name].as_series()
        if not vals: continue
        fig.add_trace(go.Scatter(
            x=times, y=vals, mode="lines", name=name,
            line=dict(color=spec.color, width=1.8),
            fill="tozeroy", fillcolor=_rgba(spec.color, 0.08), showlegend=False,
            hovertemplate=f"<b>{name}</b>: %{{y:.2f}} {spec.symbol}<extra></extra>",
        ), row=r, col=c)
        for thr_key, label, color, alpha in [("warn_high", "warn", "#fbbf24", 0.5), ("alert_high", "alert", "#ef4444", 0.5)]:
            thr = _get_thr(name, thr_key)
            if thr is not None:
                fig.add_hline(y=thr, line_dash="dash", line_color=_rgba(color, alpha), line_width=1,
                              row=r, col=c, annotation_text=label,
                              annotation_font_color=color, annotation_font_size=9)
    fig.update_layout(height=max(280 * rows, 300), paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
                      font=dict(color=CHART_TEXT, family="Inter", size=11),
                      margin=dict(l=0, r=0, t=36, b=0), template=PLOTLY_TEMPLATE)
    fig.update_xaxes(showgrid=True, gridcolor=CHART_GRID, zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor=CHART_GRID, zeroline=False)
    for ann in fig.layout.annotations: ann.font.color = CHART_TEXT; ann.font.size = 11
    return fig


def build_anomaly_bars(scores: dict[str, float]) -> go.Figure:
    names  = list(scores.keys())
    vals   = list(scores.values())
    colors = ["#ef4444" if v > 0.7 else ("#fbbf24" if v > 0.4 else "#34d399") for v in vals]
    fig = go.Figure(go.Bar(x=vals, y=names, orientation="h", marker_color=colors,
                           text=[f"{v:.3f}" for v in vals], textposition="outside",
                           hovertemplate="<b>%{y}</b>: %{x:.4f}<extra></extra>"))
    fig.update_layout(xaxis=dict(range=[0, 1.15], showgrid=True, gridcolor=CHART_GRID, title="Anomaly Score"),
                      yaxis=dict(autorange="reversed"), paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
                      font=dict(color=CHART_TEXT, family="Inter", size=11),
                      margin=dict(l=10, r=50, t=10, b=10), height=max(55 * len(names), 160), showlegend=False)
    return fig


@st.cache_data(ttl=2, show_spinner=False)
def _cached_corr(data_json: str):
    data   = _json.loads(data_json)
    engine = CorrelationEngine()
    return engine.compute_matrix(data), engine.top_pairs(data, top_n=10)


def build_corr_heatmap(data: dict[str, list[float]]) -> Optional[go.Figure]:
    trimmed = {k: v[-100:] for k, v in data.items() if len(v) >= 20}
    if len(trimmed) < 2: return None
    try:
        (mat, names), _ = _cached_corr(_json.dumps(trimmed))
    except Exception:
        return None
    fig = px.imshow(mat, x=names, y=names, color_continuous_scale="RdBu",
                    zmin=-1, zmax=1, text_auto=".2f", aspect="auto")
    fig.update_layout(paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
                      font=dict(color=CHART_TEXT, family="Inter", size=10),
                      margin=dict(l=0, r=0, t=10, b=0),
                      coloraxis_colorbar=dict(thickness=10, len=0.9), height=320)
    return fig


def build_forecast_fig(name: str):
    vals, times = eng.states[name].as_series()
    if not vals: return None
    fc = forecaster.forecast(vals, steps=FORECAST_STEPS)
    if fc is None: return None
    spec = SENSOR_REGISTRY[name]
    dt   = (times[-1] - times[-2]).total_seconds() if len(times) >= 2 else 1.0
    fut  = [times[-1].__class__.fromtimestamp(times[-1].timestamp() + dt * (i + 1)) for i in range(FORECAST_STEPS)]
    fig  = go.Figure()
    fig.add_trace(go.Scatter(x=times, y=vals, mode="lines", name="History", line=dict(color=spec.color, width=1.8)))
    fig.add_trace(go.Scatter(x=fut + fut[::-1], y=fc.upper + fc.lower[::-1],
                             fill="toself", fillcolor=_rgba(spec.color, 0.13),
                             line=dict(color="rgba(0,0,0,0)"), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=fut, y=fc.steps, mode="lines", name="Forecast",
                             line=dict(color=spec.color, width=2, dash="dot")))
    fig.add_vline(x=times[-1], line_dash="dash", line_color="#374151", line_width=1,
                  annotation_text="now", annotation_font_color=CHART_TEXT)
    fig.update_layout(paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
                      font=dict(color=CHART_TEXT, family="Inter", size=11),
                      margin=dict(l=0, r=0, t=10, b=0), height=300,
                      legend=dict(font=dict(size=10)),
                      xaxis=dict(showgrid=True, gridcolor=CHART_GRID),
                      yaxis=dict(showgrid=True, gridcolor=CHART_GRID, title=f"{name} ({spec.unit})"),
                      template=PLOTLY_TEMPLATE)
    return fig, fc


def build_distribution(name: str) -> Optional[go.Figure]:
    vals, _ = eng.states[name].as_series()
    if len(vals) < 10: return None
    spec     = SENSOR_REGISTRY[name]
    arr      = np.array(vals)
    mu, sigma = arr.mean(), arr.std()
    fig = go.Figure()
    fig.add_trace(go.Histogram(x=vals, nbinsx=30, marker_color=spec.color, opacity=0.75, name=name))
    if sigma > 1e-9 and arr.min() < arr.max():
        xr     = np.linspace(arr.min(), arr.max(), 200)
        y_norm = (1 / (sigma * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((xr - mu) / sigma) ** 2) \
                 * len(vals) * (arr.max() - arr.min()) / 30
        fig.add_trace(go.Scatter(x=xr, y=y_norm, mode="lines", name="Normal fit",
                                 line=dict(color="#f1f5f9", width=1.5, dash="dash")))
    fig.update_layout(paper_bgcolor=CHART_BG, plot_bgcolor=CHART_BG,
                      font=dict(color=CHART_TEXT, family="Inter"),
                      margin=dict(l=0, r=0, t=20, b=0), height=280, showlegend=True,
                      legend=dict(font=dict(size=11)),
                      xaxis_title=f"{name} ({spec.unit})", yaxis_title="Count",
                      template=PLOTLY_TEMPLATE)
    return fig


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 📡 SenseBoard")
    st.caption(f"v{__version__} · Universal IoT Sensor Platform")
    st.divider()

    st.markdown('<div class="sec">DATA SOURCE</div>', unsafe_allow_html=True)
    source = st.radio("Source", ["Simulator", "CSV Upload"], horizontal=True, label_visibility="collapsed")
    st.session_state.data_source = source

    if source == "CSV Upload":
        uploaded = st.file_uploader("CSV — columns = sensor names, index = timestamp",
                                    type=["csv"], label_visibility="collapsed")
        if uploaded:
            try:
                df_up   = pd.read_csv(uploaded, index_col=0, parse_dates=True)
                known   = [c for c in df_up.columns if c in SENSOR_REGISTRY]
                unknown = [c for c in df_up.columns if c not in SENSOR_REGISTRY]
                if unknown: st.warning(f"Skipping unknown columns: {unknown}")
                if not known:
                    st.error("No columns match any registered sensor.")
                else:
                    for k in known: eng.add_sensor(k)
                    loaded = eng.replay_from_dataframe(df_up[known])
                    st.success(f"Loaded: {', '.join(loaded)} ({len(df_up)} rows)")
            except Exception as e:
                st.error(f"CSV error: {e}")

    st.divider()

    st.markdown('<div class="sec">SENSOR SELECTION</div>', unsafe_allow_html=True)
    _sa, _sc = st.columns(2)
    with _sa:
        if st.button("Select All", width="stretch", key="sel_all"):
            st.session_state.active_sensors = list(SENSOR_REGISTRY.keys())
            st.rerun()
    with _sc:
        if st.button("Clear All", width="stretch", key="clr_all"):
            st.session_state.active_sensors = []
            st.rerun()

    selected: list[str] = []
    for cat in CATEGORIES:
        with st.expander(cat, expanded=(cat == "Environmental")):
            for s in sensors_by_category(cat):
                spec = SENSOR_REGISTRY[s]
                if st.checkbox(f"{spec.icon} {s}", value=(s in st.session_state.active_sensors), key=f"chk_{s}"):
                    selected.append(s)

    current = set(eng.states.keys())
    for s in set(selected) - current: eng.add_sensor(s)
    for s in current - set(selected): eng.remove_sensor(s)
    st.session_state.active_sensors = selected

    st.divider()

    st.markdown('<div class="sec">SIMULATION</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        if st.button("⏸ Pause" if st.session_state.running else ("▶ Resume" if st.session_state.tick > 0 else "▶ Start"),
                     width="stretch", type="primary", disabled=(source == "CSV Upload")):
            st.session_state.running = not st.session_state.running
    with c2:
        if st.button("↺ Reset", width="stretch"):
            eng.reset(); st.session_state.tick = 0
            st.session_state.anomaly_log = []; st.session_state.running = False
            st.rerun()

    update_rate = st.slider("Update rate (s)", 0.5, 5.0, DEFAULT_UPDATE_RATE, 0.5)
    window      = st.slider("Data window (points)", 50, 500, DEFAULT_WINDOW, 50)
    eng.set_window(window)
    st.session_state.update_rate = update_rate

    st.divider()

    st.markdown('<div class="sec">ANOMALY INJECTION</div>', unsafe_allow_html=True)
    for name in list(eng.states.keys()):
        spec   = SENSOR_REGISTRY[name]
        active = st.toggle(f"{spec.icon} {name}", value=eng.states[name].anomaly, key=f"anom_{name}")
        eng.set_anomaly(name, active)

    st.divider()

    st.markdown('<div class="sec">THRESHOLD OVERRIDE</div>', unsafe_allow_html=True)
    st.caption("Per-session. Does not affect other users.")
    if eng.states:
        sel_s = st.selectbox("Sensor", list(eng.states.keys()), label_visibility="collapsed")
        if sel_s:
            spec = SENSOR_REGISTRY[sel_s]
            for key, label in [("warn_high", f"Warn high ({spec.unit})"), ("alert_high", f"Alert high ({spec.unit})"),
                                ("warn_low",  f"Warn low ({spec.unit})"),  ("alert_low",  f"Alert low ({spec.unit})")]:
                cur = _get_thr(sel_s, key)
                if cur is not None:
                    _set_thr(sel_s, key, st.number_input(label, value=float(cur), key=f"thr_{sel_s}_{key}"))

    st.divider()

    st.markdown('<div class="sec">EXPORT</div>', unsafe_allow_html=True)
    if any(eng.states[s].values for s in eng.states):
        frames: dict = {}; times_ref: list = []
        for s, state in eng.states.items():
            vals, times = state.as_series()
            if vals: frames[s] = vals
            if len(times) > len(times_ref): times_ref = times
        if frames and times_ref:
            min_len = min(len(v) for v in frames.values())
            df_exp  = pd.DataFrame({s: v[-min_len:] for s, v in frames.items()}, index=times_ref[-min_len:])
            df_exp.index.name = "timestamp"
            ec1, ec2 = st.columns(2)
            with ec1:
                buf = io.StringIO(); df_exp.to_csv(buf)
                st.download_button("⬇ CSV", data=buf.getvalue(),
                    file_name=f"senseboard_{datetime.now():%Y%m%d_%H%M%S}.csv",
                    mime="text/csv", width="stretch")
            with ec2:
                st.download_button("⬇ JSON",
                    data=df_exp.reset_index().to_json(orient="records", date_format="iso"),
                    file_name=f"senseboard_{datetime.now():%Y%m%d_%H%M%S}.json",
                    mime="application/json", width="stretch")


# ── Header ────────────────────────────────────────────────────────────────────
h1, h2, h3, h4 = st.columns(4)
active_count  = len([s for s in eng.states if eng.states[s].values])
anomaly_count = sum(1 for s in eng.states if eng.states[s].anomaly)
alert_count   = sum(1 for s in eng.states
                    if eng.states[s].latest and get_status(eng.states[s].latest, s) == "ALERT")
with h1: st.metric("Active Sensors", active_count)
with h2: st.metric("Tick",           st.session_state.tick)
with h3: st.metric("Live Alerts",    alert_count)
with h4: st.metric("Injected",       anomaly_count)

st.caption(
    f"📡 SenseBoard · Node: SIM-01 · Source: {source} · "
    f"{'🟢 LIVE' if st.session_state.running else '⚫ PAUSED'} · "
    f"Window: {window} pts"
)

tab_live, tab_ml, tab_corr, tab_forecast, tab_stats, tab_hw = st.tabs([
    "📊 Live", "🤖 ML / Anomaly", "🔗 Correlations", "📈 Forecast", "📉 Statistics", "🔌 Hardware",
])


# ── TAB 1: LIVE ───────────────────────────────────────────────────────────────
with tab_live:
    alerts: list[tuple[str, str]] = []
    for name in eng.states:
        state = eng.states[name]
        if not state.values: continue
        val    = state.latest
        status = get_status(val, name)
        spec   = SENSOR_REGISTRY[name]
        if status == "ALERT":
            alerts.append(("critical", f"🚨 <b>{spec.icon} {name}</b> — {val:.2f} {spec.unit} exceeded ALERT threshold"))
        elif status == "WARN":
            alerts.append(("warn",     f"⚠️ <b>{spec.icon} {name}</b> — {val:.2f} {spec.unit} exceeded WARN threshold"))
        if state.anomaly:
            alerts.append(("warn",     f"⚡ <b>{name}</b> anomaly injection active"))
        if zscore_alert(list(state.values)) and status == "OK":
            alerts.append(("warn",     f"📊 <b>{name}</b> z-score spike detected"))

    if alerts:
        for atype, msg in alerts[:MAX_ALERT_DISPLAY]:
            st.markdown(f'<div class="alert-box alert-{atype}">{msg}</div>', unsafe_allow_html=True)
        if len(alerts) > MAX_ALERT_DISPLAY:
            st.caption(f"… and {len(alerts) - MAX_ALERT_DISPLAY} more alerts")
    elif st.session_state.running:
        st.markdown('<div class="alert-box alert-ok">✅ All sensors nominal</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-box alert-info">▶ Press Start in the sidebar to begin simulation</div>', unsafe_allow_html=True)

    st.markdown('<div class="sec">LIVE READINGS</div>', unsafe_allow_html=True)
    active_names = [n for n in eng.states if eng.states[n].values]
    if not active_names:
        st.markdown("""
        <div style="text-align:center; padding: 48px 24px; color: #4b5563;">
            <div style="font-size: 48px; margin-bottom: 12px;">📡</div>
            <div style="font-size: 18px; font-weight: 600; color: #9ca3af; margin-bottom: 8px;">No sensor data yet</div>
            <div style="font-size: 13px; color: #4b5563; line-height: 1.6;">
                1. Pick sensors from the sidebar (Temperature is pre-selected)<br>
                2. Press <b style="color:#6366f1">▶ Start</b> to begin simulation<br>
                3. Or upload a CSV from a real device
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        for row_sensors in [active_names[i:i + COLS_PER_ROW] for i in range(0, len(active_names), COLS_PER_ROW)]:
            cols = st.columns(len(row_sensors))
            for col, name in zip(cols, row_sensors):
                spec   = SENSOR_REGISTRY[name]
                state  = eng.states[name]
                val    = state.latest
                delta  = state.delta
                status = get_status(val, name)
                sc     = {"OK": "s-ok", "WARN": "s-warn", "ALERT": "s-alert"}.get(status, "s-idle")
                arrow  = "▲" if delta >= 0 else "▼"
                with col:
                    st.markdown(f"""
                    <div class="metric-card" style="--accent:{spec.color}">
                      <div class="metric-label">{spec.icon} {name}</div>
                      <div class="metric-value">{val:.2f}<span class="metric-unit">{spec.symbol}</span></div>
                      <div class="metric-delta">{arrow} {abs(delta):.3f} · {spec.part_examples[0]}</div>
                      <div class="metric-status {sc}">{status}</div>
                    </div>
                    """, unsafe_allow_html=True)

        st.markdown('<div class="sec">TIME SERIES</div>', unsafe_allow_html=True)
        st.plotly_chart(build_timeseries(active_names), width="stretch")


# ── TAB 2: ML / ANOMALY ───────────────────────────────────────────────────────
with tab_ml:
    st.markdown('<div class="sec">ISOLATION FOREST — ANOMALY SCORES</div>', unsafe_allow_html=True)
    st.caption("Retrains every 20 ticks. Adapts to sensor drift. Falls back to z-score below 30 data points.")

    scored_names = [n for n in eng.states if len(eng.states[n].values) >= 5]
    if not scored_names:
        st.info("Need at least 5 data points. Start the simulation.")
    else:
        scores:  dict[str, float] = {}
        results: dict = {}
        for name in scored_names:
            r = det.score(name, list(eng.states[name].values))
            scores[name] = r.score; results[name] = r

        st.plotly_chart(build_anomaly_bars(scores), width="stretch")

        st.markdown('<div class="sec">ANOMALY DETAIL</div>', unsafe_allow_html=True)
        table_rows = []
        for name, r in results.items():
            spec = SENSOR_REGISTRY[name]
            table_rows.append({
                "Sensor":     f"{spec.icon} {name}",
                "Score":      f"{r.score:.4f}",
                "Z-score":    f"{r.z_score:.3f}",
                "Anomaly":    "🔴 YES" if r.is_anomaly else "🟢 No",
                "Confidence": r.confidence,
                "Injected":   "⚡ Yes" if eng.states[name].anomaly else "—",
            })
            if r.is_anomaly:
                now_sec = datetime.now().strftime("%H:%M:%S")
                last    = st.session_state.anomaly_log[-1] if st.session_state.anomaly_log else {}
                if not (last.get("sensor") == name and last.get("time") == now_sec):
                    st.session_state.anomaly_log.append({"time": now_sec, "sensor": name, "score": r.score, "z": r.z_score})
                    if len(st.session_state.anomaly_log) > ANOMALY_LOG_LIMIT:
                        st.session_state.anomaly_log = st.session_state.anomaly_log[-ANOMALY_LOG_LIMIT:]

        st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)

        if st.session_state.anomaly_log:
            st.markdown('<div class="sec">ANOMALY EVENT LOG</div>', unsafe_allow_html=True)
            st.dataframe(pd.DataFrame(st.session_state.anomaly_log[-50:]).iloc[::-1],
                         width="stretch", hide_index=True)
            if st.button("Clear log"):
                st.session_state.anomaly_log = []; st.rerun()


# ── TAB 3: CORRELATIONS ───────────────────────────────────────────────────────
with tab_corr:
    st.markdown('<div class="sec">PEARSON CORRELATION MATRIX</div>', unsafe_allow_html=True)
    st.caption("Cached every 2 s. Sensors with ≥ 20 data points only.")

    data_dict = {n: list(eng.states[n].values) for n in eng.states if eng.states[n].values}
    if len(data_dict) < 2:
        st.info("Select ≥ 2 sensors and start the simulation.")
    else:
        corr_fig = build_corr_heatmap(data_dict)
        if corr_fig: st.plotly_chart(corr_fig, width="stretch")
        else: st.info("Need ≥ 20 data points per sensor.")

        st.markdown('<div class="sec">STRONGEST PAIRS</div>', unsafe_allow_html=True)
        trimmed = {k: v[-100:] for k, v in data_dict.items() if len(v) >= 20}
        if len(trimmed) >= 2:
            try:
                _, pairs = _cached_corr(_json.dumps(trimmed))
                if pairs:
                    st.dataframe(pd.DataFrame([{
                        "Sensor A": p.sensor_a, "Sensor B": p.sensor_b,
                        "r": f"{p.pearson_r:+.3f}", "Strength": p.strength,
                        "Direction": p.direction, "Bar": "█" * int(abs(p.pearson_r) * 10),
                    } for p in pairs]), width="stretch", hide_index=True)
            except Exception:
                pass


# ── TAB 4: FORECAST ───────────────────────────────────────────────────────────
with tab_forecast:
    st.markdown('<div class="sec">OLS LINEAR TREND FORECAST</div>', unsafe_allow_html=True)
    st.caption(f"Projects {FORECAST_STEPS} ticks ahead with 95% prediction interval. Requires ≥ 20 data points.")

    fc_candidates = [n for n in eng.states if len(eng.states[n].values) >= 20]
    if not fc_candidates:
        st.info("Need ≥ 20 data points. Keep the simulation running.")
    else:
        st.markdown('<div class="sec">TREND SUMMARY</div>', unsafe_allow_html=True)
        cols = st.columns(min(len(fc_candidates), COLS_PER_ROW))
        for col, name in zip(cols, fc_candidates):
            vals, _ = eng.states[name].as_series()
            fc = forecaster.forecast(vals)
            if fc is None: continue
            spec = SENSOR_REGISTRY[name]
            tc   = {"Rising": "trend-up", "Falling": "trend-down", "Stable": "trend-flat"}.get(fc.trend_label, "trend-flat")
            ta   = {"Rising": "↑", "Falling": "↓", "Stable": "→"}.get(fc.trend_label, "→")
            with col:
                st.markdown(f"""
                <div class="metric-card" style="--accent:{spec.color}">
                  <div class="metric-label">{spec.icon} {name}</div>
                  <div class="metric-value"><span class="{tc}">{ta}</span>
                    <span style="font-size:16px;color:#9ca3af"> {fc.trend_label}</span></div>
                  <div class="metric-delta">Slope: {fc.slope:+.4f} {spec.unit}/tick · R²: {fc.r_squared:.3f}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown('<div class="sec">FORECAST CHART</div>', unsafe_allow_html=True)
        sel_fc = st.selectbox("Select sensor", fc_candidates, key="fc_sel")
        if sel_fc:
            result = build_forecast_fig(sel_fc)
            if result:
                fig_fc, fc_data = result
                st.plotly_chart(fig_fc, width="stretch")
                spec = SENSOR_REGISTRY[sel_fc]
                with st.expander("Projection table"):
                    st.dataframe(pd.DataFrame({
                        "Tick ahead":              list(range(1, FORECAST_STEPS + 1)),
                        f"Forecast ({spec.unit})": [f"{v:.3f}" for v in fc_data.steps],
                        f"Lower 95% ({spec.unit})": [f"{v:.3f}" for v in fc_data.lower],
                        f"Upper 95% ({spec.unit})": [f"{v:.3f}" for v in fc_data.upper],
                    }), width="stretch", hide_index=True)
            else:
                st.info("Not enough data for this sensor yet.")


# ── TAB 5: STATISTICS ─────────────────────────────────────────────────────────
with tab_stats:
    st.markdown('<div class="sec">SESSION STATISTICS</div>', unsafe_allow_html=True)
    stat_names = [n for n in eng.states if eng.states[n].values]
    if not stat_names:
        st.info("No data yet.")
    else:
        stat_rows = []
        for name in stat_names:
            spec = SENSOR_REGISTRY[name]
            s    = compute_stats(list(eng.states[name].values))
            if not s: continue
            stat_rows.append({
                "Sensor": f"{spec.icon} {name}", "Unit": spec.unit,
                "Current": f"{eng.states[name].latest:.3f}",
                "Mean": f"{s.mean:.3f}", "Std Dev": f"{s.std:.3f}",
                "Min": f"{s.min:.3f}",  "Max": f"{s.max:.3f}",
                "P5": f"{s.p5:.3f}",    "P95": f"{s.p95:.3f}",
                "Range": f"{s.value_range:.3f}", "Samples": s.count,
                "Status": get_status(eng.states[name].latest, name),
            })
        st.dataframe(pd.DataFrame(stat_rows), width="stretch", hide_index=True)

        st.markdown('<div class="sec">DISTRIBUTION</div>', unsafe_allow_html=True)
        dist_cands = [n for n in stat_names if len(eng.states[n].values) >= 10]
        if dist_cands:
            dist_sel = st.selectbox("Sensor", dist_cands, key="dist_sel")
            fig_dist = build_distribution(dist_sel)
            if fig_dist: st.plotly_chart(fig_dist, width="stretch")


# ── TAB 6: HARDWARE ───────────────────────────────────────────────────────────
with tab_hw:
    st.markdown('<div class="sec">REAL HARDWARE CONNECTION</div>', unsafe_allow_html=True)
    st.info(
        "The simulator mirrors exactly what a real ESP32 publishes over MQTT. "
        "To go live: (1) run `docker compose up` to spin up a local MQTT broker, "
        "(2) uncomment `paho-mqtt` in requirements.txt, (3) flash the sketch below."
    )

    hc1, hc2 = st.columns(2)
    with hc1:
        _default_broker = os.environ.get("MQTT_BROKER_IP", "192.168.1.100")
        _default_port   = int(os.environ.get("MQTT_BROKER_PORT", "1883"))
        _default_node   = os.environ.get("MQTT_NODE_ID", "node01")
        broker_ip   = st.text_input("MQTT Broker IP", value=_default_broker,
                                    help="Set MQTT_BROKER_IP env var to pre-fill")
        broker_port = st.number_input("Port", value=_default_port, step=1,
                                      help="Default 1883 (unencrypted), 8883 (TLS)")
        node_id     = st.text_input("Node ID", value=_default_node,
                                    help="Unique ID per physical device")
    with hc2:
        mqtt_user = st.text_input("Username (optional)", value=os.environ.get("MQTT_USER", ""))
        mqtt_pass = st.text_input("Password (optional)", value="", type="password",
                                  help="Set MQTT_PASS env var to avoid typing each session")

    if st.button("Test connection", type="primary"):
        st.warning(
            "Live MQTT requires paho-mqtt installed and a reachable broker. "
            "**Local:** run `docker compose up` (Mosquitto bundled). "
            "**Cloud:** HiveMQ free tier or EMQX Cloud work from Streamlit Cloud too."
        )

    st.markdown('<div class="sec">ESP32 SKETCH</div>', unsafe_allow_html=True)
    st.code(ESP32_SKETCH_TEMPLATE.replace("<SSID>", "YOUR_WIFI_SSID")
                                  .replace("<PASSWORD>", "YOUR_WIFI_PASSWORD")
                                  .replace("<BROKER_IP>", broker_ip), language="cpp")

    st.markdown('<div class="sec">TOPIC CONVENTION</div>', unsafe_allow_html=True)
    st.markdown(f"""
| Direction | Topic | Payload |
|-----------|-------|---------|
| ESP32 → SenseBoard | `senseboard/{node_id}/<SensorName>` | float as string |
| SenseBoard → ESP32 | `senseboard/{node_id}/cmd/<action>` | JSON |

**Examples:**
```
senseboard/{node_id}/Temperature   →  "27.40"
senseboard/{node_id}/Humidity      →  "61.20"
senseboard/{node_id}/CO2 (ppm)    →  "512.00"
```
""")


# ── Live loop ─────────────────────────────────────────────────────────────────
if st.session_state.running and st.session_state.data_source == "Simulator":
    eng.tick()
    st.session_state.tick += 1
    time.sleep(st.session_state.update_rate)
    st.rerun()