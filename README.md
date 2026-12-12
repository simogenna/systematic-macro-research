# Systematic Macro Research

![tests](https://github.com/simogenna/systematic-macro-research/actions/workflows/tests.yml/badge.svg)
![research](https://github.com/simogenna/systematic-macro-research/actions/workflows/research.yml/badge.svg)

Alpha research on equity and fixed income, written from the seat of a macro strategist
reporting to an investment committee. Each note starts from an allocation question, tests
it on public data with the discipline of a production research process, and ends with a
verdict a CIO can act on, including when the answer is "this does not work".

**Living research.** On the 5th of every month GitHub Actions downloads the latest data
from FRED and Kenneth French's library, reruns every note and commits updated tables and
charts. The numbers in [`results/`](results) are never typed by hand.

## Research notes

| # | Question | Asset class | Note | Results |
|---|---|---|---|---|
| 001 | Do equity factor premia depend on the growth and inflation regime, and should an allocator rotate factors with the cycle? | Equity | [note](notes/001-equity-factors-macro-regimes.md) | [tables](results/001/summary.md) |
| 002 | Can US Treasury duration be timed with trend and curve slope, and does duration still hedge equities? | Fixed income | [note](notes/002-duration-timing.md) | [tables](results/002/summary.md) |
| 003 | Alpha or beta? How much of each strategy's return and risk is explained by known factors | Cross-asset | [note](notes/003-alpha-or-beta-risk-attribution.md) | [tables](results/003/summary.md) |

## Findings so far

- **Factor rotation by macro regime does not pay.** Factor premia differ across growth and
  inflation regimes (equities struggle when inflation is high, value shines in reflation),
  but a rotation built on this matches the return of a static mix with more risk, and shows
  no alpha against the factors it trades.
- **Duration timing works as risk management.** Trend and curve slope double the Sharpe
  ratio of a passive 10-year Treasury position since 1967, cut the worst drawdown from 45%
  to 12% and earn a timing alpha of 1.2% a year (t = 2.9). It did not help after 2021.
- **Bonds no longer hedge equities reliably.** The stock-bond correlation, negative from
  2000 to 2020, has been positive since 2021, as it was before 2000.
- **A 60/40 portfolio is about 90% equity risk.**

## Research standards

Every note follows the same rules, because most backtests that look good are the product
of the search, not of the signal:

1. **Pre-specified primary test.** The main strategy is fixed before looking at results;
   every variant tried is reported.
2. **Correction for multiple testing.** The Deflated Sharpe Ratio (Bailey & López de Prado,
   2014) discounts the best result for the number of variants tried.
3. **Real-time information only.** Signals at month *t* trade month *t+1*; macro data are
   lagged for publication delays. A test perturbs future data and checks that past
   positions do not change.
4. **Costs.** Every strategy pays transaction costs on turnover.
5. **Robust inference.** Newey–West standard errors; results split by sub-period.
6. **Honest verdicts.** A negative result is a result.

## Code

| Module | What it does |
|---|---|
| `smr.data` | FRED and Kenneth French downloaders with local cache; parsers tested offline |
| `smr.bonds` | Constant-maturity Treasury returns from yields (par-bond repricing) |
| `smr.signals` | Trend, expanding z-scores and medians, position lag, volatility targeting |
| `smr.regimes` | Growth and inflation regimes with publication lags |
| `smr.backtest` | Single- and multi-asset backtests with turnover costs |
| `smr.stats` | Performance statistics, Probabilistic and Deflated Sharpe Ratio |
| `smr.factor_models` | Factor regressions with Newey–West errors, risk attribution, rolling betas |
| `smr.research` | One module per note; `smr.pipeline` runs them all |

```bash
pip install -e ".[dev]"
pytest -q                  # 18 offline tests, including a full pipeline run on synthetic data
python -m smr.pipeline     # downloads public data and regenerates results/ and docs/
```

## Data

All public and free: FRED (Treasury yields, T-bill rates, industrial production, CPI) and
the Kenneth French Data Library (Fama–French five factors and momentum). Raw downloads are
cached in `data/`, which is git-ignored.

## References

- Asness, C., Moskowitz, T. & Pedersen, L. (2013). Value and Momentum Everywhere.
  *Journal of Finance*, 68(3).
- Bailey, D. & López de Prado, M. (2014). The Deflated Sharpe Ratio. *Journal of Portfolio
  Management*, 40(5).
- Fama, E. & French, K. (2015). A Five-Factor Asset Pricing Model. *Journal of Financial
  Economics*, 116(1).
- Fama, E. & Bliss, R. (1987). The Information in Long-Maturity Forward Rates. *American
  Economic Review*, 77(4).
- Ilmanen, A. (2011). *Expected Returns*. Wiley.
- Moskowitz, T., Ooi, Y. H. & Pedersen, L. (2012). Time Series Momentum. *Journal of
  Financial Economics*, 104(2).

## Author

**Simone Genna**, Investment Analyst, Private Markets & Quant ·
[LinkedIn](https://www.linkedin.com/in/simone-genna)
