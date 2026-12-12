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
    if kind == "MTD":
        return report_date.replace(day=1), report_date
    if kind == "QTD":
        q_month = ((report_date.month - 1) // 3) * 3 + 1
        return report_date.replace(month=q_month, day=1), report_date
    if kind == "YTD":
        return report_date.replace(month=1, day=1), report_date
    if kind == "Last 7 days":
        return report_date - timedelta(days=6), report_date
    if kind == "Last 30 days":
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
