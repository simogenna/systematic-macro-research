"""Time-series factor models and risk attribution.

* `regress`: OLS of strategy returns on factor returns with Newey-West
  (HAC) standard errors, so overlapping or autocorrelated returns do not
  inflate t-statistics. The intercept is the alpha.
* `risk_attribution`: Euler decomposition of variance. With OLS betas,
      var(y) = sum_k beta_k * cov(f_k, y) + var(residual)
  holds exactly in sample, so each factor's share of risk adds up with the
  idiosyncratic share to 100%.
* `rolling_betas`: betas re-estimated on a moving window.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class FactorFit:
    alpha: float              # per period
    betas: pd.Series
    t_alpha: float
    t_betas: pd.Series
    r2: float
    residuals: pd.Series
    n: int

    def alpha_annual(self, periods: int = 12) -> float:
        return self.alpha * periods


def _newey_west_cov(X: np.ndarray, resid: np.ndarray, lags: int) -> np.ndarray:
    n = X.shape[0]
    xu = X * resid[:, None]
    s = xu.T @ xu
    for lag in range(1, lags + 1):
        w = 1 - lag / (lags + 1)
        gamma = xu[lag:].T @ xu[:-lag]
        s += w * (gamma + gamma.T)
    xtx_inv = np.linalg.inv(X.T @ X)
    return xtx_inv @ s @ xtx_inv * n / (n - X.shape[1])


def regress(y: pd.Series, factors: pd.DataFrame, lags: int | None = None) -> FactorFit:
    """OLS with intercept and Newey-West standard errors."""
    df = pd.concat([y.rename("y"), factors], axis=1, sort=True).dropna()
    yv = df["y"].to_numpy()
    X = np.column_stack([np.ones(len(df)), df[factors.columns].to_numpy()])
    coef, *_ = np.linalg.lstsq(X, yv, rcond=None)
    resid = yv - X @ coef
    lags = lags if lags is not None else int(np.floor(4 * (len(df) / 100) ** (2 / 9)))
    se = np.sqrt(np.diag(_newey_west_cov(X, resid, lags)))
    tss = np.sum((yv - yv.mean()) ** 2)
    exact = np.sum(resid**2) < 1e-12 * tss  # y is an exact combination of the factors
    if exact:
        se = np.full_like(se, np.nan)
    return FactorFit(
        alpha=float(coef[0]),
        betas=pd.Series(coef[1:], index=factors.columns),
        t_alpha=float(coef[0] / se[0]),
        t_betas=pd.Series(coef[1:] / se[1:], index=factors.columns),
        r2=float(1 - np.sum(resid**2) / tss),
        residuals=pd.Series(resid, index=df.index),
        n=len(df),
    )


def risk_attribution(y: pd.Series, factors: pd.DataFrame, fit: FactorFit) -> pd.Series:
    """Share of the variance of y due to each factor and to the residual (sums to 1)."""
    df = pd.concat([y.rename("y"), factors], axis=1, sort=True).dropna()
    var_y = df["y"].var(ddof=1)
    contrib = {f: fit.betas[f] * df[f].cov(df["y"]) / var_y for f in factors.columns}
    contrib["Idiosyncratic"] = fit.residuals.var(ddof=1) / var_y
    return pd.Series(contrib)


def rolling_betas(y: pd.Series, factors: pd.DataFrame, window: int = 36) -> pd.DataFrame:
    df = pd.concat([y.rename("y"), factors], axis=1, sort=True).dropna()
    out = []
    for end in range(window, len(df) + 1):
        sub = df.iloc[end - window:end]
        X = np.column_stack([np.ones(window), sub[factors.columns].to_numpy()])
        coef, *_ = np.linalg.lstsq(X, sub["y"].to_numpy(), rcond=None)
        out.append(coef[1:])
    return pd.DataFrame(out, index=df.index[window - 1:], columns=factors.columns)
