"""Phase 8.1: new activity formation."""
import numpy as np
import pandas as pd
import pytest

from hctm.labor_v3 import activity as A

PAR = {"anchors": {"data_center_construction_2026_oct_rate": {"value": 105.2}},
       "assumptions": {"incremental_base_year_rate": {"value": 40.0},
                       "equipment_per_construction_dollar": {"range": [2.0, 2.0]},
                       "domestic_share_equipment": {"range": [0.5, 0.5]},
                       "software_services_per_construction_dollar": {"range": [1.0, 1.0]},
                       "new_ai_products_share_gdp_2030": {"base": [0.5, 0.5], "slow": [0, 0], "fast": [1, 1]},
                       "new_products_sector_mix": {"51": 0.5, "54": 0.5},
                       "investment_sector_mix": {"construction": {"23": 1.0}, "equipment": {"31-33": 1.0},
                                                 "software": {"51": 0.6, "54": 0.4}}}}
SECTORS = ["23", "31-33", "51", "54"]
YEARS = np.arange(2025, 2031)


def test_investment_paths_by_scenario():
    rng = np.random.default_rng(0)
    p = {s: A.investment_demand(PAR, s, YEARS, rng)["construction"] for s in ("slow", "base", "fast")}
    assert p["base"][0] == 0 and p["base"][1] == pytest.approx(65.2e3) and p["base"][-1] == pytest.approx(65.2e3)
    assert p["slow"][-1] < p["base"][-1] < p["fast"][-1]


def test_sector_demand_conserves_dollars():
    rng = np.random.default_rng(0)
    inv = A.investment_demand(PAR, "base", YEARS, rng)
    prod = A.new_products_demand(PAR, "base", YEARS, 30e6, rng)
    F = A.to_sector_demand(inv, prod, PAR, SECTORS)
    assert F.sum(axis=1) == pytest.approx(sum(v for v in inv.values()) + prod)
    assert prod[-1] == pytest.approx(30e6 * 0.005)


def test_jobs_linear_in_demand_and_zero_without_demand():
    L = np.eye(4) + 0.1
    inten = np.array([5.0, 2.0, 3.0, 6.0])
    share = np.array([[1.0, 0, 0.5, 0], [0, 1.0, 0.5, 1.0]])
    S = np.zeros((len(YEARS), 4))
    F = np.ones((len(YEARS), 4))
    js, jo = A.jobs_from_demand(F, L, inten, S, YEARS, 0.0, share)
    js2, _ = A.jobs_from_demand(2 * F, L, inten, S, YEARS, 0.0, share)
    assert np.allclose(js2, 2 * js) and np.allclose(jo.sum(axis=1), js.sum(axis=1))
    assert np.allclose(A.jobs_from_demand(0 * F, L, inten, S, YEARS, 0.0, share)[0], 0)
    js_ai, _ = A.jobs_from_demand(F, L, inten, S + 0.5, YEARS, 0.0, share)
    assert np.allclose(js_ai, 0.5 * js)
