"""Synthetic POS data generator for the Daily KPI Reporting app.

Generates deterministic POS transactions and store traffic across the last
730 days (2 years), so MTD/QTD/YTD and same-window-last-year (YoY) always
have data to compare.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

import pandas as pd

# ---------- Brand lists (top 20 per merchandising group) ----------
BEAUTY_BRANDS = [
    "Estée Lauder", "La Mer", "SkinCeuticals", "CeraVe", "Clinique",
    "Olay", "Neutrogena", "NIVEA", "Cetaphil", "Aveeno",
    "Drunk Elephant", "Augustinus Bader", "La Prairie", "Shiseido", "SK-II",
    "LANEIGE", "Sulwhasoo", "M.A.C Cosmetics", "NARS", "Charlotte Tilbury",
]
FASHION_BRANDS = [
    "Hermès", "Louis Vuitton", "Chanel", "Dior", "Gucci",
    "Prada", "Saint Laurent", "Burberry", "Fendi", "Balenciaga",
    "Celine", "Bottega Veneta", "Loewe", "Givenchy", "Valentino",
    "Versace", "Giorgio Armani", "Alexander McQueen", "Moncler", "Brunello Cucinelli",
]
WATCH_JEWELRY_BRANDS = [
    "Cartier", "Rolex", "Van Cleef & Arpels", "Bvlgari", "Tiffany & Co.",
    "Piaget", "Chopard", "Omega", "TAG Heuer", "Hublot",
    "Audemars Piguet", "Patek Philippe", "Jaeger-LeCoultre", "IWC", "Breitling",
    "Panerai", "Zenith", "Tudor", "Boucheron", "Chaumet",
]

BRANDS_BY_GROUP = {
    "Beauty": BEAUTY_BRANDS,
    "Fashion": FASHION_BRANDS,
    "Watch & Jewelry": WATCH_JEWELRY_BRANDS,
}

CATEGORIES_BY_GROUP = {
    "Beauty": ["Skincare", "Perfume", "Cosmetic", "Other"],
    "Fashion": ["Leather Goods", "Accessories", "RTW", "Shoes", "Other"],
    "Watch & Jewelry": ["Watches", "Fine Jewelry", "Other"],
}

STORES = ["Macau Boutique 1", "Macau Boutique 2"]


def _category_weights(group: str) -> list[float]:
    return {
        "Beauty": [30, 30, 35, 5],
        "Fashion": [25, 20, 30, 20, 5],
        "Watch & Jewelry": [55, 40, 5],
    }[group]


def _price_range(group: str) -> tuple[int, int]:
    return {
        "Beauty": (80, 800),
        "Fashion": (250, 5000),
        "Watch & Jewelry": (3000, 80000),
    }[group]


def _gender_weights(group: str) -> list[float]:
    return {
        "Beauty": [70, 15, 15],
        "Fashion": [55, 30, 15],
        "Watch & Jewelry": [35, 55, 10],
    }[group]


def generate_skus(seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    rows = []
    for group, brands in BRANDS_BY_GROUP.items():
        cats = CATEGORIES_BY_GROUP[group]
        cat_w = _category_weights(group)
        lo, hi = _price_range(group)
        gw = _gender_weights(group)
        for brand in brands:
            for i in range(rng.randint(5, 8)):
                cat = rng.choices(cats, weights=cat_w, k=1)[0]
                code = f"{brand[:3].upper()}-{group[:2].upper()}-{cat[:2].upper()}-{i+1:02d}"
                price = rng.randint(lo, hi)
                price = (price // 50) * 50 + rng.choice([0, 0, 0, 50])
                gender = rng.choices(["Women", "Men", "Unisex"], weights=gw)[0]
                rows.append({
                    "sku": code,
                    "sku_name": f"{brand} {cat} {i + 1}",
                    "brand": brand,
                    "merch_group": group,
                    "category": cat,
                    "gender": gender,
                    "price": price,
                })
    return pd.DataFrame(rows)


def _weekday_mult(d: date) -> float:
    return {0: 0.70, 1: 0.70, 2: 0.80, 3: 0.90, 4: 1.15, 5: 1.35, 6: 1.20}[d.weekday()]


def _month_mult(d: date) -> float:
    return {
        1: 0.90, 2: 1.15, 3: 0.95, 4: 0.95, 5: 1.00, 6: 0.90,
        7: 0.90, 8: 0.90, 9: 0.95, 10: 1.00, 11: 1.05, 12: 1.40,
    }[d.month]


def generate_data(seed: int = 42, days_back: int = 730,
                  base_orders_per_day: int = 18) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = random.Random(seed)
    end = date.today()
    start = end - timedelta(days=days_back)

    skus_df = generate_skus(seed=seed)
    weighted_skus: list[dict] = []
    weights: list[float] = []
    for _, sku in skus_df.iterrows():
        rec = sku.to_dict()
        brand_idx = BRANDS_BY_GROUP[rec["merch_group"]].index(rec["brand"])
        weighted_skus.append(rec)
        weights.append(1.0 / (brand_idx + 2) ** 0.3)

    current_year = end.year
    tx_rows: list[dict] = []
    tr_rows: list[dict] = []
    order_counter = 200000

    current = start
    while current <= end:
        wd = _weekday_mult(current)
        mo = _month_mult(current)
        yoy = 1.10 if current.year == current_year else 1.00

        for store in STORES:
            store_base = base_orders_per_day if store == "Macau Boutique 1" else int(base_orders_per_day * 0.65)
            n_orders = max(2, int(store_base * wd * mo * yoy * rng.uniform(0.75, 1.25)))

            traffic = int(store_base * 22 * wd * mo * yoy * rng.uniform(0.8, 1.2))
            tr_rows.append({
                "date": current.isoformat(),
                "store": store,
                "traffic": max(traffic, n_orders + 10),
            })

            for _ in range(n_orders):
                order_id = f"ORD-{order_counter}"
                order_counter += 1
                n_lines = rng.choices([1, 1, 1, 2, 2, 3], k=1)[0]
                for _ in range(n_lines):
                    sku = rng.choices(weighted_skus, weights=weights, k=1)[0]
                    units = rng.choices([1, 1, 1, 1, 2, 3], k=1)[0]
                    tx_rows.append({
                        "date": current.isoformat(),
                        "order_id": order_id,
                        "store": store,
                        "sku": sku["sku"],
                        "sku_name": sku["sku_name"],
                        "brand": sku["brand"],
                        "merch_group": sku["merch_group"],
                        "category": sku["category"],
                        "gender": sku["gender"],
                        "price": sku["price"],
                        "units": units,
                    })
        current += timedelta(days=1)

    tx = pd.DataFrame(tx_rows)
    tx["date"] = pd.to_datetime(tx["date"])
    traffic = pd.DataFrame(tr_rows)
    traffic["date"] = pd.to_datetime(traffic["date"])
    return tx, traffic
