# 001 · Equity factors across macro regimes: rotate or hold?

*Research note for the investment committee. Figures from the December 2026 run on data to
October 2026; the live tables are in [`results/001`](../results/001/summary.md).*

## Question

Size, value, profitability, investment and momentum premia are often said to depend on
the economic cycle. If they do, an allocator could tilt towards the factors that pay in the
current growth and inflation regime. Does such a rotation beat a static, diversified mix
of the same factors?

## Bottom line

**Hold the static mix.** Factor premia do look different across regimes, but most
differences are not statistically distinguishable from noise, and a rotation built on them
does not improve on equal weights out of sample: same return, higher volatility, deeper
drawdowns. The regime map is useful for risk conversations, not for timing.

## Data and method

- **Factors:** Fama–French five factors and momentum, US, monthly, July 1963 to
  October 2026 (Kenneth French Data Library).
- **Regimes:** a month is classified by whether year-on-year industrial production growth
  and CPI inflation are above their own expanding medians (FRED). Both are lagged one month
  for publication delays, so the regime is known when the month starts.

| Regime | Growth | Inflation | Months |
|---|---|---|---|
| Goldilocks | above median | below median | 85 |
| Reflation | above | above | 123 |
| Stagflation | below | above | 278 |
| Deflation | below | below | 274 |

- **Primary test, fixed in advance:** each month, weight the five long-short factors by their
  past Sharpe ratio in the current regime (positive Sharpe only, at least 36 past months in
  that regime, equal weights until then), against a static equal-weight mix. Costs of 5 bp
  on turnover. Six variants were tried (two weighting schemes, three history thresholds) and
  all are reported.

## Results

**Factor premia by regime (annualised Sharpe ratio)**

![Factor premia by regime](../docs/001_factor_regimes.png)

| Factor | Goldilocks | Reflation | Stagflation | Deflation | p-value, equal means |
|---|---|---|---|---|---|
| Market | 0.85 | –0.10 | 0.16 | 1.00 | **0.017** |
| Size (SMB) | –0.43 | 0.10 | 0.31 | 0.34 | 0.308 |
| Value (HML) | 0.27 | 1.23 | 0.37 | 0.01 | **0.047** |
| Profitability (RMW) | 0.27 | 0.41 | 0.65 | 0.09 | 0.235 |
| Investment (CMA) | 0.52 | 0.68 | 0.44 | 0.26 | 0.728 |
| Momentum | 1.09 | 0.94 | 0.59 | 0.13 | 0.204 |

Three patterns are economically sensible:

- **Inflation is the equity market's main enemy.** The market premium is strong when
  inflation is below its median (Sharpe 0.85 and 1.00) and close to zero when it is above
  (–0.10 and 0.16). This is the one difference that is clearly significant.
- **Value is the equity factor that works in reflation** (Sharpe 1.23), consistent with
  value stocks being shorter-duration, real-asset-heavy businesses.
- **Momentum fades in deflationary slowdowns** (Sharpe 0.13), the environment of sharp
  market reversals in which momentum is known to crash.

But only two of six series reject equal means at 5%, and with six independent tests the
chance of at least one false positive is about 26%.

**Rotation vs static mix, out of sample, 1963–2026**

![Factor allocation](../docs/001_factor_allocation.png)

| Portfolio | Return | Volatility | Sharpe | Max drawdown |
|---|---|---|---|---|
| Static equal weight | 3.8% | 4.6% | **0.82** | **15.4%** |
| Regime-conditional (primary) | 3.9% | 5.8% | 0.67 | 19.4% |
| Best variant (top-2 factors) | 4.4% | 7.7% | 0.57 | 26.9% |

The rotation adds 0.1% a year (t = 0.35) while raising volatility by a quarter. Concentrating
on the two best factors per regime earns a little more but with far more risk, and a lower
Sharpe ratio. [Note 003](003-alpha-or-beta-risk-attribution.md) confirms the verdict from a
different angle: against the factors it trades, the rotation's alpha is –0.2% a year (t = –0.68).

## What it means for allocation

1. Keep factor exposures diversified and broadly static; their combined premium is robust
   (Sharpe 0.82 over 63 years).
2. Use the regime table in risk discussions: in an inflationary regime, expect the equity
   premium to shrink and value to carry more of the load.
3. Do not pay for factor-timing products that rely on macro regimes without out-of-sample
   evidence well beyond this.

## Limits

- Regimes are defined by expanding medians, so the classification drifts as history grows;
  Goldilocks has only 85 months, which keeps estimates noisy.
- US data only; factor definitions are academic long-short portfolios before fees and
  shorting costs.
- With 36-month thresholds, the rotation stays mostly equal-weight in its first years.

## Next steps

Test with regime probabilities instead of hard labels, add international factors, and use
leading indicators (PMIs, breakeven inflation) instead of lagged realised data.
