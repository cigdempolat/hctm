"""Tests for Phase 2 components: growth ensemble, capability decomposition, hierarchical adoption, evaluation."""
import numpy as np
import pandas as pd
import pytest

from hctm.analysis import adoption_eval as AE
from hctm.forecast import capability as CAP
from hctm.forecast import growth as G


def test_exponential_recovers_doubling_rate():
    t = np.linspace(2023, 2026, 15)
    z = 3.0 * (t - 2020)  # 3 doublings per year
    m = G.fit("exponential", t, z)
    assert m.predict_fn(np.array([2027.0]))[0] == pytest.approx(21.0, abs=1e-6)


def test_piecewise_finds_the_break():
    t = np.linspace(2022, 2026, 30)
    z = np.where(t < 2024, 1.0 * (t - 2022), 2.0 + 3.0 * (t - 2024))
    m = G.fit("piecewise", t, z)
    assert m.predict_fn(np.array([2027.0]))[0] == pytest.approx(11.0, abs=0.2)


def test_random_walk_spread_grows_with_horizon():
    rng = np.random.default_rng(0)
    t = np.linspace(2023, 2026, 20)
    z = 2 * (t - 2023) + rng.normal(0, 0.3, 20)
    S = G.predict_samples(G.fit("random_walk", t, z), np.array([2026.5, 2029.0]), n=2000, rng=rng)
    assert S[:, 1].std() > S[:, 0].std()


def test_ensemble_weights_prefer_skill():
    rows = [{"model": "a", "crps": 0.2}, {"model": "a", "crps": 0.4}, {"model": "b", "crps": 2.0}]
    w = G.ensemble_weights(rows)
    assert w["a"] > w["b"] and sum(w.values()) == pytest.approx(1.0)


def test_rolling_origin_only_uses_past():
    t = np.linspace(2023, 2026, 12)
    z = 2 * (t - 2023)
    rows = G.rolling_origin(t, z, min_train=6, n=50, models=("exponential",))
    assert rows and all(r["target_t"] > r["origin"] for r in rows)


def test_capability_decomposition():
    a, b = 4.0, -0.7  # success = 50% where log2(min) = 4/0.7
    h50 = CAP.horizon_at(a, b, 0.5)
    assert h50 == pytest.approx(2 ** (4 / 0.7))
    assert CAP.horizon_at(a, b, 0.8) < h50  # reliable horizon is shorter
    sup = CAP.supervision_minutes(a, b, h50, review_share=0.2)
    assert sup == pytest.approx(0.2 * h50 + 0.5 * h50)


def test_scores_and_recalibration():
    rng = np.random.default_rng(1)
    rows = []
    for origin in (1980, 1990, 2000, 2010):
        for i in range(40):
            actual = rng.normal(50, 10)
            for model, spread in (("last_value", 10.0), ("tight", 3.0)):
                rows.append({"origin": origin, "horizon": 5, "technology": f"t{i}", "model": model, "actual": actual,
                             "median": 50.0, "p10": 50 - 1.2816 * spread, "p90": 50 + 1.2816 * spread,
                             "crps": abs(actual - 50), "pit": 0.5})
    df = pd.DataFrame(rows)
    sc = AE.score(df).set_index("model")
    assert sc.loc["last_value", "MASE_vs_last_value"] == pytest.approx(1.0)
    rc = AE.recalibration(df, "tight")
    assert rc["before"] < 0.5 and abs(rc["after_heldout"] - 0.8) < 0.1


def test_hierarchical_model_fits_small_panel():
    pytest.importorskip("pymc")
    from hctm.analysis import hier_adoption as H
    rows = []
    for name, fam, r, t0 in (("A", "f1", 0.4, 1960), ("B", "f1", 0.3, 1975), ("C", "f2", 0.6, 1995)):
        for y in range(t0 - 15, t0 + 16, 2):
            rows.append({"Entity": name, "Year": y, "v": 90 / (1 + np.exp(-r * (y - t0)))})
    adoption = pd.DataFrame(rows)
    tm = {"A": {"scope": "household", "group": "f1"}, "B": {"scope": "household", "group": "f1"},
          "C": {"scope": "household", "group": "f2"}}
    d = H.prepare(adoption, "v", tm)
    fit = H.fit(d, draws=150, tune=200, chains=1)
    s = H.summary(fit).set_index("technology")
    assert s.loc["C", "D_median"] < s.loc["B", "D_median"]  # faster technology has shorter diffusion time
    D = H.new_technology_D(fit, 2027.0, n=500)
    assert np.all(D > 0)
