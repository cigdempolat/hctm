"""V4 Phase 18: DOT parsing, labels, leakage-free tracking, metrics, promotion rule."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
P18 = ROOT / "reports" / "phase18"
need = pytest.mark.skipif(not (P18 / "summary.json").exists(), reason="run python -m hctm phase18")


def test_title_normalisation():
    from hctm.emerging_v2.parse import norm_title
    assert norm_title("ACCOUNTANT, TAX (profess. & kin.)") == "TAX ACCOUNTANT"
    assert norm_title("FILE CLERK II") == norm_title("FILE CLERK I") == "FILE CLERK"
    assert norm_title("AD- DRESSOGRAPH OPERATOR") == "ADDRESSOGRAPH OPERATOR"
    assert norm_title("SALESMAN, SECURITIES", True) == norm_title("SALES REPRESENTATIVE, SECURITIES", True)


def test_new_format_parser_reads_codes_and_alternates():
    from hctm.emerging_v2.parse import _parse_new
    txt = "601.381-010 DIE FINISHER (machine shop) alternate titles: die fitter\n   Grinds, files, sands and polishes dies to shape.\nGOE: 05.05.07 STRENGTH: M\n"
    r = _parse_new(txt, 1991)
    assert r[0]["code"] == "601.381-010" and r[0]["industry"] == "machine shop" and "die fitter" in r[0]["alt_titles"]
    assert "GOE" not in r[0]["definition"]


def test_precision_metric():
    from hctm.emerging_v2.backtest import _prec
    y = np.arange(100, dtype=float)
    assert _prec(y, y) == 1.0 and _prec(-y, y) == 0.0


def test_clusters_do_not_use_future_text():
    from hctm.emerging_v2 import clusters as CL
    rng = np.random.default_rng(0)
    words = ["weld", "steel", "loom", "yarn", "lathe", "drill", "cook", "bake", "type", "file", "drive", "truck"]
    rows = [{"edition": e, "definition": " ".join(rng.choice(words, 12)) + (" computer program data" if e == 1977 else ""), "industry": "x",
             "status": "known", "major": ""} for e in (1949, 1965, 1977) for _ in range(150)]
    df = pd.DataFrame(rows)
    f = CL.fit(df, 1965, "lsa")
    assert "computer" not in f["emb"].tf.vocabulary_


@need
def test_promotion_rule_respected_and_failures_kept():
    s = json.loads((P18 / "summary.json").read_text())
    for m, c in s["dot_ci_models_vs_best_baseline"].items():
        assert (m in s["dot_promoted_models"]) == (c["ci_low"] > 0)
    # the host rule is reported with its CIs whatever they are (it validated under LSA embeddings, not under sentence embeddings)
    assert set(s["dot_host_rule_ci"]) >= {"permutation_null", "frequency", "v3_text_novelty"}
    b = pd.read_csv(P18 / "dot_backtest.csv")
    assert {"v3_text_novelty", "permutation_null", "frequency", "growth", "host_past_emergence"} <= set(b.method)


@need
def test_labels_counts_sane():
    c = pd.read_csv(P18 / "dot_label_counts.csv").set_index("edition")
    assert c.loc[1977, "renamed_gender"] > 100      # 1977 gender-neutral renaming is detected, not counted as new work
    assert c.loc[1977, "new"] < c.loc[1977, "known"]
