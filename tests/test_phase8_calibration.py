"""Phase 8.4: conformal calibration, nested origins."""
import numpy as np
import pandas as pd
import pytest

from hctm.validation import calibration as C


def test_conformal_quantile_finite_sample():
    assert C.conformal_q(np.arange(1, 10)) == 8          # ceil(10 x 0.8) = 8th smallest
    assert C.conformal_q(np.arange(1, 5)) == 4


def test_conformal_covers_exchangeable_data():
    rng = np.random.default_rng(0)
    rows = []
    for o in range(1950, 2010, 5):
        for i in range(30):
            y = rng.uniform(20, 80)
            rows.append({"model": "m", "horizon": 5, "origin": o, "target_year": o + 5, "technology": f"t{i}",
                         "family": "f", "actual": y, "median": y + rng.normal(0, 5), "p10": y - 1, "p90": y + 1,
                         "crps": 1.0, "p_ge_50": 0.5, "share_at_origin": 40.0})
    ev = C.evaluate(pd.DataFrame(rows))
    cf = ev[ev["method"] == "conformal"]
    cov = ((cf["actual"] >= cf["lo"]) & (cf["actual"] <= cf["hi"])).mean()
    assert cov == pytest.approx(0.8, abs=0.06)
    assert (ev.groupby("origin")["n_cal"].min() > 0).all()


def test_nested_calibration_uses_only_observed_targets():
    rows = [{"model": "m", "horizon": 5, "origin": o, "target_year": o + 5, "technology": "a", "family": "f",
             "actual": 50.0, "median": 50.0, "p10": 45.0, "p90": 55.0, "crps": 1.0, "p_ge_50": 0.5,
             "share_at_origin": 40.0} for o in range(1900, 2000, 5)]
    ev = C.evaluate(pd.DataFrame(rows))
    for o, n in ev.groupby("origin")["n_cal"].first().items():
        assert n == sum(1 for r in rows if r["target_year"] <= o)
