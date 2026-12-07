"""Tests for Phase 7 validation helpers."""
import numpy as np
import pandas as pd
import pytest

from hctm.validation import phase7 as P


def test_prob_above_matches_quantiles():
    p = P.prob_above(np.array([40.0, 10.0]), np.array([50.0, 20.0]), np.array([60.0, 30.0]))
    assert p[0] == pytest.approx(0.5) and p[1] == pytest.approx(0.0)
    assert P.prob_above(np.array([40.0]), np.array([45.0]), np.array([50.0]))[0] == pytest.approx(0.1)


def test_leakage_check_flags_future_free_rows():
    rows = pd.DataFrame({"origin": [2000, 2000], "target_year": [2005, 1999]})
    assert P.leakage_check(rows, None, "") == 1


def test_robot_backtest_uses_only_past_points():
    sup = pd.DataFrame({"series": "US robot density", "year": [2015, 2016, 2017, 2023], "value": [100.0, 110.0, 121.0, 999.0]})
    rb = P.robot_backtest(sup, origin=2017)
    ex = rb[rb["model"] == "exponential_trend"]["forecast"].iloc[0]
    assert ex == pytest.approx(121.0 * 1.1 ** 6, rel=0.02)      # 999 never enters the fit
    assert rb[rb["model"] == "last_value"]["forecast"].iloc[0] == 121.0


def test_family_scores_shapes():
    rows = []
    for tech, fam in (("A", "f1"), ("B", "f2")):
        for m, med in (("hierarchical", 50), ("v1_bayes", 52), ("last_value", 40), ("linear_5y", 55)):
            rows.append({"origin": 2000, "horizon": 5, "technology": tech, "family": fam, "target_year": 2005,
                         "actual": 54.0, "model": m, "median": med, "p10": med - 5, "p90": med + 5,
                         "crps": abs(med - 54) * 0.8, "share_at_origin": 40.0, "p_ge_50": 0.5})
    f = P.family_scores(pd.DataFrame(rows))
    assert set(f["family"]) == {"f1", "f2"} and (f[f["model"] == "last_value"]["MASE"] == 1).all()
