"""Phase 12: similarity, Pareto front, gaps, recommendation logic on a toy world, privacy of the profile."""
import dataclasses

import numpy as np
import pandas as pd
import pytest

from hctm.recommend import engine as EN
from hctm.recommend import similarity as SIM
from hctm.recommend import validate as V

SOCS = ["a", "b", "c", "d", "e"]


def _world():
    rng = np.random.default_rng(0)
    X = pd.DataFrame(rng.normal(size=(5, 6)), index=SOCS)
    X.loc["b"] = X.loc["a"] + 0.05
    W = SIM.combined({k: X for k in SIM.PARTS}, SOCS)
    occ = pd.DataFrame({"occupation": list("ABCDE"), "emp_2025": [100.0, 80, 50, 40, 30], "wage": [50e3, 60e3, 30e3, 90e3, 55e3],
                        "bls_growth": [0.0, 0.1, -0.1, 0.05, 0.2], "job_zone": [3, 3, 2, 5, 3], "edu_years": [2.0, 2, 0, 6, 3]}, index=SOCS)
    LV = pd.DataFrame({"2.A.1.a": [3, 4, 2, 6, 3.5], "2.C.1.a": [2, 2.5, 1, 5, 4]}, index=SOCS, dtype=float)
    IM = LV / 7 * 4 + 1
    S = np.tile([0.05, 0.02, 0.1, 0.01, 0.03], (4, 1))
    return EN.World(occ=occ, W=W, LV=LV, IM=IM, names={"2.A.1.a": "Reading", "2.C.1.a": "Admin"}, S=S, thr=(0.0, 0.5))


def test_cosine_similarity_properties():
    w = _world()
    assert np.allclose(w.W.to_numpy(), w.W.to_numpy().T)
    assert w.W.to_numpy().min() >= 0 and w.W.to_numpy().max() <= 1 + 1e-9
    assert w.W.loc["a", "b"] > w.W.loc["a", "c"]


def test_pareto_front():
    d = pd.DataFrame({"x": [1, 2, 2, 0], "y": [2, 1, 2, 0], "c": [1, 1, 1, 0]})
    f = EN.pareto(d, ["x", "y"], ["c"])
    assert f.tolist() == [False, False, True, True]


def test_gaps_nonnegative_and_ordered():
    w = _world()
    g = EN.gaps(w, w.LV.loc["c"], "d")
    assert (g["gap"] >= 0).all() and g["weighted_gap"].is_monotonic_decreasing


def test_recommend_employee_rules():
    w = _world()
    r = EN.recommend(w, EN.Profile(occupation="a"))
    c = r["candidates"]
    assert "a" not in c.index
    assert not c.loc["d", "viable"]                     # job-zone difference 2 is not viable without stretch
    assert set(r["pathways"].values()) <= set(r["front"].index)
    assert r["front"]["wage_ratio"].min() >= 0.75


def test_profile_has_no_identity_fields():
    names = {f.name for f in dataclasses.fields(EN.Profile)}
    assert not names & {"name", "email", "phone", "address", "birth_date", "age", "gender", "ssn"}


def test_evaluate_detects_signal():
    rng = np.random.default_rng(1)
    n = 30
    S = pd.DataFrame(rng.uniform(size=(n, n)), index=range(n), columns=range(n))
    S = (S + S.T) / 2
    A = (S.to_numpy() > 0.6).astype(float) * S.to_numpy()
    labs = pd.DataFrame({"id": range(n), "classification": ["g%d" % (i % 3) for i in range(n)],
                         "median_earnings": rng.uniform(2e4, 9e4, n)})
    r = V.evaluate(S, A, labs)
    assert r["auc_similarity"] > 0.95 and r["share_of_flow_in_viable"] > 0.1
