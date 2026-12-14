"""KPI aggregations for Daily KPI Reporting."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Optional

import pandas as pd


def yoy_same_period(start: date, end: date) -> tuple[date, date]:
    """Return the same calendar window in the prior year."""
    def shift(d: date) -> date:
        try:
            return d.replace(year=d.year - 1)
        except ValueError:
            return d.replace(year=d.year - 1, day=28)
    return shift(start), shift(end)


def period_bounds(kind: str, report_date: date) -> tuple[date, date]:
    """Period selector. Supports Yesterday / MTD / QTD / YTD / Last 7D / Last 30D
    plus legacy aliases Last 7 days / Last 30 days."""
    if kind in ("Yesterday", "YESTERDAY"):
        d = report_date - timedelta(days=1)
        return d, d
    if kind == "MTD":
        return report_date.replace(day=1), report_date
    if kind == "QTD":
        q_month = ((report_date.month - 1) // 3) * 3 + 1
        return report_date.replace(month=q_month, day=1), report_date
    if kind == "YTD":
        return report_date.replace(month=1, day=1), report_date
    if kind in ("Last 7D", "Last 7 days"):
        return report_date - timedelta(days=6), report_date
    if kind in ("Last 30D", "Last 30 days"):
        return report_date - timedelta(days=29), report_date
    raise ValueError(kind)


def filter_df(df: pd.DataFrame, col: str, values: list) -> pd.DataFrame:
    if not values:
        return df.iloc[0:0]
    return df[df[col].isin(values)]


def slice_period(tx: pd.DataFrame, traffic: pd.DataFrame,
                 start: date, end: date) -> tuple[pd.DataFrame, pd.DataFrame]:
    mask_tx = (tx["date"] >= pd.Timestamp(start)) & (tx["date"] <= pd.Timestamp(end))
    mask_tr = (traffic["date"] >= pd.Timestamp(start)) & (traffic["date"] <= pd.Timestamp(end))
    return tx[mask_tx], traffic[mask_tr]


def kpis(tx: pd.DataFrame, traffic: pd.DataFrame) -> dict:
    sales = float((tx["price"] * tx["units"]).sum()) if len(tx) else 0.0
    units = int(tx["units"].sum()) if len(tx) else 0
    transactions = int(tx["order_id"].nunique()) if len(tx) else 0
    visits = int(traffic["traffic"].sum()) if len(traffic) else 0
    return {
        "sales": sales,
        "units": units,
        "transactions": transactions,
        "visits": visits,
        "conversion": (transactions / visits) if visits else 0.0,
        "upt": (units / transactions) if transactions else 0.0,
        "aov": (sales / transactions) if transactions else 0.0,
    }


def pct_change(current: float, prior: float) -> Optional[float]:
    if prior == 0:
        return None
    return (current - prior) / prior


def aggregate(tx: pd.DataFrame, by: str) -> pd.DataFrame:
    if len(tx) == 0:
        return pd.DataFrame(columns=[by, "sales", "units", "transactions", "upt", "aov"])
    tx = tx.copy()
    tx["revenue"] = tx["price"] * tx["units"]
    grouped = tx.groupby(by, dropna=False).agg(
        sales=("revenue", "sum"),
        units=("units", "sum"),
        transactions=("order_id", "nunique"),
    ).reset_index()
    grouped["upt"] = grouped.apply(
        lambda r: r["units"] / r["transactions"] if r["transactions"] else 0.0, axis=1)
    grouped["aov"] = grouped.apply(
        lambda r: r["sales"] / r["transactions"] if r["transactions"] else 0.0, axis=1)
    return grouped.sort_values("sales", ascending=False).reset_index(drop=True)


def top_skus(tx: pd.DataFrame, n: int = 30) -> pd.DataFrame:
    if len(tx) == 0:
        return pd.DataFrame(columns=["sku", "sku_name", "brand", "merch_group",
                                     "category", "units", "sales", "transactions", "upt"])
    tx = tx.copy()
    tx["revenue"] = tx["price"] * tx["units"]
    g = tx.groupby(["sku", "sku_name", "brand", "merch_group", "category"], dropna=False).agg(
        sales=("revenue", "sum"),
        units=("units", "sum"),
        transactions=("order_id", "nunique"),
    ).reset_index()
    g["upt"] = g.apply(lambda r: r["units"] / r["transactions"] if r["transactions"] else 0.0, axis=1)
    return g.sort_values("sales", ascending=False).head(n).reset_index(drop=True)


# ---------- New: variance decomposition ----------
def variance_decomposition(cur: dict, pri: dict) -> dict:
    """Exact Sales = Traffic × Conversion × AOV decomposition.
    Returns dollar contributions of each lever to YoY sales gap.
    Sum of returns equals cur.sales - pri.sales."""
    t_c, c_c, a_c = cur["visits"], cur["conversion"], cur["aov"]
    t_p, c_p, a_p = pri["visits"], pri["conversion"], pri["aov"]
    d_t = (t_c - t_p) * c_p * a_p
    d_c = t_c * (c_c - c_p) * a_p
    d_a = t_c * c_c * (a_c - a_p)
    return {
        "prior_sales": pri["sales"],
        "current_sales": cur["sales"],
        "delta_traffic": d_t,
        "delta_conversion": d_c,
        "delta_aov": d_a,
        "total_delta": cur["sales"] - pri["sales"],
    }


def daily_series(tx: pd.DataFrame, traffic: pd.DataFrame,
                 start: date, end: date) -> pd.DataFrame:
    """Daily Sales, Transactions, Units, Traffic, Conversion, AOV, UPT."""
    days = pd.date_range(start, end, freq="D")
    base = pd.DataFrame({"date": days})
    if len(tx) == 0:
        for col in ("sales", "transactions", "units"):
            base[col] = 0
    else:
        d = tx.copy()
        d["revenue"] = d["price"] * d["units"]
        agg = d.groupby("date").agg(
            sales=("revenue", "sum"),
            transactions=("order_id", "nunique"),
            units=("units", "sum"),
        ).reset_index()
        base = base.merge(agg, on="date", how="left").fillna(0)

    tr = traffic.groupby("date").agg(traffic=("traffic", "sum")).reset_index()
    base = base.merge(tr, on="date", how="left").fillna(0)
    base["conversion"] = base.apply(
        lambda r: r["transactions"] / r["traffic"] if r["traffic"] > 0 else 0, axis=1)
    base["aov"] = base.apply(
        lambda r: r["sales"] / r["transactions"] if r["transactions"] > 0 else 0, axis=1)
    base["upt"] = base.apply(
        lambda r: r["units"] / r["transactions"] if r["transactions"] > 0 else 0, axis=1)
    return base
