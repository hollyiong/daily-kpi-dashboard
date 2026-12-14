"""Daily KPI Reporting — Editorial Executive Intelligence Suite
Quiet-luxury design · 4-tab architecture · variance decomposition · sparklines."""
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

from src.data_gen import (
    BRANDS_BY_GROUP, CATEGORIES_BY_GROUP, STORES, generate_data,
)
from src.kpi import (
    aggregate, daily_series, filter_df, kpis, pct_change, period_bounds,
    slice_period, top_skus, variance_decomposition, yoy_same_period,
)

st.set_page_config(page_title="Daily KPI · Editorial Briefing", page_icon="◆", layout="wide")

# ============================================================
# DESIGN SYSTEM
# ============================================================
GOLD = "#B4975A"
CHARCOAL = "#1A1A1A"
MUTED = "#6E6A63"
BORDER = "#E8E5DF"
ALABASTER = "#FAF9F6"
POS = "#2E6F40"
NEG = "#A63A3A"
LUXURY_PALETTE = [CHARCOAL, GOLD, "#8C6D46", "#C5B9A5", "#4A4845", MUTED, "#D4C4B0", "#A8875A"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@300;400;500;600&display=swap');

.stApp, .stApp * { color: #1A1A1A; }
.stApp { background: #FAF9F6; font-family: 'Inter', sans-serif; font-weight: 300; }
h1, h2, h3, h4 { font-family: 'Cormorant Garamond', serif !important; font-weight: 500 !important; color: #1A1A1A !important; }
[data-testid="stAppViewContainer"] { background: #FAF9F6; }
[data-testid="stHeader"] { background: rgba(250,249,246,0.92) !important; }
[data-testid="stToolbar"] { visibility: hidden; }
#MainMenu, footer { visibility: hidden; }
[data-testid="stSidebar"] { background: #F4F1EC !important; }
[data-testid="stSidebar"] * { color: #1A1A1A !important; }
[data-testid="stSidebar"] label { color: #6E6A63 !important; }

.main-title { font-family: 'Cormorant Garamond', serif !important; font-size: 2.6rem !important; line-height: 1.05 !important; margin: 0.2rem 0 0.1rem !important; font-weight: 500 !important; color: #1A1A1A !important; }
.hero-eyebrow { font-size: 0.6rem; letter-spacing: 0.26em; text-transform: uppercase; color: #B4975A !important; margin-bottom: 3px; font-weight: 600; }
.section-title { font-size: 1.25rem !important; margin: 1.4rem 0 0.3rem !important; font-weight: 500 !important; color: #1A1A1A !important; }
.section-hint { font-size: 0.76rem; color: #6E6A63 !important; margin: 0 0 0.7rem; font-style: italic; }

/* Executive variance callout */
.exec-callout {
    background: #FFFFFF; border: 1px solid #E8E5DF; border-left: 4px solid #B4975A;
    padding: 22px 28px; margin: 0.8rem 0 1.2rem;
}
.exec-callout .sent { font-family: 'Cormorant Garamond', serif; font-size: 1.35rem; line-height: 1.35; color: #1A1A1A !important; margin: 0; font-weight: 500; }
.exec-callout .sent strong { color: #1A1A1A !important; font-weight: 600; }
.exec-callout .sent .pos { color: #2E6F40 !important; font-weight: 600; }
.exec-callout .sent .neg { color: #A63A3A !important; font-weight: 600; }

/* KPI cards */
.kpi-card {
    background: #FFFFFF; border: 1px solid #E8E5DF; border-top: 3px solid #B4975A;
    padding: 12px 14px 10px; height: 118px; position: relative;
}
.kpi-label { font-size: 0.58rem; letter-spacing: 0.14em; text-transform: uppercase; color: #6E6A63 !important; font-weight: 500; margin-bottom: 2px; }
.kpi-value { font-family: 'Cormorant Garamond', serif; font-size: 1.55rem; font-weight: 500; line-height: 1.1; color: #1A1A1A !important; font-variant-numeric: tabular-nums; }
.kpi-delta { font-size: 0.68rem; font-weight: 600; font-variant-numeric: tabular-nums; margin-top: 1px; }
.kpi-delta.pos { color: #2E6F40 !important; }
.kpi-delta.neg { color: #A63A3A !important; }
.kpi-delta.neutral { color: #6E6A63 !important; }
.kpi-spark { position: absolute; right: 10px; bottom: 8px; opacity: 0.85; }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 0; border-bottom: 1px solid #E8E5DF; background: transparent; }
.stTabs [data-baseweb="tab"] {
    background: transparent !important; border: none !important;
    padding: 11px 18px !important; font-family: 'Inter', sans-serif !important;
    font-size: 0.68rem !important; letter-spacing: 0.13em !important;
    text-transform: uppercase !important; color: #6E6A63 !important;
    font-weight: 500 !important; border-bottom: 2px solid transparent !important;
}
.stTabs [aria-selected="true"] { color: #1A1A1A !important; border-bottom: 2px solid #B4975A !important; }

/* Expander as filter bar */
[data-testid="stExpander"] { border: 1px solid #E8E5DF !important; border-radius: 0 !important; background: #FFFFFF !important; }
[data-testid="stExpander"] summary { font-family: 'Inter', sans-serif !important; font-size: 0.7rem !important; letter-spacing: 0.14em !important; text-transform: uppercase !important; color: #6E6A63 !important; font-weight: 500 !important; }

/* Widgets */
[data-baseweb="select"] > div { background: #FFFFFF !important; border-color: #E8E5DF !important; border-radius: 0 !important; }
[data-baseweb="select"] * { color: #1A1A1A !important; }
[data-baseweb="tag"] { background: #F4F1EC !important; color: #1A1A1A !important; }
[data-baseweb="popover"], [data-baseweb="popover"] * { background: #FFFFFF !important; color: #1A1A1A !important; }
[data-baseweb="menu"] li:hover { background: #F4F1EC !important; }
[data-baseweb="input"], [data-baseweb="input"] * { background: #FFFFFF !important; color: #1A1A1A !important; }
div[data-testid="stSelectbox"] label, div[data-testid="stMultiSelect"] label,
div[data-testid="stDateInput"] label { font-size: 0.64rem !important; letter-spacing: 0.12em !important; text-transform: uppercase !important; color: #6E6A63 !important; font-weight: 500 !important; }

/* Dataframe */
[data-testid="stDataFrame"] { border: 1px solid #E8E5DF !important; }
[data-testid="stDataFrame"] * { color: #1A1A1A !important; }

/* Buttons */
.stButton > button, .stDownloadButton > button {
    background: #1A1A1A !important; color: #FAF9F6 !important; border: none !important;
    border-radius: 0 !important; letter-spacing: 0.14em !important;
    text-transform: uppercase !important; font-size: 0.66rem !important;
    padding: 0.6rem 1.4rem !important; font-weight: 500 !important;
}
.stButton > button:hover, .stDownloadButton > button:hover { background: #B4975A !important; }

hr { border: none; border-top: 1px solid #E8E5DF !important; margin: 1.4rem 0 !important; }
[data-testid="stAlert"], [data-testid="stAlert"] * { background: #FBF8F2 !important; color: #1A1A1A !important; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ============================================================
# HELPERS
# ============================================================
def theme(fig, height=360):
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=CHARCOAL, size=11),
        margin=dict(l=10, r=10, t=30, b=10), height=height,
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=GOLD,
                        font=dict(family="Inter, sans-serif", size=11, color=CHARCOAL)),
        legend=dict(font=dict(size=10, color=CHARCOAL), bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(showgrid=True, gridcolor=BORDER, gridwidth=0.5, zeroline=False,
                     tickfont=dict(size=10, color=MUTED), showline=True, linecolor=BORDER)
    fig.update_yaxes(showgrid=True, gridcolor=BORDER, gridwidth=0.5, zeroline=False,
                     tickfont=dict(size=10, color=MUTED), showline=True, linecolor=BORDER)
    for ann in fig.layout.annotations:
        ann.font = dict(family="Inter, sans-serif", color=CHARCOAL, size=10)
    return fig


def money_short(v: float) -> str:
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:,.2f}M"
    if abs(v) >= 1_000:
        return f"${v/1_000:,.0f}K"
    return f"${v:,.0f}"


def delta_class(pct):
    if pct is None:
        return "neutral"
    return "pos" if pct >= 0 else "neg"


def sparkline_svg(series, color=GOLD, w=78, h=26):
    """Minimal SVG polyline sparkline."""
    vals = [float(v) for v in series if pd.notna(v)]
    if len(vals) < 2:
        return ""
    lo, hi = min(vals), max(vals)
    span = hi - lo or 1.0
    pts = []
    for i, v in enumerate(vals):
        x = 2 + i * (w - 4) / (len(vals) - 1)
        y = h - 2 - ((v - lo) / span) * (h - 4)
        pts.append(f"{x:.1f},{y:.1f}")
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'xmlns="http://www.w3.org/2000/svg"><polyline fill="none" '
            f'stroke="{color}" stroke-width="1.5" stroke-linecap="round" '
            f'stroke-linejoin="round" points="{" ".join(pts)}"/></svg>')


def render_kpi_card(col, label, value, delta_pct, spark_series, formatter):
    dcls = delta_class(delta_pct)
    if delta_pct is None:
        dhtml = '<span class="kpi-delta neutral">— vs PY</span>'
    else:
        arrow = "▲" if delta_pct >= 0 else "▼"
        dhtml = f'<span class="kpi-delta {dcls}">{arrow} {abs(delta_pct):.1f}%</span>'
    spark = sparkline_svg(spark_series)
    col.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{formatter(value)}</div>{dhtml}'
        f'<div class="kpi-spark">{spark}</div></div>',
        unsafe_allow_html=True,
    )


# ============================================================
# LOAD DATA
# ============================================================
@st.cache_data(show_spinner=False)
def load_data():
    return generate_data()

tx, traffic = load_data()

# ============================================================
# HEADER
# ============================================================
st.markdown('<div class="hero-eyebrow">Point-of-Sale · Executive Intelligence</div>', unsafe_allow_html=True)
st.markdown('<h1 class="main-title">Daily KPI Briefing</h1>', unsafe_allow_html=True)

# ============================================================
# COLLAPSIBLE FILTER BAR (top)
# ============================================================
with st.expander("Filters  ·  Report date · Period · Store · Group · Brand · Category · Gender", expanded=False):
    f1, f2, f3, f4 = st.columns([1, 1, 1, 1])
    max_date = tx["date"].max().date()
    min_date = tx["date"].min().date()
    with f1:
        report_date = st.date_input("Report date", value=max_date, min_value=min_date, max_value=max_date)
    with f2:
        period_kind = st.selectbox(
            "Period", ["Yesterday", "MTD", "QTD", "YTD", "Last 7D", "Last 30D"])
    with f3:
        store = st.multiselect("Store", STORES)
    with f4:
        group = st.multiselect("Merchandising group", list(BRANDS_BY_GROUP.keys()))

    f5, f6, f7 = st.columns([1, 1, 1])
    brand_pool = ([b for g in group for b in BRANDS_BY_GROUP[g]] if group
                  else [b for bs in BRANDS_BY_GROUP.values() for b in bs])
    cat_pool = ([c for g in group for c in CATEGORIES_BY_GROUP[g]] if group
                else [c for cs in CATEGORIES_BY_GROUP.values() for c in cs])
    with f5:
        brand = st.multiselect("Brand", sorted(brand_pool))
    with f6:
        category = st.multiselect("Category", sorted(set(cat_pool)))
    with f7:
        gender = st.multiselect("Gender", ["Women", "Men", "Unisex"])

# ---------- period resolution ----------
p_start, p_end = period_bounds(period_kind, report_date)
py_start, py_end = yoy_same_period(p_start, p_end)
days_in_period = max((p_end - p_start).days + 1, 1)

# ---------- filter ----------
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

if len(cur_tx) == 0:
    st.info("No current-period data for the selected filters. Adjust your filters or period.")
    st.stop()

# ---------- daily series for sparklines & charts ----------
cur_daily = daily_series(cur_tx, cur_tr, p_start, p_end)
# sparkline window: last 14 days of the selected period (or available)
spark_window = cur_daily.tail(min(len(cur_daily), 14))

# ============================================================
# TAB 1 — EXECUTIVE BRIEFING
# ============================================================
tab1, tab2, tab3, tab4 = st.tabs([
    "Executive Briefing", "Merchandising & Brands", "Boutique & Client", "Top 30 SKUs",
])

with tab1:
    # ---------- Automated Variance Callout (2 sentences) ----------
    vd = variance_decomposition(cur, pri)
    sales_pct = (cur["sales"] / pri["sales"] - 1) * 100 if pri["sales"] else 0
    conv_pct = (cur["conversion"] / pri["conversion"] - 1) * 100 if pri["conversion"] else 0
    aov_pct = (cur["aov"] / pri["aov"] - 1) * 100 if pri["aov"] else 0
    traf_pct = (cur["visits"] / pri["visits"] - 1) * 100 if pri["visits"] else 0

    # which lever has the largest absolute dollar contribution?
    lever_map = {
        "Traffic": vd["delta_traffic"],
        "Conversion": vd["delta_conversion"],
        "Basket Size (AOV)": vd["delta_aov"],
    }
    top_lever = max(lever_map, key=lambda k: abs(lever_map[k]))

    # top merchandising group by YoY dollar growth
    cur_g = aggregate(cur_tx, "merch_group")[["merch_group", "sales"]]
    pri_g = aggregate(pri_tx, "merch_group")[["merch_group", "sales"]].rename(columns={"sales": "prior_sales"})
    mg = cur_g.merge(pri_g, on="merch_group", how="left").fillna(0)
    mg["growth"] = mg["sales"] - mg["prior_sales"]
    top_g = mg.sort_values("growth", ascending=False).iloc[0]

    s_cls = "pos" if sales_pct >= 0 else "neg"
    l_cls = "pos" if vd[f"delta_{top_lever.split()[0].lower() if 'Basket' not in top_lever else 'aov'}"] >= 0 else "neg"

    sentence1 = (
        f"{period_kind} Sales are <span class='{s_cls}'>{sales_pct:+.1f}% YoY</span>, "
        f"with <strong>{top_g['merch_group']}</strong> contributing "
        f"<strong>+{money_short(top_g['growth'])}</strong> of incremental revenue."
    )
    sentence2 = (
        f"The gap is driven primarily by <strong>{top_lever}</strong> "
        f"({money_short(lever_map[top_lever])}), with Traffic at <strong>{traf_pct:+.1f}%</strong>, "
        f"Conversion at <strong>{conv_pct:+.1f}%</strong>, and AOV at <strong>{aov_pct:+.1f}%</strong>."
    )

    st.markdown(
        f'<div class="exec-callout"><p class="sent">{sentence1} {sentence2}</p></div>',
        unsafe_allow_html=True,
    )

    # ---------- Hero KPI Strip (7 metrics, sparklines) ----------
    st.markdown('<h2 class="section-title">Hero KPI Strip</h2>', unsafe_allow_html=True)

    kpi_defs = [
        ("Sales", cur["sales"], pri["sales"], cur_daily["sales"], lambda v: money_short(v)),
        ("Traffic", cur["visits"], pri["visits"], cur_daily["traffic"], lambda v: f"{v:,.0f}"),
        ("Conversion", cur["conversion"], pri["conversion"], cur_daily["conversion"], lambda v: f"{v*100:.1f}%"),
        ("Transactions", cur["transactions"], pri["transactions"], cur_daily["transactions"], lambda v: f"{v:,.0f}"),
        ("AOV", cur["aov"], pri["aov"], cur_daily["aov"], lambda v: f"${v:,.0f}"),
        ("UPT", cur["upt"], pri["upt"], cur_daily["upt"], lambda v: f"{v:.2f}"),
        ("Units", cur["units"], pri["units"], cur_daily["units"], lambda v: f"{v:,.0f}"),
    ]

    cols_row1 = st.columns(4)
    for i in range(4):
        label, cv, pv, spark, fmt = kpi_defs[i]
        dpct = (cv / pv - 1) * 100 if pv else None
        render_kpi_card(cols_row1[i], label, cv, dpct, spark, fmt)

    cols_row2 = st.columns(3)
    for j in range(3):
        label, cv, pv, spark, fmt = kpi_defs[4 + j]
        dpct = (cv / pv - 1) * 100 if pv else None
        render_kpi_card(cols_row2[j], label, cv, dpct, spark, fmt)

    # ---------- Sales Bridge / Waterfall ----------
    st.markdown('<h2 class="section-title">Sales Bridge — YoY Variance Decomposition</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">How Traffic, Conversion and Basket Size contribute to the dollar gap vs. prior year.</p>',
                unsafe_allow_html=True)

    wf_y = [vd["prior_sales"], vd["delta_traffic"], vd["delta_conversion"], vd["delta_aov"], 0]
    wf_x = ["Prior Year", "Traffic", "Conversion", "AOV", "Current"]
    wf_measure = ["absolute", "relative", "relative", "relative", "total"]

    def wf_color(i):
        if wf_measure[i] != "relative":
            return CHARCOAL
        return POS if wf_y[i] >= 0 else NEG

    waterfall = go.Figure(go.Waterfall(
        orientation="v",
        measure=wf_measure,
        x=wf_x,
        y=wf_y,
        text=[money_short(vd["prior_sales"]),
              f"{vd['delta_traffic']:+,.0f}",
              f"{vd['delta_conversion']:+,.0f}",
              f"{vd['delta_aov']:+,.0f}",
              money_short(cur["sales"])],
        textposition="outside",
        textfont=dict(family="Inter, sans-serif", size=11, color=CHARCOAL),
        marker=dict(color=[wf_color(i) for i in range(5)]),
        connector=dict(line=dict(color=BORDER, width=1)),
        hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>",
    ))
    waterfall.update_yaxes(tickprefix="$", tickformat=",.0f")
    theme(waterfall, height=320)
    st.plotly_chart(waterfall, use_container_width=True,
                    config={"displayModeBar": False})

    # ---------- Daily Pacing Trend ----------
    st.markdown('<h2 class="section-title">Daily Pacing</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Current period vs. same calendar window last year. Hover for exact daily gap.</p>',
                unsafe_allow_html=True)

    pri_daily = daily_series(pri_tx, pri_tr, py_start, py_end)
    # align prior series onto current dates for hover
    cur_dates = cur_daily["date"].tolist()
    pri_vals = pri_daily["sales"].tolist()
    pri_aligned = (pri_vals + [np.nan] * len(cur_dates))[: len(cur_dates)]

    pacing = go.Figure()
    pacing.add_trace(go.Scatter(
        x=cur_daily["date"], y=cur_daily["sales"], name="Current",
        mode="lines", line=dict(color=CHARCOAL, width=2.2),
        fill="tozeroy", fillcolor="rgba(180,151,90,0.10)",
        hovertemplate="%{x|%d %b}<br>Current: $%{y:,.0f}<extra></extra>",
    ))
    pacing.add_trace(go.Scatter(
        x=cur_daily["date"], y=pri_aligned, name="Prior Year",
        mode="lines", line=dict(color=GOLD, width=1.4, dash="dot"),
        hovertemplate="%{x|%d %b}<br>Prior Year: $%{y:,.0f}<extra></extra>",
    ))
    pacing.update_yaxes(tickprefix="$", tickformat=",.0f")
    theme(pacing, height=300)
    st.plotly_chart(pacing, use_container_width=True,
                    config={"displayModeBar": False})

# ============================================================
# TAB 2 — MERCHANDISING & BRAND DRILL-DOWN
# ============================================================
with tab2:
    st.markdown('<h2 class="section-title">Merchandising Hierarchy</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Drill from Merchandising Group → Category → Brand. '
                'Tile size = revenue; colour = YoY growth (terracotta negative, sage positive).</p>',
                unsafe_allow_html=True)

    level = st.radio("Drill level", ["Group", "Category", "Brand"], horizontal=True)
    if level == "Group":
        path = ["merch_group"]
    elif level == "Category":
        path = ["merch_group", "category"]
    else:
        path = ["merch_group", "category", "brand"]

    cur_h = cur_tx.copy()
    cur_h["revenue"] = cur_h["price"] * cur_h["units"]
    pri_h = pri_tx.copy()
    pri_h["revenue"] = pri_h["price"] * pri_h["units"]

    cur_agg = cur_h.groupby(path, dropna=False).agg(sales=("revenue", "sum")).reset_index()
    pri_agg = pri_h.groupby(path, dropna=False).agg(prior_sales=("revenue", "sum")).reset_index()
    tree_df = cur_agg.merge(pri_agg, on=path, how="left").fillna({"prior_sales": 0})
    tree_df["yoy"] = tree_df.apply(
        lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] * 100 if r["prior_sales"] else 0,
        axis=1)

    if len(tree_df):
        tm = px.treemap(
            tree_df, path=path, values="sales", color="yoy",
            color_continuous_scale=[
                (0.0, NEG), (0.35, "#D9B8A8"), (0.5, "#F4F1EC"),
                (0.65, "#B8C9A8"), (1.0, POS),
            ],
            color_continuous_midpoint=0,
            hover_data={"sales": ":$,.0f", "yoy": ":.1f"},
            labels={"sales": "Sales", "yoy": "YoY %"},
        )
        tm.update_traces(
            textfont=dict(family="Inter, sans-serif", size=11),
            marker=dict(line=dict(color="#FFFFFF", width=1.5)),
            hovertemplate="<b>%{label}</b><br>Sales: $%{value:,.0f}<br>YoY: %{color:.1f}%<extra></extra>",
        )
        tm.update_layout(coloraxis_colorbar=dict(
            title="YoY %", thickness=10, len=0.6,
            tickfont=dict(size=10, color=MUTED),
        ))
        theme(tm, height=460)
        st.plotly_chart(tm, use_container_width=True,
                        config={"displayModeBar": False})

    # ---------- Top 10 vs Bottom 10 brands ----------
    st.markdown('<h2 class="section-title">Top 10 Performing vs. Bottom 10 Lagging Brands</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Ranked by YoY growth %. Positive in sage, negative in terracotta.</p>',
                unsafe_allow_html=True)

    cur_b = aggregate(cur_tx, "brand")[["brand", "sales"]]
    pri_b = aggregate(pri_tx, "brand")[["brand", "sales"]].rename(columns={"sales": "prior_sales"})
    mb = cur_b.merge(pri_b, on="brand", how="left").fillna({"prior_sales": 0})
    mb["yoy"] = mb.apply(
        lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] * 100 if r["prior_sales"] else 0,
        axis=1)
    mb = mb.sort_values("yoy", ascending=False)

    top10 = mb.head(10).copy()
    bottom10 = mb.tail(10).copy().sort_values("yoy")  # worst first
    comb = pd.concat([top10, bottom10])
    comb["side"] = ["Top 10"] * len(top10) + ["Bottom 10"] * len(bottom10)

    if len(comb):
        bar = go.Figure()
        for side, color in [("Top 10", POS), ("Bottom 10", NEG)]:
            sub = comb[comb["side"] == side]
            bar.add_trace(go.Bar(
                y=sub["brand"], x=sub["yoy"], orientation="h", name=side,
                marker=dict(color=color),
                text=[f"{v:+.1f}%" for v in sub["yoy"]],
                textposition="outside",
                textfont=dict(family="Inter, sans-serif", size=10, color=CHARCOAL),
                hovertemplate="%{y}<br>YoY: %{x:+.1f}%<extra></extra>",
            ))
        bar.update_xaxes(ticksuffix="%", title_text="YoY growth %")
        bar.update_yaxes(autorange="reversed")
        bar.update_layout(barmode="overlay", showlegend=True)
        theme(bar, height=520)
        st.plotly_chart(bar, use_container_width=True,
                        config={"displayModeBar": False})

# ============================================================
# TAB 3 — BOUTIQUE & CLIENT DYNAMICS
# ============================================================
with tab3:
    st.markdown('<h2 class="section-title">Boutique Comparison</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Side-by-side Traffic, Conversion and AOV for the two Macau boutiques.</p>',
                unsafe_allow_html=True)

    store_cols = st.columns(2)
    for idx, s in enumerate(STORES):
        s_tx = cur_tx[cur_tx["store"] == s]
        s_pri = pri_tx[pri_tx["store"] == s]
        s_tr = cur_tr[cur_tr["store"] == s]
        s_tr_pri = pri_tr[pri_tr["store"] == s]
        sk = kpis(s_tx, s_tr)
        sp = kpis(s_pri, s_tr_pri)

        def d(k):
            return (sk[k] / sp[k] - 1) * 100 if sp[k] else None

        with store_cols[idx]:
            st.markdown(f"#### {s}")
            c1, c2, c3 = st.columns(3)
            render_kpi_card(c1, "Traffic", sk["visits"], d("visits"),
                            cur_daily["traffic"], lambda v: f"{v:,.0f}")
            render_kpi_card(c2, "Conversion", sk["conversion"], d("conversion"),
                            cur_daily["conversion"], lambda v: f"{v*100:.1f}%")
            render_kpi_card(c3, "AOV", sk["aov"], d("aov"),
                            cur_daily["aov"], lambda v: f"${v:,.0f}")

    # ---------- Gender & Category Mix (100% stacked) ----------
    st.markdown('<h2 class="section-title">Gender Mix Shift — Current Year vs. Prior Year</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Share of revenue by gender, normalised to 100% for each period.</p>',
                unsafe_allow_html=True)

    cur_gd = aggregate(cur_tx, "gender")[["gender", "sales"]].copy()
    cur_gd["period"] = "Current Year"
    pri_gd = aggregate(pri_tx, "gender")[["gender", "sales"]].copy()
    pri_gd["period"] = "Prior Year"
    gd = pd.concat([cur_gd, pri_gd])
    gd["total"] = gd.groupby("period")["sales"].transform("sum")
    gd["share"] = gd["sales"] / gd["total"] * 100

    if len(gd):
        gbar = px.bar(
            gd, x="period", y="share", color="gender", barmode="stack",
            color_discrete_map={"Women": GOLD, "Men": CHARCOAL, "Unisex": "#C5B9A5"},
            text=gd["share"].map(lambda v: f"{v:.0f}%"),
            labels={"share": "Revenue share %", "period": "", "gender": "Gender"},
        )
        gbar.update_traces(textposition="inside", textfont=dict(size=10, color="#FFFFFF"))
        gbar.update_yaxes(range=[0, 100], ticksuffix="%")
        theme(gbar, height=300)
        st.plotly_chart(gbar, use_container_width=True,
                        config={"displayModeBar": False})

# ============================================================
# TAB 4 — TOP 30 SKUs & DATA EXPLORER
# ============================================================
with tab4:
    st.markdown('<h2 class="section-title">Top 30 Key SKUs — Executive Table</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Ranked by revenue. Inline bar = revenue contribution %; '
                'YoY colour-coded green / red.</p>', unsafe_allow_html=True)

    cur_top = top_skus(cur_tx, n=30)
    pri_top = top_skus(pri_tx, n=30).rename(columns={"sales": "prior_sales"})

    if len(cur_top):
        m = cur_top.merge(pri_top[["sku", "prior_sales"]], on="sku", how="left").fillna({"prior_sales": 0})
        m["Rev %"] = m["sales"] / cur["sales"] * 100
        m["Units/Day"] = m["units"] / days_in_period
        m["YoY"] = m.apply(
            lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] * 100 if r["prior_sales"] else np.nan,
            axis=1)

        table = m[["sku_name", "brand", "merch_group", "category",
                    "units", "sales", "Rev %", "Units/Day", "YoY"]].copy()
        table.columns = ["SKU", "Brand", "Group", "Category",
                         "Units", "Sales", "Rev %", "Units/Day", "YoY %"]

        def color_yoy(v):
            if pd.isna(v):
                return f"color: {MUTED}"
            return f"color: {POS}; font-weight: 600" if v >= 0 else f"color: {NEG}; font-weight: 600"

        styled = (table.style
                  .format({"Sales": "${:,.0f}", "Rev %": "{:.1f}%",
                           "Units/Day": "{:.1f}", "YoY %": "{:+.1f}%",
                           "Units": "{:,.0f}"})
                  .applymap(color_yoy, subset=["YoY %"])
                  .bar(subset=["Rev %"], color="#E8DCC8"))

        st.dataframe(styled, use_container_width=True, hide_index=True, height=560)
    else:
        st.caption("No SKU data for the current filters.")

    # ---------- Export ----------
    st.markdown('<h2 class="section-title">Export</h2>', unsafe_allow_html=True)
    export = cur_tx.copy()
    export["revenue"] = export["price"] * export["units"]
    csv = export.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered transactions (CSV)",
        data=csv,
        file_name=f"transactions_{p_start}_{p_end}.csv",
        mime="text/csv",
    )
