from pathlib import Path

import pandas as pd
import pytest

from hctm.careers_v2 import engine as EN

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "reports/phase21/pathways_examples.csv").exists(), reason="run phase21 first")


def _pw():
    return pd.read_csv(ROOT / "reports/phase21/pathways_examples.csv").fillna({"justification": ""})


def test_declining_never_labelled_stable_and_justified():
    assert EN.check_rules(_pw()) == []
    df = _pw()
    d = df[df[["demand_slow_pct", "demand_base_pct", "demand_fast_pct"]].min(axis=1) <= EN.DECLINE_PCT]
    assert len(d) > 0 and (d.stability_label != "stable or growing").all() and (d.justification != "").all()


def test_all_scenarios_and_pathway_types_present():
    df = _pw()
    assert {"stay", "adapt", "adjacent", "multi_step", "leadership"} <= set(df.path_type)
    assert not any(df.path_type == "emerging")
    assert df[["demand_slow_pct", "demand_base_pct", "demand_fast_pct"]].notna().all().all()


def test_current_occupation_included_and_regret_nonneg():
    df = _pw()
    for name, g in df.groupby("profile"):
        assert (g.path_type == "stay").any()
        r = g.max_regret.dropna()
        assert (r >= -1e-9).all() and r.min() < 1e-6      # at least one pathway has zero max regret only if dominant; min is small


def test_feasibility_validated_model_beats_similarity_leave_family_out():
    r = pd.read_csv(ROOT / "reports/phase21/feasibility_backtest.csv").set_index("model")
    assert r.loc["logistic (all features)", "auc_gain_vs_sim_lo"] > 0
    assert r.loc["logistic (all features)", "auc_gain_vs_size_lo"] > 0


def test_learning_plans_have_no_invented_durations():
    for f in (ROOT / "reports/phase21/examples").glob("*.md"):
        t = f.read_text(encoding="utf-8")
        assert "Duration: unknown" in t
        assert "90 days" not in t and "90-day" not in t
