"""Phase 8.9: censoring and competing outcomes."""
import numpy as np
import pandas as pd
import pytest

from hctm.analysis import selection_bias as SB


def test_kaplan_meier_known_values():
    km = SB.kaplan_meier(np.array([1.0, 2.0, 3.0, 4.0]), np.array([1, 0, 1, 1]))
    assert km["S"].tolist() == pytest.approx([0.75, 0.375, 0.0])


def test_cumulative_incidence_sums_to_at_most_one_and_matches_km_without_competing():
    t = np.array([1.0, 2, 3, 4, 5, 6])
    c = np.array([1, 2, 0, 1, 2, 1])
    cif = SB.cumulative_incidence(t, c)
    assert (cif["cif_reached"] + cif["cif_stalled"] <= 1 + 1e-12).all()
    ev = np.array([1, 0, 0, 1, 0, 1])
    km = SB.kaplan_meier(t, ev)
    cif2 = SB.cumulative_incidence(t, ev)
    assert cif2["cif_reached"].iloc[-1] == pytest.approx(km["F"].iloc[-1])


def test_weibull_recovers_parameters_with_censoring():
    rng = np.random.default_rng(0)
    T = 20 * rng.weibull(2.0, 4000)
    C = rng.uniform(0, 40, 4000)
    w = SB.weibull_fit(np.minimum(T, C), (T <= C).astype(int))
    assert w["k"] == pytest.approx(2.0, rel=0.08) and w["lam"] == pytest.approx(20, rel=0.05)


def test_classify_statuses():
    rows = []
    for tech, vals in {"A": [10, 30, 60, 80], "B": [10, 20, 30, 40], "C": [10, 40, 42, 30], "D": [60, 70, 80, 90]}.items():
        for y, v in zip([2000, 2005, 2010, 2015], vals):
            rows.append({"Entity": tech, "Year": y, "share": v})
    tm = {k: {"scope": "household", "group": "g"} for k in "ABCD"}
    c = SB.classify(pd.DataFrame(rows), "share", tm).set_index("technology")
    assert c.loc["A", "status"] == "reached" and c.loc["A", "time"] == pytest.approx(5 + 20 / 30 * 5)
    assert c.loc["B", "status"] == "censored" and c.loc["C", "status"] == "stalled_below_50"
    assert c.loc["D", "status"] == "left_truncated"
