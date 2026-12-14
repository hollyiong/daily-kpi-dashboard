"""Daily KPI Reporting — Executive Luxury Retail Intelligence
Quiet-luxury editorial suite: variance decomposition, hierarchy drill-down,
boutique & client dynamics, SKU explorer."""
from __future__ import annotations

import math
from collections import Counter
from itertools import combinations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from src.data_gen import BRANDS_BY_GROUP, CATEGORIES_BY_GROUP, STORES, generate_data
from src.kpi import (
    aggregate, filter_df, kpis, period_bounds, slice_period, top_skus, yoy_same_period,
)

st.set_page_config(page_title="Daily KPI · Executive Suite", page_icon="◆", layout="wide")

# ============================================================
# DESIGN SYSTEM
# ============================================================
INK = "#1A1A1A"
SLATE = "#6E6A63"
GOLD = "#B4975A"
SAGE = "#2E6F40"
TERRA = "#A63A3A"
BORDER = "#E8E5DF"
SURFACE = "#FFFFFF"
BG = "#FAF9F6"
PALETTE = [INK, GOLD, "#8C6D46", "#C5B9A5", "#4A4845", SLATE, "#D4C4B0", "#A8875A"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@300;400;500;600&display=swap');

.stApp, .stApp * { color: #1A1A1A; }
.stApp { background: #FAF9F6; font-family: 'Inter', sans-serif; font-weight: 300; }
h1, h2, h3, h4 { font-family: 'Cormorant Garamond', serif !important; font-weight: 500 !important; color: #1A1A1A !important; }
[data-testid="stAppViewContainer"] { background: #FAF9F6; }
[data-testid="stSidebar"] { background: #F3EFEA !important; }
[data-testid="stSidebar"] * { color: #1A1A1A !important; }
[data-testid="stSidebar"] label { color: #6E6A63 !important; }
[data-testid="stHeader"] { background: rgba(250,249,246,0.95) !important; }

.main-title { font-family: 'Cormorant Garamond', serif !important; font-size: 2.9rem !important;
    line-height: 1.05 !important; margin: 0.2rem 0 0.1rem !important; font-weight: 500 !important; }
.main-subtitle { font-size: 0.88rem; color: #6E6A63 !important; margin: 0 0 1rem; letter-spacing: 0.02em; }
.hero-eyebrow { font-size: 0.62rem; letter-spacing: 0.24em; text-transform: uppercase;
    color: #B4975A !important; margin-bottom: 2px; font-weight: 600; }
.section-title { font-size: 1.25rem !important; margin: 1.4rem 0 0.3rem !important; font-weight: 500 !important; }
.section-hint { font-size: 0.76rem; color: #6E6A63 !important; margin: 0 0 0.7rem; font-style: italic; }

/* Executive callout */
.exec-callout {
    background: linear-gradient(135deg, #FFFFFF 0%, #FAF9F6 100%);
    border: 1px solid #E8E5DF; border-left: 4px solid #B4975A;
    padding: 26px 30px; margin: 0.8rem 0 1.2rem;
}
.exec-callout .eyebrow { font-size: 0.64rem; letter-spacing: 0.24em; text-transform: uppercase;
    color: #B4975A !important; margin-bottom: 10px; font-weight: 600; }
.exec-callout .headline { font-family: 'Cormorant Garamond', serif; font-size: 1.5rem;
    line-height: 1.3; color: #1A1A1A !important; margin: 0; font-weight: 500; font-style: italic; }
.exec-callout .body { font-size: 0.88rem; line-height: 1.7; color: #3A3633 !important; margin: 12px 0 0; }
.exec-callout .body strong { color: #1A1A1A !important; font-weight: 600; }

/* Metric cards */
[data-testid="stMetric"] {
    background: #FFFFFF !important; border: 1px solid #E8E5DF;
    border-top: 3px solid #B4975A; padding: 12px 14px 10px !important;
    border-radius: 0 !important; box-shadow: 0 1px 2px rgba(26,26,26,0.03);
}
[data-testid="stMetric"] * { color: #1A1A1A; }
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {
    color: #6E6A63 !important; text-transform: uppercase !important;
    font-size: 0.62rem !important; letter-spacing: 0.12em !important; font-weight: 500 !important;
    font-family: 'Inter', sans-serif !important;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {
    font-family: 'Cormorant Garamond', serif !important; font-weight: 500 !important;
    color: #1A1A1A !important; font-size: 1.65rem !important;
    font-variant-numeric: tabular-nums; line-height: 1.1 !important;
}
[data-testid="stMetricDelta"], [data-testid="stMetricDelta"] * {
    font-family: 'Inter', sans-serif !important; font-size: 0.7rem !important;
    font-weight: 500 !important; font-variant-numeric: tabular-nums;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 0; border-bottom: 1px solid #E8E5DF; background: transparent; }
.stTabs [data-baseweb="tab"] {
    background: transparent !important; border: none !important;
    padding: 10px 18px !important; font-family: 'Inter', sans-serif !important;
    font-size: 0.68rem !important; letter-spacing: 0.14em !important;
    text-transform: uppercase !important; color: #6E6A63 !important;
    font-weight: 500 !important; border-bottom: 2px solid transparent !important;
}
.stTabs [data-baseweb="tab"] * { color: #6E6A63 !important; }
.stTabs [aria-selected="true"] { color: #1A1A1A !important; border-bottom: 2px solid #B4975A !important; }
.stTabs [aria-selected="true"] * { color: #1A1A1A !important; }

/* Dataframes */
[data-testid="stDataFrame"], [data-testid="stDataFrame"] * { color: #1A1A1A !important; }
[data-testid="stDataFrame"] { border: 1px solid #E8E5DF !important; font-variant-numeric: tabular-nums; }

/* Selectbox / inputs */
[data-baseweb="select"] > div { background: #FFFFFF !important; border-color: #E8E5DF !important; border-radius: 0 !important; }
[data-baseweb="select"] * { color: #1A1A1A !important; }
[data-baseweb="select"] svg { fill: #6E6A63 !important; }
[data-baseweb="tag"] { background: #F3EFEA !important; color: #1A1A1A !important; }
[data-baseweb="tag"] * { color: #1A1A1A !important; }
[data-baseweb="popover"], [data-baseweb="popover"] * { background: #FFFFFF !important; color: #1A1A1A !important; }
[data-baseweb="menu"], [data-baseweb="menu"] * { background: #FFFFFF !important; color: #1A1A1A !important; }
[data-baseweb="menu"] li:hover, [role="option"]:hover { background: #F3EFEA !important; }
[role="option"][aria-selected="true"] { background: #F3EFEA !important; color: #1A1A1A !important; }
[data-baseweb="input"], [data-baseweb="input"] * { background: #FFFFFF !important; color: #1A1A1A !important; }
[data-baseweb="input"] input { color: #1A1A1A !important; }
[data-testid="stDateInput"] [data-baseweb="input"] input { color: #1A1A1A !important; }
[data-testid="stDateInput"] svg { fill: #6E6A63 !important; }

div[data-testid="stSelectbox"] > label, div[data-testid="stMultiSelect"] > label,
div[data-testid="stDateInput"] > label, div[data-testid="stRadio"] > label {
    font-size: 0.66rem !important; letter-spacing: 0.12em !important;
    text-transform: uppercase !important; color: #6E6A63 !important; font-weight: 500 !important;
}
.stButton > button, .stDownloadButton > button {
    background: #1A1A1A !important; color: #FAF9F6 !important;
    border: none !important; border-radius: 0 !important;
    letter-spacing: 0.15em !important; text-transform: uppercase !important;
    font-size: 0.66rem !important; padding: 0.6rem 1.4rem !important; font-weight: 500 !important;
}
.stButton > button:hover, .stDownloadButton > button:hover { background: #B4975A !important; }
hr { border: none; border-top: 1px solid #E8E5DF !important; margin: 1.4rem 0 !important; }
[data-testid="stAlert"], [data-testid="stAlert"] * { background: #FBF8F2 !important; color: #1A1A1A !important; }
[data-testid="stAlert"] { border: 1px solid #E8E5DF !important; }
[data-testid="stExpander"] { border: 1px solid #E8E5DF !important; background: #FFFFFF !important; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ============================================================
# PLOTLY THEME
# ============================================================
def theme(fig, height=380):
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=INK, size=11),
        title_font=dict(family="Cormorant Garamond, serif", color=INK, size=13),
        margin=dict(l=12, r=12, t=28, b=12), height=height,
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=GOLD,
                        font=dict(family="Inter, sans-serif", size=11, color=INK)),
        legend=dict(font=dict(family="Inter, sans-serif", size=10, color=INK),
                    bgcolor="rgba(255,255,255,0.92)", bordercolor=BORDER, borderwidth=1,
                    title=dict(font=dict(color=INK))),
    )
    fig.update_xaxes(showgrid=True, gridcolor=BORDER, gridwidth=0.5, zeroline=False,
                     tickfont=dict(size=10, color=SLATE),
                     title_font=dict(family="Inter, sans-serif", color=SLATE, size=10),
                     linecolor=BORDER, showline=True)
    fig.update_yaxes(showgrid=True, gridcolor=BORDER, gridwidth=0.5, zeroline=False,
                     tickfont=dict(size=10, color=SLATE),
                     title_font=dict(family="Inter, sans-serif", color=SLATE, size=10),
                     linecolor=BORDER, showline=True)
    for ann in fig.layout.annotations:
        ann.font = dict(family="Inter, sans-serif", color=INK, size=10)
    for trace in fig.data:
        if hasattr(trace, "colorbar") and trace.colorbar:
            trace.colorbar.tickfont = dict(color=INK, size=10, family="Inter, sans-serif")
            trace.colorbar.title = dict(font=dict(color=INK, size=10, family="Inter, sans-serif"))
    return fig


def fmt_money(v, compact=True):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if compact:
        if abs(v) >= 1_000_000: return f"${v/1_000_000:.2f}M"
        if abs(v) >= 1_000: return f"${v/1_000:.1f}K"
    return f"${v:,.0f}"


def pct(cur_v, pri_v):
    return round((cur_v / pri_v - 1) * 100, 1) if pri_v else None


# ============================================================
# DATA
# ============================================================
@st.cache_data(show_spinner=False)
def load_data():
    return generate_data()

tx, traffic = load_data()

# ============================================================
# HEADER + COMPACT CONTROLS
# ============================================================
st.markdown('<div class="hero-eyebrow">Point-of-Sale · Executive Intelligence</div>', unsafe_allow_html=True)
st.markdown('<h1 class="main-title">Daily KPI Reporting</h1>', unsafe_allow_html=True)
st.markdown('<p class="main-subtitle">Where is our variance against last year — and is it Traffic, Conversion or Basket?</p>',
            unsafe_allow_html=True)

max_date = tx["date"].max().date()
min_date = tx["date"].min().date()

with st.expander("Controls · Report date, period & filters", expanded=False):
    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        report_date = st.date_input("Report date", value=max_date, min_value=min_date, max_value=max_date)
    with c2:
        period_kind = st.selectbox("Period", ["MTD", "QTD", "YTD", "Yesterday", "Last 7D", "Last 30D"])
    with c3:
        store = st.multiselect("Store", STORES, placeholder="All boutiques")

    c4, c5, c6 = st.columns(3)
    with c4:
        group = st.multiselect("Merchandising group", list(BRANDS_BY_GROUP.keys()))
    with c5:
        brand_pool = ([b for g in group for b in BRANDS_BY_GROUP[g]] if group
                      else [b for bs in BRANDS_BY_GROUP.values() for b in bs])
        brand = st.multiselect("Brand", sorted(brand_pool))
    with c6:
        cat_pool = ([c for g in group for c in CATEGORIES_BY_GROUP[g]] if group
                    else [c for cs in CATEGORIES_BY_GROUP.values() for c in cs])
        category = st.multiselect("Category", sorted(set(cat_pool)))

    gender = st.multiselect("Gender", ["Women", "Men", "Unisex"], placeholder="All genders")

if period_kind == "Yesterday":
    p_start = p_end = report_date
    py_start, py_end = yoy_same_period(p_start, p_end)
else:
    p_start, p_end = period_bounds(period_kind, report_date)
    py_start, py_end = yoy_same_period(p_start, p_end)

# Filter
tx_f = tx.copy()
if group:    tx_f = filter_df(tx_f, "merch_group", group)
if brand:    tx_f = filter_df(tx_f, "brand", brand)
if category: tx_f = filter_df(tx_f, "category", category)
if gender:   tx_f = filter_df(tx_f, "gender", gender)
if store:    tx_f = filter_df(tx_f, "store", store)

tr_for_kpi = filter_df(traffic, "store", store) if store else traffic

cur_tx, _ = slice_period(tx_f, tr_for_kpi, p_start, p_end)
pri_tx, _ = slice_period(tx_f, tr_for_kpi, py_start, py_end)
cur_tr = slice_period(tx, tr_for_kpi, p_start, p_end)[1]
pri_tr = slice_period(tx, tr_for_kpi, py_start, py_end)[1]

cur = kpis(cur_tx, cur_tr)
pri = kpis(pri_tx, pri_tr)
days_in_period = (p_end - p_start).days + 1

if len(cur_tx) == 0:
    st.info("No current-period data for the selected filters. Adjust filters or period.")
    st.stop()

# ============================================================
# EXECUTIVE CALL-OUT (2 sentences)
# ============================================================
def build_callout(cur, pri, cur_tx, pri_tx, label):
    sales_pct = pct(cur["sales"], pri["sales"])
    direction = "up" if (sales_pct or 0) >= 0 else "down"

    # Lever: log-ratio attribution
    def lr(a, b): return math.log(a / b) if a > 0 and b > 0 else 0.0
    l_conv, l_atv, l_traf = lr(cur["conversion"], pri["conversion"]), lr(cur["aov"], pri["aov"]), lr(cur["visits"], pri["visits"])
    lever = max({"conversion": abs(l_conv), "atv": abs(l_atv), "traffic": abs(l_traf)}.items(), key=lambda x: x[1])[0]

    # Top group
    cur_g = aggregate(cur_tx, "merch_group")[["merch_group", "sales"]]
    pri_g = aggregate(pri_tx, "merch_group")[["merch_group", "sales"]].rename(columns={"sales": "prior"})
    mg = cur_g.merge(pri_g, on="merch_group", how="left").fillna(0)
    mg["growth"] = mg["sales"] - mg["prior"]
    top_g = mg.sort_values("growth", ascending=False).iloc[0]

    lever_phrase = {
        "conversion": f"a {abs(pct(cur['conversion'], pri['conversion']) or 0):.1f}% lift in conversion",
        "atv": f"a {abs(pct(cur['aov'], pri['aov']) or 0):.1f}% lift in AOV",
        "traffic": f"a {abs(pct(cur['visits'], pri['visits']) or 0):.1f}% increase in traffic",
    }[lever]
    other_map = {
        "conversion": f"a {pct(cur['aov'], pri['aov']) or 0:+.1f}% move in AOV",
        "atv": f"a {pct(cur['conversion'], pri['conversion']) or 0:+.1f}% move in conversion",
        "traffic": f"a {pct(cur['conversion'], pri['conversion']) or 0:+.1f}% move in conversion",
    }
    s1 = (f"{label} Sales are <strong>{direction} {abs(sales_pct or 0):.1f}% YoY</strong>, propelled by "
          f"<strong>{lever_phrase}</strong> across <strong>{top_g['merch_group']}</strong>.")
    s2 = f"Offsetting the mix: {other_map[lever]} — the lever to protect or press is {lever}."
    return f"{s1} {s2}"

callout = build_callout(cur, pri, cur_tx, pri_tx, period_kind)
st.markdown(f"""
<div class="exec-callout">
  <div class="eyebrow">Executive Briefing · {period_kind}</div>
  <p class="headline">{callout}</p>
</div>
""", unsafe_allow_html=True)

# ============================================================
# TABS
# ============================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "Executive Briefing", "Merchandising & Brand", "Boutique & Client", "Top 30 SKUs & Explorer",
])

# ---------- TAB 1 ----------
with tab1:
    st.markdown('<h2 class="section-title">Hero KPI Strip</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Each card shows current value, YoY % delta, and a sparkline of the period trajectory.</p>',
                unsafe_allow_html=True)

    def daily_series(df_tx, df_tr, date_range):
        d = df_tx.copy()
        d["revenue"] = d["price"] * d["units"]
        sales = d.groupby("date")["revenue"].sum().reindex(pd.to_datetime(list(date_range)), fill_value=0)
        return sales.tolist()

    spark_days = pd.date_range(p_start, p_end)
    spark_sales = daily_series(cur_tx, cur_tr, spark_days)
    # Sub-proxies for sparkline shape (same daily cadence)
    spark_txn = cur_tx.groupby("date")["order_id"].nunique().reindex(spark_days, fill_value=0).tolist()
    spark_units = cur_tx.groupby("date")["units"].sum().reindex(spark_days, fill_value=0).tolist()
    spark_traffic = cur_tr.groupby("date")["traffic"].sum().reindex(spark_days, fill_value=0).tolist()

    def kpi_card(col, label, value_str, delta_val, spark, fmt_delta="%+.1f%%"):
        col.metric(label, value_str, delta=f"{delta_val:{fmt_delta}}" if delta_val is not None else "—",
                   chart_data=spark if spark else None, chart_type="line")

    r1c1, r1c2, r1c3, r1c4 = st.columns(4)
    kpi_card(r1c1, "Sales", fmt_money(cur["sales"]), pct(cur["sales"], pri["sales"]), spark_sales)
    kpi_card(r1c2, "Traffic", f"{cur['visits']:,}", pct(cur["visits"], pri["visits"]), spark_traffic)
    kpi_card(r1c3, "Conversion", f"{cur['conversion']*100:.2f}%", pct(cur["conversion"], pri["conversion"]), None)
    kpi_card(r1c4, "Transactions", f"{cur['transactions']:,}", pct(cur["transactions"], pri["transactions"]), spark_txn)

    r2c1, r2c2, r2c3 = st.columns(3)
    kpi_card(r2c1, "AOV", fmt_money(cur["aov"]), pct(cur["aov"], pri["aov"]), None)
    kpi_card(r2c2, "UPT", f"{cur['upt']:.2f}", pct(cur["upt"], pri["upt"]), None)
    kpi_card(r2c3, "Units", f"{cur['units']:,}", pct(cur["units"], pri["units"]), spark_units)

    # Sales Bridge / Variance Decomposition
    st.markdown('<h2 class="section-title">Sales Bridge — Variance Decomposition</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">How Traffic, Conversion and Basket Size (AOV) contribute to the dollar gap vs. last year.</p>',
                unsafe_allow_html=True)

    prior_sales = pri["sales"]
    traffic_eff = (cur["visits"] - pri["visits"]) * pri["conversion"] * pri["aov"]
    conv_eff = (cur["conversion"] - pri["conversion"]) * cur["visits"] * pri["aov"]
    aov_eff = (cur["aov"] - pri["aov"]) * cur["conversion"] * cur["visits"]
    residual = cur["sales"] - (prior_sales + traffic_eff + conv_eff + aov_eff)

    wf = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "relative", "total"],
        x=["Prior Year", "Traffic", "Conversion", "Basket / AOV", "Interaction", "This Year"],
        y=[prior_sales, traffic_eff, conv_eff, aov_eff, residual, cur["sales"]],
        text=[fmt_money(prior_sales), f"{traffic_eff:+,.0f}", f"{conv_eff:+,.0f}",
              f"{aov_eff:+,.0f}", f"{residual:+,.0f}", fmt_money(cur["sales"])],
        textposition="outside",
        textfont=dict(family="Inter", size=10, color=INK),
        increasing=dict(marker=dict(color=SAGE)),
        decreasing=dict(marker=dict(color=TERRA)),
        totals=dict(marker=dict(color=INK)),
        connector=dict(line=dict(color=SLATE, width=0.8, dash="dot")),
        hovertemplate="<b>%{x}</b><br>Contribution: $%{y:,.0f}<extra></extra>",
    ))
    wf.update_yaxes(title_text="Sales ($)", tickprefix="$", tickformat=",.0f")
    theme(wf, height=360)
    st.plotly_chart(wf, use_container_width=True, config={"displayModeBar": False})

    # Daily pacing trend
    st.markdown('<h2 class="section-title">Daily Pacing — Current vs. Prior Year</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Solid charcoal = current period; dashed gold = same calendar window last year.</p>',
                unsafe_allow_html=True)

    cur_daily = (cur_tx.assign(revenue=cur_tx["price"] * cur_tx["units"])
                 .groupby("date")["revenue"].sum().reindex(spark_days, fill_value=0).reset_index())
    pri_days = pd.date_range(py_start, py_end)
    pri_daily = (pri_tx.assign(revenue=pri_tx["price"] * pri_tx["units"])
                 .groupby("date")["revenue"].sum().reindex(pri_days, fill_value=0).reset_index())
    pri_daily["aligned"] = spark_days[:len(pri_daily)]

    pacing = go.Figure()
    pacing.add_trace(go.Scatter(x=cur_daily["date"], y=cur_daily["revenue"], name="This year",
                                line=dict(color=INK, width=2), fill="tozeroy",
                                fillcolor="rgba(26,26,26,0.06)",
                                hovertemplate="%{x|%d %b}<br>This year: $%{y:,.0f}<extra></extra>"))
    pacing.add_trace(go.Scatter(x=pri_daily["aligned"], y=pri_daily["revenue"], name="Prior year",
                                line=dict(color=GOLD, width=1.5, dash="dot"),
                                hovertemplate="%{x|%d %b}<br>Prior year: $%{y:,.0f}<extra></extra>"))
    pacing.update_yaxes(title_text="Daily Sales ($)", tickprefix="$", tickformat=",.0f")
    theme(pacing, height=340)
    st.plotly_chart(pacing, use_container_width=True, config={"displayModeBar": False})

# ---------- TAB 2 ----------
with tab2:
    st.markdown('<h2 class="section-title">Merchandising Hierarchy</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Treemap: area = revenue share, colour = YoY growth (green positive, terracotta negative). '
                'Drill from Group → Category → Brand via the expander below.</p>', unsafe_allow_html=True)

    h = cur_tx.copy()
    h["revenue"] = h["price"] * h["units"]
    ph = pri_tx.copy()
    ph["revenue"] = ph["price"] * ph["units"]

    h_g = h.groupby(["merch_group", "category", "brand"])["revenue"].sum().reset_index()
    p_g = ph.groupby(["merch_group", "category", "brand"])["revenue"].sum().rename("prior").reset_index()
    tm = h_g.merge(p_g, on=["merch_group", "category", "brand"], how="left").fillna({"prior": 0})
    tm["yoy"] = tm.apply(lambda r: (r["revenue"] - r["prior"]) / r["prior"] * 100 if r["prior"] else 0, axis=1)

    treemap = px.treemap(
        tm, path=["merch_group", "category", "brand"], values="revenue", color="yoy",
        color_continuous_scale=[[0, TERRA], [0.5, "#FFFFFF"], [1, SAGE]],
        color_continuous_midpoint=0,
        hover_data={"revenue": ":$,.0f", "yoy": ":.1f"},
    )
    treemap.update_traces(textfont=dict(family="Inter", size=11, color=INK),
                          marker=dict(line=dict(color="#FFFFFF", width=1)))
    treemap.update_layout(coloraxis_colorbar=dict(title="YoY %", thickness=10, len=0.6,
                                                   tickfont=dict(color=INK)))
    theme(treemap, height=480)
    st.plotly_chart(treemap, use_container_width=True, config={"displayModeBar": False})

    # Progressive drill-down
    with st.expander("Drill-down · Group → Category → Brand"):
        g_sel = st.selectbox("Group", ["All"] + list(BRANDS_BY_GROUP.keys()), key="drill_g")
        d2 = cur_tx if g_sel == "All" else cur_tx[cur_tx["merch_group"] == g_sel]
        if len(d2):
            cat_opts = sorted(d2["category"].unique())
            c_sel = st.selectbox("Category", ["All"] + cat_opts, key="drill_c")
            d3 = d2 if c_sel == "All" else d2[d2["category"] == c_sel]
            if len(d3):
                b_sel = st.selectbox("Brand", ["All"] + sorted(d3["brand"].unique()), key="drill_b")
                d4 = d3 if b_sel == "All" else d3[d3["brand"] == b_sel]
                k = kpis(d4, tr_for_kpi)
                st.caption(f"Selection · Sales {fmt_money(k['sales'])} · Units {k['units']:,} · AOV {fmt_money(k['aov'])}")

    # Top 10 vs Bottom 10 brands
    st.markdown('<h2 class="section-title">Brand Performance — Top 10 vs. Bottom 10</h2>', unsafe_allow_html=True)
    b_cur = aggregate(cur_tx, "brand")[["brand", "sales"]]
    b_pri = aggregate(pri_tx, "brand")[["brand", "sales"]].rename(columns={"sales": "prior"})
    bm = b_cur.merge(b_pri, on="brand", how="left").fillna({"prior": 0})
    bm["yoy"] = bm.apply(lambda r: (r["sales"] - r["prior"]) / r["prior"] * 100 if r["prior"] else 0, axis=1)
    bm = bm.sort_values("sales", ascending=False)
    top10 = bm.head(10)
    bottom10 = bm.tail(10)
    comp = pd.concat([top10.assign(bucket="Top 10"), bottom10.assign(bucket="Bottom 10")])
    bar = px.bar(comp, x="sales", y="brand", orientation="h", color="bucket",
                 color_discrete_map={"Top 10": INK, "Bottom 10": GOLD},
                 labels={"sales": "Sales ($)", "brand": ""})
    bar.update_traces(texttemplate="$%{x:,.0f}", textposition="outside",
                      textfont=dict(family="Inter", size=9, color=INK))
    bar.update_yaxes(autorange="reversed")
    theme(bar, height=420)
    st.plotly_chart(bar, use_container_width=True, config={"displayModeBar": False})

# ---------- TAB 3 ----------
with tab3:
    st.markdown('<h2 class="section-title">Boutique Comparison</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Side-by-side Traffic, Conversion and AOV across the two Macau boutiques.</p>',
                unsafe_allow_html=True)

    for s in STORES:
        s_tx = cur_tx[cur_tx["store"] == s]
        s_tr = cur_tr[cur_tr["store"] == s]
        p_tx = pri_tx[pri_tx["store"] == s]
        p_tr = pri_tr[pri_tr["store"] == s]
        k = kpis(s_tx, s_tr)
        kp = kpis(p_tx, p_tr)
        st.markdown(f"**{s}**")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Traffic", f"{k['visits']:,}", delta=f"{pct(k['visits'], kp['visits']):+.1f}%" if kp["visits"] else "—")
        c2.metric("Conversion", f"{k['conversion']*100:.2f}%", delta=f"{pct(k['conversion'], kp['conversion']):+.1f}%" if kp["conversion"] else "—")
        c3.metric("AOV", fmt_money(k["aov"]), delta=f"{pct(k['aov'], kp['aov']):+.1f}%" if kp["aov"] else "—")
        c4.metric("Sales", fmt_money(k["sales"]), delta=f"{pct(k['sales'], kp['sales']):+.1f}%" if kp["sales"] else "—")
        st.markdown("")

    st.markdown('<h2 class="section-title">Gender & Category Mix — Current vs. Prior Year</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">100% stacked bars: revenue mix shift by gender, current year vs. prior year.</p>',
                unsafe_allow_html=True)

    def gender_mix(df, label):
        d = df.copy()
        d["revenue"] = d["price"] * d["units"]
        g = d.groupby("gender")["revenue"].sum().reset_index()
        g["share"] = g["revenue"] / g["revenue"].sum() * 100 if g["revenue"].sum() else 0
        g["period"] = label
        return g

    mix = pd.concat([gender_mix(cur_tx, "Current"), gender_mix(pri_tx, "Prior")])
    stack = px.bar(mix, x="share", y="period", color="gender", orientation="h",
                   color_discrete_map={"Women": INK, "Men": GOLD, "Unisex": "#C5B9A5"},
                   labels={"share": "Revenue mix (%)", "period": ""},
                   text=mix["share"].map(lambda v: f"{v:.0f}%"))
    stack.update_traces(textposition="inside", textfont=dict(family="Inter", size=10, color="#FFFFFF"))
    stack.update_xaxes(range=[0, 100], ticksuffix="%")
    theme(stack, height=260)
    st.plotly_chart(stack, use_container_width=True, config={"displayModeBar": False})

# ---------- TAB 4 ----------
with tab4:
    st.markdown('<h2 class="section-title">Top 30 SKUs — Executive Scorecard</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Inline progress bar = revenue contribution; YoY variance colour-coded.</p>',
                unsafe_allow_html=True)

    cur_top = top_skus(cur_tx, n=30)
    pri_top = top_skus(pri_tx, n=30).rename(columns={"sales": "prior_sales"})

    if len(cur_top):
        m = cur_top.merge(pri_top[["sku", "prior_sales"]], on="sku", how="left").fillna({"prior_sales": 0})
        m["rev_share"] = (m["sales"] / cur["sales"] * 100).round(1)
        m["yoy"] = m.apply(lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] * 100
                           if r["prior_sales"] else None, axis=1)
        m["yoy_badge"] = m["yoy"].map(
            lambda v: f"▲ {v:+.1f}%" if v is not None and v >= 0
            else (f"▼ {v:+.1f}%" if v is not None else "—"))
        m["units_per_day"] = (m["units"] / days_in_period).round(1)
        disp = m[["sku_name", "brand", "merch_group", "units", "sales",
                  "rev_share", "units_per_day", "yoy_badge"]].copy()
        disp.columns = ["SKU", "Brand", "Group", "Units", "Sales", "Revenue Share %",
                        "Units / Day", "YoY"]

        st.dataframe(
            disp, use_container_width=True, hide_index=True, height=560,
            column_config={
                "Revenue Share %": st.column_config.ProgressColumn(
                    "Revenue Share %", format="%.1f%%", min_value=0,
                    max_value=float(disp["Revenue Share %"].max() or 1)),
                "Sales": st.column_config.NumberColumn("Sales", format="$%d"),
                "Units": st.column_config.NumberColumn("Units", format="%d"),
                "Units / Day": st.column_config.NumberColumn("Units / Day", format="%.1f"),
            },
        )

    st.divider()
    st.markdown('<h2 class="section-title">Export</h2>', unsafe_allow_html=True)
    export = cur_tx.copy()
    export["revenue"] = export["price"] * export["units"]
    st.download_button(
        "Download current-period transactions (CSV)",
        data=export.to_csv(index=False).encode("utf-8"),
        file_name=f"transactions_{p_start}_{p_end}.csv", mime="text/csv",
    )
