"""Tests for the v2 integrity fixes (audit C1-C4, H2, M5-M7, L1)."""
import json

import numpy as np
import pandas as pd
import pytest
import yaml

from hctm.backtest import fits_as_of
from hctm.config import get_paths
from hctm.forecast import clocks as C
from hctm.ingest.fetch import fetch_all
from hctm.catalog import load_sources
from hctm.timeaxis import end_of_year, quarter_mid
from hctm.validation import metrics as M

REAL = get_paths()


def test_time_axis():
    assert end_of_year(2030) == pytest.approx(2030.9167, abs=1e-3)
    assert quarter_mid(["2026-04-01"]).iloc[0] == pytest.approx(2026.375)


def test_no_duplicate_technologies_in_fits():
    tm = yaml.safe_load((REAL.catalog / "technology_map.yaml").read_text(encoding="utf-8"))["technologies"]
    dups = {k for k, v in tm.items() if v.get("scope") == "duplicate"}
    assert {"Refrigerator", "Washer", "Computer"} <= dups
    for k in dups:
        assert tm[k]["duplicate_of"] in tm and tm[tm[k]["duplicate_of"]]["scope"] == "household"


def test_fits_as_of_uses_no_future_data():
    years = np.arange(1950, 2000)
    share = 90 / (1 + np.exp(-0.3 * (years - 1975)))
    df = pd.DataFrame({"Entity": "A", "Year": years, "v": share})
    f = fits_as_of(df, "v", {"A": {"scope": "household"}}, 1970)
    assert f.iloc[0]["last_year"] == 1970  # nothing after the forecast year


def test_external_measurement_dated_from_metr_file():
    p = yaml.safe_load((REAL.catalog / "clock_parameters.yaml").read_text(encoding="utf-8"))["intelligence"]
    assert "anchor" not in p  # the mis-dated anchor is gone (C1)
    e = p["external_measurements"][0]
    assert str(e["release"]) == "2026-04-07" and e["suite"] == "TH1.1"


def test_milestones_are_scenario_conditional():
    years = np.array([2028.0, np.nan, 2029.0, 2030.0])
    scen = np.array(["slow", "base", "base", "fast"])
    rows = C.milestone_summary("x", years, scen)
    by = {r["scenario"]: r for r in rows}
    assert set(by) == {"slow", "base", "fast", C.MIXTURE}
    assert by["base"]["prob_by_2035"] == 0.5
    assert by["slow"]["prob_by_2027"] == 0.0 and by["slow"]["prob_by_2028"] == 1.0


def test_checksum_mismatch_detected(project):
    sources = load_sources(project.catalog)
    fetch_all(sources, project)
    (project.raw / "gdp_test.csv").write_text("Entity,Year,x\nA,2000,1\n", encoding="utf-8")
    st = {r["id"]: r["status"] for r in fetch_all(sources, project)}
    assert st["gdp_test"] == "checksum_mismatch"


def test_scoring_rules():
    assert M.crps_sample(np.full(100, 5.0), 5.0) == pytest.approx(0.0)
    assert M.crps_sample(np.full(100, 5.0), 7.0) == pytest.approx(2.0)
    assert M.mase([1, 2], [1, 2], [2, 3]) == 0.0
    assert M.coverage([0, 0], [1, 1], [0.5, 2]) == 0.5
    assert M.pit(np.arange(10), 4.5) == 0.5


def test_step4_components_add_up():
    p = REAL.root / "reports" / "step4" / "aggregate_2030.csv"
    if not p.exists():
        pytest.skip("run the pipeline first")
    a = pd.read_csv(p, index_col=0)
    net = a["gained_existing_2030"] + a["new_work_2030"] - a["displaced_2030"]
    assert np.allclose(net, a["net_2030"], rtol=1e-6)
