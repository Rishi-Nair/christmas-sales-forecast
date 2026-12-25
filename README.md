# Christmas sales forecast

**When does Christmas really start for an online gift shop, and can you forecast the rush from August?**

This project looks at two years of real orders from a UK online gift wholesaler (39,516 orders, Dec 2009 to Dec 2011). It answers three questions a marketing or merchandising team asks every autumn:

1. How big is the Christmas run-up, and when does it start?
2. Standing at the end of August, how well can we forecast September to early December?
3. Which products need extra stock, including the ones that don't say "Christmas" on the label?

![Weekly sales 2010 vs 2011](outputs/season_shape.png)

## Key findings

| Question | Answer |
|---|---|
| Size of the run-up | Weekly sales from September to mid-December are **1.9×** the February to July level. The 2010 peak was the week ending **12 December**. |
| When Christmas products sell | **73%** of the year's Christmas-product sales happen in **September to November**. Only 14% happen in December. |
| Halfway point | Half of each year's Christmas-product sales were done by **24 October 2010** and **23 October 2011**. The date barely moved. |
| Forecast from August 2011 | The best simple method got the **14-week season total within 2%**, with a **16%** average weekly error. Using the recent average would have missed by 38%. |
| Hidden seasonal stock | **30** products without a Christmas word in their name still sell at least **5×** more per month in autumn. Hot water bottles and hand warmers lead. |

**What to do with this:** the customers are shops, and they buy for Christmas in October. So stock and marketing for Christmas lines need to be in place by **early September**, not December. Campaigns that start in late November arrive after half of the season has gone.

![When Christmas products sell](outputs/christmas_items_by_month.png)

## The forecast

Standing at 28 August 2011, using only data up to that date, I forecast the 14 weeks from September to 4 December 2011 four ways:

| Method | Average weekly error | Season total error |
|---|---|---|
| Recent average (last 12 weeks, flat) | 35.8% | −38.0% |
| Same week last year | 20.9% | +0.6% |
| Last year × growth | 20.7% | +1.4% |
| **Smoothed last year × growth** | **16.1%** | **+1.7%** |

- **Growth** is the last 26 weeks divided by the same 26 weeks a year earlier (1.008, so flat).
- **Smoothed** uses a 3-week centred moving average of last year, so one unusually big or small week last year doesn't get copied forward.

![Forecast vs actual](outputs/forecast_vs_actual.png)

The season total is what matters for buying stock, and every method that uses last year's shape gets it within 2%. The weekly misses are mostly timing: a big order lands a week earlier or later than the year before. The forecast is too high for the week ending 4 December, because early December 2010 had two exceptional weeks. A real plan would treat that week with care.

## Shops buy early

![Halfway point of Christmas sales](outputs/christmas_halfway.png)

Christmas products barely sell until July, then climb steeply from September. The two years are almost the same curve, which is why last year's shape is such a good forecast.

## Products that surge before Christmas

![Products with the biggest pre-Christmas surge](outputs/surge_products.png)

**Surge** means a product's average monthly sales in September to November divided by its average in February to July. Only products that sold in at least 5 of those 6 spring and summer months are counted. Without that rule, products launched in autumn (zero spring sales) look like infinite surges.

Many of the biggest surges aren't Christmas-named at all. Examples are the owl-design hand warmer (216×), hot water bottles (17× to 41×) and the rotating silver angels tea-light holder (44×). A keyword-based "Christmas range" list would miss them. The full list is in [`outputs/hidden_seasonal_products.csv`](outputs/hidden_seasonal_products.csv).

## Method

1. **Clean** ([`src/xmas.py`](src/xmas.py)): drop cancelled invoices, returns, postage, fees and zero prices, then compute revenue = quantity × price.
2. **Tag Christmas products**: a name containing Christmas, Xmas, Advent, Santa, Reindeer, Snowflake, Snowman, Nativity, Tinsel, Bauble, Mistletoe, Stocking, Noel or Elf. That gives 257 products.
3. **Weekly totals** (weeks ending Sunday). The last full week in the data ends 4 December 2011.
4. **Forecast** with the four methods above. Score each on mean absolute percentage error and on the error in the season total.
5. **Surge table** over one full year (December 2010 to November 2011).

## Run it yourself

```bash
pip install -r requirements.txt
python -m src.run    # downloads the data on first run (45 MB), writes charts and tables to outputs/
pytest               # 6 tests
```

## Outputs

| File | What it holds |
|---|---|
| `outputs/results.json` | Every headline number |
| `outputs/forecast_scores.csv`, `forecast_weekly.csv` | Forecast accuracy and the week-by-week forecasts |
| `outputs/surge_products.csv` | Top 50 surging products |
| `outputs/hidden_seasonal_products.csv` | Surging products that don't have a Christmas word in their name |

## Limits

- The data covers only two Christmases, so there is one test season. A longer history would allow proper seasonal models (for example Holt-Winters) and more than one backtest.
- These are wholesale customers, so the timing is earlier than for a shop that sells to the public. The method transfers but the dates do not.
- Revenue uses list prices × quantities and ignores discounts.

## Data

Daqing Chen, *Online Retail II* dataset, UCI Machine Learning Repository (2019). https://doi.org/10.24432/C5CG6D. Licensed CC BY 4.0.
