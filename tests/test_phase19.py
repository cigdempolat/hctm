"""V4 Phase 19: skill history accounting, technology name resolution, validation and promotion rules."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
P19 = ROOT / "reports" / "phase19"
need = pytest.mark.skipif(not (P19 / "summary.json").exists(), reason="run python -m hctm phase19")


def test_harmonise_vendor_prefix():
    from hctm.skills_v2.forecast import harmonise
    mp = harmonise(["adobe_systems_adobe_photoshop", "microsoft_excel", "foo_r"], ["adobe_photoshop", "microsoft_excel", "r"])
    assert mp["adobe_systems_adobe_photoshop"] == "adobe_photoshop"
    assert "microsoft_excel" not in mp and "foo_r" not in mp    # exact names untouched; 1-char suffix not matched


def test_demand_index_and_split():
    from hctm.skills_v2.history import demand
    W = pd.DataFrame({"a": [1.0, 0.0], "b": [0.5, 0.5]}, index=["x", "y"])
    e = pd.Series([3.0, 1.0], index=["x", "y"])
    assert np.isclose(demand(W, e)["a"], 0.75) and np.isclose(demand(W, e)["b"], 0.5)


@need
def test_history_change_splits_exactly():
    T = pd.read_csv(P19 / "element_demand_history.csv", index_col=0)
    assert np.allclose(T["dA_comp"] + T["dA_int"], T["dA_total"]) and np.allclose(T["dB_comp"] + T["dB_int"], T["dB_total"])


@need
def test_promotion_matches_evidence():
    s = json.loads((P19 / "summary.json").read_text())
    c, t = s["element_ci"], s["technology_ci"]
    b = pd.read_csv(P19 / "element_backtest.csv").set_index("method")
    assert b.loc["momentum", "spearman"] > c["momentum_vs_permutation_p95"]
    assert c["mae_static_minus_half_momentum"][0] > 0
    tb = pd.read_csv(P19 / "technology_backtest.csv").set_index("method")
    assert tb.loc["momentum", "spearman"] > t["permutation_p95"] and t["momentum_vs_frequency"][0] > 0
    assert s["promoted"] == {"elements": "half_momentum", "technologies": "momentum"}


@need
def test_specific_competencies_exclude_ubiquitous_tools():
    lk = pd.read_csv(P19 / "element_specific_competencies.csv")
    assert not lk["technology"].str.contains("Microsoft Excel|Microsoft Outlook|Microsoft Word", regex=True).any()
    assert (lk["occupations"] >= 5).all()


@need
def test_taxonomy_levels():
    tax = pd.read_csv(P19 / "taxonomy.csv.gz")
    assert set(tax["level"]) == {1, 2, 3}
    assert tax.groupby("level").size().min() > 100
