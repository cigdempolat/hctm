"""Tests for the Phase 4 stock-flow consistent economy."""
import numpy as np
import pytest

from hctm.economy import sfc
from hctm.economy.phase4 import wealth_to_quintiles

T = 6


def _calib():
    return sfc.Calib(gdp0=30e6, shares={"comp": 0.51, "taxes": 0.068, "gos": 0.422, "pce": 0.676, "investment": 0.18,
                                        "government": 0.174, "nx": -0.03},
                     wage_q=np.array([0.1, 0.13, 0.16, 0.23, 0.38]), equity_q=np.array([0.1, 0.11, 0.14, 0.18, 0.47]),
                     emp_path=np.linspace(150e6, 152e6, T), years=np.arange(2025, 2025 + T, dtype=float))


def _shock(n=4, size=0.1):
    S = np.tile(np.linspace(0, size, T), (n, 1))
    return {"S": S, "S_q": np.repeat(S[:, :, None], 5, axis=2) * np.array([0.8, 1.2, 1.1, 1.0, 0.9]),
            "wage_q_change": np.zeros((n, T, 5)), "rho": np.full(n, 0.3), "pass_through": np.full(n, 0.7)}


def _zero(n=1):
    return {"S": np.zeros((n, T)), "S_q": np.zeros((n, T, 5)), "wage_q_change": np.zeros((n, T, 5)),
            "rho": np.zeros(n), "pass_through": np.zeros(n)}


@pytest.mark.parametrize("policy", sfc.POLICIES)
def test_accounts_close_for_every_policy(policy):
    c = _calib()
    b = sfc.run(c, **_zero())
    r = sfc.run(c, **_shock(), policy=policy, G_real=b["G_real_solved"], k_mpc=b["k_mpc"])  # asserts inside
    assert np.isfinite(r["Y"]).all()


def test_baseline_tracks_projected_employment():
    c = _calib()
    b = sfc.run(c, **_zero())
    assert np.allclose(b["N"][0], c.emp_path, rtol=1e-6)
    r = sfc.run(c, **_zero(), G_real=b["G_real_solved"], k_mpc=b["k_mpc"])   # same inputs, demand-solved
    assert np.allclose(r["Y"], b["Y"], rtol=1e-6)


def test_no_levy_policy_without_shock_equals_status_quo():
    c = _calib()
    b = sfc.run(c, **_zero())
    kw = dict(G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    a = sfc.run(c, **_zero(), policy="status_quo", **kw)
    u = sfc.run(c, **_zero(), policy="ubi", **kw)        # profit share never rises, so levy = 0
    assert np.allclose(a["YDreal_q"], u["YDreal_q"], rtol=1e-6) and np.all(u["levy"] <= 1e-6 * u["Y"])


def test_fund_pays_only_what_it_earns():
    c = _calib()
    b = sfc.run(c, **_zero())
    r = sfc.run(c, **_shock(size=0.2), policy="citizen_fund", G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    assert np.allclose(r["Ffd"], 0, atol=1e-6)          # levy fully spent on shares, payouts = income
    assert (np.diff(r["phi"], axis=1) >= 0).all() and r["phi"][:, -1].min() > 0


def test_ai_shock_lowers_employment_and_labor_share():
    c = _calib()
    b = sfc.run(c, **_zero())
    r = sfc.run(c, **_shock(), G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    assert r["N"][:, -1].mean() < b["N"][0, -1]
    assert (r["WB"] / r["Y"])[:, -1].mean() < (b["WB"] / b["Y"])[0, -1]


def test_wealth_quintiles_sum_to_one():
    q = wealth_to_quintiles({"bottom_50": 0.025, "p50_p90": 0.305, "p90_p99": 0.345, "top_1": 0.325}, 0.5)
    assert q.sum() == pytest.approx(1) and np.all(np.diff(q) > 0)
