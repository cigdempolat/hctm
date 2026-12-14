import json
from pathlib import Path

import pandas as pd
import pytest

from hctm.life import budget as B
from hctm.life import scenario as SC

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports/phase22"
pytestmark = pytest.mark.skipif(not (R / "summary.json").exists(), reason="run phase22 first")


def test_identities():
    s = json.loads((R / "summary.json").read_text())
    assert s["identity_24h_group_days_max_abs_min"] < 1e-6 and s["identity_24h_scenario_days_max_abs_min"] < 1e-6
    assert s["identity_shares_max_abs"] < 1e-9 and s["identity_budget_max_abs_usd"] < 1e-6


def test_scenario_days_sum_to_1440_and_2035_has_no_tech():
    sim = pd.read_csv(R / "life_days_scenarios.csv")
    acts = [c for c in sim.columns if c not in ("horizon", "scenario", "mechanism", "tech", "group", "share")]
    assert ((sim[acts].sum(axis=1) - 1440).abs() < 1e-6).all()
    assert (sim[sim.horizon == 2035].tech == "none").all()
    assert set(sim.group) >= {"unemployed", "retired_proxy", "population"}


def test_unemployment_shift_keeps_shares_closed():
    base = pd.read_csv(R / "group_shares_2023_24.csv", index_col=0)["share"]
    for u in (0.02, 0.05, 0.12):
        s = SC.shares(base, u)
        assert abs(s.sum() - base.sum()) < 1e-12
        assert abs(s["unemployed"] / (s["unemployed"] + s["employed_full_time"] + s["employed_part_time"]) - u) < 1e-12
        assert s["retired_proxy"] == base["retired_proxy"]


def test_budget_predict_closes_and_proportional_at_zero_change():
    prev = pd.Series({"a": 10.0, "b": 30.0, "other": 60.0})
    new = B.predict(prev, 80.0, pd.Series({"a": 1.5, "b": 0.5}))
    assert abs(new.sum() - 80.0) < 1e-9
    assert B.predict(prev, 100.0, None).sub(prev).abs().max() < 1e-9


def test_unavailable_and_unvalidated_are_stated():
    s = json.loads((R / "summary.json").read_text())
    assert "self_employed" in s["unavailable_groups"]
    assert s["tech_channel_horizons"] == [2030]
    txt = (R / "report.md").read_text(encoding="utf-8")
    assert "Not promoted" in txt or "not promoted" in txt
