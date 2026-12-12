"""Signals and position sizing.

Every signal is computed with data up to month t and applied to the
return of month t+1: `lag_positions` is the single place where that shift
happens, so no strategy can look ahead by accident.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def trend(excess_returns: pd.Series, lookback: int = 12) -> pd.Series:
    """Time-series momentum: sign of the trailing cumulative excess return."""
    cum = (1 + excess_returns).rolling(lookback).apply(np.prod, raw=True) - 1
    return np.sign(cum)


def expanding_zscore(x: pd.Series, min_periods: int = 60) -> pd.Series:
    """Z-score using only past information (expanding mean and std)."""
    mu = x.expanding(min_periods).mean()
    sd = x.expanding(min_periods).std()
    return (x - mu) / sd


def above_expanding_median(x: pd.Series, min_periods: int = 60) -> pd.Series:
    """1 when x is above its own expanding median, else 0 (NaN in the burn-in)."""
    med = x.expanding(min_periods).median()
    out = (x > med).astype(float)
    return out.where(med.notna())


def lag_positions(positions: pd.Series | pd.DataFrame, periods: int = 1):
    """Shift positions so that a signal formed at t trades the return of t+1."""
    return positions.shift(periods)


def vol_target(returns: pd.Series, positions: pd.Series, target: float = 0.10,
               lookback: int = 36, periods: int = 12, cap: float = 2.0) -> pd.Series:
    """Scale positions to a target annual volatility using past realised volatility."""
    vol = returns.rolling(lookback).std() * np.sqrt(periods)
    return (positions * (target / vol)).clip(-cap, cap)
