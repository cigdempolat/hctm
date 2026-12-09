"""Phase 10: industry data helpers, bottleneck arithmetic, explorer profiles, growth backtest."""
import numpy as np
import pandas as pd
import pytest

from hctm.opportunities import backtest as BT
from hctm.opportunities import bottleneck as BN
from hctm.opportunities import data as D
from hctm.opportunities import explorer as X


def _real(n=6, years=range(1997, 2026), seed=0):
    rng = np.random.default_rng(seed)
    g = rng.uniform(-0.01, 0.06, n)
    return pd.DataFrame({y: 100 * (1 + g) ** (y - 1997) for y in years}, index=range(1, n + 1)), g


def test_sector_mapping():
    assert D._sector("311", 16) == "31-33" and D._sector("44, 45", 81) == "44-45"
    assert D._sector("491", 170) == "99" and D._sector("2211", 12) == "22" and D._sector("—", 171) == "99"


def test_cagr_and_capacity_constant_growth():
    real, g = _real()
    assert np.allclose(D.cagr(real, 2000, 2020), g)
    assert np.allclose(D.rolling_capacity(real), g)


def test_industry_pressure_arithmetic():
    ind = pd.DataFrame({"naics": ["2211", "23", "518"], "title": ["power", "constr", "compute"],
                        "output_2025_musd": [1.0, 1.0, 1.0], "bls_real_cagr_2025_35": [0.02, 0.01, 0.04],
                        "capacity_cagr_p90": [0.01, 0.02, 0.08], "real_cagr_2015_2025": [0.01, 0.01, 0.1]})
    deltas = pd.DataFrame({"ai_delta_median_pct": [0.0, 0.0, 0.0], "ai_delta_p90_pct": [5.0, 5.0, 5.0]}, index=["22", "23", "51"])
    p = BN.industry_pressure(ind, deltas).set_index(["resource", "case"])["pressure"]
    assert p[("energy", "BLS + HCTM AI median")] == pytest.approx(2.0)
    assert p[("energy", "BLS + HCTM AI p90")] > p[("energy", "BLS + HCTM AI median")]


def test_explorer_profiles_and_ranks():
    ind = pd.DataFrame({"ep": [1, 2, 3, 4], "title": list("abcd"), "naics": ["511", "23", "722", "999"],
                        "sector": ["51", "23", "72", "99"], "output_2025_musd": [100.0, 200, 50, 10],
                        "bls_real_cagr_2025_35": [0.04, 0.01, 0.0, 0.0], "real_cagr_1997_2025": [0.05, 0.01, 0.0, 0.0]})
    deltas = pd.DataFrame({"ai_delta_median_pct": [2.0, 3.0, 0.5], "ai_delta_p10_pct": [0, 0, 0], "ai_delta_p90_pct": [1, 1, 1],
                           "share_draws_positive": [0.97, 1.0, 0.6]}, index=["51", "23", "72"])
    bds = pd.DataFrame({"estabs_entry_rate": [10, 13, 9], "estabs_exit_rate": [10, 11, 9], "churn": [20, 24, 18],
                        "estab_cagr": [0, 0.02, 0.01]}, index=["51", "23", "72"])
    costs = pd.DataFrame({"margin_proxy": [0.37, 0.18, 0.13], "labor_cost_share": [0.2, 0.3, 0.3], "input_cost_share": [0.4] * 3,
                          "capital_share_va": [0.6, 0.35, 0.24]}, index=["51", "23", "72"])
    t = X.table(ind, deltas, bds, costs)
    assert "d" not in set(t["title"]) and t["attractiveness"].between(0, 1).all()
    assert t.iloc[0]["title"] in ("a", "b") and t.set_index("title").loc["c", "profile"].startswith("less attractive")


def test_growth_backtest_perfect_persistence():
    real, g = _real(n=30, seed=1)
    bt, rows = BT.run(real, real.index)
    b = bt.set_index("signal")
    assert b.loc["long_run_1997_2015", "spearman"] == pytest.approx(1.0)
    assert b.loc["long_run_1997_2015", "mae_pp"] == pytest.approx(0.0, abs=1e-9)
