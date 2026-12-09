"""Phase 11: skill metrics, validation helpers and knowledge graph."""
import numpy as np
import pandas as pd
import pytest

from hctm.skills import graph as G
from hctm.skills import metrics as MT
from hctm.skills import validate as V

SOCS = ["11-1011", "15-1252", "29-1141", "43-9061"]


def _data():
    IM = pd.DataFrame({"2.A.1.a Reading": [4, 3, 4, 2], "2.B.1.a Social": [5, 2, 5, 3], "2.C.1.a Admin": [5, 2, 2, 5]},
                      index=SOCS, dtype=float)
    LV = IM + 1
    occ = pd.DataFrame({"occupation": ["ceo", "dev", "nurse", "clerk"], "emp_2025": [100.0, 200, 300, 400],
                        "emp_2035_bls": [110.0, 240, 360, 360], "wage": [200e3, 130e3, 90e3, 40e3]}, index=SOCS)
    S = {"base": np.array([[0.05, 0.15, 0.02, 0.20], [0.04, 0.10, 0.01, 0.15]])}
    edu = pd.Series([4.0, 4, 2, 0], index=SOCS)
    return IM, LV, occ, S, edu


def test_weights_and_wcorr():
    IM, *_ = _data()
    W = MT.weights(IM)
    assert W.min().min() >= 0 and W.max().max() <= 1
    x = np.array([1.0, 2, 3]); assert MT.wcorr(x, 2 * x, np.ones(3)) == pytest.approx(1.0)


def test_metrics_relative_effect_and_complementarity():
    IM, LV, occ, S, edu = _data()
    m = MT.compute(IM, LV, occ, S, edu)
    assert m["rel_ai_effect_median_pp"].sum() == pytest.approx(0.0, abs=1e-9)
    # Social is concentrated in nurse/ceo (low saving): positive complementarity, gains relative weight
    assert m.loc["2.B.1.a Social", "complementarity"] > 0 > m.loc["2.C.1.a Admin", "complementarity"]
    assert m.loc["2.B.1.a Social", "robust_share"] == 1.0
    assert set(m["type"]) == {"skill", "knowledge"}
    r = MT.rank_summary(m)
    assert r["durable_value"].between(0, 1).all()


def test_map_2025_to_2010_splits_equally():
    cw = pd.DataFrame({"old_code": ["a", "b", "c"], "new_code": ["X", "X", "Y"]})
    m = V.map_2025_to_2010(pd.Series({"X": 10.0, "Y": 4.0}), cw)
    assert m["a"] == 5 and m["b"] == 5 and m["c"] == 4


def test_hot_tech_persistence():
    t25 = pd.DataFrame({"soc": ["1", "2", "1"], "example": ["Excel", "Excel", "Fax"], "hot": [True, True, False]})
    t31 = pd.DataFrame({"soc": ["1", "2", "3"], "example": ["Excel", "Excel", "Excel"], "hot": [True] * 3})
    h = V.hot_tech(t25, t31)
    assert h.loc[True, "still_listed"] == 1.0 and h.loc[False, "still_listed"] == 0.0


def test_graph_edges_reference_nodes():
    IM, LV, occ, S, edu = _data()
    tasks = pd.DataFrame({"soc": ["11-1011"], "task_id": [1], "task": ["lead"]})
    staff = pd.DataFrame({"54": [10.0, 50, 0, 20], "62": [0.0, 0, 80, 5]}, index=SOCS)
    tech = pd.DataFrame({"soc": ["15-1252"], "technology": ["dev env"], "example": ["Python"], "hot": [True]})
    esco = pd.DataFrame({"onet_code": ["29-1141.00"], "concept_uri": ["u1"], "esco_occupation": ["nurse"], "confidence": [1.0]})
    N, E = G.build(IM, LV, occ, tasks, staff, tech, esco, {"54": "Prof", "62": "Health"})
    ids = set(N["id"])
    assert E["source"].isin(ids).all() and E["target"].isin(ids).all()
    assert set(E["type"]) == {"requires", "performs", "employed_in", "uses", "esco_match"}
