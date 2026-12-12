"""Daily KPI Reporting — Executive Luxury Retail Intelligence
Alabaster editorial design, automated data storytelling, 360° analytics."""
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
    aggregate, filter_df, kpis, pct_change, period_bounds,
    slice_period, top_skus, yoy_same_period,
)

st.set_page_config(page_title="Daily KPI · Luxury Intelligence", page_icon="◆", layout="wide")

# ---------- PART A — Design System ----------
LUXURY_PALETTE = ["#1A1918", "#B89758", "#8C6D46", "#C5B9A5", "#4A4845", "#6E6A63", "#D4C4B0", "#A8875A"]
DOW_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@300;400;500;600&display=swap');

/* ---------- Base ---------- */
.stApp, .stApp * { color: #1A1918; }
.stApp { background: #FAF8F5; font-family: 'Inter', sans-serif; font-weight: 300; }
h1, h2, h3, h4 { font-family: 'Cormorant Garamond', serif !important; font-weight: 500 !important; color: #1A1918 !important; }
[data-testid="stAppViewContainer"] { background: #FAF8F5; }
[data-testid="stSidebar"] { background: #F3EFEA !important; }
[data-testid="stSidebar"] * { color: #1A1918 !important; }
[data-testid="stSidebar"] label { color: #6E6A63 !important; }
[data-testid="stHeader"] { background: rgba(250,248,245,0.9) !important; }

/* ---------- Markdown body ---------- */
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] span, [data-testid="stMarkdownContainer"] li,
[data-testid="stMarkdownContainer"] strong { color: #1A1918 !important; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: #6E6A63 !important; }

/* ---------- Headings / custom ---------- */
.main-title { font-family: 'Cormorant Garamond', serif !important; font-size: 3.2rem !important; line-height: 1.05 !important; margin: 0.4rem 0 0.2rem !important; font-weight: 500 !important; color: #1A1918 !important; }
.main-subtitle { font-size: 0.92rem; color: #6E6A63 !important; margin: 0 0 1.2rem; letter-spacing: 0.02em; }
.hero-eyebrow { font-size: 0.65rem; letter-spacing: 0.24em; text-transform: uppercase; color: #B89758 !important; margin-bottom: 4px; font-weight: 500; }
.section-title { font-size: 1.35rem !important; margin: 1.6rem 0 0.4rem !important; font-weight: 500 !important; color: #1A1918 !important; }
.section-hint { font-size: 0.8rem; color: #6E6A63 !important; margin: 0 0 0.9rem; font-style: italic; }

/* ---------- Executive Summary ---------- */
.exec-summary {
    background: linear-gradient(135deg, #FFFFFF 0%, #FAF8F5 100%);
    border: 1px solid #E5DFD5; border-left: 4px solid #B89758;
    padding: 30px 34px; margin: 1.5rem 0 1.8rem;
    box-shadow: 0 1px 2px rgba(26,25,24,0.03);
}
.exec-summary .eyebrow { font-size: 0.66rem; letter-spacing: 0.24em; text-transform: uppercase; color: #B89758 !important; margin-bottom: 14px; font-weight: 600; }
.exec-summary .headline { font-family: 'Cormorant Garamond', serif; font-size: 1.65rem; line-height: 1.25; color: #1A1918 !important; margin: 0 0 16px; font-weight: 500; font-style: italic; }
.exec-summary .body { font-size: 0.93rem; line-height: 1.75; color: #3A3633 !important; margin: 0; font-family: 'Inter', sans-serif; font-weight: 300; }
.exec-summary .body strong { color: #1A1918 !important; font-weight: 600; }

/* ---------- st.metric cards ---------- */
[data-testid="stMetric"] {
    background: #FFFFFF !important; border: 1px solid #E5DFD5;
    border-top: 3px solid #B89758; padding: 16px 18px 14px !important;
    border-radius: 0 !important; box-shadow: 0 1px 2px rgba(26,25,24,0.03);
}
[data-testid="stMetric"] * { color: #1A1918; }
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * {
    color: #6E6A63 !important; text-transform: uppercase !important;
    font-size: 0.66rem !important; letter-spacing: 0.14em !important; font-weight: 500 !important;
    font-family: 'Inter', sans-serif !important;
}
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * {
    font-family: 'Cormorant Garamond', serif !important; font-weight: 500 !important;
    color: #1A1918 !important; font-size: 2rem !important;
    font-variant-numeric: tabular-nums; line-height: 1.05 !important;
}
[data-testid="stMetricDelta"], [data-testid="stMetricDelta"] * {
    font-family: 'Inter', sans-serif !important; font-size: 0.72rem !important;
    font-weight: 500 !important; font-variant-numeric: tabular-nums;
}
[data-testid="stMetricDelta"] [data-testid="stMetricDeltaIcon-Up"] + div,
[data-testid="stMetricDelta"] [data-testid="stMetricDeltaIcon-Down"] + div { color: inherit !important; }

/* ---------- Tabs ---------- */
.stTabs [data-baseweb="tab-list"] { gap: 0; border-bottom: 1px solid #E5DFD5; background: transparent; }
.stTabs [data-baseweb="tab"] {
    background: transparent !important; border: none !important;
    padding: 12px 20px !important; font-family: 'Inter', sans-serif !important;
    font-size: 0.72rem !important; letter-spacing: 0.14em !important;
    text-transform: uppercase !important; color: #6E6A63 !important;
    font-weight: 500 !important; border-bottom: 2px solid transparent !important;
}
.stTabs [data-baseweb="tab"] * { color: #6E6A63 !important; }
.stTabs [aria-selected="true"] { color: #1A1918 !important; border-bottom: 2px solid #B89758 !important; }
.stTabs [aria-selected="true"] * { color: #1A1918 !important; }

/* ---------- Dataframes (glide-data-grid cells) ---------- */
[data-testid="stDataFrame"], [data-testid="stDataFrame"] * { color: #1A1918 !important; }
[data-testid="stDataFrame"] { border: 1px solid #E5DFD5 !important; font-variant-numeric: tabular-nums; }
[data-testid="stDataFrame"] canvas { color: #1A1918 !important; }

/* ---------- Selectbox / multiselect ---------- */
[data-baseweb="select"] > div { background: #FFFFFF !important; border-color: #E5DFD5 !important; border-radius: 0 !important; }
[data-baseweb="select"] * { color: #1A1918 !important; }
[data-baseweb="select"] svg { fill: #6E6A63 !important; }
[data-baseweb="tag"] { background: #F3EFEA !important; color: #1A1918 !important; }
[data-baseweb="tag"] * { color: #1A1918 !important; }
[data-baseweb="popover"] { background: #FFFFFF !important; }
[data-baseweb="popover"] * { color: #1A1918 !important; }
[data-baseweb="menu"] { background: #FFFFFF !important; }
[data-baseweb="menu"] li { color: #1A1918 !important; background: #FFFFFF !important; }
[data-baseweb="menu"] li:hover, [role="option"]:hover { background: #F3EFEA !important; }
[role="option"][aria-selected="true"] { background: #F3EFEA !important; color: #1A1918 !important; }
[data-baseweb="input"] { background: #FFFFFF !important; }
[data-baseweb="input"] * { color: #1A1918 !important; }
[data-baseweb="input"] input { color: #1A1918 !important; }

/* ---------- Date input ---------- */
[data-testid="stDateInput"] [data-baseweb="input"] input { color: #1A1918 !important; }
[data-testid="stDateInput"] svg { fill: #6E6A63 !important; }

/* ---------- Form labels ---------- */
div[data-testid="stSelectbox"] > label, div[data-testid="stMultiSelect"] > label,
div[data-testid="stDateInput"] > label, div[data-testid="stRadio"] > label {
    font-size: 0.7rem !important; letter-spacing: 0.12em !important;
    text-transform: uppercase !important; color: #6E6A63 !important; font-weight: 500 !important;
}

/* ---------- Buttons ---------- */
.stButton > button, .stDownloadButton > button {
    background: #1A1918 !important; color: #FAF8F5 !important;
    border: none !important; border-radius: 0 !important;
    letter-spacing: 0.15em !important; text-transform: uppercase !important;
    font-size: 0.7rem !important; padding: 0.7rem 1.6rem !important; font-weight: 500 !important;
}
.stButton > button:hover, .stDownloadButton > button:hover { background: #B89758 !important; }

/* ---------- Divider / alerts ---------- */
hr { border: none; border-top: 1px solid #E5DFD5 !important; margin: 1.8rem 0 !important; }
[data-testid="stAlert"] { background: #FBF8F2 !important; color: #1A1918 !important; border: 1px solid #E5DFD5 !important; }
[data-testid="stAlert"] * { color: #1A1918 !important; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

# ---------- Plotly theme helper ----------
def theme(fig, height=400):
    fig.update_layout(
        plot_bgcolor="#FFFFFF", paper_bgcolor="#FFFFFF",
        font=dict(family="Inter, sans-serif", color="#1A1918", size=11),
        title_font=dict(family="Cormorant Garamond, serif", color="#1A1918", size=14),
        margin=dict(l=20, r=20, t=30, b=20), height=height,
        hoverlabel=dict(
            bgcolor="#FFFFFF", bordercolor="#B89758",
            font=dict(family="Inter, sans-serif", size=11, color="#1A1918"),
        ),
        legend=dict(
            font=dict(family="Inter, sans-serif", size=10, color="#1A1918"),
            bgcolor="rgba(255,255,255,0.9)", bordercolor="#E5DFD5", borderwidth=1,
            title=dict(font=dict(color="#1A1918")),
        ),
    )
    fig.update_xaxes(
        showgrid=True, gridcolor="#E5DFD5", gridwidth=0.5, zeroline=False,
        tickfont=dict(size=10, color="#1A1918"),
        title_font=dict(family="Inter, sans-serif", color="#1A1918", size=11),
        linecolor="#E5DFD5", showline=True,
    )
    fig.update_yaxes(
        showgrid=True, gridcolor="#E5DFD5", gridwidth=0.5, zeroline=False,
        tickfont=dict(size=10, color="#1A1918"),
        title_font=dict(family="Inter, sans-serif", color="#1A1918", size=11),
        linecolor="#E5DFD5", showline=True,
    )
    # subplot titles
    for ann in fig.layout.annotations:
        ann.font = dict(family="Inter, sans-serif", color="#1A1918", size=11)
    # colorbars
    for trace in fig.data:
        if hasattr(trace, "colorbar") and trace.colorbar:
            trace.colorbar.tickfont = dict(color="#1A1918", size=10, family="Inter, sans-serif")
            trace.colorbar.title = dict(font=dict(color="#1A1918", size=11, family="Inter, sans-serif"))
    return fig

# ---------- Load data ----------
@st.cache_data(show_spinner=False)
def load_data():
    return generate_data()

tx, traffic = load_data()

# ---------- Header ----------
st.markdown('<div class="hero-eyebrow">Point-of-Sale · Retail Intelligence</div>', unsafe_allow_html=True)
st.markdown('<h1 class="main-title">Daily KPI Reporting</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="main-subtitle">Sales, conversion, UPT and AOV — sliced by merchandising group, brand, '
    'category, gender and top 30 SKUs — with automated executive read and YoY pulse.</p>',
    unsafe_allow_html=True,
)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## Reporting period")
    max_date = tx["date"].max().date()
    min_date = tx["date"].min().date()
    report_date = st.date_input("Report date", value=max_date, min_value=min_date, max_value=max_date)

    period_kind = st.selectbox("Period", ["MTD", "QTD", "YTD", "Last 7 days", "Last 30 days"])
    p_start, p_end = period_bounds(period_kind, report_date)
    py_start, py_end = yoy_same_period(p_start, p_end)
    st.caption(f"Current · {p_start} → {p_end}")
    st.caption(f"Prior year · {py_start} → {py_end}")

    st.divider()
    st.markdown("## Filters")
    group = st.multiselect("Merchandising group", list(BRANDS_BY_GROUP.keys()))
    brand_pool = ([b for g in group for b in BRANDS_BY_GROUP[g]] if group
                  else [b for bs in BRANDS_BY_GROUP.values() for b in bs])
    cat_pool = ([c for g in group for c in CATEGORIES_BY_GROUP[g]] if group
                else [c for cs in CATEGORIES_BY_GROUP.values() for c in cs])
    brand = st.multiselect("Brand", sorted(brand_pool))
    category = st.multiselect("Category", sorted(set(cat_pool)))
    gender = st.multiselect("Gender", ["Women", "Men", "Unisex"])
    store = st.multiselect("Store", STORES)

# ---------- Filter & slice ----------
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
    st.info("No current-period data for the selected filters. Adjust your filters or period.")
    st.stop()

# ---------- PART B — Automated Executive Data Storytelling ----------
def build_exec_summary(cur_tx, pri_tx, cur, pri, period_label, days):
    sales_pct = ((cur["sales"] - pri["sales"]) / pri["sales"] * 100) if pri["sales"] else 0
    direction = "up" if sales_pct >= 0 else "down"

    # Top / lagging group by $ contribution
    cur_g = aggregate(cur_tx, "merch_group")[["merch_group", "sales"]]
    pri_g = aggregate(pri_tx, "merch_group")[["merch_group", "sales"]].rename(columns={"sales": "prior_sales"})
    mg = cur_g.merge(pri_g, on="merch_group", how="left").fillna(0)
    mg["growth"] = mg["sales"] - mg["prior_sales"]
    mg["yoy"] = mg.apply(lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] * 100
                         if r["prior_sales"] else 0, axis=1)
    top_g = mg.sort_values("growth", ascending=False).iloc[0]
    lag_g = mg.sort_values("growth", ascending=True).iloc[0]

    # Lever diagnosis (log-ratio attribution)
    def lr(a, b): return math.log(a / b) if a > 0 and b > 0 else 0.0
    l_conv = lr(cur["conversion"], pri["conversion"])
    l_atv = lr(cur["aov"], pri["aov"])
    l_traf = lr(cur["visits"], pri["visits"])
    contribs = {"conversion": abs(l_conv), "atv": abs(l_atv), "traffic": abs(l_traf)}
    lever = max(contribs, key=contribs.get)

    conv_pct = (cur["conversion"] / pri["conversion"] - 1) * 100 if pri["conversion"] else 0
    atv_pct = (cur["aov"] / pri["aov"] - 1) * 100 if pri["aov"] else 0
    traf_pct = (cur["visits"] / pri["visits"] - 1) * 100 if pri["visits"] else 0

    # Hero SKU
    sku_top = top_skus(cur_tx, n=1)
    hero = sku_top.iloc[0] if len(sku_top) else None
    hero_upd = (hero["units"] / days) if hero is not None and days else 0
    hero_share = (hero["sales"] / cur["sales"] * 100) if hero is not None and cur["sales"] else 0

    # Lagging segment
    def lag_by(df_cur, df_pri, dim):
        c = aggregate(df_cur, dim)[[dim, "sales"]]
        p = aggregate(df_pri, dim)[[dim, "sales"]].rename(columns={"sales": "prior_sales"})
        m = c.merge(p, on=dim, how="left").fillna(0)
        m["yoy"] = m.apply(lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] * 100
                           if r["prior_sales"] else None, axis=1)
        m = m.dropna(subset=["yoy"])
        return m.sort_values("yoy").iloc[0] if len(m) > 1 else None

    lag_gen = lag_by(cur_tx, pri_tx, "gender")
    lag_cat = lag_by(cur_tx, pri_tx, "category")
    lag_seg = None
    if lag_gen is not None and lag_gen["yoy"] < 0:
        lag_seg = f"<strong>{lag_gen['gender']}</strong> down <strong>{lag_gen['yoy']:.1f}%</strong> YoY"
    elif lag_cat is not None and lag_cat["yoy"] < 0:
        lag_seg = f"<strong>{lag_cat['category']}</strong> down <strong>{lag_cat['yoy']:.1f}%</strong> YoY"

    # Headline (1 italic sentence)
    lever_phrase = {
        "conversion": f"conversion ({cur['conversion']*100:.1f}%) is doing the work",
        "atv":        f"basket size (ATV ${cur['aov']:,.0f}) is doing the work",
        "traffic":    f"incremental footfall is doing the work",
    }[lever]
    top_phrase = f"{top_g['merch_group']} led growth" if top_g["growth"] > 0 else "the portfolio held flat"
    headline = f"{top_phrase}, but {lever_phrase}."

    # Body (3–4 sentences)
    body = []
    body.append(f"{period_label} sales reached <strong>${cur['sales']:,.0f}</strong>, "
                f"{direction} <strong>{abs(sales_pct):.1f}%</strong> vs. prior year.")
    body.append(f"<strong>{top_g['merch_group']}</strong> contributed <strong>+${top_g['growth']:,.0f}</strong> "
                f"of incremental revenue, while <strong>{lag_g['merch_group']}</strong> "
                f"trailed at <strong>{lag_g['yoy']:+.1f}%</strong> YoY.")
    body.append({
        "conversion": f"Conversion moved {pri['conversion']*100:.1f}% → {cur['conversion']*100:.1f}% "
                     f"({conv_pct:+.1f}%), while ATV held at ${cur['aov']:,.0f} ({atv_pct:+.1f}%) — "
                     f"the team is closing more of the traffic already on the floor rather than trading up.",
        "atv": f"ATV moved ${pri['aov']:,.0f} → ${cur['aov']:,.0f} ({atv_pct:+.1f}%), while conversion held at "
              f"{cur['conversion']*100:.1f}% ({conv_pct:+.1f}%) — higher-ticket composition is driving the gain, "
              f"not more visitors.",
        "traffic": f"Store traffic moved {pri['visits']:,} → {cur['visits']:,} ({traf_pct:+.1f}%), while conversion "
                  f"and ATV held — incremental footfall is doing the work, and floor coverage is the lever to protect.",
    }[lever])
    if hero is not None:
        body.append(f"<strong>Hero SKU velocity:</strong> {hero['sku_name']} at "
                    f"<strong>{hero_upd:.1f} units/day</strong> ({hero_share:.1f}% of period sales).")
    if lag_seg:
        body.append(f"<strong>Watch today:</strong> {lag_seg} — a floor coaching opportunity.")
    return headline, " ".join(body)

headline, body = build_exec_summary(cur_tx, pri_tx, cur, pri, period_kind, days_in_period)

st.markdown(f"""
<div class="exec-summary">
  <div class="eyebrow">Executive Summary · {period_kind}</div>
  <div class="headline">{headline}</div>
  <p class="body">{body}</p>
</div>
""", unsafe_allow_html=True)

# ---------- PART C — 360° Analytics Tabs ----------
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Executive Overview", "Brand Quadrant", "Pareto & SKU", "Basket Affinity", "Weekend Pulse",
])

# ============================================================
# TAB 1 — Executive Overview & YoY Pulse
# ============================================================
with tab1:
    st.markdown('<h2 class="section-title">Headline KPIs</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Conversion = transactions ÷ store traffic (traffic is store-wide, not brand-attributable).</p>',
                unsafe_allow_html=True)

    def delta(cur_v, pri_v): return round((cur_v / pri_v - 1) * 100, 1) if pri_v else None

    r1c1, r1c2, r1c3, r1c4 = st.columns(4)
    r1c1.metric("Sales (YoY %)", f"${cur['sales']:,.0f}", delta=delta(cur["sales"], pri["sales"]))
    r1c2.metric("Transactions (YoY %)", f"{cur['transactions']:,}", delta=delta(cur["transactions"], pri["transactions"]))
    r1c3.metric("Units (YoY %)", f"{cur['units']:,}", delta=delta(cur["units"], pri["units"]))
    r1c4.metric("Traffic (YoY %)", f"{cur['visits']:,}", delta=delta(cur["visits"], pri["visits"]))

    r2c1, r2c2, r2c3, r2c4 = st.columns(4)
    r2c1.metric("Conversion % (YoY %)", f"{cur['conversion']*100:.2f}%", delta=delta(cur["conversion"], pri["conversion"]))
    r2c2.metric("UPT (YoY %)", f"{cur['upt']:.2f}", delta=delta(cur["upt"], pri["upt"]))
    r2c3.metric("AOV (YoY %)", f"${cur['aov']:,.0f}", delta=delta(cur["aov"], pri["aov"]))
    r2c4.empty()

    # Rolling 30-day YoY dual-trend
    st.markdown('<h2 class="section-title">Rolling 30-Day Pulse</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Rolling 30-day sales and conversion, current year vs. same window last year.</p>',
                unsafe_allow_html=True)

    def rolling_series(df_tx, df_tr, date_range, window=30):
        d = df_tx.copy()
        d["revenue"] = d["price"] * d["units"]
        daily = d.groupby("date").agg(sales=("revenue", "sum"), txns=("order_id", "nunique")).reset_index()
        daily_tr = df_tr.groupby("date").agg(traffic=("traffic", "sum")).reset_index()
        merged = daily.merge(daily_tr, on="date", how="outer").fillna(0).sort_values("date")
        merged["rolling_sales"] = merged["sales"].rolling(window=window, min_periods=1).sum()
        merged["rolling_txns"] = merged["txns"].rolling(window=window, min_periods=1).sum()
        merged["rolling_traffic"] = merged["traffic"].rolling(window=window, min_periods=1).sum()
        merged["rolling_conv"] = merged.apply(
            lambda r: r["rolling_txns"] / r["rolling_traffic"] if r["rolling_traffic"] > 0 else 0, axis=1)
        target = pd.DataFrame({"date": pd.to_datetime(list(date_range))})
        return target.merge(merged[["date", "rolling_sales", "rolling_conv"]], on="date", how="left").fillna(0)

    cur_days = pd.date_range(p_start, p_end)
    pri_days = pd.date_range(py_start, py_end)
    cur_roll = rolling_series(tx_f, tr_for_kpi, cur_days)
    pri_roll = rolling_series(tx_f, tr_for_kpi, pri_days)

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        subplot_titles=("Rolling 30-Day Sales", "Rolling 30-Day Conversion %"),
                        vertical_spacing=0.14)
    fig.add_trace(go.Scatter(x=cur_roll["date"], y=cur_roll["rolling_sales"], name="This year",
                             line=dict(color="#1A1918", width=2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=cur_roll["date"], y=pri_roll["rolling_sales"], name="Prior year",
                             line=dict(color="#B89758", width=1.5, dash="dot")), row=1, col=1)
    fig.add_trace(go.Scatter(x=cur_roll["date"], y=cur_roll["rolling_conv"], name="This year",
                             line=dict(color="#1A1918", width=2), showlegend=False), row=2, col=1)
    fig.add_trace(go.Scatter(x=cur_roll["date"], y=pri_roll["rolling_conv"], name="Prior year",
                             line=dict(color="#B89758", width=1.5, dash="dot"), showlegend=False), row=2, col=1)
    fig.update_yaxes(title_text="Sales ($)", row=1, col=1)
    fig.update_yaxes(title_text="Conversion %", tickformat=".1%", row=2, col=1)
    theme(fig, height=420)
    st.plotly_chart(fig, use_container_width=True)

    # Category mix donut
    st.markdown('<h2 class="section-title">Category Mix</h2>', unsafe_allow_html=True)
    cur_cat = aggregate(cur_tx, "category")
    if len(cur_cat):
        donut = go.Figure(data=[go.Pie(
            labels=cur_cat["category"], values=cur_cat["sales"], hole=0.62,
            marker=dict(colors=LUXURY_PALETTE, line=dict(color="#FFFFFF", width=2)),
            textinfo="label+percent",
            textfont=dict(family="Inter", size=11, color="#1A1918"),
            hovertemplate="<b>%{label}</b><br>Sales: $%{value:,.0f}<br>Share: %{percent}<extra></extra>",
        )])
        donut.update_layout(showlegend=True, margin=dict(l=20, r=20, t=20, b=20), height=340)
        theme(donut, height=340)
        donut.update_layout(legend=dict(font=dict(color="#1A1918", size=11)))
        theme(donut, height=340)
        st.plotly_chart(donut, use_container_width=True)

    # Group / gender breakdowns
    with st.expander("Group · Gender breakdowns"):
        for dim, title in [("merch_group", "By Merchandising Group"), ("gender", "By Gender")]:
            st.markdown(f"**{title}**")
            c = aggregate(cur_tx, dim)
            p = aggregate(pri_tx, dim).rename(columns={"sales": "prior_sales"})
            m = c.merge(p[[dim, "prior_sales"]], on=dim, how="left").fillna(0)
            m["YoY Sales"] = m.apply(lambda r: f"{(r['sales']-r['prior_sales'])/r['prior_sales']*100:+.1f}%"
                                     if r["prior_sales"] else "—", axis=1)
            disp = m[[dim, "sales", "units", "transactions", "upt", "aov", "YoY Sales"]].copy()
            disp.columns = [dim.title(), "Sales", "Units", "Transactions", "UPT", "AOV", "YoY Sales"]
            disp["Sales"] = disp["Sales"].map(lambda v: f"${v:,.0f}")
            disp["AOV"] = disp["AOV"].map(lambda v: f"${v:,.0f}")
            disp["UPT"] = disp["UPT"].map(lambda v: f"{v:.2f}")
            st.dataframe(disp, use_container_width=True, hide_index=True)

# ============================================================
# TAB 2 — Brand Quadrant Matrix
# ============================================================
with tab2:
    st.markdown('<h2 class="section-title">Brand Quadrant Matrix</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">All brands plotted by period revenue (X) vs. YoY growth % (Y), '
                'sized by ATV. Quadrants split on the median of each axis.</p>', unsafe_allow_html=True)

    cur_b = aggregate(cur_tx, "brand")[["brand", "sales", "aov", "units", "transactions", "upt"]]
    pri_b = aggregate(pri_tx, "brand")[["brand", "sales"]].rename(columns={"sales": "prior_sales"})
    mb = cur_b.merge(pri_b, on="brand", how="left").fillna({"prior_sales": 0})
    mb["yoy"] = mb.apply(lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] * 100
                         if r["prior_sales"] else 0, axis=1)

    if len(mb) < 2:
        st.caption("Select a wider brand set to see the quadrant matrix.")
    else:
        med_x = mb["sales"].median()
        med_y = mb["yoy"].median()

        def quad(r):
            if r["sales"] >= med_x and r["yoy"] >= med_y:  return "Star Performers"
            if r["sales"] >= med_x:                          return "Cash Cows"
            if r["yoy"] >= med_y:                            return "Rising Challengers"
            return "Watchlist"
        mb["quadrant"] = mb.apply(quad, axis=1)

        color_map = {"Star Performers": "#B89758", "Cash Cows": "#1A1918",
                     "Rising Challengers": "#8C6D46", "Watchlist": "#6E6A63"}

        scatter = px.scatter(
            mb, x="sales", y="yoy", size="aov", color="quadrant",
            hover_name="brand", color_discrete_map=color_map,
            labels={"sales": "Period Net Sales ($)", "yoy": "YoY Growth %", "aov": "ATV ($)"},
            size_max=42,
        )
        scatter.update_traces(marker=dict(line=dict(width=1, color="#FFFFFF"), opacity=0.85))
        scatter.add_hline(y=med_y, line_dash="dot", line_color="#6E6A63", opacity=0.5,
                          annotation_text=f"Median YoY {med_y:+.1f}%", annotation_position="bottom right")
        scatter.add_vline(x=med_x, line_dash="dot", line_color="#6E6A63", opacity=0.5,
                          annotation_text=f"Median ${med_x:,.0f}", annotation_position="top right")
        scatter.update_xaxes(tickprefix="$", tickformat=",.0f")
        scatter.update_yaxes(ticksuffix="%")
        theme(scatter, height=520)
        st.plotly_chart(scatter, use_container_width=True)

        # Brand scorecard
        st.markdown('<h2 class="section-title">Brand Scorecard</h2>', unsafe_allow_html=True)
        rank = mb.sort_values("sales", ascending=False).copy()
        rank["YoY Sales"] = rank["yoy"].map(lambda v: f"{v:+.1f}%")
        rank["ATV"] = rank["aov"].map(lambda v: f"${v:,.0f}")
        rank["Sales"] = rank["sales"].map(lambda v: f"${v:,.0f}")
        rank["UPT"] = rank["upt"].map(lambda v: f"{v:.2f}")
        disp = rank[["brand", "quadrant", "Sales", "YoY Sales", "ATV", "Units", "Transactions", "UPT"]].copy()
        disp.columns = ["Brand", "Quadrant", "Sales", "YoY Sales", "ATV", "Units", "Txns", "UPT"]
        st.dataframe(disp, use_container_width=True, hide_index=True, height=400)

# ============================================================
# TAB 3 — Pareto 80/20 & Top 30 SKU Velocity
# ============================================================
with tab3:
    st.markdown('<h2 class="section-title">Pareto 80/20 — SKU Revenue Concentration</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Cumulative share of revenue by SKU, ranked highest to lowest. '
                'Top 30 threshold marked.</p>', unsafe_allow_html=True)

    tx_rev = cur_tx.copy()
    tx_rev["revenue"] = tx_rev["price"] * tx_rev["units"]
    sku_rev = (tx_rev.groupby(["sku", "sku_name"])["revenue"].sum()
               .reset_index().sort_values("revenue", ascending=False).reset_index(drop=True))
    sku_rev["rank"] = sku_rev.index + 1
    sku_rev["cum_pct"] = sku_rev["revenue"].cumsum() / sku_rev["revenue"].sum() * 100
    sku_rev["rev_pct"] = sku_rev["revenue"] / sku_rev["revenue"].sum() * 100

    if len(sku_rev) > 1:
        pareto = make_subplots(specs=[[{"secondary_y": True}]])
        pareto.add_trace(go.Bar(x=sku_rev["rank"], y=sku_rev["revenue"], name="Revenue",
                                marker_color="#B89758", opacity=0.9), secondary_y=False)
        pareto.add_trace(go.Scatter(x=sku_rev["rank"], y=sku_rev["cum_pct"], name="Cumulative %",
                                    line=dict(color="#1A1918", width=2), mode="lines+markers",
                                    marker=dict(size=4)), secondary_y=True)
        if len(sku_rev) >= 30:
            pareto.add_vline(x=30, line_dash="dash", line_color="#8C6D46",
                             annotation_text="Top 30", annotation_position="top")
        pareto.add_hline(y=80, line_dash="dash", line_color="#8C6D46", secondary_y=True,
                         annotation_text="80%", annotation_position="bottom left")
        pareto.update_yaxes(title_text="Revenue ($)", tickprefix="$", tickformat=",.0f", secondary_y=False)
        pareto.update_yaxes(title_text="Cumulative %", range=[0, 105], secondary_y=True)
        pareto.update_xaxes(title_text="SKU Rank")
        theme(pareto, height=420)
        st.plotly_chart(pareto, use_container_width=True)

        top30 = sku_rev.head(30).copy()
        top30_cum = top30["cum_pct"].iloc[-1]
        st.caption(f"Top 30 SKUs = {top30_cum:.1f}% of period revenue.")

    st.markdown('<h2 class="section-title">Top 30 Key SKUs — Velocity Scorecard</h2>', unsafe_allow_html=True)
    cur_top = top_skus(cur_tx, n=30)
    pri_top = top_skus(pri_tx, n=30).rename(columns={"sales": "prior_sales"})
    if len(cur_top):
        m = cur_top.merge(pri_top[["sku", "prior_sales"]], on="sku", how="left").fillna(0)
        m["YoY"] = m.apply(lambda r: f"{(r['sales']-r['prior_sales'])/r['prior_sales']*100:+.1f}%"
                           if r["prior_sales"] else "—", axis=1)
        m["Rev %"] = (m["sales"] / cur["sales"] * 100).map(lambda v: f"{v:.1f}%")
        m["Units/Day"] = (m["units"] / days_in_period).map(lambda v: f"{v:.1f}")
        disp = m[["sku_name", "brand", "merch_group", "category", "units", "sales", "Rev %", "Units/Day", "YoY"]].copy()
        disp.columns = ["SKU", "Brand", "Group", "Category", "Units", "Sales", "Rev %", "Units/Day", "YoY"]
        disp["Sales"] = disp["Sales"].map(lambda v: f"${v:,.0f}")
        st.dataframe(disp, use_container_width=True, hide_index=True, height=520)

# ============================================================
# TAB 4 — Basket Affinity & Cross-Selling Intelligence
# ============================================================
with tab4:
    st.markdown('<h2 class="section-title">Basket Affinity — Single vs. Multi-Item</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">A "multi-item" order = more than one distinct SKU in a single '
                'transaction. ATV lift quantifies the add-on opportunity.</p>', unsafe_allow_html=True)

    order_skus = cur_tx.groupby("order_id").agg(n_skus=("sku", "nunique")).reset_index()
    single_ids = set(order_skus[order_skus["n_skus"] == 1]["order_id"])
    multi_ids = set(order_skus[order_skus["n_skus"] > 1]["order_id"])

    single_tx = cur_tx[cur_tx["order_id"].isin(single_ids)].copy()
    multi_tx = cur_tx[cur_tx["order_id"].isin(multi_ids)].copy()
    single_tx["revenue"] = single_tx["price"] * single_tx["units"]
    multi_tx["revenue"] = multi_tx["price"] * multi_tx["units"]

    single_atv = single_tx["revenue"].sum() / len(single_ids) if single_ids else 0
    multi_atv = multi_tx["revenue"].sum() / len(multi_ids) if multi_ids else 0
    lift = ((multi_atv / single_atv) - 1) * 100 if single_atv else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Single-item orders", f"{len(single_ids):,}")
    c2.metric("Multi-item orders", f"{len(multi_ids):,}")
    c3.metric("Single-item ATV", f"${single_atv:,.0f}")
    c4.metric("Multi-item ATV", f"${multi_atv:,.0f}", delta=round(lift, 1))

    # Category pairs
    st.markdown('<h2 class="section-title">Top Category Pairs</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Categories co-occurring within the same multi-item order — '
                'the most common cross-sell paths.</p>', unsafe_allow_html=True)

    if len(multi_tx):
        cat_pairs = Counter()
        for _, grp in multi_tx.groupby("order_id"):
            for a, b in combinations(sorted(set(grp["category"])), 2):
                cat_pairs[(a, b)] += 1
        top_cat_pairs = pd.DataFrame([
            {"Pair": f"{a}  +  {b}", "Orders": c} for (a, b), c in cat_pairs.most_common(12)
        ])
        if len(top_cat_pairs):
            bar = go.Figure(go.Bar(
                x=top_cat_pairs["Orders"], y=top_cat_pairs["Pair"], orientation="h",
                marker=dict(color="#B89758"),
                text=top_cat_pairs["Orders"], textposition="outside",
                textfont=dict(family="Inter", size=11, color="#1A1918"),
            ))
            bar.update_yaxes(autorange="reversed", title_text="")
            bar.update_xaxes(title_text="Multi-item orders")
            theme(bar, height=380)
            st.plotly_chart(bar, use_container_width=True)
        else:
            st.caption("No multi-item orders in this period.")

        # Brand pairs
        st.markdown('<h2 class="section-title">Top Brand Pairs</h2>', unsafe_allow_html=True)
        brand_pairs = Counter()
        for _, grp in multi_tx.groupby("order_id"):
            for a, b in combinations(sorted(set(grp["brand"])), 2):
                brand_pairs[(a, b)] += 1
        top_brand_pairs = pd.DataFrame([
            {"Pair": f"{a}  +  {b}", "Orders": c} for (a, b), c in brand_pairs.most_common(12)
        ])
        if len(top_brand_pairs):
            st.dataframe(top_brand_pairs, use_container_width=True, hide_index=True)
        else:
            st.caption("No cross-brand pairs in this period.")
    else:
        st.caption("No multi-item orders in this period.")

# ============================================================
# TAB 5 — Weekend Pulse
# ============================================================
with tab5:
    st.markdown('<h2 class="section-title">Day-of-Week Elasticity</h2>', unsafe_allow_html=True)
    st.markdown('<p class="section-hint">Average daily metrics by day of week and merchandising group. '
                'Weekend (Fri–Sun) is highlighted in the bar view below.</p>', unsafe_allow_html=True)

    tx_dow = cur_tx.copy()
    tx_dow["revenue"] = tx_dow["price"] * tx_dow["units"]
    tx_dow["dow"] = tx_dow["date"].dt.dayofweek

    tr_dow = cur_tr.groupby("date").agg(traffic=("traffic", "sum")).reset_index()
    tr_dow["dow"] = tr_dow["date"].dt.dayofweek

    daily_group = (tx_dow.groupby(["date", "dow", "merch_group"])
                   .agg(sales=("revenue", "sum"), txns=("order_id", "nunique")).reset_index())
    daily_group = daily_group.merge(tr_dow[["date", "traffic"]], on="date", how="left")

    grp_dow = daily_group.groupby(["merch_group", "dow"]).agg(
        avg_sales=("sales", "mean"), avg_txns=("txns", "mean"), avg_traffic=("traffic", "mean")).reset_index()
    grp_dow["avg_conv"] = grp_dow["avg_txns"] / grp_dow["avg_traffic"]
    grp_dow["avg_atv"] = grp_dow["avg_sales"] / grp_dow["avg_txns"]
    grp_dow["dow_name"] = grp_dow["dow"].map(dict(enumerate(DOW_NAMES)))

    if len(grp_dow):
        # Heatmap: Conversion by Group × DOW
        pivot_conv = grp_dow.pivot_table(index="merch_group", columns="dow_name", values="avg_conv")
        pivot_conv = pivot_conv.reindex(columns=DOW_NAMES)

        st.markdown("**Conversion % by group and day of week**")
        hm = go.Figure(data=go.Heatmap(
            z=pivot_conv.values * 100,
            x=pivot_conv.columns.tolist(),
            y=pivot_conv.index.tolist(),
            colorscale=[[0, "#FAF8F5"], [1, "#B89758"]],
            text=np.round(pivot_conv.values * 100, 1),
            texttemplate="%{text}%",
            textfont=dict(family="Inter", size=11, color="#1A1918"),
            colorbar=dict(title="Conv %", thickness=10, len=0.7),
            hovertemplate="Group: %{y}<br>Day: %{x}<br>Conversion: %{z:.2f}%<extra></extra>",
        ))
        hm.update_xaxes(title_text="")
        hm.update_yaxes(title_text="")
        theme(hm, height=280)
        st.plotly_chart(hm, use_container_width=True)

        # Weekday vs Weekend grouped bar
        st.markdown('<h2 class="section-title">Weekday vs. Weekend (Fri–Sun)</h2>', unsafe_allow_html=True)
        grp_dow["period"] = grp_dow["dow"].map(lambda d: "Weekend (Fri–Sun)" if d >= 4 else "Weekday (Mon–Thu)")

        wk = (grp_dow.groupby(["merch_group", "period"])
              .apply(lambda g: pd.Series({
                  "Sales / day": g["avg_sales"].mean(),
                  "Conversion": (g["avg_txns"].sum() / g["avg_traffic"].sum()) if g["avg_traffic"].sum() else 0,
                  "ATV": (g["avg_sales"].sum() / g["avg_txns"].sum()) if g["avg_txns"].sum() else 0,
              })).reset_index())

        for metric, fmt, title in [
            ("Sales / day", "$%{text}", "Average Daily Sales"),
            ("Conversion", "%{text}", "Conversion %"),
            ("ATV", "$%{text}", "ATV"),
        ]:
            val_col = metric
            fig_bar = px.bar(
                wk, x="merch_group", y=val_col, color="period", barmode="group",
                color_discrete_map={"Weekday (Mon–Thu)": "#1A1918", "Weekend (Fri–Sun)": "#B89758"},
                labels={"merch_group": "", val_col: title},
            )
            fig_bar.update_traces(texttemplate="%{y:.2f}" if metric == "Conversion" else "$%{y:,.0f}",
                                  textposition="outside", textfont=dict(family="Inter", size=10))
            if metric == "Conversion":
                fig_bar.update_yaxes(tickformat=".1%")
            theme(fig_bar, height=320)
            st.plotly_chart(fig_bar, use_container_width=True)

# ---------- Export ----------
st.divider()
st.markdown('<h2 class="section-title">Export</h2>', unsafe_allow_html=True)
export = cur_tx.copy()
export["revenue"] = export["price"] * export["units"]
csv = export.to_csv(index=False).encode("utf-8")
st.download_button(
    "Download current-period transactions (CSV)",
    data=csv, file_name=f"transactions_{p_start}_{p_end}.csv", mime="text/csv",
)
