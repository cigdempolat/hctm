"""Phase 8.3: multi-sector stock-flow model."""
import numpy as np
import pytest

from hctm.economy import msfc

T = 5


def _cal(split=False):
    L = np.array([[1.3, 0.2, 0.1], [0.1, 1.2, 0.2], [0.05, 0.1, 1.1]])
    c0 = np.array([4e6, 6e6, 8e6]); i0 = np.array([1e6, 2e6, 0.5e6]); g0 = np.array([0.5e6, 1e6, 3e6])
    nx0 = np.array([-0.5e6, 0.2e6, 0.1e6])
    staff = np.array([[3e6, 1e6, 2e6], [2e6, 4e6, 1e6], [1e6, 2e6, 8e6], [0.5e6, 1e6, 3e6], [1e6, 0.5e6, 2e6]])
    wage = np.array([0.03, 0.04, 0.05, 0.08, 0.12])
    l = np.array([0.25, 0.3, 0.45]); t = np.array([0.05, 0.04, 0.06])
    if split:   # split sector 2 into two identical halves
        P = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 0, 1]], float)
        Ag = np.eye(3) - np.linalg.inv(L)
        A4 = np.zeros((4, 4)); A4[:3, :3] = Ag; A4[3, :3] = Ag[2] / 2; A4[2, :3] = Ag[2] / 2
        A4[:, 2] = np.r_[Ag[:2, 2], Ag[2, 2] / 2, Ag[2, 2] / 2]; A4[:, 3] = A4[:, 2]
        L = np.linalg.inv(np.eye(4) - A4)
        half = lambda v: np.r_[v[:2], v[2] / 2, v[2] / 2]  # noqa: E731
        c0, i0, g0, nx0 = half(c0), half(i0), half(g0), half(nx0)
        staff = np.c_[staff[:, :2], staff[:, 2] / 2, staff[:, 2] / 2]
        l, t = np.r_[l, l[2]], np.r_[t, t[2]]
    x0 = L @ (c0 + i0 + g0 + nx0)
    scale = (l * x0).sum() / (staff.sum(axis=1) * wage).sum()
    emp = staff.sum() * np.linspace(1, 1.03, T)
    return msfc.MCalib(L=L, x0=x0, l=l, t=t, c0=c0, i0=i0, g0=g0, nx0=nx0, staff=staff, wage0=wage * scale,
                       qmap=np.arange(5), equity_q=np.array([0.05, 0.1, 0.15, 0.2, 0.5]), emp_path=emp,
                       years=np.arange(2025, 2025 + T, dtype=float))


def _shock(n, no, rng, top=0.2):
    return np.clip(np.linspace(0, 1, T)[None, :, None] * rng.uniform(0, top, (n, 1, no)), 0, 0.9)


def test_baseline_reproduces_calibration_year():
    c = _cal()
    b = msfc.run(c, np.zeros((1, T, 5)), np.zeros(1), np.ones(1))
    assert np.allclose(b["x"][0, 0], c.x0, rtol=1e-6)
    assert b["G_real_solved"][0] == pytest.approx(c.g0.sum(), rel=1e-6)
    assert np.allclose(b["p"][0, 0], 1.0)
    assert b["unemployed"][0, 0] / b["LF"][0] == pytest.approx(c.u0, rel=1e-6)


@pytest.mark.parametrize("pol", msfc.POLICIES)
def test_identities_hold_under_shocks(pol):
    c = _cal()
    rng = np.random.default_rng(1)
    b = msfc.run(c, np.zeros((1, T, 5)), np.zeros(1), np.ones(1))
    n = 3
    r = msfc.run(c, _shock(n, 5, rng), rng.uniform(0, 1, n), rng.uniform(0.3, 1.5, n), policy=pol,
                 ai_inv=rng.uniform(0, 1e5, (n, T, 3)), G_real=b["G_real_solved"], k_mpc=b["k_mpc"])   # asserts inside
    assert np.all(r["iters"] < c.max_iter)


def test_aggregation_invariance_when_sector_is_split():
    c1, c2 = _cal(), _cal(split=True)
    rng = np.random.default_rng(2)
    S = _shock(2, 5, rng)
    out = []
    for c in (c1, c2):
        b = msfc.run(c, np.zeros((1, T, 5)), np.zeros(1), np.ones(1))
        out.append(msfc.run(c, S, np.array([0.5, 0.8]), np.array([1.0, 1.0]), G_real=b["G_real_solved"], k_mpc=b["k_mpc"]))
    for k in ("Y", "jobs", "unemployed", "WB"):
        assert np.allclose(out[0][k], out[1][k], rtol=1e-6), k


def test_ai_saving_lowers_jobs_and_prices_without_investment():
    c = _cal()
    b = msfc.run(c, np.zeros((1, T, 5)), np.zeros(1), np.ones(1))
    S = np.full((1, T, 5), 0.1)
    r = msfc.run(c, S, np.ones(1), np.ones(1), G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    assert r["jobs"][0, -1] < b["jobs"][0, -1] and np.all(r["p"][0, -1] < 1)


def test_adversarial_signs_on_small_economy():
    import dataclasses
    c = _cal()
    b = msfc.run(c, np.zeros((1, T, 5)), np.zeros(1), np.ones(1))
    kw = dict(G_real=b["G_real_solved"], k_mpc=b["k_mpc"])
    one = (np.ones(1), np.ones(1))
    lo = msfc.run(c, np.full((1, T, 5), 0.05), *one, **kw)
    hi = msfc.run(c, np.full((1, T, 5), 0.5), *one, **kw)
    assert hi["jobs"][0, -1] < lo["jobs"][0, -1]
    hi_fixed = msfc.run(dataclasses.replace(c, index_transfers=False), np.full((1, T, 5), 0.5), *one, **kw)
    assert hi["YDreal_q"][0, -1, 0] < hi_fixed["YDreal_q"][0, -1, 0]
    sw = msfc.run(c, np.full((1, T, 5), 0.5), *one, policy="shorter_week", **kw)
    assert sw["jobs"][0, -1] > hi["jobs"][0, -1]
