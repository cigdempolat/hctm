import numpy as np
import pandas as pd
import pytest

from hctm.forecast import clocks as C
from hctm.forecast.metr import doubling_trend, fit_horizon

ECON = {"cost_decline_per_year_median": 13, "cost_decline_per_year_range": [4.7, 75], "rate_halving_years": 2}
INTEL = {"doubling_time_drift_per_year": {"slow": [1.0, 1.0], "base": [1.0, 1.0], "fast": [1.0, 1.0]}}


def test_fit_horizon_recovers_known_50pct_point():
    rng = np.random.default_rng(0)
    minutes = 2 ** rng.uniform(0, 10, 4000)
    p = 1 / (1 + np.exp(-(-1.2 * (np.log2(minutes) - np.log2(60)))))  # 50% at 60 minutes
    success = rng.random(4000) < p
    assert fit_horizon(minutes, success) == pytest.approx(60, rel=0.15)


def test_doubling_trend_on_synthetic_models():
    rel = pd.date_range("2024-01-01", periods=10, freq="90D")
    yrs = (rel - pd.Timestamp("2020-01-01")).days / 365.25
    h = pd.DataFrame({"model": list("abcdefghij"), "release": rel,
                      "horizon_min": 2 ** (yrs * 3.0 - 10)})  # 3 doublings/year = 4-month doubling
    h["boot"] = [[v] for v in h["horizon_min"]]
    res = doubling_trend(h, n_boot=100)
    assert res["doubling_months"] == pytest.approx(4.0, rel=0.01)


def test_first_crossing():
    t = np.array([2027.0, 2028.0, 2029.0])
    paths = np.array([[0, 1, 2], [0, 0, 0]])
    out = C.first_crossing(t, paths, 1)
    assert out[0] == 2028.0 and np.isnan(out[1])


def test_constant_doubling_gives_expected_growth():
    cfg = C.MCConfig(n=500, t0=2027.0, horizon_end=2028.0)
    rng = np.random.default_rng(1)
    scen = C.draw_scenarios(cfg, rng)
    paths = C.intelligence(cfg, rng, scen, 0.0, [6.0], INTEL)  # 6-month doubling, no drift
    growth = paths[:, -1] - paths[:, 0]
    assert np.allclose(growth, 2.0, atol=1e-6)  # two doublings in a year


def test_economic_paths_are_monotone_and_bounded():
    cfg = C.MCConfig(n=1000)
    rng = np.random.default_rng(2)
    scen = C.draw_scenarios(cfg, rng)
    p = C.economic(cfg, rng, scen, ECON)
    assert np.all(np.diff(p, axis=1) >= -1e-12)
    assert np.all(p[:, 0] == 0)


def test_adoption_posterior_recovers_logistic():
    rng = np.random.default_rng(3)
    t = np.arange(2024.5, 2027, 0.25)
    y = C._logistic(t, 80, 2025.5, 8)
    post = C.fit_adoption_posterior(t, y, rng, 100_000, (55, 100), (2018, 2032), 9.8, (5.1, 18.3), 1.0)
    w = post["w"].to_numpy()
    assert np.sum(w * post["t50"]) == pytest.approx(2025.5, abs=0.6)


def test_milestone_summary_counts_unreached_as_late():
    years = np.array([2028.0] * 3 + [np.nan] * 7)
    scen = np.array(["base"] * 10)
    row = [r for r in C.milestone_summary("x", years, scen) if r["scenario"] == "base"][0]
    assert np.isnan(row["median"])  # most paths never reach it
    assert row["prob_by_2030"] == pytest.approx(0.3)
