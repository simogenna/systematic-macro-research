# 003 · Alpha or beta? Factor models and risk attribution

*Research note for the investment committee. Figures from the December 2026 run; the live
tables are in [`results/003`](../results/003/summary.md).*

## Question

A good Sharpe ratio is not proof of skill: the same return may be available cheaply as
exposure to known factors. For any strategy, how much of its return is genuine alpha, and
where does its risk really come from?

## Bottom line

- **The 60/40 portfolio is an equity portfolio in disguise:** 60% of capital in equities
  produces **87.5% of the risk**.
- **The macro factor rotation (note 001) has no timing alpha:** its returns are explained
  by static factor exposures (alpha –0.2% a year, t = –0.7).
- **Duration timing (note 002) does show skill:** alpha of **1.2% a year (t = 2.9)** after
  controlling for its bond exposure, with about a third of its risk coming from timing
  decisions rather than from the bond market.

## Method

Each strategy's monthly excess return is regressed on seven factors: the Fama–French five
factors, momentum and a bond factor (TERM: 10-year Treasury return over T-bills).

- **Alpha** is the intercept, with Newey–West standard errors that are robust to
  autocorrelation and changing volatility.
- **Risk attribution** splits variance exactly into factor contributions and an
  idiosyncratic part: var(y) = Σ βₖ·cov(fₖ, y) + var(ε).
- **Rolling 36-month betas** show how exposures move over time.

## Results

| Strategy | Alpha (annual) | t-stat | R² | Equity beta | Bond beta |
|---|---|---|---|---|---|
| 60/40 portfolio | 0.0% | n/a | 1.00 | 0.60 | 0.40 |
| Regime factor rotation (note 001) | –0.2% | –0.68 | 0.84 | –0.02 | 0.02 |
| Duration timing (note 002) | **1.2%** | **2.93** | 0.69 | –0.02 | 0.56 |

The 60/40 portfolio is built from the factors, so its fit is exact and the t-statistic is
undefined; it is included for the risk split.

![Risk attribution](../docs/003_risk_attribution.png)

| Share of variance | Equity | Momentum | Value + investment | Size + profitability | Bonds | Idiosyncratic |
|---|---|---|---|---|---|---|
| 60/40 portfolio | 87.5% | 0% | 0% | 0% | 12.5% | 0% |
| Regime factor rotation | 1.2% | 47.0% | 27.1% | 8.9% | 0% | 15.7% |
| Duration timing | –0.1% | 1.1% | 0% | 0.7% | 66.9% | 31.4% |

![Rolling betas](../docs/003_rolling_betas.png)

- **60/40:** equities are more than twice as volatile as Treasuries, so a 60% weight
  dominates the risk budget. Balancing risk would mean much more duration, which is exactly
  what [note 002](002-duration-timing.md) shows to be a weaker hedge today.
- **Factor rotation:** almost half its risk is momentum. Its 16% idiosyncratic share is
  the timing itself, and the timing does not pay.
- **Duration timing:** its bond beta swings between about 0.1 and 1.0. That moving exposure
  produces the 31% idiosyncratic risk, and it is rewarded with significant alpha.

## What it means for allocation

1. Budget risk, not capital: report the 60/40 as roughly 90% equity risk to the committee.
2. Before paying for an active strategy, regress it on cheap factors. Pay only for the
   intercept, and only when it is robust.
3. Of the two active ideas tested so far, only duration timing passes this test. It is the
   one worth developing further.

## Limits

- Linear, unconditional factor model: time-varying exposures are captured only through
  rolling betas.
- Factors are academic long-short portfolios before costs; an investable version would
  lower the hurdle a little.
