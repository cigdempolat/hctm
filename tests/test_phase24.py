import json
from pathlib import Path

import pandas as pd
import pytest

from hctm.final_validation import registry as RG
from hctm.scival import prospective as PR

ROOT = Path(__file__).resolve().parents[1]
O = ROOT / "reports/phase24"
pytestmark = pytest.mark.skipif(not (O / "summary.json").exists(), reason="run python -m hctm phase24")


def test_promotion_rule_applied_mechanically():
    d = pd.read_csv(O / "model_registry.csv")
    prod = d[d.eligibility == "production"]
    assert (prod.ci_low > 0).all()
    assert (d[d.eligibility != "production"].ci_low.fillna(-1) <= 0).all()


def test_registry_numbers_match_source_files():
    d = RG.entries(ROOT)
    saved = pd.read_csv(O / "model_registry.csv")
    assert len(d) == len(saved) and (d.eligibility.to_numpy() == saved.eligibility.to_numpy()).all()


def test_known_failures_not_promoted():
    d = pd.read_csv(O / "model_registry.csv")
    bad = d[d.model.str.contains("host past-emergence|Poisson|composition model|Engel|ridge on occupation|hot-technology|births|entry|momentum only")]
    assert (bad[bad.component.str.contains("DOT|time-use|household|sector growth")].eligibility != "production").all()


def test_identities_and_prospective_intact():
    assert pd.read_csv(O / "identities.csv").passed.all()
    p = PR.evaluate(ROOT)
    assert p.intact.all() and {"P7_unemployment_2030", "P8_bds_sector_growth_2028", "P9_skill_elements_2030"} <= set(p.id)


def test_prospective_entries_not_rewritten():
    import yaml
    reg = yaml.safe_load(open(ROOT / "forecasts/prospective_registry.yaml"))
    assert len({e["id"] for e in reg}) == len(reg)
    assert all(PR.entry_hash(e) == e["hash"] for e in reg)


def test_provenance_status_consistent_with_registry():
    from hctm.observatory import provenance as P
    assert P.STATUS["emergence"] != "validated" and P.STATUS["macro"] == "unvalidated"


def test_recommendation_eval_labelled_modelled():
    s = json.loads((O / "summary.json").read_text())
    assert "modelled" in s["recommendation_outcomes"] and s["n_origins"] >= 50
    assert "realised outcomes after a move cannot be evaluated" in (O / "report.md").read_text()
