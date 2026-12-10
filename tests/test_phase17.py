"""V4 Phase 17: knowledge graph schema, provenance, resolution, evidence rules."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
need = pytest.mark.skipif(not any((ROOT / "data" / "kg").glob("*/edges.parquet")) if (ROOT / "data" / "kg").exists() else True,
                          reason="run python -m hctm phase17")


def test_edge_builder_is_positional():
    """Regression: Series values with a non-range index must not be realigned (found by the staffing check)."""
    from hctm.kg.build import _e
    v = pd.Series([10.0, 20.0, 30.0], index=[7, 3, 9])
    e = _e(["a", "b", "c"], ["x", "y", "z"], "employs", v, source="s", date="d")
    assert e["value"].tolist() == [10.0, 20.0, 30.0]


def test_resolution_ids():
    from hctm.kg import resolve as RS
    assert RS.occ_id(["15-1252.00"]).iloc[0] == "occ:15-1252"
    assert RS.esco_id(["http://data.europa.eu/esco/occupation/abc"]).iloc[0] == "esco:abc"
    assert RS.norm_tech("Microsoft Excel®") == RS.norm_tech("microsoft  excel") == "microsoft_excel"


def test_evidence_rules_reject_unquoted_and_invented_numbers():
    from hctm.kg.evidence import EvidenceRecord, check
    text = "Augmentation innovations raise new work emergence in exposed occupations."
    ok = EvidenceRecord("tech:x", "occ:1", "changes_demand", "Augmentation innovations raise new work emergence", "paper", "2024")
    assert check(ok, text) == []
    bad = EvidenceRecord("tech:x", "occ:1", "changes_demand", "raise demand by 12%", "paper", "2024", effect="+12%")
    errs = check(bad, text)
    assert any("verbatim" in x for x in errs)
    inv = EvidenceRecord("tech:x", "occ:1", "changes_demand", "Augmentation innovations raise new work emergence", "paper", "2024", effect="+12%")
    assert any("invented" in x for x in check(inv, text))


@need
def test_graph_passes_structural_validation_and_has_provenance():
    from hctm.kg import store as ST
    from hctm.kg import validate as V
    n, e = ST.load(ROOT)
    s = V.structural(n, e)
    assert s["passed"], s
    for c in ("source", "source_date", "evidence", "validation_status", "scenario_dependency"):
        assert (e[c] != "").all() or c == "scenario_dependency"
    assert (e[e.relation == "changes_demand"]["evidence"] == "model_output").all()
    assert (e[e.relation.isin(["served_by", "time_saved_by"])]["validation_status"] == "unvalidated").all()


@need
def test_manifest_and_empirical_checks():
    m = json.loads(sorted((ROOT / "data" / "kg").glob("manifest_*.json"))[-1].read_text())
    r = m["report"]
    assert r["structural"]["passed"]
    assert r["staffing_totals"]["median_abs_rel_diff"] < 0.05
    assert r["related_vs_random"]["auc"] > 0.7
