from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from hctm.markets import backtest as BT
from hctm.markets import records as R
from hctm.markets import run as RUN

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not (ROOT / "reports/phase20/opportunity_records.json").exists(), reason="run phase20 first")


def _recs():
    import json
    return json.loads((ROOT / "reports/phase20/opportunity_records.json").read_text())


def test_no_invented_market_fields_and_all_sourced():
    a = RUN.audit(_recs())
    assert a["passed"], a


def test_every_record_has_required_fields():
    need = {"target_customer", "problem", "proposed_service", "evidence", "capital_requirements", "competition", "technology_readiness",
            "regulatory_constraints", "market_size", "revenue", "profitability", "customer_acquisition_cost", "validation_status"}
    for r in _recs():
        assert need <= set(r)
        assert r["validation_status"].startswith("unvalidated")
        assert r["proposed_service"]["status"] in ("hypothesis", "unknown")


def test_labour_cost_is_labelled_not_market_size():
    for r in _recs():
        if r["kind"] == "task_substitution":
            assert "NOT market size" in r["exposed_labor_comp_busd"]["source"]


def test_backtest_no_leakage_features_use_past_only():
    bds = pd.read_csv(ROOT / "data/raw/manual/bds2023_sec.csv")
    f = BT.features(BT.panel(bds))
    row = f[(f.sector == "62") & (f.origin == 2000)].iloc[0]
    d = bds[bds.sector.astype(str) == "62"].set_index("year")
    assert row.lag_growth == pytest.approx((d.emp[2000] / d.emp[1995]) ** 0.2 - 1)
    assert row.target == pytest.approx((d.emp[2005] / d.emp[2000]) ** 0.2 - 1)
    # altering future data cannot change features
    b2 = bds.copy(); b2.loc[b2.year > 2000, "emp"] *= 2
    f2 = BT.features(BT.panel(b2))
    r2 = f2[(f2.sector == "62") & (f2.origin == 2000)].iloc[0]
    assert r2.lag_growth == row.lag_growth and r2.entry == row.entry


def test_match_is_overlap_feature():
    m = R.match(_recs(), ["skill:onet:2.C.5.a", "skill:onet:2.C.4.e"])
    assert m.skill_overlap.between(0, 1).all() and len(m) > 0
