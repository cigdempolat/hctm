"""Phase 8.5/8.6: task-capability framework."""
import numpy as np
import pandas as pd
import pytest

from hctm.labor_v3 import task_capability as TC


def _table():
    return pd.DataFrame({"task_id": [1, 2, 3, 4], "soc": ["43-4051", "43-4051", "29-1141", "29-1141"],
                         "exposure": ["E1", "E0", "E1", "E2"], "weight": [1.0, 1.0, 1.0, 1.0],
                         "job_zone": [2, 2, 5, 5], "consequence_of_error": [2.0, 2.0, 4.8, 4.8],
                         "regulated": [False, False, True, True], "evidence": "x", "version": "v0"})


def test_reliability_ratio_anchors():
    assert TC.reliability_ratio(np.array([0.5]), 0.19)[0] == pytest.approx(1.0)
    assert TC.reliability_ratio(np.array([0.8]), 0.19)[0] == pytest.approx(0.19)


def test_feasibility_monotone():
    t = _table()
    lo = TC.feasibility(t, np.array([np.log(30.0)]), 0.19)[:, 0]
    hi = TC.feasibility(t, np.array([np.log(3000.0)]), 0.19)[:, 0]
    assert np.all(hi >= lo)
    assert lo[0] > lo[2]                     # simple, low-stakes task feasible before complex high-stakes task


def test_regulation_delays_and_exposure_gates():
    t = _table()
    years = np.arange(2025, 2036)
    feas = np.ones((4, len(years)))
    adopt = np.linspace(0, 1, len(years))
    S0 = TC.occupation_saving(t, feas, adopt, 0.5, years, 0.0, pd.Index(["43-4051", "29-1141"]))
    S3 = TC.occupation_saving(t, feas, adopt, 0.5, years, 3.0, pd.Index(["43-4051", "29-1141"]))
    assert (S3["29-1141"] <= S0["29-1141"] + 1e-12).all() and (S3["43-4051"] == S0["43-4051"]).all()
    assert S0["43-4051"].iloc[-1] == pytest.approx(0.5 * 0.5 * (1 - TC.REVIEW_SHARE))   # half the tasks exposed


def test_evidence_required_for_updates():
    t = _table()
    with pytest.raises(ValueError):
        TC.apply_evidence(t, [1], "exposure", "E2", "", "2026-12-01", "v1")
    t2 = TC.apply_evidence(t, [2], "exposure", "E2", "https://example.org/study", "2026-12-01", "v1")
    assert t2.loc[t2["task_id"] == 2, "exposure"].item() == "E2" and (t2["version"] == "v1").all()
    assert "example.org" in t2.loc[t2["task_id"] == 2, "evidence"].item()
