"""Tests for Phase 5: event study, Sobol estimators, fixed-parameter draws."""
import numpy as np
import pandas as pd
import pytest

from hctm.causal import did
from hctm.labor_v2 import model as M
from hctm.sensitivity import sobol


def _fake_panel(effect=-0.05, pretrend=0.0, n=120, seed=0):
    rng = np.random.default_rng(seed)
    socs = [f"{g:02d}-{i:04d}" for g in (11, 13, 15) for i in range(n // 3)]
    x = pd.Series(rng.normal(size=len(socs)), index=socs)
    emp = {}
    for y in range(2019, 2026):
        post = max(0, y - 2022)
        emp[y] = pd.Series(np.exp(10 + rng.normal(0, 0.005, len(socs)) + effect * x.to_numpy() * post / 3
                                  + pretrend * x.to_numpy() * (y - 2022)), index=socs)
    return emp, x


def test_event_study_recovers_known_effect():
    emp, x = _fake_panel(effect=-0.06)
    b = did.event_study(did.panel(emp, x, min_emp=0))
    assert b[2025] == pytest.approx(-0.06 * np.std(x), abs=0.01)
    assert abs(b[2019]) < 0.01 and abs(b[2023] + 0.02 * np.std(x)) < 0.01


def test_trend_specification_removes_linear_pretrend():
    emp, x = _fake_panel(effect=0.0, pretrend=0.02)
    df = did.panel(emp, x, min_emp=0)
    assert abs(did.event_study(df)[2019]) > 0.03            # plain spec sees the trend
    assert abs(did.event_study(df, trend=True)[2025]) < 0.01  # trend spec does not mistake it for an effect


def test_sobol_matches_ishigami():
    s = sobol.sample({"a": (-np.pi, np.pi), "b": (-np.pi, np.pi), "c": (-np.pi, np.pi)}, 2048, seed=1)
    ind = sobol.indices(s, sobol.ishigami(sobol.stacked(s)), n_boot=20)
    assert ind.loc["a", "S1"] == pytest.approx(0.314, abs=0.05)
    assert ind.loc["b", "ST"] == pytest.approx(0.442, abs=0.05)
    assert ind.loc["c", "ST"] == pytest.approx(0.244, abs=0.05)


def test_fit_adoption_quantile_is_deterministic_and_monotone():
    t, y = np.array([2025.0, 2025.5, 2026.0]), np.array([0.015, 0.018, 0.02])
    pot = np.array([0.1, 0.1, 0.1])
    lo = M.fit_adoption(t, y, pot, 12.0, (4.5, 36.0), np.random.default_rng(1), n_prior=3000, q=0.1)
    lo2 = M.fit_adoption(t, y, pot, 12.0, (4.5, 36.0), np.random.default_rng(1), n_prior=3000, q=0.1)
    hi = M.fit_adoption(t, y, pot, 12.0, (4.5, 36.0), np.random.default_rng(1), n_prior=3000, q=0.9)
    a = lambda p: 1 / (1 + np.exp(-np.log(81) / p[1] * (2030 - p[0])))  # noqa: E731
    assert lo == lo2 and a(lo) <= a(hi)
