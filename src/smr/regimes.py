"""Macro regimes from growth and inflation, built with real-time information.

A month is classified by whether year-on-year industrial production growth
and CPI inflation are above or below their own expanding medians. Macro
data are published with a delay, so both series are lagged by one month
before classification: the regime used for month t is known at the start
of month t.
"""

from __future__ import annotations

import pandas as pd

from smr.signals import above_expanding_median

LABELS = {
    (1.0, 0.0): "Goldilocks (growth up, inflation down)",
    (1.0, 1.0): "Reflation (growth up, inflation up)",
    (0.0, 1.0): "Stagflation (growth down, inflation up)",
    (0.0, 0.0): "Deflation (growth down, inflation down)",
}
SHORT = {
    "Goldilocks (growth up, inflation down)": "Goldilocks",
    "Reflation (growth up, inflation up)": "Reflation",
    "Stagflation (growth down, inflation up)": "Stagflation",
    "Deflation (growth down, inflation down)": "Deflation",
}


def yoy(level: pd.Series) -> pd.Series:
    return level.pct_change(12)


def classify(growth_level: pd.Series, price_level: pd.Series,
             publication_lag: int = 1, min_periods: int = 60) -> pd.Series:
    """Return a monthly Series of regime labels."""
    g = above_expanding_median(yoy(growth_level), min_periods).shift(publication_lag)
    p = above_expanding_median(yoy(price_level), min_periods).shift(publication_lag)
    df = pd.concat({"g": g, "p": p}, axis=1, sort=True).dropna()
    return pd.Series([SHORT[LABELS[(row.g, row.p)]] for row in df.itertuples()],
                     index=df.index, name="regime")
