"""Treasury returns from constant-maturity yields.

FRED publishes yields, not returns. The monthly return of a constant-
maturity par bond is approximated by buying a par bond at last month's
yield and repricing it one month later at this month's yield (with one
month less to maturity), plus one month of coupon. This is the standard
approach for long histories of bond returns.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def par_bond_price(coupon: np.ndarray, yld: np.ndarray, maturity: float,
                   freq: int = 2) -> np.ndarray:
    """Price (per 1 of face) of a bond paying `coupon` annually in `freq` instalments."""
    n = maturity * freq
    c = coupon / freq
    y = yld / freq
    with np.errstate(divide="ignore", invalid="ignore"):
        annuity = np.where(np.abs(y) < 1e-12, n, (1 - (1 + y) ** -n) / y)
    return c * annuity + (1 + y) ** -n


def bond_returns(yields_pct: pd.Series, maturity: float = 10.0) -> pd.Series:
    """Monthly total return of a constant-maturity par bond from yields in percent."""
    y = yields_pct.astype(float) / 100.0
    y_prev = y.shift(1)
    price = par_bond_price(y_prev.to_numpy(), y.to_numpy(), maturity - 1 / 12)
    ret = price - 1.0 + y_prev / 12.0
    return pd.Series(ret, index=y.index, name=f"tsy{int(maturity)}y").dropna()


def modified_duration(yld_pct: float, maturity: float = 10.0, freq: int = 2) -> float:
    """Modified duration of a par bond (useful to sanity-check returns)."""
    y = yld_pct / 100.0
    if abs(y) < 1e-12:
        return maturity
    return (1 - (1 + y / freq) ** (-maturity * freq)) / y
