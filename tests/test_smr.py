from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from smr import stats
from smr.backtest import run, run_portfolio
from smr.bonds import bond_returns, modified_duration
from smr.data import parse_fred_csv, parse_french_csv
from smr.regimes import classify
from smr.research import note001, note002
from smr.signals import above_expanding_median, lag_positions, trend

FIX = Path(__file__).parent / "fixtures"
IDX = pd.date_range("1960-01-31", periods=720, freq="ME")


@pytest.fixture(scope="module")
def synthetic():
    rng = np.random.default_rng(0)
    n = len(IDX)
    y10 = pd.Series(6 + np.cumsum(rng.normal(0, 0.25, n)), index=IDX).clip(0.5, 15)
    tb3 = (y10 - 1.2 + rng.normal(0, 0.5, n)).clip(0.05, None)
    indpro = pd.Series(np.exp(np.cumsum(rng.normal(0.002, 0.01, n))), index=IDX)
    cpi = pd.Series(np.exp(np.cumsum(rng.normal(0.003, 0.003, n))), index=IDX)
    cols = ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "Mom"]
    factors = pd.DataFrame(rng.normal(0.004, 0.035, (n, 6)), index=IDX, columns=cols)
    return {"y10": y10, "tb3": tb3, "indpro": indpro, "cpi": cpi, "factors": factors}

# ---------- data parsers ----------


def test_parse_fred_csv_handles_missing_values():
    s = parse_fred_csv((FIX / "fred_sample.csv").read_text())
    assert list(s.round(2)) == [1.51, 0.70]


def test_parse_french_reads_monthly_block_only():
    df = parse_french_csv((FIX / "french_sample.csv").read_text())
    assert list(df.columns) == ["Mkt-RF", "SMB", "HML", "RF"]
    assert len(df) == 3
    assert df.iloc[0]["Mkt-RF"] == pytest.approx(0.0296)
    assert df.index[0] == pd.Timestamp("1926-07-31")

# ---------- bonds ----------


def test_unchanged_yield_returns_one_month_of_coupon():
    y = pd.Series([4.0, 4.0, 4.0], index=IDX[:3])
    r = bond_returns(y)
    assert r.iloc[-1] == pytest.approx(0.04 / 12, abs=1e-12)


def test_yield_rise_loses_about_duration_times_change():
    y = pd.Series([4.0, 5.0], index=IDX[:2])
    r = bond_returns(y).iloc[-1]
    expected = -modified_duration(4.0) * 0.01 + 0.04 / 12
    assert r == pytest.approx(expected, abs=0.006)  # convexity makes the loss smaller
    assert r > expected

# ---------- signals and no look-ahead ----------


def test_trend_sign():
    up = pd.Series(0.01, index=IDX[:24])
    assert trend(up, 12).dropna().eq(1).all()


def test_strategies_do_not_look_ahead(synthetic):
    df = note002.build(synthetic["y10"], synthetic["tb3"])
    base = note002.strategies(df)
    cut = df.index[400]
    shocked = df.copy()
    shocked.loc[shocked.index > cut, ["excess", "slope"]] *= -5
    after = note002.strategies(shocked)
    for k in base:
        pd.testing.assert_series_equal(base[k].loc[:cut], after[k].loc[:cut], check_names=False)


def test_lag_positions_shifts_by_one():
    s = pd.Series([1.0, 0.0, 1.0], index=IDX[:3])
    assert lag_positions(s).tolist()[1:] == [1.0, 0.0]


def test_expanding_median_has_burn_in():
    x = pd.Series(np.arange(100.0), index=IDX[:100])
    out = above_expanding_median(x, min_periods=60)
    assert out.iloc[:59].isna().all() and out.iloc[60:].eq(1).all()

# ---------- regimes ----------


def test_regimes_use_lagged_data(synthetic):
    reg = classify(synthetic["indpro"], synthetic["cpi"])
    assert set(reg.unique()) <= {"Goldilocks", "Reflation", "Stagflation", "Deflation"}
    cpi2 = synthetic["cpi"].copy()
    cpi2.iloc[-1] *= 2  # a shock in the last month cannot change that month's regime
    reg2 = classify(synthetic["indpro"], cpi2)
    assert reg.iloc[-1] == reg2.iloc[-1]

# ---------- backtest and statistics ----------


def test_costs_charged_on_turnover():
    r = pd.Series([0.01, 0.01, 0.01], index=IDX[:3])
    p = pd.Series([1.0, 0.0, 1.0], index=IDX[:3])
    out = run(r, p, cost_bps=10)
    assert out["turnover"].tolist() == [1.0, 1.0, 1.0]
    assert out["net"].sum() == pytest.approx(0.02 - 0.003)


def test_portfolio_backtest_equal_weight():
    r = pd.DataFrame({"a": [0.01, 0.02], "b": [0.03, 0.0]}, index=IDX[:2])
    w = pd.DataFrame(0.5, index=r.index, columns=r.columns)
    out = run_portfolio(r, w, cost_bps=0)
    assert out["net"].tolist() == pytest.approx([0.02, 0.01])


def test_deflated_sharpe_penalises_many_trials():
    r = pd.Series(np.random.default_rng(1).normal(0.005, 0.03, 600))
    trials = list(np.random.default_rng(2).normal(0.05, 0.05, 50))
    assert stats.deflated_sharpe(r, trials) < stats.probabilistic_sharpe(r)
    assert 0 <= stats.deflated_sharpe(r, trials) <= 1

# ---------- end-to-end on synthetic data ----------


def test_notes_run_end_to_end(synthetic, tmp_path):
    out1 = note001.run(synthetic["factors"], synthetic["indpro"], synthetic["cpi"], tmp_path)
    out2 = note002.run_note(synthetic["y10"], synthetic["tb3"], synthetic["factors"]["Mkt-RF"],
                            tmp_path)
    assert out1["n_variants_tried"] == 6 and out2["n_variants_tried"] == 7
    for f in ["results/001/summary.md", "results/002/summary.md", "docs/001_factor_regimes.png",
              "docs/002_duration_timing.png", "docs/002_stock_bond_correlation.png"]:
        assert (tmp_path / f).exists(), f

# ---------- factor models and risk attribution ----------


def test_regression_recovers_alpha_and_betas():
    from smr.factor_models import regress, risk_attribution
    rng = np.random.default_rng(3)
    F = pd.DataFrame(rng.normal(0, 0.04, (3000, 2)), index=pd.RangeIndex(3000), columns=["a", "b"])
    y = 0.002 + 0.8 * F["a"] - 0.3 * F["b"] + rng.normal(0, 0.01, 3000)
    fit = regress(y, F)
    assert fit.alpha == pytest.approx(0.002, abs=0.0005)
    assert fit.betas["a"] == pytest.approx(0.8, abs=0.02)
    assert fit.betas["b"] == pytest.approx(-0.3, abs=0.02)
    assert fit.t_alpha > 3
    shares = risk_attribution(y, F, fit)
    assert shares.sum() == pytest.approx(1.0, abs=1e-9)
    assert shares["Idiosyncratic"] == pytest.approx(1 - fit.r2, abs=1e-9)


def test_pipeline_end_to_end_offline(synthetic, tmp_path, monkeypatch):
    from smr import data, pipeline
    series = {"INDPRO": synthetic["indpro"], "CPIAUCSL": synthetic["cpi"],
              "DGS10": synthetic["y10"], "TB3MS": synthetic["tb3"]}
    monkeypatch.setattr(data, "equity_factors", lambda: synthetic["factors"])
    monkeypatch.setattr(data, "fred_monthly", lambda s, how="last": series[s])
    out = pipeline.main(str(tmp_path))
    assert set(out) >= {"note001", "note002", "note003"}
    assert (tmp_path / "results" / "summary.json").exists()
    assert (tmp_path / "docs" / "003_risk_attribution.png").exists()
    attrib = out["note003"]["risk_attribution"]["60/40 portfolio"]
    assert sum(attrib.values()) == pytest.approx(1.0, abs=1e-3)


def test_incomplete_month_dropped_for_daily_series_only():
    from smr.data import drop_incomplete_month
    daily = pd.Series(1.0, index=pd.bdate_range("2026-10-01", "2026-12-11"))
    out = drop_incomplete_month(daily, pd.Timestamp("2026-12-13"))
    assert out.index[-1] == pd.Timestamp("2026-11-30")
    monthly = pd.Series(1.0, index=pd.date_range("2024-01-01", "2026-12-01", freq="MS"))
    assert len(drop_incomplete_month(monthly, pd.Timestamp("2026-12-13"))) == len(monthly)


def test_regime_rotation_has_no_missing_months(synthetic):
    reg = classify(synthetic["indpro"], synthetic["cpi"])
    rets = synthetic["factors"][note001.FACTORS].loc[reg.index]
    w = note001.regime_weights(rets, reg, min_obs=60)
    assert len(w) == len(rets) - 1
    assert np.allclose(w.sum(axis=1), 1.0)


def test_exact_fit_has_undefined_t_stats():
    from smr.factor_models import regress
    rng = np.random.default_rng(4)
    F = pd.DataFrame(rng.normal(0, 0.04, (200, 2)), columns=["a", "b"])
    fit = regress(0.6 * F["a"] + 0.4 * F["b"], F)
    assert np.isnan(fit.t_alpha) and fit.r2 == pytest.approx(1.0)
