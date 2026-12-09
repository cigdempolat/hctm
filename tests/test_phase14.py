"""Phase 14: held-out-family conformal, precision@k, ranking robustness, prospective registry integrity."""
from datetime import date

import numpy as np
import pandas as pd
import pytest
import yaml

from hctm.scival import adoption as AD
from hctm.scival import prospective as PR
from hctm.scival import recommend as RC
from hctm.scival import robustness as RB


def test_held_out_family_uses_only_other_families_and_past():
    rows = []
    for fam in ("a", "b"):
        for o in range(1960, 2000, 2):
            rows.append({"model": "m", "horizon": 5, "family": fam, "origin": o, "technology": fam, "method": "raw",
                         "lo": 40.0, "hi": 60.0, "point": 50.0, "actual": 50.0 + (15 if fam == "a" else 0)})
    d = AD.held_out_family(pd.DataFrame(rows), min_cal=3)
    # family b is corrected with family a's scores (+5: widened, covered); family a with b's (-10: narrowed to a
    # point, so a's misses are not hidden by its own history)
    assert d[d["family"] == "b"]["covered_lofo"].all() and (d[d["family"] == "b"]["width_lofo"] == 30).all()
    assert (d[d["family"] == "a"]["width_lofo"] == 0).all() and not d[d["family"] == "a"]["covered_lofo"].any()


def test_precision_at_k_beats_base_rate_when_similarity_is_informative():
    n = 40
    rng = np.random.default_rng(0)
    S = pd.DataFrame(rng.uniform(size=(n, n)), index=range(n), columns=range(n))
    S = (S + S.T) / 2
    A = (S.to_numpy() > 0.7).astype(float)
    labs = pd.DataFrame({"id": range(n), "classification": ["g%d" % (i % 2) for i in range(n)], "median_earnings": rng.uniform(2e4, 9e4, n)})
    r = RC.precision_at_k(S, A, labs, k=5)
    assert r["precision_similarity"] > 0.9 > r["base_rate"]


def test_composite_robustness_perfect_when_components_agree():
    df = pd.DataFrame({"a": np.arange(50.0), "b": np.arange(50.0) * 2, "c": np.arange(50.0) ** 2})
    r = RB.composite(df, ["a", "b", "c"], k=10, n=20)
    assert r["top_k_overlap_mean"] == 1.0 and r["spearman_p10"] > 0.999


def test_jaccard():
    assert RC.jaccard([1, 2], [2, 3]) == pytest.approx(1 / 3) and RC.jaccard([], []) == 1.0


def test_prospective_registry_hash_and_no_rewrite(tmp_path):
    e = {"id": "X", "component": "c", "made": "2026-12-09", "vintage": "v", "prediction": "p", "resolve_after": "2028-01-01",
         "data": "d", "success": "s", "status": "pending"}
    e["hash"] = PR.entry_hash(e)
    PR.save(tmp_path, [e])
    changed = dict(e, prediction="edited")
    PR.save(tmp_path, [changed])                                      # same id: original kept
    reg = yaml.safe_load(open(tmp_path / "forecasts" / "prospective_registry.yaml"))
    assert len(reg) == 1 and reg[0]["prediction"] == "p"
    ev = PR.evaluate(tmp_path, today=date(2027, 1, 1))
    assert ev.loc[0, "intact"] and ev.loc[0, "status"] == "pending"
    assert PR.evaluate(tmp_path, today=date(2028, 6, 1)).loc[0, "status"] == "due: evaluate"
    reg[0]["prediction"] = "tampered"
    (tmp_path / "forecasts" / "prospective_registry.yaml").write_text(yaml.safe_dump(reg))
    assert not PR.evaluate(tmp_path, today=date(2027, 1, 1)).loc[0, "intact"]
