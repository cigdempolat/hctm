"""Phase 8.2: reference scenarios."""
import numpy as np
import pandas as pd
import pytest

from hctm.labor_v3 import counterfactuals as CF


def _data():
    socs = ["13-1031", "13-1111", "13-2011", "23-1011", "23-2011", "29-1141"]
    oews = pd.DataFrame({"soc": socs, "occupation": socs, "employment": [100.0, 200, 300, 400, 150, 500],
                         "mean_wage": 50000.0})
    ep = pd.DataFrame({"soc": ["00-0000"] + socs, "type": ["Summary"] + ["Line item"] * 6,
                       "emp_base_k": [1650.0, 0.1, 0.2, 0.3, 0.4, 0.15, 0.5],
                       "emp_proj_k": [1716.0, 0.095, 0.22, 0.33, 0.41, 0.15, 0.6]})
    rng = np.random.default_rng(0)
    eby = {y: pd.Series(oews["employment"].to_numpy() * np.exp(rng.normal(0, 0.02, 6) + 0.01 * (y - 2019) * np.arange(6)),
                        index=socs) for y in range(2019, 2026)}
    return oews, ep, eby


def test_references_built_and_named_occupations_only_change_in_r2():
    oews, ep, eby = _data()
    refs = CF.build(oews, ep, eby, np.array([2025, 2030, 2035]))
    assert set(refs) == set(CF.REFERENCES)
    d = refs["bls_published"]["growth_10y"] - refs["bls_no_named_ai"]["growth_10y"]
    changed = set(d[d.abs() > 1e-12].index)
    assert changed <= set(CF.NAMED_AI_REDUCTIONS) and "13-1031" in changed


def test_trend_references_match_bls_total_growth():
    oews, ep, eby = _data()
    refs = CF.build(oews, ep, eby, np.array([2025, 2035]))
    g_tot = 1716 / 1650 - 1
    for k in ("fixed_structure", "trend_2019_2025", "trend_2019_2022"):
        r = refs[k]
        assert r[2035].sum() / r[2025].sum() - 1 == pytest.approx(g_tot, rel=1e-9)


def test_spread_nonnegative():
    oews, ep, eby = _data()
    sp = CF.baseline_spread(CF.build(oews, ep, eby, np.array([2025, 2030])), 2030)
    assert (sp["range_pp"] >= 0).all()
