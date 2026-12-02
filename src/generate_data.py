"""Generate a SYNTHETIC retail sales dataset (2 years, ~6,000 orders) for the visualization project.

Hidden patterns planted on purpose so the charts have a story to tell:
  * steady growth + strong Q4 seasonality
  * West region grows fastest
  * discounts above 15% eat margin and turn orders unprofitable, mostly in Furniture
Replace data/sales.csv with your own file (same columns) to reuse the whole project.
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
N = 6000
CATS = {"Technology": (320, 0.22), "Furniture": (280, 0.12), "Office Supplies": (60, 0.17)}
PRODUCTS = {
    "Technology": ["Wireless Mouse", "Laptop Stand", "USB-C Hub", "Webcam", "Headset", "Monitor"],
    "Furniture": ["Desk Chair", "Standing Desk", "Bookcase", "Filing Cabinet", "Lamp", "Sofa"],
    "Office Supplies": ["Notebook Pack", "Pen Set", "Stapler", "Binder", "Printer Paper", "Labels"],
}
REGIONS = ["West", "East", "Central", "South"]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]

dates = pd.date_range("2024-01-01", "2025-12-31")
day_idx = np.arange(len(dates))
season = 1 + 0.55 * np.exp(-((dates.month.values - 11.5) ** 2) / 3.0) + 0.1 * (dates.month.values == 3)
w = season * (1 + day_idx / len(dates) * 0.6)
d = rng.choice(dates, size=N, p=w / w.sum())
d = pd.to_datetime(d)

cat = rng.choice(list(CATS), size=N, p=[0.30, 0.25, 0.45])
region = np.where(d.year == 2025, rng.choice(REGIONS, N, p=[0.36, 0.28, 0.20, 0.16]),
                  rng.choice(REGIONS, N, p=[0.27, 0.30, 0.23, 0.20]))
seg = rng.choice(SEGMENTS, N, p=[0.52, 0.30, 0.18])
prod = [rng.choice(PRODUCTS[c]) for c in cat]
qty = rng.integers(1, 8, N)
price = np.array([CATS[c][0] for c in cat]) * rng.lognormal(0, 0.25, N)
disc = rng.choice([0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40],
                  N, p=[0.38, 0.14, 0.14, 0.10, 0.10, 0.08, 0.06])
disc = np.where((cat == "Furniture") & (rng.random(N) < 0.25), np.maximum(disc, 0.30), disc)
sales = price * qty * (1 - disc)
base_margin = np.array([CATS[c][1] for c in cat])
profit = sales * (base_margin - 0.9 * np.maximum(0, disc - 0.15)) + rng.normal(0, 0.02, N) * sales

df = pd.DataFrame({"order_date": d.date, "region": region, "segment": seg, "category": cat, "product": prod,
                   "quantity": qty, "discount": disc, "sales": sales.round(2), "profit": profit.round(2)})
out = Path(__file__).resolve().parent.parent / "data" / "sales.csv"
df.sort_values("order_date").to_csv(out, index=False)
print(f"Wrote {len(df)} rows -> {out}")
