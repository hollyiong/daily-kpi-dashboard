"""Daily KPI Reporting — POS sales, conversion, UPT, AOV
by merchandising group, brand, category, gender, store, and top 30 SKUs.
MTD/QTD/YTD vs same window last year (YoY)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import streamlit as st

from src.data_gen import (
    BRANDS_BY_GROUP, CATEGORIES_BY_GROUP, STORES, generate_data,
)
from src.kpi import (
    aggregate, filter_df, kpis, pct_change, period_bounds,
    slice_period, top_skus, yoy_same_period,
)

st.set_page_config(page_title="Daily KPI Reporting", page_icon="◆", layout="wide")

# ---------- Quiet-luxury CSS ----------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@400;500;600&family=Inter:wght@300;400;500&display=swap');
.stApp { background: #F5F1EA; color: #221E1A; font-family: 'Inter', sans-serif; font-weight: 300; }
h1, h2, h3 { font-family: 'Cormorant Garamond', serif !important; font-weight: 500 !important; color: #221E1A; }
.main-title { font-size: 3rem !important; line-height: 1.1 !important; margin: 0.4rem 0 0.2rem !important; }
.main-subtitle { font-size: 0.92rem; color: rgba(34,30,26,0.55); margin: 0 0 1.5rem; letter-spacing: 0.02em; }
.section-title { font-size: 1.35rem !important; margin: 1.6rem 0 0.4rem !important; }
.section-hint { font-size: 0.8rem; color: rgba(34,30,26,0.55); margin: 0 0 0.8rem; font-style: italic; }
.hero-eyebrow { font-size: 0.65rem; letter-spacing: 0.22em; text-transform: uppercase; color: #A8875A; margin-bottom: 6px; }
.kpi-card { background: #FBF8F2; border: 1px solid rgba(34,30,26,0.1); border-left: 3px solid #A8875A; padding: 14px 16px; margin-bottom: 8px; }
.kpi-label { font-size: 0.62rem; letter-spacing: 0.14em; text-transform: uppercase; color: rgba(34,30,26,0.55); margin-bottom: 4px; }
.kpi-value { font-family: 'Cormorant Garamond', serif; font-size: 1.75rem; font-weight: 500; line-height: 1.1; color: #221E1A; }
.kpi-delta { font-size: 0.72rem; margin-top: 4px; color: rgba(34,30,26,0.6); }
.kpi-delta.pos { color: #2E7D5B; }
.kpi-delta.neg { color: #B14A3A; }
[data-testid="stSidebar"] { background: #EFE9E1 !important; }
.stButton > button { background: #221E1A !important; color: #F5F1EA !important; border: none !important; border-radius: 0 !important; letter-spacing: 0.15em !important; text-transform: uppercase !important; font-size: 0.72rem !important; padding: 0.7rem 1.6rem !important; font-weight: 500 !important; }
div[data-testid="stSelectbox"] label, div[data-testid="stMultiSelect"] label, div[data-testid="stDateInput"] label { font-size: 0.72rem !important; letter-spacing: 0.12em !important; text-transform: uppercase !important; color: rgba(34,30,26,0.6) !important; font-weight: 500 !important; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def load_data():
    return generate_data()


tx, traffic = load_data()

# ---------- Header ----------
st.markdown('<div class="hero-eyebrow">Point-of-sale · Daily KPI</div>', unsafe_allow_html=True)
st.markdown('<h1 class="main-title">Daily KPI Reporting</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="main-subtitle">Sales, conversion, UPT and AOV — by merchandising group, brand, category, '
    'gender, and top 30 SKUs — with MTD / QTD / YTD and same-window-last-year (YoY) comparison.</p>',
    unsafe_allow_html=True,
)

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## Reporting period")
    max_date = tx["date"].max().date()
    min_date = tx["date"].min().date()
    report_date = st.date_input("Report date", value=max_date,
                                min_value=min_date, max_value=max_date)

    period_kind = st.selectbox(
        "Period",
        ["MTD", "QTD", "YTD", "Last 7 days", "Last 30 days"],
        help="All periods compare with the same calendar window last year.",
    )
    p_start, p_end = period_bounds(period_kind, report_date)
    py_start, py_end = yoy_same_period(p_start, p_end)
    st.caption(f"Current: {p_start} → {p_end}")
    st.caption(f"YoY prior: {py_start} → {py_end}")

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

# ---------- Filter + slice ----------
tx_f = tx.copy()
if group: tx_f = filter_df(tx_f, "merch_group", group)
if brand: tx_f = filter_df(tx_f, "brand", brand)
if category: tx_f = filter_df(tx_f, "category", category)
if gender: tx_f = filter_df(tx_f, "gender", gender)
if store: tx_f = filter_df(tx_f, "store", store)

tr_for_kpi = filter_df(traffic, "store", store) if store else traffic

cur_tx, _ = slice_period(tx_f, tr_for_kpi, p_start, p_end)
pri_tx, _ = slice_period(tx_f, tr_for_kpi, py_start, py_end)
cur_tr = slice_period(tx, tr_for_kpi, p_start, p_end)[1]
pri_tr = slice_period(tx, tr_for_kpi, py_start, py_end)[1]

cur = kpis(cur_tx, cur_tr)
pri = kpis(pri_tx, pri_tr)

# ---------- KPI tiles ----------
st.markdown('<h2 class="section-title">Headline KPIs</h2>', unsafe_allow_html=True)
st.markdown('<p class="section-hint">Conversion = transactions ÷ store traffic (traffic is store-wide, not brand-attributable).</p>', unsafe_allow_html=True)

def render_kpi(col, label, value, delta_pct, formatter):
    if delta_pct is None:
        delta_html = '<div class="kpi-delta">— vs prior year</div>'
    else:
        cls = "pos" if delta_pct >= 0 else "neg"
        arrow = "▲" if delta_pct >= 0 else "▼"
        delta_html = f'<div class="kpi-delta {cls}">{arrow} {abs(delta_pct):.1%} vs prior year</div>'
    col.markdown(
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{formatter(value)}</div>{delta_html}</div>',
        unsafe_allow_html=True,
    )

c1, c2, c3, c4 = st.columns(4)
render_kpi(c1, "Sales", cur["sales"], pct_change(cur["sales"], pri["sales"]), lambda v: f"${v:,.0f}")
render_kpi(c2, "Transactions", cur["transactions"], pct_change(cur["transactions"], pri["transactions"]), lambda v: f"{v:,}")
render_kpi(c3, "Units", cur["units"], pct_change(cur["units"], pri["units"]), lambda v: f"{v:,}")
render_kpi(c4, "Traffic", cur["visits"], pct_change(cur["visits"], pri["visits"]), lambda v: f"{v:,}")

c5, c6, c7, c8 = st.columns(4)
render_kpi(c5, "Conversion", cur["conversion"], pct_change(cur["conversion"], pri["conversion"]), lambda v: f"{v:.1%}")
render_kpi(c6, "UPT", cur["upt"], pct_change(cur["upt"], pri["upt"]), lambda v: f"{v:.2f}")
render_kpi(c7, "AOV", cur["aov"], pct_change(cur["aov"], pri["aov"]), lambda v: f"${v:,.0f}")
c8.empty()

# ---------- Daily trend ----------
st.markdown('<h2 class="section-title">Daily trend</h2>', unsafe_allow_html=True)
st.markdown('<p class="section-hint">Daily sales across the current period, compared with the same calendar days last year.</p>', unsafe_allow_html=True)

def daily_sales(df, start, end):
    days = pd.date_range(start, end, freq="D")
    base = pd.DataFrame({"date": days})
    if len(df) == 0:
        base["sales"] = 0.0
        return base
    d = df.copy()
    d["revenue"] = d["price"] * d["units"]
    agg = d.groupby("date").agg(sales=("revenue", "sum")).reset_index()
    base = base.merge(agg, on="date", how="left").fillna({"sales": 0.0})
    return base

cur_d = daily_sales(cur_tx, p_start, p_end)
pri_d = daily_sales(pri_tx, py_start, py_end)
pri_sales = pri_d["sales"].tolist()
pri_sales = (pri_sales + [np.nan] * len(cur_d))[: len(cur_d)]

chart_df = pd.DataFrame({
    "Date": cur_d["date"].values,
    "This year": cur_d["sales"].values,
    "Last year (same period)": pri_sales,
}).set_index("Date")
st.line_chart(chart_df, height=260)

# ---------- Breakdown tables ----------
def render_breakdown(title, hint, cur_tx, pri_tx, by):
    st.markdown(f'<h2 class="section-title">{title}</h2>', unsafe_allow_html=True)
    st.markdown(f'<p class="section-hint">{hint}</p>', unsafe_allow_html=True)
    cur_g = aggregate(cur_tx, by)
    pri_g = aggregate(pri_tx, by).rename(columns={
        "sales": "prior_sales", "units": "prior_units",
        "transactions": "prior_transactions", "upt": "prior_upt", "aov": "prior_aov",
    })
    if len(cur_g) == 0:
        st.caption("No current-period data for this filter.")
        return
    m = cur_g.merge(
        pri_g[[by, "prior_sales", "prior_units", "prior_transactions", "prior_upt"]],
        on=by, how="left",
    ).fillna({"prior_sales": 0, "prior_units": 0, "prior_transactions": 0, "prior_upt": 0})
    m["YoY Sales"] = m.apply(
        lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] if r["prior_sales"] else None, axis=1)
    m["YoY Units"] = m.apply(
        lambda r: (r["units"] - r["prior_units"]) / r["prior_units"] if r["prior_units"] else None, axis=1)
    m["YoY UPT"] = m.apply(
        lambda r: (r["upt"] - r["prior_upt"]) / r["prior_upt"] if r["prior_upt"] else None, axis=1)
    d = m[[by, "sales", "units", "transactions", "upt", "aov", "YoY Sales", "YoY Units", "YoY UPT"]].copy()
    d.columns = [by, "Sales", "Units", "Transactions", "UPT", "AOV", "YoY Sales", "YoY Units", "YoY UPT"]
    d["Sales"] = d["Sales"].map(lambda v: f"${v:,.0f}")
    d["AOV"] = d["AOV"].map(lambda v: f"${v:,.0f}")
    d["UPT"] = d["UPT"].map(lambda v: f"{v:.2f}")
    for c in ["YoY Sales", "YoY Units", "YoY UPT"]:
        d[c] = d[c].map(lambda v: f"{v:+.1%}" if pd.notna(v) else "—")
    st.dataframe(d, use_container_width=True, hide_index=True)

render_breakdown("By merchandising group", "Beauty, Fashion, Watch & Jewelry.", cur_tx, pri_tx, "merch_group")
render_breakdown("By brand", "Top 20 brands per group, sorted by current-period sales.", cur_tx, pri_tx, "brand")
render_breakdown("By category", "Leather Goods, Accessories, RTW, Shoes, Watches, Fine Jewelry, Skincare, Perfume, Cosmetic, Other.", cur_tx, pri_tx, "category")
render_breakdown("By gender", "Women, Men, Unisex.", cur_tx, pri_tx, "gender")

# ---------- Top 30 SKUs ----------
st.markdown('<h2 class="section-title">Top 30 key SKUs</h2>', unsafe_allow_html=True)
st.markdown('<p class="section-hint">Ranked by current-period revenue, with YoY comparison.</p>', unsafe_allow_html=True)

cur_top = top_skus(cur_tx, n=30)
pri_top = top_skus(pri_tx, n=30).rename(columns={
    "sales": "prior_sales", "units": "prior_units",
    "transactions": "prior_transactions", "upt": "prior_upt",
})
if len(cur_top) == 0:
    st.caption("No current-period data for this filter.")
else:
    m = cur_top.merge(
        pri_top[["sku", "prior_sales", "prior_units", "prior_transactions", "prior_upt"]],
        on="sku", how="left",
    ).fillna({"prior_sales": 0, "prior_units": 0, "prior_transactions": 0, "prior_upt": 0})
    m["YoY Sales"] = m.apply(
        lambda r: (r["sales"] - r["prior_sales"]) / r["prior_sales"] if r["prior_sales"] else None, axis=1)
    d = m[["sku_name", "brand", "merch_group", "category",
           "units", "sales", "transactions", "upt", "YoY Sales"]].copy()
    d.columns = ["SKU", "Brand", "Group", "Category", "Units", "Sales", "Transactions", "UPT", "YoY Sales"]
    d["Sales"] = d["Sales"].map(lambda v: f"${v:,.0f}")
    d["YoY Sales"] = d["YoY Sales"].map(lambda v: f"{v:+.1%}" if pd.notna(v) else "—")
    d["UPT"] = d["UPT"].map(lambda v: f"{v:.2f}")
    st.dataframe(d, use_container_width=True, hide_index=True)

# ---------- Export ----------
st.divider()
st.markdown('<h2 class="section-title">Export</h2>', unsafe_allow_html=True)
st.markdown('<p class="section-hint">Download the filtered current-period transactions for further analysis.</p>', unsafe_allow_html=True)

if len(cur_tx):
    export = cur_tx.copy()
    export["revenue"] = export["price"] * export["units"]
    csv = export.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download current-period transactions (CSV)",
        data=csv,
        file_name=f"transactions_{p_start}_{p_end}.csv",
        mime="text/csv",
    )
else:
    st.caption("Nothing to export — no current-period data for this filter.")
