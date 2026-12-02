"""CodeAlpha Task: Data Visualization.

Reads data/sales.csv and produces:
  charts/*.png        individual, insight-titled charts
  charts/dashboard.png  one-page executive dashboard
  charts/tableau_ready.csv  tidy monthly table to drop into Tableau / Power BI
  index.html          the data story (open in a browser or serve with GitHub Pages)

Usage: python main.py [--data data/sales.csv]
"""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from src import style
from src.charts import *   # noqa

def save_individual(df, out):
    for name, fn, size in CHARTS:
        fig, ax = plt.subplots(figsize=size)
        fn(ax, df)
        fig.tight_layout(); fig.savefig(out / f"{name}.png", dpi=200); plt.close(fig)

def dashboard(df, out):
    k = kpis(df)
    fig = plt.figure(figsize=(18, 12.5))
    fig.text(0.04, 0.965, "Sales performance dashboard", fontsize=24, fontweight="bold", color=style.INK, va="top")
    fig.text(0.04, 0.932, f"{df['order_date'].min():%b %Y} – {df['order_date'].max():%b %Y}  ·  {k['orders']:,} orders",
             fontsize=12, color=style.MUTED, va="top")
    tiles = [("Total sales", style.money(k["sales"]), style.INK), ("Total profit", style.money(k["profit"]), style.INK),
             ("Profit margin", f"{k['margin']:.1%}", style.INK), (f"Sales growth {k['year']}", f"{k['growth']:+.0%}", style.GREEN)]
    for i, (lab, val, col) in enumerate(tiles):
        x = 0.04 + i * 0.235
        fig.patches.append(plt.Rectangle((x, 0.835), 0.22, 0.075, transform=fig.transFigure, fc="#f3f4f6", ec="none"))
        fig.text(x + 0.012, 0.893, lab, fontsize=11, color=style.MUTED, va="top")
        fig.text(x + 0.012, 0.851, val, fontsize=24, fontweight="bold", color=col, va="center")
    gs = fig.add_gridspec(2, 3, left=0.05, right=0.97, top=0.79, bottom=0.07, hspace=0.42, wspace=0.28)
    for i, fn in enumerate([monthly_trend, category_mix, discount_margin, region_heatmap, regional_growth, product_profit]):
        ax = fig.add_subplot(gs[i // 3, i % 3]); fn(ax, df); ax.title.set_fontsize(11)
        ax.title.set_wrap(True) if hasattr(ax.title, "set_wrap") else None
    fig.savefig(out / "dashboard.png", dpi=150); plt.close(fig)

def story(df):
    k = kpis(df)
    cat = df.groupby("category").agg(s=("sales", "sum"), p=("profit", "sum")); cat["m"] = cat.p / cat.s
    reg = df.groupby(["region", "year"])["sales"].sum().unstack(); gr = (reg.iloc[:, -1] / reg.iloc[:, -2] - 1)
    band = df.groupby("disc_band", observed=True).agg(s=("sales", "sum"), p=("profit", "sum")); band["m"] = band.p / band.s
    loss_orders = (df["profit"] < 0).mean()
    heavy = df[df["discount"] > 0.2]
    q4 = df[df["month"] >= 10]["sales"].sum() / df["sales"].sum()
    return {
        "k": k, "worst_cat": cat["m"].idxmin(), "worst_m": cat["m"].min(), "best_cat": cat["m"].idxmax(), "best_m": cat["m"].max(),
        "top_region": gr.idxmax(), "top_growth": gr.max(), "low_region": gr.idxmin(), "low_growth": gr.min(), "loss_orders": loss_orders,
        "heavy_share": len(heavy) / len(df), "heavy_margin": heavy["profit"].sum() / heavy["sales"].sum(),
        "heavy_loss": -heavy.loc[heavy["profit"] < 0, "profit"].sum(), "q4": q4,
        "band": band["m"].round(3).to_dict(),
    }

HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sales Data Story</title><style>
:root{{--ink:#1f2937;--mute:#6b7280;--bg:#fff;--card:#f3f4f6;--acc:#0072B2}}
@media(prefers-color-scheme:dark){{:root{{--ink:#e5e7eb;--mute:#9ca3af;--bg:#111827;--card:#1f2937;--acc:#56b4e9}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,sans-serif}}
main{{max-width:900px;margin:0 auto;padding:40px 16px 80px}}
h1{{font-size:2rem;margin:0 0 4px}} .sub{{color:var(--mute);margin-bottom:28px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:24px 0 36px}}
.kpi{{background:var(--card);border-radius:10px;padding:14px 16px}} .kpi b{{display:block;font-size:1.7rem}} .kpi span{{color:var(--mute);font-size:.85rem}}
section{{margin:44px 0}} h2{{font-size:1.25rem;margin:0 0 6px}} p{{margin:6px 0 14px}}
img{{width:100%;border-radius:8px;border:1px solid var(--card)}}
.rec{{background:var(--card);border-left:4px solid var(--acc);padding:14px 18px;border-radius:6px}}
footer{{color:var(--mute);font-size:.85rem;margin-top:60px}}
</style></head><body><main>
<h1>Where is the money made, and where does it leak?</h1>
<div class="sub">A data story from {n:,} orders, {d0} to {d1} · CodeAlpha Data Visualization · by farhatullah119</div>
<div class="kpis">
<div class="kpi"><b>{sales}</b><span>Total sales</span></div><div class="kpi"><b>{profit}</b><span>Total profit</span></div>
<div class="kpi"><b>{margin:.1%}</b><span>Profit margin</span></div><div class="kpi"><b>{growth:+.0%}</b><span>Sales growth {year}</span></div></div>
<img src="charts/dashboard.png" alt="Sales dashboard">
<section><h2>1. Growth is real and seasonal</h2>
<p>Sales grew {growth:.0%} in {year}. Q4 alone brings {q4:.0%} of annual revenue, so stock and staffing should be planned around October to December.</p>
<img src="charts/01_monthly_trend.png" alt="Monthly sales trend"></section>
<section><h2>2. {worst_cat} sells, but barely pays</h2>
<p>{best_cat} earns a {best_m:.0%} margin; {worst_cat} earns only {worst_m:.0%}. Volume is not the problem, price and discounting are.</p>
<img src="charts/02_category_mix.png" alt="Category mix"></section>
<section><h2>3. Heavy discounts are where profit leaks</h2>
<p>Orders discounted above 20% are {heavy_share:.0%} of all orders but earn almost nothing ({heavy_margin:.1%} margin). Every one of the {loss_orders:.0%} of orders that lose money carries a discount of 30% or more, and together they lose {heavy_loss_k}.</p>
<img src="charts/04_discount_vs_margin.png" alt="Discount vs margin"></section>
<section><h2>4. {top_region} is the growth engine</h2>
<p>{top_region} grew {top_growth:.0%} year over year, ahead of every other region. {low_region} is the only region going backwards ({low_growth:+.0%}).</p>
<img src="charts/05_regional_growth.png" alt="Regional growth">
<img src="charts/03_region_category_profit.png" alt="Profit by region and category" style="margin-top:14px"></section>
<section><h2>5. Best and weakest products</h2><p>The weakest sellers still make money, but their profit is a fraction of the leaders. Reprice or bundle them.</p><img src="charts/06_product_profit.png" alt="Product profit"></section>
<section class="rec"><h2>Recommendations</h2><ol>
<li>Cap discounts at 25% (Furniture first). Every loss-making order sits at 30% or deeper.</li>
<li>Put extra marketing budget into {top_region} and investigate why {low_region} is shrinking.</li>
<li>Build Q4 inventory early; it carries {q4:.0%} of annual sales.</li>
<li>Reprice or bundle the products at the bottom of the profit chart.</li></ol></section>
<footer>Data is synthetic, generated by src/generate_data.py, so the numbers illustrate the method rather than a real business.</footer>
</main></body></html>"""

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data/sales.csv"); a = ap.parse_args()
    style.apply()
    df = prepare(pd.read_csv(a.data)); out = Path("charts"); out.mkdir(exist_ok=True)
    save_individual(df, out); dashboard(df, out)
    (df.groupby(["year", "month", "region", "category"]).agg(sales=("sales", "sum"), profit=("profit", "sum"), orders=("sales", "size"))
       .reset_index().to_csv(out / "tableau_ready.csv", index=False))
    s = story(df); k = s["k"]
    html = HTML.format(n=k["orders"], d0=f"{df['order_date'].min():%b %Y}", d1=f"{df['order_date'].max():%b %Y}",
                       sales=style.money(k["sales"]), profit=style.money(k["profit"]), margin=k["margin"], growth=k["growth"], year=k["year"],
                       q4=s["q4"], worst_cat=s["worst_cat"], best_cat=s["best_cat"], best_m=s["best_m"], worst_m=s["worst_m"],
                       heavy_share=s["heavy_share"], heavy_margin=s["heavy_margin"], heavy_loss_k=style.money(s["heavy_loss"]),
                       loss_orders=s["loss_orders"], top_region=s["top_region"], top_growth=s["top_growth"], low_region=s["low_region"], low_growth=s["low_growth"])
    Path("index.html").write_text(html)
    for k_, v in s.items(): print(k_, v)
    print("Done: charts/ and index.html")

if __name__ == "__main__":
    main()
