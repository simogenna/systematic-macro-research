"""Note 002: timing US Treasury duration with trend and curve slope.

Question for the investment committee: can the duration of a bond
allocation be managed actively with two simple, public signals, or should
it stay at the benchmark?

Signals, formed at month-end t and applied to month t+1:
* trend: sign of the trailing 12-month excess return of the 10-year bond;
* slope: 10-year yield minus 3-month bill above its expanding median
  (a steep curve has historically paid for duration risk).

Pre-specified primary strategy: the average of trend (long/flat) and slope
(long/flat), so exposure is 0, 0.5 or 1 times the benchmark duration.
All variants tried are reported and enter the Deflated Sharpe Ratio.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from smr import stats
from smr.backtest import run
from smr.bonds import bond_returns
from smr.research.common import GREY, INK, ORANGE, PLUM, RED, TEAL, md_table, out_dirs, save, style
from smr.signals import above_expanding_median, lag_positions, trend

PERIODS = {
    "Start-1981 rising rates": ("1962-01-01", "1981-12-31"),
    "1982-2020 falling rates": ("1982-01-01", "2020-12-31"),
    "2021-today": ("2021-01-01", "2100-01-01"),
}


def build(dgs10: pd.Series, tb3: pd.Series) -> pd.DataFrame:
    df = pd.concat({"y10": dgs10, "tb3": tb3}, axis=1, sort=True).dropna()
    df["bond"] = bond_returns(df["y10"])
    df["cash"] = df["tb3"].shift(1) / 100 / 12  # bill yield known at the start of the month
    df["excess"] = df["bond"] - df["cash"]
    df["slope"] = df["y10"] - df["tb3"]
    return df.dropna()


def strategies(df: pd.DataFrame) -> dict[str, pd.Series]:
    ex = df["excess"]
    tr12 = trend(ex, 12)
    tr6 = trend(ex, 6)
    slope_on = above_expanding_median(df["slope"])
    raw = {
        "Buy and hold": pd.Series(1.0, index=ex.index),
        "Trend 12m long/flat": (tr12 > 0).astype(float).where(tr12.notna()),
        "Trend 12m long/short": tr12,
        "Trend 6m long/flat": (tr6 > 0).astype(float).where(tr6.notna()),
        "Trend 6m long/short": tr6,
        "Slope long/flat": slope_on,
        "Slope long/short": (2 * slope_on - 1),
    }
    raw["Combined trend + slope (primary)"] = (raw["Trend 12m long/flat"] + raw["Slope long/flat"]) / 2
    return {k: lag_positions(v) for k, v in raw.items()}


def run_note(dgs10: pd.Series, tb3: pd.Series, equity_excess: pd.Series, root=None) -> dict:
    res_dir, docs = out_dirs("002", Path(root or "."))
    df = build(dgs10, tb3)
    pos = strategies(df)
    bt = {k: run(df["excess"], p, cost_bps=2.0) for k, p in pos.items()}
    net = pd.DataFrame({k: v["net"] for k, v in bt.items()}).dropna()
    primary = "Combined trend + slope (primary)"
    variants = [k for k in net.columns if k != "Buy and hold"]

    perf = pd.DataFrame({k: stats.summary(net[k]) for k in net}).T
    perf["avg_exposure"] = [bt[k]["position"].loc[net.index].abs().mean() for k in net]
    perf["turnover_per_year"] = [bt[k]["turnover"].loc[net.index].sum() / (len(net) / 12) for k in net]
    by_period = pd.DataFrame({
        name: {k: stats.summary(net.loc[a:b, k])["sharpe"] for k in net}
        for name, (a, b) in PERIODS.items()
    })
    trial_srs = [stats.per_period_sharpe(net[k]) for k in variants]
    diff = net[primary] - net["Buy and hold"]
    tests = {
        "primary_variant": primary,
        "n_variants_tried": len(variants),
        "psr_primary_vs_0": stats.probabilistic_sharpe(net[primary]),
        "dsr_primary": stats.deflated_sharpe(net[primary], trial_srs),
        "psr_buy_and_hold_vs_0": stats.probabilistic_sharpe(net["Buy and hold"]),
        "diff_vs_buy_and_hold_ann": float(diff.mean() * 12),
        "diff_t_stat": stats.t_stat(diff),
        "sample_start": str(net.index[0].date()),
        "sample_end": str(net.index[-1].date()),
    }

    # stock-bond correlation (CIO view: does duration still hedge equities?)
    sb = pd.concat({"eq": equity_excess, "bd": df["excess"]}, axis=1, sort=True).dropna()
    corr36 = sb["eq"].rolling(36).corr(sb["bd"])

    net.to_csv(res_dir / "strategy_returns.csv")
    perf.to_csv(res_dir / "performance.csv")
    by_period.to_csv(res_dir / "sharpe_by_period.csv")
    corr36.to_frame("stock_bond_corr_36m").to_csv(res_dir / "stock_bond_correlation.csv")

    # Charts
    fig, ax = plt.subplots(figsize=(9, 4.6))
    for k, c, lw in [("Buy and hold", GREY, 2.0), ("Trend 12m long/flat", ORANGE, 1.3),
                     ("Slope long/flat", PLUM, 1.3), (primary, TEAL, 2.0)]:
        ax.plot((1 + net[k]).cumprod(), color=c, lw=lw, label=k)
    ax.set_yscale("log")
    ax.set_ylabel("Growth of 1, excess over T-bills (log)")
    ax.set_title(f"10-year US Treasury: duration timing, {net.index[0]:%Y}-{net.index[-1]:%Y}, "
                 "net of 2 bp", fontsize=10)
    style(ax)
    ax.legend(frameon=False, fontsize=8)
    save(fig, docs / "002_duration_timing.png")

    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.fill_between(corr36.index, corr36, 0, where=corr36 >= 0, color=RED, alpha=0.35,
                    label="Positive: bonds fall with equities")
    ax.fill_between(corr36.index, corr36, 0, where=corr36 < 0, color=TEAL, alpha=0.35,
                    label="Negative: bonds hedge equities")
    ax.plot(corr36.index, corr36, color=INK, lw=0.8)
    ax.set_ylabel("36-month correlation")
    ax.set_title("Stock-bond correlation, US equity vs 10-year Treasury excess returns", fontsize=10)
    style(ax, zero=True)
    ax.legend(frameon=False, fontsize=8, loc="lower left")
    save(fig, docs / "002_stock_bond_correlation.png")

    pct = "{:.1%}"
    md = [
        "# Note 002 results (generated by the pipeline)",
        "",
        (f"Sample: {net.index[0]:%Y-%m} to {net.index[-1]:%Y-%m}, {len(net)} months. "
         "Returns in excess of 3-month T-bills, net of 2 bp per unit of turnover."),
        "",
        "## Performance",
        "",
        md_table(perf[["ann_return", "ann_vol", "sharpe", "max_drawdown", "avg_exposure",
                       "turnover_per_year"]],
                 {"ann_return": pct, "ann_vol": pct, "sharpe": "{:.2f}", "max_drawdown": pct,
                  "avg_exposure": "{:.2f}", "turnover_per_year": "{:.1f}"}),
        "",
        "## Sharpe ratio by period",
        "",
        md_table(by_period, {c: "{:.2f}" for c in by_period.columns}),
        "",
        "## Stock-bond correlation (36 months)",
        "",
        (f"Latest: {corr36.dropna().iloc[-1]:.2f}. Average 1965-1999: "
         f"{corr36.loc['1965':'1999'].mean():.2f}; 2000-2020: "
         f"{corr36.loc['2000':'2020'].mean():.2f}; 2021-today: {corr36.loc['2021':].mean():.2f}."),
        "",
        "## Primary test",
        "",
        "```json",
        json.dumps(tests, indent=2),
        "```",
    ]
    (res_dir / "summary.md").write_text("\n".join(md) + "\n")
    return {"performance": perf.round(4).to_dict(), "sharpe_by_period": by_period.round(3).to_dict(),
            "corr_latest": float(corr36.dropna().iloc[-1]),
            "corr_avg": {"1965-1999": float(corr36.loc['1965':'1999'].mean()),
                         "2000-2020": float(corr36.loc['2000':'2020'].mean()),
                         "2021-": float(corr36.loc['2021':].mean())}, **tests}
