from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from hctm.backtest import metr_backtest, naive_crossing, predict_crossings
from hctm.forecast.clocks import _logistic

ROOT = Path(__file__).resolve().parents[1]


def test_predict_crossings_on_clean_s_curve():
    yrs = np.arange(1980, 2010, 1.0)
    sh = _logistic(yrs, 95, 1995, 15)
    pred = predict_crossings(yrs, sh, 1992.0, 15.0, (8.0, 28.0), k_floor=80)
    lo, med, hi = pred[50]["q"]
    assert lo <= 1995.6 <= hi
    assert abs(med - 1995.6) < 2


def test_naive_crossing_line():
    yrs = np.arange(2000, 2011, 1.0)
    assert naive_crossing(yrs, 5 * (yrs - 2000), 2010, 75) == pytest.approx(2015)


def test_metr_backtest_perfect_trend():
    rel = pd.date_range("2023-01-01", "2026-01-01", freq="60D")
    yrs = (rel - pd.Timestamp("2020-01-01")).days / 365.25
    h = pd.DataFrame({"model": [f"m{i}" for i in range(len(rel))], "release": rel, "horizon_min": 2 ** (2 * yrs - 4)})
    r = metr_backtest(h, split="2025-01-01")
    assert r["train_doubling_months"] == pytest.approx(6.0, rel=1e-3)
    assert abs(r["mean_error_doublings"]) < 1e-6


@pytest.mark.skipif(not (ROOT / "reports" / "step4" / "occupations_2030.csv").exists(), reason="run the pipeline first")
def test_dashboard_renders_without_errors():
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=120).run()
    assert not at.exception
    assert len(at.tabs) == 19  # 15 top-level tabs + 4 sub-tabs in the Phase 9 screen
