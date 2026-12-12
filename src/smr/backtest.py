"""Vectorised single-asset and multi-asset backtests with transaction costs."""

from __future__ import annotations

import pandas as pd


def run(returns: pd.Series, positions: pd.Series, cost_bps: float = 2.0) -> pd.DataFrame:
    """Apply already-lagged positions to returns and charge costs on turnover.

    Returns a DataFrame with gross, cost and net return, position and turnover.
    """
    df = pd.concat({"ret": returns, "pos": positions}, axis=1, sort=True).dropna()
    turnover = df["pos"].diff().abs().fillna(df["pos"].abs())
    gross = df["pos"] * df["ret"]
    cost = turnover * cost_bps / 1e4
    return pd.DataFrame({"gross": gross, "cost": cost, "net": gross - cost,
                         "position": df["pos"], "turnover": turnover})


def run_portfolio(returns: pd.DataFrame, weights: pd.DataFrame,
                  cost_bps: float = 5.0) -> pd.DataFrame:
    """Multi-asset version: already-lagged weights times returns, costs on turnover."""
    w = weights.reindex(returns.index).dropna(how="all")
    r = returns.reindex(w.index)
    turnover = w.diff().abs().sum(axis=1).fillna(w.abs().sum(axis=1))
    gross = (w * r).sum(axis=1)
    cost = turnover * cost_bps / 1e4
    return pd.DataFrame({"gross": gross, "cost": cost, "net": gross - cost,
                         "turnover": turnover})
