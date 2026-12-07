import numpy as np
import pandas as pd
import pytest

from hctm.labor import employment as E
from hctm.labor import tasks as T


def _tasks():
    return pd.DataFrame({
        "soc": ["11-1111"] * 3 + ["22-2222"] * 2,
        "task_id": [1, 2, 3, 4, 5],
        "title": ["A"] * 3 + ["B"] * 2,
        "weight": [2.0, 1.0, 1.0, 2.0, 2.0],
        "exposure": ["E1", "E2", "E0", "E0", "E0"],
        "auto_degree": [1.0, 0.25, 0.0, 0.0, 0.0],
    })


def test_task_saving_floor_and_intensity():
    t = _tasks()
    assert list(T.task_saving(t, 0.0)) == [0.5, 0.5, 0.0, 0.0, 0.0]
    assert T.task_saving(t, 1.0)[0] == 1.0  # fully automatable task at full intensity
    assert T.task_saving(t, 1.0)[1] == 0.5  # automation below 50% keeps the 50% floor


def test_savings_components_weighting():
    s1, s2 = T.occupation_savings_components(_tasks(), ["11-1111", "22-2222"], 0.0)
    assert s1[0] == pytest.approx(0.5 * 2 / 4)
    assert s2[0] == pytest.approx(0.5 * 1 / 4)
    assert s1[1] == 0 and s2[1] == 0


def test_calibrate_t50_hits_target():
    t50 = T.calibrate_t50(0.02, 2026.4, 0.25, 10.0)
    assert T.adoption_curve(2026.4, t50, 10.0) * 0.25 == pytest.approx(0.02)


def test_employment_ratio_cases():
    assert E.employment_ratio(0.0, 1.0, 0.6, 1.0) == 1.0
    low = E.employment_ratio(0.3, 0.1, 0.6, 1.0)
    high = E.employment_ratio(0.3, 3.0, 0.6, 1.0)
    assert low < 0.75 and high > 1.0  # elastic demand can more than offset savings
    be = E.breakeven_elasticity(0.3, 0.6, 1.0)
    assert E.employment_ratio(0.3, be, 0.6, 1.0) == pytest.approx(1.0)


def test_workforce_simulator_matches_worked_example():
    r = E.workforce_simulator(100, 0.5, 0.3, 0.2)
    assert r["existing_work"] == pytest.approx(65)
    assert r["new_internal_roles"] == pytest.approx(7)
    assert r["final_workforce"] == pytest.approx(72)
    assert r["net_change_pct"] == pytest.approx(-28)
