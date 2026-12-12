"""Note 001: equity factor premia across macro regimes.

Question for the investment committee: should an allocator rotate between
equity factors (size, value, profitability, investment, momentum) according
to the growth and inflation regime, or hold them statically?

Pre-specified primary test: a regime-conditional portfolio that weights the
five long-short factors by their past Sharpe ratio in the current regime
(positive Sharpe only, at least 36 past months in that regime), against a
static equal-weight portfolio of the same factors. All other variants are
reported and enter the Deflated Sharpe Ratio.
"""

from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import f_oneway

from smr import stats
from smr.backtest import run_portfolio
from smr.regimes import classify
from smr.research.common import GREY, INK, PALETTE, TEAL, md_table, out_dirs, save, style

FACTORS = ["SMB", "HML", "RMW", "CMA", "Mom"]
REGIME_ORDER = ["Goldilocks", "Reflation", "Stagflation", "Deflation"]


def regime_table(returns: pd.DataFrame, regime: pd.Series) -> pd.DataFrame:
    df = returns.join(regime, how="inner")
    rows = []
    for f in returns.columns:
        for reg in REGIME_ORDER:
            r = df.loc[df.regime == reg, f]
            s = stats.summary(r)
            rows.append({"factor": f, "regime": reg, "ann_return": s["ann_return"],
                         "ann_vol": s["ann_vol"], "sharpe": s["sharpe"],
                         "t_stat": stats.t_stat(r), "months": s["months"]})
    return pd.DataFrame(rows)


def equality_pvalues(returns: pd.DataFrame, regime: pd.Series) -> pd.Series:
    df = returns.join(regime, how="inner")
    out = {}
    for f in returns.columns:
        groups = [df.loc[df.regime == reg, f].dropna() for reg in REGIME_ORDER]
        out[f] = f_oneway(*groups).pvalue
    return pd.Series(out, name="p_value_equal_means")


def regime_weights(returns: pd.DataFrame, regime: pd.Series, min_obs: int = 36,
                   scheme: str = "sharpe") -> pd.DataFrame:
    """Weights for month t using returns up to t-1 and the regime known at t.

    Until a regime has `min_obs` past months the portfolio stays equal-weight,
    so the rotation only departs from the static mix when it has evidence.
    """
    df = returns.join(regime, how="inner")
    w = pd.DataFrame(np.nan, index=df.index, columns=returns.columns)
    eq = np.full(len(returns.columns), 1 / len(returns.columns))
    for i in range(1, len(df)):
        reg = df["regime"].iloc[i]
        past = df.iloc[:i]
        past = past.loc[past.regime == reg, returns.columns]
        if len(past) < min_obs:
            w.iloc[i] = eq
            continue
        sr = (past.mean() / past.std(ddof=1)).to_numpy()
        if scheme == "sharpe":
            pos = np.clip(sr, 0, None)
            w.iloc[i] = pos / pos.sum() if pos.sum() > 0 else eq
        elif scheme == "top2":
            top = np.argsort(sr)[-2:]
            v = np.zeros(len(sr))
            v[top] = 0.5
            w.iloc[i] = v
    return w.dropna()


def run(factors: pd.DataFrame, indpro: pd.Series, cpi: pd.Series, root=None) -> dict:
    from pathlib import Path
    res_dir, docs = out_dirs("001", Path(root or "."))
    fac = factors[FACTORS + ["Mkt-RF"]].dropna()
    regime = classify(indpro, cpi)
    regime = regime.reindex(fac.index).dropna()
    fac = fac.loc[regime.index]

    # 1. Factor premia by regime
    table = regime_table(fac, regime)
    table.to_csv(res_dir / "factor_by_regime.csv", index=False)
    pvals = equality_pvalues(fac, regime)
    regime_counts = regime.value_counts().reindex(REGIME_ORDER)
    sharpe_grid = table.pivot(index="factor", columns="regime", values="sharpe")[REGIME_ORDER]
    sharpe_grid = sharpe_grid.reindex(["Mkt-RF", *FACTORS])
    full = pd.DataFrame({f: stats.summary(fac[f]) for f in fac.columns}).T
    full["t_stat"] = [stats.t_stat(fac[f]) for f in fac.columns]

    # 2. Static vs regime-conditional factor portfolios
    rets = fac[FACTORS]
    variants = {}
    for scheme in ["sharpe", "top2"]:
        for m in [24, 36, 60]:
            variants[f"{scheme}_min{m}"] = regime_weights(rets, regime, m, scheme)
    start = max(w.index[0] for w in variants.values())
    static_w = pd.DataFrame(1 / len(FACTORS), index=rets.loc[start:].index, columns=FACTORS)
    bt = {"Static equal weight": run_portfolio(rets, static_w)["net"].loc[start:]}
    for k, w in variants.items():
        bt[k] = run_portfolio(rets, w.loc[start:])["net"]
    bt = pd.DataFrame(bt).dropna()
    primary = "sharpe_min36"
    trial_srs = [stats.per_period_sharpe(bt[k]) for k in variants]
    perf = pd.DataFrame({k: stats.summary(bt[k]) for k in bt}).T
    diff = bt[primary] - bt["Static equal weight"]
    tests = {
        "primary_variant": primary,
        "n_variants_tried": len(variants),
        "diff_ann_return": float(diff.mean() * 12),
        "diff_t_stat": stats.t_stat(diff),
        "psr_primary_vs_0": stats.probabilistic_sharpe(bt[primary]),
        "dsr_primary": stats.deflated_sharpe(bt[primary], trial_srs),
        "sample_start": str(bt.index[0].date()),
        "sample_end": str(bt.index[-1].date()),
    }
    bt.to_csv(res_dir / "portfolio_returns.csv")
    perf.to_csv(res_dir / "portfolio_performance.csv")

    # Charts
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    vals = sharpe_grid.to_numpy()
    lim = np.nanmax(np.abs(vals))
    im = ax.imshow(vals, cmap="RdBu", vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(len(REGIME_ORDER)), [f"{r}\n({regime_counts[r]} m)" for r in REGIME_ORDER])
    ax.set_yticks(range(len(sharpe_grid)), sharpe_grid.index)
    for i in range(vals.shape[0]):
        for j in range(vals.shape[1]):
            ax.text(j, i, f"{vals[i, j]:.2f}", ha="center", va="center", fontsize=9,
                    color="white" if abs(vals[i, j]) > lim * 0.6 else INK)
    fig.colorbar(im, ax=ax, label="Annualised Sharpe ratio")
    ax.set_title(f"US equity factors by macro regime, {fac.index[0]:%Y}-{fac.index[-1]:%Y}",
                 fontsize=10)
    save(fig, docs / "001_factor_regimes.png")

    fig, ax = plt.subplots(figsize=(9, 4.4))
    for (k, c, lw) in [("Static equal weight", GREY, 2.0), (primary, TEAL, 2.0)]:
        ax.plot((1 + bt[k]).cumprod(), color=c, lw=lw,
                label="Regime-conditional (primary)" if k == primary else k)
    for k, c in zip([v for v in variants if v != primary], PALETTE[1:], strict=False):
        ax.plot((1 + bt[k]).cumprod(), color=c, lw=0.8, alpha=0.6, label=k)
    ax.set_yscale("log")
    ax.set_ylabel("Growth of 1 (log scale, net of costs)")
    ax.set_title("Static vs regime-conditional factor allocation, out of sample", fontsize=10)
    style(ax)
    ax.legend(frameon=False, fontsize=7, ncol=2)
    save(fig, docs / "001_factor_allocation.png")

    # Markdown summary
    pct = "{:.1%}"
    fmt_tab = sharpe_grid.copy()
    fmt_tab.index.name = "Sharpe ratio"
    md = [
        "# Note 001 results (generated by the pipeline)",
        "",
        f"Sample: {fac.index[0]:%Y-%m} to {fac.index[-1]:%Y-%m}, {len(fac)} months.",
        "",
        "## Months in each regime",
        "",
        md_table(regime_counts.to_frame("months")),
        "",
        "## Full-sample factor premia",
        "",
        md_table(full[["ann_return", "ann_vol", "sharpe", "t_stat"]],
                 {"ann_return": pct, "ann_vol": pct, "sharpe": "{:.2f}", "t_stat": "{:.2f}"}),
        "",
        "## Annualised Sharpe ratio by regime",
        "",
        md_table(fmt_tab, {c: "{:.2f}" for c in REGIME_ORDER}),
        "",
        "## Test of equal mean returns across regimes (ANOVA p-value)",
        "",
        md_table(pvals.to_frame(), {"p_value_equal_means": "{:.3f}"}),
        "",
        "## Factor allocation, out of sample, net of 5 bp costs",
        "",
        md_table(perf[["ann_return", "ann_vol", "sharpe", "max_drawdown"]],
                 {"ann_return": pct, "ann_vol": pct, "sharpe": "{:.2f}", "max_drawdown": pct}),
        "",
        "## Primary test",
        "",
        "```json",
        json.dumps(tests, indent=2),
        "```",
    ]
    (res_dir / "summary.md").write_text("\n".join(md) + "\n")
    return {"sharpe_by_regime": sharpe_grid.round(3).to_dict(), "anova_p": pvals.round(4).to_dict(),
            "full_sample": full[["ann_return", "sharpe", "t_stat"]].round(4).to_dict(),
            "performance": perf[["ann_return", "ann_vol", "sharpe", "max_drawdown"]].round(4).to_dict(),
            "regime_months": regime_counts.to_dict(), **tests}
