"""Tests for the Phase 3 labor model."""
import numpy as np
import pandas as pd
import pytest

from hctm.labor_v2 import model as M


def _onet():
    return pd.DataFrame({
        "onet_soc": ["11-1111.00"] * 3 + ["22-2222.00"] * 2,
        "task_id": [1, 2, 3, 4, 5],
        "Task": ["Write reports", "Analyze data", "Lift heavy boxes", "Operate forklift", "Counsel clients"],
        "freq_per_year": [250, 250, 100, 500, 50], "importance": [4, 4, 3, 4, 5], "relevance_pct": [100] * 5})


def _labels():
    return pd.DataFrame({"Task ID": [1, 2, 3, 4, 5], "gpt4_exposure": ["E1", "E2", "E0", "E0", "E0"]})


def test_channels_are_disjoint_and_shares_sum_to_one():
    t = M.task_table(_onet(), _labels())
    assert set(t["channel"]) == {"ai", "robot", "none"}
    assert not (t["exposed_ai"] & t["physical"]).any()  # no task in two channels
    s = M.occupation_shares(t)
    assert np.allclose(s[["e1", "e2", "robot", "none"]].sum(axis=1), 1.0)


def test_frequency_weighting():
    t = M.task_table(_onet(), _labels(), gamma=1.0)
    w = t.set_index("task_id")["weight"]
    assert w[4] / w[3] == pytest.approx((4 * 500) / (3 * 100))


def test_baseline_uses_projection_growth():
    oews = pd.DataFrame({"soc": ["11-1111"], "occupation": ["A"], "employment": [1000.0], "mean_wage": [50000.0]})
    ep = pd.DataFrame({"soc": ["00-0000", "11-1111"], "type": ["Summary", "Line item"], "emp_base_k": [100.0, 1.0],
                       "emp_proj_k": [110.0, 1.2], "openings_k_per_year": [10.0, 0.1]})
    b = M.baseline_paths(oews, ep, np.array([2025, 2030, 2035]))
    assert b.loc["11-1111", 2035] == pytest.approx(1200.0) and b.loc["11-1111", 2030] == pytest.approx(1100.0)


def test_industry_response_signs():
    S = np.array([0.2, 0.0])
    staff = np.array([[100.0, 0.0], [0.0, 100.0]])
    wb = staff * 50000
    L = np.array([[1.2, 0.1], [0.0, 1.1]])
    dp, dx = M.industry_response(S, staff, wb, L, labor_share=0.5, pass_through=1.0, elasticity=1.0)
    assert dp[0] < 0 and dx[0] > 0       # AI-heavy sector gets cheaper and sells more
    assert dp[1] <= 0                    # downstream sector benefits through the supply chain


def test_bea_sector_mapping():
    assert M.bea_sector("111CA") == "11" and M.bea_sector("3361MV") == "31-33" and M.bea_sector("GSLE") == "99"
    assert M.bea_sector("5415") == "54" and M.bea_sector("HS") == "53"


def test_sector_leontief_preserves_output_identity():
    codes = ["111CA", "113FF", "211", "54"]
    L = pd.DataFrame(np.array([[1.3, 0.1, 0.0, 0.05], [0.2, 1.1, 0.0, 0.0], [0.1, 0.0, 1.2, 0.1], [0.1, 0.1, 0.1, 1.2]]),
                     index=codes, columns=codes)
    f = pd.Series([10.0, 5.0, 8.0, 20.0], index=codes)
    Ls = M.sector_leontief(L, f)
    x = (L @ f).groupby([M.bea_sector(c) for c in codes]).sum()
    fs = f.groupby([M.bea_sector(c) for c in codes]).sum()
    assert np.allclose((Ls @ fs).reindex(x.index), x)


def test_industry_final_demand_conserves_total():
    make = pd.DataFrame([[90.0, 0.0], [10.0, 50.0]], index=["A", "B"], columns=["A", "B"])
    fin = pd.DataFrame({"code": ["A", "B"], "total_final": [40.0, 30.0]})
    f = M.industry_final_demand(fin, make)
    assert f.sum() == pytest.approx(70.0) and f["A"] == pytest.approx(36.0)
