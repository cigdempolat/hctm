"""Tests for the Phase 6 civilization modules."""
import numpy as np
import pandas as pd
import pytest

from hctm.civilization import modules as C
from hctm.civilization.phase6 import schedule

CAT = {"time_use_2025": {"by_age": {"35-44": [9.40, 1.16, 1.98, 0.72, 1.23, 0.09, 4.83, 0.09, 0.17, 3.89, 0.12, 0.32]},
                         "sleep_share_of_personal_care": {"value": 0.921}},
       "ai_chatbot_use_by_age": {"years": [2024, 2026], "18-29": [55, 66], "30-49": [41, 61], "50-64": [25, 42],
                                 "65+": [12, 23]},
       "home_broadband_by_income_2025": {"under_30k": 54, "all": 78},
       "resources": {"data_center_share_us_electricity_2023": {"value": 4.4},
                     "data_center_share_2030": {"central": 11.8, "range": [9.5, 15.3]},
                     "price_elasticity_to_demand_growth": {"range": [0.2, 0.8]},
                     "electricity_share_of_household_spending": {"low_income": 4.0, "high_income": 1.5}}}


def test_two_point_logistic_passes_through_points():
    r, t50 = C.two_point_logistic(2024.1, 0.41, 2026.1, 0.61, 0.9)
    assert C.logistic(2024.1, 0.9, r, t50) == pytest.approx(0.41)
    assert C.logistic(2026.1, 0.9, r, t50) == pytest.approx(0.61)


def test_ai_use_reproduces_survey_and_stays_below_ceiling():
    u = C.ai_use_by_age(CAT, 2026.1, np.array([0.9, 0.95]))
    assert u["65+"].to_numpy() == pytest.approx([0.23, 0.23])
    assert (C.ai_use_by_age(CAT, 2035.0, np.array([0.9])) < 0.9).all().all()


@pytest.mark.parametrize("hours", [0.0, 6.0, 8.07])
def test_days_always_sum_to_24(hours):
    b = C.baseline_day(CAT, 40)
    assert b.sum() == pytest.approx(24.0, abs=0.02)
    w = C.workday(b, hours)
    for d in (w, C.displaced_day(w, 1.5), C.apply_ai_at_home(w, {"purchasing": 0.2, "phone_mail": 0.3})):
        assert d.sum() == pytest.approx(b.sum()) and (d >= 0).all()
    assert C.split_sleep(w, 0.921).sum() == pytest.approx(b.sum())


def test_displaced_day_moves_work_to_search_and_other():
    w = C.workday(C.baseline_day(CAT, 40), 8.0)
    d = C.displaced_day(w, 1.5)
    assert d["work"] == 0 and d["education"] >= w["education"] + 1.5 and d["leisure"] > w["leisure"]


def test_schedule_covers_24_hours():
    b = C.split_sleep(C.workday(C.baseline_day(CAT, 40), 8.07), 0.921)
    blocks = schedule(b.to_dict(), True)
    assert blocks[0][0] == "06:30" and blocks[-1][1] == "06:30" and blocks[-1][2] == "sleep"


def test_electricity_scenarios_ordered():
    rng = np.random.default_rng(0)
    e = {s: C.electricity(CAT, s, rng) for s in ("slow", "base", "fast")}
    assert e["slow"]["added_demand_pct"] < e["base"]["added_demand_pct"] < e["fast"]["added_demand_pct"]
    assert e["base"]["budget_hit_low_income_pct"] > e["base"]["budget_hit_high_income_pct"]


def test_group_gini():
    assert C.group_gini(np.ones(5)) == pytest.approx(0)
    assert C.group_gini(np.array([0, 0, 0, 0, 1.0])) == pytest.approx(0.8)


def test_access_multiplier():
    assert C.access_multiplier(CAT, "under_30k") == pytest.approx(54 / 78)
