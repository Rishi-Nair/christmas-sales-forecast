import numpy as np
import pandas as pd

from src import xmas


def test_is_christmas():
    assert xmas.is_christmas("PAPER CHAIN KIT 50'S CHRISTMAS")
    assert xmas.is_christmas("set of 3 wooden reindeer decorations")
    assert not xmas.is_christmas("JUMBO BAG RED RETROSPOT")


def test_clean_drops_returns_and_fees():
    df = pd.DataFrame({
        "Invoice": ["1", "C2", "3", "4"],
        "StockCode": ["10002", "10002", "POST", "10003"],
        "Description": ["a", "a", "postage", "b"],
        "Quantity": [2, -1, 1, 0],
        "Price": [1.5, 1.5, 18.0, 2.0],
        "InvoiceDate": pd.to_datetime(["2010-01-01"] * 4),
    })
    out = xmas.clean(df)
    assert list(out["Invoice"]) == ["1"]
    assert out["revenue"].iat[0] == 3.0


def _two_years():
    idx = pd.date_range("2009-01-04", periods=104, freq="W-SUN")
    pattern = 100 + 50 * np.sin(np.arange(52) / 52 * 2 * np.pi)
    vals = np.concatenate([pattern, pattern * 1.2])
    return pd.Series(vals, index=idx)


def test_growth_factor_recovers_growth():
    s = _two_years()
    assert abs(xmas.growth_factor(s) - 1.2) < 1e-9


def test_last_year_times_growth_is_exact_on_clean_data():
    s = _two_years()
    train, test = s.iloc[:-10], s.iloc[-10:]
    f = xmas.forecast(train, test.index)
    assert xmas.mape(test, f["Last year x growth"]) < 1e-6


def test_half_sold_date_and_season_error():
    s = pd.Series([1, 1, 1, 1], index=pd.date_range("2010-01-03", periods=4, freq="W-SUN"))
    assert xmas.half_sold_date(s) == s.index[1]
    assert xmas.season_error([100, 100], [110, 110]) == 10.0


def test_surge_ignores_autumn_launches():
    rows = []
    for m in range(1, 13):
        date = pd.Timestamp(2011, m, 15)
        rows.append(("10001", "STEADY MUG", 100.0, date))            # same every month
        rows.append(("10002", "WOOL SCARF", 400.0 if m in (9, 10, 11) else 50.0, date))
        if m >= 9:
            rows.append(("10003", "NEW LAUNCH", 5000.0, date))      # no spring sales
    d = pd.DataFrame(rows, columns=["StockCode", "Description", "revenue", "InvoiceDate"])
    t = xmas.surge_table(d, min_revenue=0)
    assert "10003" not in t.index
    assert t.index[0] == "10002" and abs(t.loc["10002", "surge"] - 8) < 1e-9
    assert abs(t.loc["10001", "surge"] - 1) < 1e-9
