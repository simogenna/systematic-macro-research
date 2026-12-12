# 002 · Timing US Treasury duration, and whether duration still hedges equities

*Research note for the investment committee. Figures from the December 2026 run on data to
November 2026; the live tables are in [`results/002`](../results/002/summary.md).*

## Question

Can the duration of a bond allocation be managed actively with two simple, public signals,
trend and curve slope, or should it stay at benchmark? And, since bonds are held largely
to protect against equity losses, does that protection still work?

## Bottom line

**Duration timing works as risk management, not as a return engine.** Over 60 years the
combined signal doubles the Sharpe ratio of a passive 10-year position and cuts its worst
drawdown from 45% to 12%, with significant timing skill once its lower average exposure is
accounted for. It did not help after 2021. Separately, **the stock-bond correlation has
turned positive again**: duration is no longer a reliable equity hedge when inflation is
the dominant risk.

## Data and method

- **Bond returns:** constant-maturity 10-year Treasury, reconstructed monthly from FRED
  yields by repricing a par bond; returns in excess of 3-month T-bills. Sample February 1967
  to November 2026 after a five-year burn-in for the signals.
- **Signals**, formed at month-end and applied to the next month:
  - *trend*: sign of the trailing 12-month excess return;
  - *slope*: 10-year yield minus 3-month bill, compared with its expanding median.
- **Primary strategy, fixed in advance:** average of trend and slope, each long or flat, so
  exposure is 0, 0.5 or 1 times benchmark duration. Costs of 2 bp on turnover. Seven
  variants were tried (lookbacks, long/flat vs long/short) and all are reported.

## Results

![Duration timing](../docs/002_duration_timing.png)

| Strategy | Return | Volatility | Sharpe | Max drawdown | Avg exposure |
|---|---|---|---|---|---|
| Buy and hold | 1.6% | 8.0% | 0.20 | 44.8% | 1.00 |
| Trend 12m, long/flat | 2.2% | 5.9% | 0.37 | 15.4% | 0.53 |
| Slope, long/flat | 2.2% | 6.2% | 0.36 | 19.2% | 0.57 |
| **Combined (primary)** | **2.2%** | **5.5%** | **0.40** | **11.9%** | **0.55** |

- The primary strategy earns more than buy and hold with half the average exposure. Its
  Deflated Sharpe Ratio is 0.95: after allowing for the seven variants tried, the
  probability that its true Sharpe ratio is positive remains 95%.
- The raw return difference against buy and hold (+0.6% a year, t = 1.0) is not significant
  on its own, but the strategy holds only half the duration. Against the bond factor,
  [note 003](003-alpha-or-beta-risk-attribution.md) finds a **timing alpha of 1.2% a year
  (t = 2.9)**.

**By period: where the value came from**

| Strategy | Start–1981, rising rates | 1982–2020, falling rates | 2021–today |
|---|---|---|---|
| Buy and hold | –0.35 | 0.57 | –0.69 |
| Combined (primary) | 0.02 | 0.57 | –0.75 |
| Slope, long/short | 0.38 | 0.34 | 0.45 |
| Trend 12m, long/short | 0.35 | 0.38 | 0.12 |

The primary strategy earned its edge by stepping aside during the rising-rate 1970s and
keeping up during the 40-year bull market. After 2021 it lost money: the 2022 sell-off was
too fast for a 12-month trend to step aside in time, and a long/flat design cannot profit
from falling bond prices. The long/short variants were positive in all three periods; that is a
hypothesis for future testing, not a reason to switch after seeing the results.

**Does duration still hedge equities?**

![Stock-bond correlation](../docs/002_stock_bond_correlation.png)

| Period | Average 36-month correlation, equity vs bond excess returns |
|---|---|
| 1965–1999 | +0.31 |
| 2000–2020 | –0.33 |
| 2021–today | +0.27 (latest +0.34) |

The negative correlation that made 60/40 portfolios so efficient was a feature of the
2000–2020 low-inflation era, not a constant. Before 2000, and again since 2021, bonds have
tended to fall with equities.

## What it means for allocation

1. Keep strategic duration, but consider a trend-and-slope overlay as a **drawdown
   control**: it would have avoided most of the 1970s losses at a modest cost in good years.
2. Do not count on duration alone to protect equity risk while inflation remains above
   target. Diversification needs other sources: trend-following, real assets, cash.
3. Re-test the overlay as the post-2021 sample grows; its recent failure is the main open risk.

## Limits

- One maturity and one market; futures-based implementation would add financing and roll
  effects not modelled here.
- The slope signal uses an expanding median, so its threshold reflects the whole history
  up to each date, including the 1980s rate levels.
- Monthly rebalancing only; costs are a flat 2 bp per unit of turnover.

## Next steps

Extend to the whole curve (2, 5, 30 years) and to Bunds and gilts, add a carry signal, and
size positions by volatility instead of fixed steps.
