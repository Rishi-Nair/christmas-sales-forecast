"""Christmas demand analysis and forecasting for an online gift wholesaler.

Everything here is plain pandas/numpy so each step is easy to follow.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

CHRISTMAS_WORDS = [
    "CHRISTMAS", "XMAS", "ADVENT", "SANTA", "REINDEER", "SNOWFLAKE", "SNOWMAN",
    "NATIVITY", "TINSEL", "BAUBLE", "MISTLETOE", "STOCKING", "NOEL", "ELF ",
]
_XMAS_RE = re.compile("|".join(re.escape(w) for w in CHRISTMAS_WORDS))


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Keep real product sales: no cancellations, returns, postage or fees."""
    d = df.copy()
    d = d[~d["Invoice"].astype(str).str.startswith("C")]
    d = d[d["StockCode"].astype(str).str.match(r"^\d")]
    d = d[(d["Quantity"] > 0) & (d["Price"] > 0)]
    d["revenue"] = d["Quantity"] * d["Price"]
    d["Description"] = d["Description"].astype(str).str.strip().str.upper()
    return d


def is_christmas(description: str) -> bool:
    """True when a product name contains a Christmas word."""
    return bool(_XMAS_RE.search(str(description).upper()))


def weekly(d: pd.DataFrame, col: str = "revenue") -> pd.Series:
    """Weekly totals, weeks ending Sunday."""
    return d.set_index("InvoiceDate")[col].resample("W-SUN").sum()


# ---------- forecasting ----------

def same_week_last_year(series: pd.Series, dates: pd.DatetimeIndex) -> np.ndarray:
    """Value 52 weeks earlier for each forecast week."""
    return np.array([series.get(d - pd.Timedelta(weeks=52), np.nan) for d in dates])


def growth_factor(train: pd.Series, weeks: int = 26) -> float:
    """Ratio of the last `weeks` weeks to the same weeks a year earlier."""
    recent = train.iloc[-weeks:]
    before = [train.get(d - pd.Timedelta(weeks=52), np.nan) for d in recent.index]
    before = np.array(before, dtype=float)
    ok = ~np.isnan(before)
    return float(recent.values[ok].sum() / before[ok].sum())


def smooth(series: pd.Series, window: int = 3) -> pd.Series:
    """Centred moving average; quiet weeks (holidays) are kept as they are."""
    return series.rolling(window, center=True, min_periods=1).mean()


def forecast(train: pd.Series, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """Four simple forecasts for the weeks in `dates`."""
    g = growth_factor(train)
    out = pd.DataFrame(index=dates)
    out["Recent average"] = train.iloc[-12:].mean()
    out["Same week last year"] = same_week_last_year(train, dates)
    out["Last year x growth"] = out["Same week last year"] * g
    out["Smoothed last year x growth"] = same_week_last_year(smooth(train), dates) * g
    return out


def mape(actual, pred) -> float:
    actual, pred = np.asarray(actual, float), np.asarray(pred, float)
    return float(np.mean(np.abs(actual - pred) / actual) * 100)


def season_error(actual, pred) -> float:
    """Error on the season total, in percent (positive = over-forecast)."""
    return float((np.sum(pred) - np.sum(actual)) / np.sum(actual) * 100)


# ---------- product timing ----------

def half_sold_date(series: pd.Series) -> pd.Timestamp:
    """First date by which half of the series' total has happened."""
    c = series.cumsum() / series.sum()
    return c[c >= 0.5].index[0]


def surge_table(d: pd.DataFrame, season=(9, 10, 11), base=(2, 3, 4, 5, 6, 7),
                min_revenue: float = 3000, min_base_months: int = 5) -> pd.DataFrame:
    """How much more each product sells per month in the run-up than in spring/summer.

    Only products that already sold in at least `min_base_months` of the base months
    count, so autumn launches (zero base sales) do not show up as huge surges.
    """
    m = d.assign(month=d["InvoiceDate"].dt.month)
    g = m.groupby(["StockCode", "month"])["revenue"].sum().unstack(fill_value=0)
    g = g.reindex(columns=range(1, 13), fill_value=0)
    season_avg = g[list(season)].mean(axis=1)
    base_avg = g[list(base)].mean(axis=1)
    names = d.groupby("StockCode")["Description"].agg(lambda s: s.mode().iat[0])
    t = pd.DataFrame({
        "product": names.reindex(g.index).str.title().str.rstrip(" .,"),
        "season_monthly": season_avg,
        "base_monthly": base_avg,
        "total": g.sum(axis=1),
    })
    t["base_months_sold"] = (g[list(base)] > 0).sum(axis=1)
    t["surge"] = t["season_monthly"] / t["base_monthly"].where(t["base_monthly"] > 0)
    t["peak_month"] = g.idxmax(axis=1)
    t["christmas_name"] = t["product"].map(is_christmas)
    keep = (t["total"] >= min_revenue) & (t["base_months_sold"] >= min_base_months)
    return t[keep].sort_values("surge", ascending=False)


# ---------- data loading ----------

DATA_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"


def load_raw(data_dir) -> pd.DataFrame:
    """Load the UCI Online Retail II data, downloading it (45 MB) on first run."""
    import io
    import urllib.request
    import zipfile
    from pathlib import Path

    data_dir = Path(data_dir)
    cache, raw_file = data_dir / "transactions.pkl", data_dir / "online_retail_II.xlsx"
    if cache.exists():
        return pd.read_pickle(cache)
    data_dir.mkdir(parents=True, exist_ok=True)
    if not raw_file.exists():
        with urllib.request.urlopen(DATA_URL) as resp:
            payload = resp.read()
        with zipfile.ZipFile(io.BytesIO(payload)) as zf:
            name = next(n for n in zf.namelist() if n.lower().endswith(".xlsx"))
            raw_file.write_bytes(zf.read(name))
    sheets = pd.read_excel(raw_file, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    df = pd.concat(sheets.values(), ignore_index=True)
    df.to_pickle(cache)
    return df
