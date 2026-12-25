"""Run the full Christmas analysis and write charts, tables and results.json."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import pandas as pd

from src import xmas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
BLUE, ORANGE, GREY, INK = "#257de0", "#f47230", "#9aa3ad", "#2b2f36"
plt.rcParams.update({
    "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#c9ced4", "axes.labelcolor": INK, "xtick.color": INK,
    "ytick.color": INK, "axes.grid": True, "grid.color": "#eceff2", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "legend.frameon": False,
})
k = mt.FuncFormatter(lambda v, _: f"£{v/1000:,.0f}k")

TRAIN_END = pd.Timestamp("2011-08-28")
TEST_END = pd.Timestamp("2011-12-04")   # last full week in the data


def main():
    raw = xmas.load_raw(ROOT / "data")
    d = xmas.clean(raw)
    d["christmas"] = d["Description"].map(xmas.is_christmas)
    s = xmas.weekly(d)
    s = s[s.index <= TEST_END]

    # --- 1. the shape of the season: 2010 vs 2011 by week of year
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for year, col in [(2010, GREY), (2011, BLUE)]:
        part = s[(s.index.year == year)]
        ax.plot(part.index.dayofyear, part.values, color=col, lw=2, label=str(year))
    ax.axvspan(244, 340, color=ORANGE, alpha=0.08)
    ax.text(247, ax.get_ylim()[1] * 0.93, "Sep to early Dec run-up", color=INK, fontsize=9)
    ax.set_xticks([1, 60, 121, 182, 244, 305, 335], ["Jan", "Mar", "May", "Jul", "Sep", "Nov", "Dec"])
    ax.yaxis.set_major_formatter(k)
    ax.set_ylabel("Weekly revenue")
    ax.set_title("Sales roughly double from September to early December", loc="left", fontsize=12)
    ax.legend(loc="upper left")
    fig.tight_layout(); fig.savefig(OUT / "season_shape.png", dpi=150); plt.close(fig)

    # --- 2. forecast the 2011 run-up using only data up to the end of August
    train, test = s[s.index <= TRAIN_END], s[s.index > TRAIN_END]
    f = xmas.forecast(train, test.index)
    scores = pd.DataFrame({
        "weekly_error_pct": {c: xmas.mape(test, f[c]) for c in f},
        "season_total_error_pct": {c: xmas.season_error(test, f[c]) for c in f},
    }).round(1)
    scores.index.name = "method"
    scores.to_csv(OUT / "forecast_scores.csv")
    best = scores["weekly_error_pct"].idxmin()
    growth = xmas.growth_factor(train)

    fig, ax = plt.subplots(figsize=(9, 4.2))
    hist = s[(s.index > TRAIN_END - pd.Timedelta(weeks=20))]
    ax.plot(hist.index, hist.values, color=INK, lw=2, label="Actual")
    ax.plot(f.index, f[best], color=ORANGE, lw=2, ls="--", label=f"Forecast: {best.lower()}")
    ax.plot(f.index, f["Recent average"], color=GREY, lw=2, ls=":", label="Forecast: recent average")
    ax.axvline(TRAIN_END, color="#c9ced4", lw=1)
    ax.text(TRAIN_END, ax.get_ylim()[1] * 0.95, "  forecast made here", fontsize=9, color=INK)
    ax.yaxis.set_major_formatter(k)
    ax.set_title(f"Forecast from August 2011: {scores.loc[best,'weekly_error_pct']:.0f}% average weekly error, "
                 f"{scores.loc[best,'season_total_error_pct']:+.0f}% on the season total",
                 loc="left", fontsize=12)
    ax.legend(loc="upper left")
    fig.tight_layout(); fig.savefig(OUT / "forecast_vs_actual.png", dpi=150); plt.close(fig)
    f.assign(actual=test).round(0).to_csv(OUT / "forecast_weekly.csv")

    # --- 3. when Christmas products sell (Dec 2010 to Nov 2011, one full year)
    year = d[(d.InvoiceDate >= "2010-12-01") & (d.InvoiceDate < "2011-12-01")]
    xm = year[year.christmas]
    by_month = xm.groupby(xm.InvoiceDate.dt.to_period("M"))["revenue"].sum()
    share = by_month / by_month.sum() * 100
    fig, ax = plt.subplots(figsize=(9, 3.8))
    labels = [p.strftime("%b") for p in share.index]
    colors = [ORANGE if p.month in (9, 10, 11) else GREY for p in share.index]
    ax.bar(labels, share.values, color=colors, width=0.7)
    for i, v in enumerate(share.values):
        if v >= 5:
            ax.text(i, v + 0.6, f"{v:.0f}%", ha="center", fontsize=9, color=INK)
    ax.set_ylabel("Share of year's Christmas-product sales")
    ax.yaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    sep_nov = share[[p.month in (9, 10, 11) for p in share.index]].sum()
    ax.set_title(f"{sep_nov:.0f}% of Christmas-product sales happen in September to November",
                 loc="left", fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / "christmas_items_by_month.png", dpi=150); plt.close(fig)

    # --- 4. halfway point of the Christmas-product season, each year
    halfway = {}
    fig, ax = plt.subplots(figsize=(9, 3.8))
    for yr, col in [(2010, GREY), (2011, BLUE)]:
        part = d[d.christmas & (d.InvoiceDate >= f"{yr}-01-01") & (d.InvoiceDate <= f"{yr}-12-04")]
        ws = xmas.weekly(part)
        hd = xmas.half_sold_date(ws)
        halfway[yr] = hd.strftime("%d %b %Y")
        c = ws.cumsum() / ws.sum() * 100
        ax.plot(c.index.dayofyear, c.values, color=col, lw=2, label=f"{yr}: half sold by {hd:%d %b}")
    ax.axhline(50, color="#c9ced4", lw=1)
    ax.set_xticks([1, 121, 182, 244, 274, 305, 335], ["Jan", "May", "Jul", "Sep", "Oct", "Nov", "Dec"])
    ax.yaxis.set_major_formatter(mt.PercentFormatter(decimals=0))
    ax.set_ylabel("Christmas-product sales so far")
    ax.set_title("Shops buy early: half of Christmas stock is sold by late October", loc="left", fontsize=12)
    ax.legend(loc="upper left")
    fig.tight_layout(); fig.savefig(OUT / "christmas_halfway.png", dpi=150); plt.close(fig)

    # --- 5. products that surge before Christmas
    surge = xmas.surge_table(year)
    surge.round(2).head(50).to_csv(OUT / "surge_products.csv")
    top = surge.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.barh(top["product"], top["surge"], color=[ORANGE if c else BLUE for c in top["christmas_name"]], height=0.65)
    for i, v in enumerate(top["surge"]):
        ax.text(v, i, f"  {v:,.0f}x", va="center", fontsize=9, color=INK)
    ax.set_xlabel("Monthly sales Sep-Nov ÷ monthly sales Feb-Jul")
    ax.grid(axis="y", visible=False)
    ax.set_title("Biggest pre-Christmas surges (orange = Christmas in the name)", loc="left", fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / "surge_products.png", dpi=150); plt.close(fig)

    # surging products that do not say Christmas: hidden seasonal stock
    hidden = surge[(~surge.christmas_name) & (surge.surge >= 5)]
    hidden.round(2).head(25).to_csv(OUT / "hidden_seasonal_products.csv")

    results = {
        "data": {"orders": int(d.Invoice.nunique()), "weeks": int(len(s)),
                 "christmas_products": int(d.loc[d.christmas, "StockCode"].nunique())},
        "season": {
            "peak_week_2010": s[s.index.year == 2010].idxmax().strftime("%d %b %Y"),
            "run_up_vs_summer_2010": round(float(s["2010-09-01":"2010-12-12"].mean() / s["2010-02-01":"2010-07-31"].mean()), 2),
            "christmas_share_sep_nov_pct": round(float(sep_nov), 1),
            "christmas_half_sold": halfway,
        },
        "forecast": {"train_end": str(TRAIN_END.date()), "test_weeks": int(len(test)),
                     "growth_factor": round(growth, 3), "best_method": best,
                     "scores": scores.to_dict(orient="index")},
        "surge_top5": surge.head(5)[["product", "surge", "peak_month"]].round(1).to_dict(orient="records"),
        "hidden_seasonal_count": int(len(hidden)),
        "hidden_top5": hidden.head(5)[["product", "surge"]].round(1).to_dict(orient="records"),
    }
    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
