"""Phase 8.7: accounting units, shorter week, bounds, conservation and convergence (property tests)."""
import numpy as np
import pytest

from hctm import units as U
from hctm.economy import sfc, sfc3

T = 6


def _calib(rng=None, mod=sfc3):
    rng = rng or np.random.default_rng(0)
    return mod.Calib(gdp0=30e6, shares={"comp": 0.51, "taxes": 0.068, "gos": 0.422, "pce": 0.676, "investment": 0.18,
                                        "government": 0.174, "nx": -0.03},
                     wage_q=np.array([0.1, 0.13, 0.16, 0.23, 0.38]), equity_q=rng.dirichlet(np.ones(5)),
                     emp_path=np.linspace(155e6, 158e6, T), years=np.arange(2025, 2025 + T, dtype=float))


def _zero(n=1):
    return {"S": np.zeros((n, T)), "S_q": np.zeros((n, T, 5)), "wage_q_change": np.zeros((n, T, 5)),
            "rho": np.zeros(n), "pass_through": np.zeros(n)}


def _shock(rng, n=3, top=0.2):
    S = np.tile(np.linspace(0, rng.uniform(0, top), T), (n, 1))
    return {"S": S, "S_q": np.clip(np.repeat(S[:, :, None], 5, 2) * rng.uniform(0.5, 1.5, 5), 0, 0.9),
            "wage_q_change": rng.normal(0, 0.02, (n, T, 5)), "rho": rng.uniform(0, 1, n),
            "pass_through": rng.uniform(0, 1, n)}


def test_unit_conversions():
    assert U.hours_from_jobs(1) == pytest.approx(34.2 * 52)
    assert U.fte_from_hours(2080) == 1
    assert U.workers_from_jobs(1.054e6) == pytest.approx(1e6)
    assert U.unemployment_rate(100, 96) == pytest.approx(0.04)


def test_baseline_unemployment_in_persons_matches_u0():
    c = _calib()
    b = sfc3.run(c, **_zero())
    rate = b["unemployed"][0] / b["LF"]
    assert np.allclose(rate, c.u0, atol=1e-9)
    assert np.allclose(b["workers"][0] * c.jobs_per_worker, b["jobs"][0])


@pytest.mark.parametrize("seed", range(12))
def test_property_bounds_identities_convergence(seed):
    rng = np.random.default_rng(seed)
    c = _calib(rng)
    c.levy = rng.uniform(0, 1)
    b = sfc3.run(c, **_zero())
    pol = sfc3.POLICIES[seed % len(sfc3.POLICIES)]
    r = sfc3.run(c, **_shock(rng), policy=pol, G_real=b["G_real_solved"], k_mpc=b["k_mpc"])   # asserts inside
    assert np.all(r["iters"] < c.max_iter)
    assert np.all((r["phi"] >= 0) & (r["phi"] <= 1)) and np.all(r["p"] > 0)
    fte = U.fte_from_hours(U.hours_from_jobs((r["jobs_q"] * r["hours_q"]).sum(axis=2), c.weekly_hours))
    assert np.allclose(fte, r["fte"])
    assert np.all(r["unemployed"] <= r["LF"][None, :] + 1e-6)


def test_shorter_week_uses_each_groups_own_savings():
    rng = np.random.default_rng(3)
    c = _calib(rng)
    b = sfc3.run(c, **_zero())
    sh = _shock(rng)
    r = sfc3.run(c, **sh, policy="shorter_week", G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    assert np.allclose(r["hours_q"], 1 - c.shorter_week_share * sh["S_q"])
    q = sfc3.run(c, **sh, policy="status_quo", G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    assert np.all(r["jobs"][:, -1] > q["jobs"][:, -1])            # same work spread over more jobs


def test_v2_shorter_week_formula_differs_documented_bug():
    """v2 applied 1 - share x S x (1 - rho) to every fifth; kept for reproducibility, superseded by sfc3."""
    rng = np.random.default_rng(3)
    c2 = _calib(rng, mod=sfc)
    b = sfc.run(c2, **_zero())
    sh = _shock(np.random.default_rng(3))
    r = sfc.run(c2, **sh, policy="shorter_week", G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    expect = 1 - c2.shorter_week_share * sh["S"] * (1 - sh["rho"][:, None])
    assert np.allclose(r["hours"], expect)


def test_new_jobs_raise_jobs_one_for_one_at_fixed_output():
    rng = np.random.default_rng(5)
    c = _calib(rng)
    b = sfc3.run(c, **_zero())
    kw = dict(G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    a = sfc3.run(c, **_zero(), **kw)
    nj = np.full((1, T), 1e6)
    n = sfc3.run(c, **_zero(), new_jobs=nj, **kw)
    assert np.all(n["jobs"] > a["jobs"])
