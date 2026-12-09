"""Phase 13: schedule status, quality checks, change detection, CUSUM, vintages and revision reports."""
import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from hctm.continuous import changes as CH
from hctm.continuous import drift as DR
from hctm.continuous import quality as Q
from hctm.continuous import revision as RV


def test_change_detector_flags_shock_not_noise():
    rng = np.random.default_rng(0)
    vals = 100 * np.exp(np.cumsum(0.02 + 0.005 * rng.standard_normal(30)))
    vals[20] *= 0.85                              # a shock
    r = CH.replay(pd.Series(vals, index=range(1990, 2020)))
    flagged = set(r.loc[r["meaningful"], "period"])
    assert 2010 in flagged and len(flagged) <= 3


def test_revisions():
    d, added = CH.revisions(pd.Series([1.0, 2.0], index=[1, 2]), pd.Series([1.0, 2.1, 3.0], index=[1, 2, 3]))
    assert d.loc[2, "meaningful"] and not d.loc[1, "meaningful"] and added == [3]


def test_cusum_alarm_on_bias_only():
    rng = np.random.default_rng(1)
    assert not DR.cusum(rng.standard_normal(30) * 0.5)["alarm"].any()
    assert DR.cusum(np.full(20, 1.5))["alarm"].any()


def test_quality_checks():
    base = Q.profile(pd.DataFrame({"soc": ["a", "b"], "employment": [1, 2]}))
    bad = pd.DataFrame({"soc": ["a", "a", "c", "d", "e"], "wage": [1, -2, 3, 4, 5]})
    levels = {r["check"].split(":")[0]: r["level"] for r in Q.check_table("t", bad, base)}
    assert levels["missing columns"] == "fail" and levels["negative values in wage"] == "fail"
    assert any(k.startswith("row count") for k in levels) and any(k.startswith("duplicate keys") for k in levels)
    assert Q.check_table("t", pd.DataFrame({"soc": ["a", "b"], "employment": [1, 2]}), base)[0]["level"] == "pass"


def _vintage(tmp, name, jobs, lo, hi, top, inputs):
    d = tmp / name
    (d / "x").mkdir(parents=True)
    pd.DataFrame({"jobs": [jobs], "lo": [lo], "hi": [hi]}).to_csv(d / "x" / "m.csv", index=False)
    pd.DataFrame({"t": top}).to_csv(d / "x" / "top.csv", index=False)
    (d / "manifest.json").write_text(json.dumps({"date": name, "label": name, "inputs": inputs, "params": {"p.yaml": "1"},
                                                 "code_commit": "abc"}))
    return d


def test_revision_meaningful_and_attribution(tmp_path):
    specs = [{"id": "jobs", "file": "x/m.csv", "value": "jobs", "noise": ["lo", "hi"], "abs_tol": 0.1, "depends_on": ["oews"]},
             {"id": "top", "file": "x/top.csv", "value": "t", "kind": "topk", "k": 3, "depends_on": ["onet"]}]
    a = _vintage(tmp_path, "a", -2.0, -3.0, -1.0, ["x", "y", "z"], {"oews": "1", "onet": "1"})
    b = _vintage(tmp_path, "b", -2.2, -3.1, -1.2, ["x", "y", "z"], {"oews": "1", "onet": "1"})
    c = _vintage(tmp_path, "c", -4.0, -5.0, -3.0, ["x", "q", "r"], {"oews": "2", "onet": "2"})
    ab = RV.compare(a, b, specs).set_index("metric")
    assert not ab.loc["jobs", "meaningful"] and not ab.loc["top", "meaningful"]
    txt, ac, att = RV.report(a, c, specs)
    assert ac.set_index("metric")["meaningful"].all()
    assert att.set_index("metric").loc["jobs", "changed_inputs"] == "oews"
    assert "MEANINGFUL" in txt


def test_vintages_are_immutable(tmp_path, monkeypatch):
    from hctm.continuous import vintages as VG
    monkeypatch.setattr(VG, "fingerprints", lambda root: {"inputs": {}, "params": {}, "code_commit": "x"})
    monkeypatch.setattr(VG.SCH, "log_event", lambda root, e: None)
    (tmp_path / "reports" / "p").mkdir(parents=True)
    (tmp_path / "reports" / "p" / "a.csv").write_text("x\n1\n")
    VG.create(tmp_path, "t", outputs=["p/a.csv"], when="2026-01-01")
    with pytest.raises(FileExistsError):
        VG.create(tmp_path, "t", outputs=["p/a.csv"], when="2026-01-01")
