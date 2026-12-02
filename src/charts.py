"""One function per chart. Each draws onto an Axes so it can be saved alone or placed in the dashboard."""
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter, PercentFormatter
from .style import *

MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"]
DISC_BINS = [-0.01, 0.0, 0.1, 0.15, 0.2, 0.3, 0.5]
DISC_LAB = ["0%", "1–10%", "11–15%", "16–20%", "21–30%", "31%+"]

def prepare(df):
    df = df.copy()
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["year"], df["month"] = df["order_date"].dt.year, df["order_date"].dt.month
    df["disc_band"] = pd.cut(df["discount"], DISC_BINS, labels=DISC_LAB)
    return df

def kpis(df):
    y = df.groupby("year")["sales"].sum()
    last, prev = y.index.max(), y.index.max() - 1
    return {"sales": df["sales"].sum(), "profit": df["profit"].sum(),
            "margin": df["profit"].sum() / df["sales"].sum(), "orders": len(df),
            "growth": y[last] / y[prev] - 1, "year": last}

def monthly_trend(ax, df):
    m = df.groupby(["year", "month"])["sales"].sum().unstack(0)
    yrs = list(m.columns)
    for y, c, lw in zip(yrs, [GREY, BLUE], [2, 3]):
        ax.plot(m.index, m[y], color=c, lw=lw, marker="o", ms=4, label=str(y))
        ax.text(12.2, m[y].iloc[-1], str(y), color=c, va="center", fontweight="bold")
    pk = m[yrs[-1]].idxmax()
    ax.annotate(f"{MONTHS[pk-1]} peak\n{money(m[yrs[-1]].max())}", (pk, m[yrs[-1]].max()),
                (pk-3.2, m[yrs[-1]].max()*0.97), arrowprops=dict(arrowstyle="-", color=MUTED), color=INK, fontsize=9)
    g = m[yrs[-1]].sum() / m[yrs[-2]].sum() - 1
    ax.set_title(f"Sales grew {g:.0%} year over year, peaking every Q4")
    ax.set_xticks(range(1, 13)); ax.set_xticklabels(MONTHS); ax.set_xlim(0.7, 12.9)
    ax.yaxis.set_major_formatter(FuncFormatter(money)); ax.set_ylim(0)

def category_mix(ax, df):
    g = df.groupby("category").agg(sales=("sales", "sum"), profit=("profit", "sum")).sort_values("sales")
    g["margin"] = g["profit"] / g["sales"]
    ax.barh(g.index, g["sales"], color=[CAT[c] for c in g.index], height=0.6)
    for i, (c, r) in enumerate(g.iterrows()):
        ax.text(r["sales"] + g["sales"].max()*0.015, i, f"{money(r['sales'])}  ·  {r['margin']:.0%} margin",
                va="center", color=INK, fontsize=9.5)
    worst = g["margin"].idxmin()
    ax.set_title(f"{worst} sells well but keeps the least profit per dollar")
    ax.xaxis.set_major_formatter(FuncFormatter(money)); ax.set_xlim(0, g["sales"].max()*1.5)
    ax.grid(axis="y", visible=False)

def region_heatmap(ax, df):
    p = df.pivot_table(index="region", columns="category", values="profit", aggfunc="sum")
    p = p.loc[p.sum(axis=1).sort_values(ascending=False).index]
    sns.heatmap(p/1e3, annot=True, fmt=".0f", cmap=sns.light_palette(BLUE, as_cmap=True), cbar=False, ax=ax,
                linewidths=2, linecolor="white", annot_kws={"fontsize": 10})
    ax.set_title("Profit ($K): Technology carries every region")
    ax.set_xlabel(""); ax.set_ylabel(""); ax.tick_params(length=0); ax.grid(False)
    for sp in ax.spines.values(): sp.set_visible(False)

def discount_margin(ax, df):
    g = df.groupby("disc_band", observed=True).agg(s=("sales", "sum"), p=("profit", "sum"))
    mg = g["p"] / g["s"]
    ax.bar(mg.index.astype(str), mg, color=[RED if v < 0 else BLUE for v in mg], width=0.62)
    for i, v in enumerate(mg):
        ax.text(i, v + (0.008 if v >= 0 else -0.008), f"{v:.0%}", ha="center",
                va="bottom" if v >= 0 else "top", fontweight="bold", color=INK)
    ax.axhline(0, color=INK, lw=1)
    ax.set_title(f"Margin falls from {mg.iloc[0]:.0%} to {mg.iloc[-1]:.0%} as discounts deepen")
    ax.set_xlabel("Discount band"); ax.yaxis.set_major_formatter(PercentFormatter(1, 0))
    ax.set_ylim(min(mg.min()*1.4, -0.03), mg.max()*1.25)

def regional_growth(ax, df):
    y = df.groupby(["region", "year"])["sales"].sum().unstack()
    g = (y.iloc[:, -1] / y.iloc[:, -2] - 1).sort_values()
    ax.barh(g.index, g, color=[RED if v < 0 else BLUE if v == g.max() else GREY for v in g], height=0.55)
    pad = (g.max() - min(g.min(), 0)) * 0.03
    for i, v in enumerate(g):
        ax.text(v + (pad if v >= 0 else -pad), i, f"{v:+.0%}", va="center", ha="left" if v >= 0 else "right",
                fontweight="bold", color=INK)
    ax.axvline(0, color=INK, lw=1)
    tail = f", {g.idxmin()} is shrinking" if g.min() < 0 else ""
    ax.set_title(f"{g.idxmax()} is growing fastest{tail}")
    ax.xaxis.set_major_formatter(PercentFormatter(1, 0))
    ax.set_xlim(min(g.min() * 1.6, 0), g.max() * 1.25); ax.grid(axis="y", visible=False)

def product_profit(ax, df, n=5):
    g = df.groupby("product")["profit"].sum().sort_values()
    sel = pd.concat([g.head(n), g.tail(n)])
    ax.barh(sel.index, sel, color=[RED if v < 0 else BLUE for v in sel], height=0.62)
    ax.axvline(0, color=INK, lw=1)
    for i, v in enumerate(sel):
        ax.text(v + (g.max()*0.015 if v >= 0 else -g.max()*0.015), i, money(v),
                va="center", ha="left" if v >= 0 else "right", fontsize=9, color=INK)
    ax.set_title(f"Five best and five weakest products by profit")
    ax.xaxis.set_major_formatter(FuncFormatter(money)); ax.grid(axis="y", visible=False)
    lo, hi = min(sel.min(), 0), sel.max(); ax.set_xlim(lo - (hi-lo)*0.12 if lo < 0 else 0, hi + (hi-lo)*0.15)

def segment_category(ax, df):
    p = df.pivot_table(index="segment", columns="category", values="sales", aggfunc="sum")
    p = p.div(p.sum(axis=1), axis=0)[list(CAT)]
    left = np.zeros(len(p))
    for c in p.columns:
        ax.barh(p.index, p[c], left=left, color=CAT[c], height=0.55, label=c)
        for i, v in enumerate(p[c]):
            if v > 0.08: ax.text(left[i] + v/2, i, f"{v:.0%}", ha="center", va="center", color="white", fontweight="bold")
        left += p[c].values
    ax.set_title("Category mix is similar across customer segments")
    ax.xaxis.set_major_formatter(PercentFormatter(1, 0)); ax.set_xlim(0, 1); ax.grid(axis="y", visible=False)
    ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12), fontsize=9)

CHARTS = [("01_monthly_trend", monthly_trend, (8, 4.5)), ("02_category_mix", category_mix, (8, 3.8)),
          ("03_region_category_profit", region_heatmap, (7, 4.2)), ("04_discount_vs_margin", discount_margin, (8, 4.5)),
          ("05_regional_growth", regional_growth, (7, 3.6)), ("06_product_profit", product_profit, (8, 4.6)),
          ("07_segment_mix", segment_category, (8, 3.6))]
