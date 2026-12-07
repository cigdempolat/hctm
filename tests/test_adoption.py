import numpy as np
import pandas as pd
import pytest

from hctm.analysis.adoption import crossing_year, fit_all, fit_logistic, logistic, reliable, speed_trend
from hctm.analysis.jcurve import window_means


def test_logistic_fit_recovers_parameters():
    years = np.arange(1950, 2000)
    share = logistic(years, 90, 0.25, 1970) + np.random.default_rng(1).normal(0, 0.5, len(years))
    f = fit_logistic(years, share, "x")
    assert f is not None
    assert abs(f.K - 90) < 2 and abs(f.r - 0.25) < 0.02 and abs(f.t0 - 1970) < 0.5
    assert abs(f.diffusion_years - np.log(81) / 0.25) < 1.5
    assert f.r2 > 0.99


def test_flat_series_not_fitted():
    assert fit_logistic(np.arange(2000, 2010), np.full(10, 40.0)) is None


def test_crossing_year_interpolates():
    assert crossing_year([2000, 2001, 2002], [40, 45, 55]) == pytest.approx(2001.5)
    assert crossing_year([2000, 2001], [60, 70]) is None  # starts above
    assert crossing_year([2000, 2001], [10, 20]) is None  # never reaches


def test_speed_trend_detects_faster_diffusion():
    rows = []
    for i, t10 in enumerate(range(1900, 2010, 10)):
        rows.append({"t10": t10, "diffusion_years": 60 * 0.85 ** i})
    res = speed_trend(pd.DataFrame(rows), n_boot=200)
    assert res["pct_change_per_decade"] == pytest.approx(-15, abs=0.5)
    assert res["pct_change_per_decade_ci90"][1] < 0


def test_fit_all_respects_exclusions():
    years = np.arange(1950, 1990)
    df = pd.DataFrame({"Entity": ["A"] * 40 + ["B"] * 40, "Year": list(years) * 2,
                       "v": list(logistic(years, 95, 0.3, 1965)) * 2})
    fits = fit_all(df, {"A": {"scope": "household", "group": "g"}, "B": {"scope": "exclude"}}, "v")
    assert list(fits["technology"]) == ["A"]
    assert len(reliable(fits)) == 1


def test_window_means():
    g = pd.Series([1.0] * 10 + [0.0] * 10 + [3.0] * 10, index=range(1990, 2020))
    w = window_means(g, 2000)
    assert [x["avg_growth_pct"] for x in w] == [1.0, 0.0, 3.0]
