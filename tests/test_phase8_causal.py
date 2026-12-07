"""Phase 8.8: alternative controls, placebo reference year, relative-magnitude bounds."""
import numpy as np
import pandas as pd
import pytest

from hctm.causal import did
from hctm.causal import robustness as RB


def _panel(effect=-0.05, confound=0.0, seed=0, n=150):
    rng = np.random.default_rng(seed)
    socs = [f"{g:02d}-{i:04d}" for g in (11, 13, 15) for i in range(n // 3)]
    x = pd.Series(rng.normal(size=len(socs)), index=socs)
    z = pd.Series(0.8 * x.to_numpy() + rng.normal(0, 0.6, len(socs)), index=socs)   # confounder correlated with x
    eby = {}
    for y in range(2019, 2026):
        post = max(0, y - 2022)
        eby[y] = pd.Series(np.exp(10 + effect * x.to_numpy() * post / 3 + confound * z.to_numpy() * (y - 2019) / 6
                                  + rng.normal(0, 0.003, len(socs))), index=socs)
    return eby, x, z


def test_controls_remove_confounded_effect():
    eby, x, z = _panel(effect=0.0, confound=0.08)
    df = did.panel(eby, x, min_emp=0)
    df, cols = RB.add_controls(df, pd.DataFrame({"z": z}))
    naive = did.event_study(df)[2025]
    ctrl = did.event_study(df, controls=cols)[2025]
    assert abs(naive) > 0.01 and abs(ctrl) < 0.003


def test_placebo_reference_year_finds_nothing_without_effect():
    eby, x, _ = _panel(effect=-0.06)
    df = did.panel(eby, x, min_emp=0)
    b = did.event_study(df[df["year"] <= 2022], ref=2020)
    assert abs(b[2022]) < 0.005 and abs(did.event_study(df)[2025]) > 0.03


def test_relative_magnitude_bounds():
    beta = pd.Series({2019: 0.0, 2020: -0.01, 2021: 0.0, 2023: -0.02, 2024: -0.04, 2025: -0.06})
    boot = pd.DataFrame({k: v + np.random.default_rng(1).normal(0, 0.001, 500) for k, v in beta.items()})
    t, brk = RB.relative_magnitude_bounds(beta, boot, 2025, Ms=(0, 1, 2))
    assert RB.pre_max_change(beta) == pytest.approx(0.01)
    assert t.loc[t["M"] == 0, "includes_zero"].item() is False or t.loc[t["M"] == 0, "includes_zero"].item() == False  # noqa: E712
    assert brk == pytest.approx(abs(boot[2025].quantile(0.975)) / (0.01 * 3), rel=1e-9)
    assert t.loc[t["M"] == 2, "includes_zero"].item()
