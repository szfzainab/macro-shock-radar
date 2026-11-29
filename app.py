"""Streamlit dashboard:  streamlit run app.py"""
from pathlib import Path
import tempfile

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yaml

from radar import load_signals, BusinessProfile, scan, margin_at_risk
from radar.data import describe
from radar.profile import PRIORITIES

ROOT = Path(__file__).resolve().parent
COLORS = {"CRITICAL": "#f87171", "HIGH": "#fb923c", "WATCH": "#facc15", "INFO": "#94a3b8"}
ACCENT, SURFACE, GRID = "#10b981", "#0b1220", "#1f2a40"
ICON = {"CRITICAL": "🔴", "HIGH": "🟠", "WATCH": "🟡", "INFO": "⚪"}

st.set_page_config(page_title="Macro Shock Radar", page_icon="📡", layout="wide")


@st.cache_data(ttl=6 * 3600, show_spinner="Fetching latest market data…")
def get_signals(live: bool):
    return load_signals(live=live)


# ---------- Sidebar: business profile ----------
st.sidebar.title("📡 Macro Shock Radar")
st.sidebar.caption("Early warnings for your margins, before they hit.")
profiles = {p.stem: p for p in sorted((ROOT / "profiles").glob("*.yaml"))}
choice = st.sidebar.selectbox("Business profile", list(profiles),
                              format_func=lambda k: yaml.safe_load(profiles[k].read_text())["name"])
raw = profiles[choice].read_text()
with st.sidebar.expander("Edit profile (YAML)"):
    raw = st.text_area("profile", raw, height=320, label_visibility="collapsed")
live = st.sidebar.toggle("Live data", value=True, help="Off = bundled snapshot (works offline)")
signals, source = get_signals(live)
last = signals["oil_brent"].index[-1]
backtest = st.sidebar.toggle("Backtest mode", help="Run the radar as if it were an earlier month")
as_of = None
if backtest:
    months = pd.date_range("2000-01", last, freq="MS")
    as_of = st.sidebar.select_slider("As of", months, value=pd.Timestamp("2022-03-01"),
                                     format_func=lambda d: d.strftime("%b %Y"))
min_pr = st.sidebar.select_slider("Notify me from", PRIORITIES, value="WATCH")

try:
    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as f:
        f.write(raw)
    profile = BusinessProfile.from_yaml(f.name)
    profile.notifications.min_priority = min_pr
except Exception as e:  # noqa: BLE001
    st.error(f"Profile error: {e}")
    st.stop()

alerts = scan(profile, signals, as_of)
stamp = (as_of or last).strftime("%B %Y")

# ---------- Header ----------
st.title(profile.name)
st.caption(f"{profile.description} · Data as of **{stamp}** "
           f"({'backtest' if as_of is not None else source})")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Net margin impact", f"{margin_at_risk(alerts):+.1f} pp",
          help="Sum of first-round effects of current moves on operating margin")
c2.metric("Operating margin", f"{profile.operating_margin:.0%}")
c3.metric("Critical / High", f"{sum(a.priority == 'CRITICAL' for a in alerts)} / "
          f"{sum(a.priority == 'HIGH' for a in alerts)}")
c4.metric("Signals monitored", len(profile.costs) + len({m.currency for m in profile.markets}) + 1)

# ---------- Alerts ----------
st.subheader("Prioritised alerts")
if not alerts:
    st.success("No alerts at or above your notification level.")
for a in alerts:
    impact = "revenue upside" if a.kind == "opportunity" else f"{a.margin_impact_pp:+.1f} pp margin"
    with st.expander(f"{ICON[a.priority]} **{a.priority}** · {a.title} · {impact}",
                     expanded=a.priority in ("CRITICAL", "HIGH")):
        st.markdown(f"**What happened.** {a.what_happened}")
        st.markdown(f"**Why it matters to you.** {a.why_it_matters}")
        st.markdown("**Suggested actions**\n" + "\n".join(f"- {x}" for x in a.actions))

# ---------- Signal charts ----------
st.subheader("Signals behind the alerts")
names = list(dict.fromkeys([c.signal for c in profile.costs] + ["oil_brent"]))
cols = st.columns(min(3, len(names)))
for col, n in zip(cols, names):
    s = signals[n].dropna()
    s = s[(s.index <= (as_of or last)) & (s.index >= (as_of or last) - pd.DateOffset(years=5))]
    label, unit = describe(n)
    fig = go.Figure(go.Scatter(x=s.index, y=s.values, mode="lines", line=dict(color=ACCENT, width=2),
                               fill="tozeroy", fillcolor="rgba(16,185,129,0.08)",
                               hovertemplate="%{x|%b %Y}: %{y:,.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[s.index[-1]], y=[s.iloc[-1]], mode="markers",
                             marker=dict(color=ACCENT, size=9, line=dict(color=SURFACE, width=2)),
                             hoverinfo="skip", showlegend=False))
    fig.update_layout(title=f"{label} ({unit}) · 5y", height=260, template="plotly_dark",
                      margin=dict(l=10, r=10, t=40, b=10), hovermode="x unified", showlegend=False,
                      paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
                      font=dict(family="monospace", color="#cbd5e1"),
                      yaxis=dict(gridcolor=GRID, zeroline=False), xaxis=dict(showgrid=False))
    col.plotly_chart(fig, use_container_width=True)

st.caption("Automated first-round estimates from your profile's cost shares and pass-through. "
           "Not financial advice. Data: public commodity, FX and CPI series via github.com/datasets.")
