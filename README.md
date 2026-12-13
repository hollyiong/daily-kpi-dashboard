# Daily KPI Reporting

Built to answer the question a retail manager actually asks every morning: where is the gap versus last year, and is it traffic, conversion or basket? This is a working prototype on synthetic data — the KPI definitions and slicers mirror a real luxury POS reporting stack.

A Streamlit dashboard that reports daily POS KPIs — Sales, Transactions, Units,
Traffic, Conversion, UPT, AOV — sliced by merchandising group, brand, category,
gender, store, and top 30 SKUs, with Month-to-Date (MTD) and Year-over-Year (YoY)
comparison.

## Live Demo
https://daily-kpi-report.streamlit.app/

## What it does
1. Generates deterministic synthetic POS data across the last 730 days, so MTD,
   QTD, YTD, Last 7 / 30 days, and YoY all have data to compare.
2. Filters by merchandising group, brand, category, gender, and store.
3. Renders eight headline KPIs with YoY delta, a daily sales trend vs last year,
   four breakdown tables, and a top-30 SKU table.
4. Exports the filtered current-period transactions as CSV.

## Dimensions covered
- **Merchandising groups:** Beauty, Fashion, Watch & Jewelry
- **Brands:** top 20 per group (60 brands total)
- **Categories:** Leather Goods, Accessories, RTW, Shoes, Watches, Fine Jewelry,
  Skincare, Perfume, Cosmetic, Other
- **Gender:** Women, Men, Unisex
- **Stores:** 2 Macau boutiques
- **Top 30 SKUs:** by current-period revenue, with YoY

## KPI definitions
- **Sales** = Σ(unit price × units)
- **Transactions** = distinct order_id count
- **Units** = Σ(units)
- **Traffic** = Σ(store traffic) — store-level, not brand-attributable
- **Conversion** = transactions ÷ traffic
- **UPT** = units ÷ transactions
- **AOV** = sales ÷ transactions

## MTD and YoY
- Pick a report date; the period selector switches between MTD, QTD, YTD,
  Last 7 days, and Last 30 days.
- Every period compares against the same calendar window in the prior year.
- Missing prior-year data shows as "—" rather than zero.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
