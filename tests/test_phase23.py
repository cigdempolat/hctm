from pathlib import Path

import numpy as np
import pytest

from hctm.insights import analysis as A
from hctm.insights.facts import Fact, Statement, verify

ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "reports/phase23/summary.json"
pytestmark = pytest.mark.skipif(not S.exists(), reason="run python -m hctm phase23")


def test_template_rejects_typed_numbers():
    with pytest.raises(ValueError):
        Statement("Jobs fall 5 percent", {}).check_template()
    Statement("In 2030 jobs change by {x}", {"x": Fact("a.csv", "c")}).check_template()


def test_fact_resolution_and_tamper_detection(tmp_path):
    import pandas as pd
    (tmp_path / "t.csv").write_text("k,v\na,1.5\nb,2.5\n")
    st = Statement("value {x}", {"x": Fact("t.csv", "v", {"k": "a"}, "{:.1f}")})
    a = st.audit(tmp_path)
    assert a["text"] == "value 1.5" and verify([a], tmp_path) == []
    (tmp_path / "t.csv").write_text("k,v\na,9.5\nb,2.5\n")
    assert len(verify([a], tmp_path)) == 1


def test_all_insight_numbers_traceable():
    import json
    s = json.loads(S.read_text())
    assert s["traceability_problems"] == [] and s["n_facts"] > 100
    for a in json.loads((ROOT / "reports/phase23/insight_audit.json").read_text()):
        Statement(a["template"], {}).check_template()
    assert verify(json.loads((ROOT / "reports/phase23/insight_audit.json").read_text()), ROOT) == []


def test_nine_questions_answered():
    import json
    for i in json.loads((ROOT / "reports/phase23/insights.json").read_text()):
        assert set(i["answers"]) == set(__import__("hctm.insights.run", fromlist=["Q9"]).Q9)
        assert all(len(v) > 0 for v in i["answers"].values())


def test_changepoint_detects_large_shift_and_bh():
    rng = np.random.default_rng(0)
    x = np.r_[rng.normal(0, 1, 15), rng.normal(4, 1, 15)]
    r = A.changepoint(x, 300, rng)
    assert abs(r["idx"] - 15) <= 2 and r["p"] < 0.05
    q = A.bh(np.array([0.001, 0.02, 0.5]))
    assert (q >= np.array([0.001, 0.02, 0.5])).all() and q[0] <= q[1] <= q[2]


def test_scenario_accounting_and_no_market_fields():
    import pandas as pd
    d = pd.read_csv(ROOT / "reports/phase23/decomposition.csv")
    assert d.median_gap_m.abs().max() < 1.0      # medians of draws do not add exactly; gap stays small
    o = pd.read_csv(ROOT / "reports/phase23/opportunities.csv")
    assert (o.market_size == "unknown").all()


def test_retrieval_smoke():
    idx = A.evidence_index(ROOT)
    r = A.retrieve(idx, "macro unemployment projections validated", 5)
    assert "macro" in set(r.key)
