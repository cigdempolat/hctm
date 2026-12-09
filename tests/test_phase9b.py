"""Phase 9b: historical backtest helpers, Future Human Needs engine, novelty classifier, corrected intensity."""
import numpy as np
import pandas as pd
import pytest

from hctm.emerging import backtest as BT
from hctm.emerging import engine as E
from hctm.emerging import history as H
from hctm.labor_v3 import activity as A
from hctm.needs import engine as N
from hctm.needs import novelty as NV

ACTS = ["personal_care", "eating", "household", "purchasing", "work", "education", "leisure", "phone_mail"]
BASE = pd.Series([10, 1, 2, 0.6, 4, 0.5, 5, 0.9], index=ACTS)
RULES = {"renamed_similarity": 0.9, "min_persistence_years": 3, "min_independent_sources": 2}


def test_restructuring_labels():
    cw = pd.DataFrame({"old_code": ["1", "2", "2", "3", "3"], "old_title": ["A", "B", "B", "Misc, All Other", "Misc, All Other"],
                       "new_code": ["1", "2a", "2b", "3", "3x"], "new_title": ["A", "B1", "B2", "Misc, All Other", "New job"]})
    cls = H.classify_crosswalk(cw, "old_code", "old_title", "new_code", "new_title")
    lab = BT.restructuring_labels(cls, cw).set_index("soc")
    assert lab.loc["1", "restructured"] == 0 and lab.loc["2", "restructured"] == 1 and lab.loc["3", "restructured"] == 1
    assert lab.loc["3", "residual"] == 1


def test_auc_table_perfect_and_null():
    df = pd.DataFrame({"y": [0, 0, 0, 1, 1, 1], "good": [1, 2, 3, 4, 5, 6], "flat": [1] * 6})
    t = BT.auc_table(df, "y", ["good", "flat"], n_boot=50).set_index("signal")
    assert t.loc["good", "auc"] == 1.0 and t.loc["flat", "auc"] == 0.5


def test_persistence_fates():
    emb = E.Embedder(dim=20).fit(["operate drones for surveys", "prepare budget reports", "teach reading",
                                 "install solar panels", "clean kitchen equipment"] * 2)
    em15 = pd.DataFrame({"soc": ["1", "1", "2"], "category": ["New"] * 3,
                         "text": ["operate drones for surveys", "teach reading", "install solar panels"]})
    ts25 = pd.DataFrame({"soc": ["1"], "text": ["operate drones for surveys"]})
    em25 = pd.DataFrame({"text": ["install solar panels"]})
    f = BT.persistence(ts25, em25, em15, emb)["fate_2020"].tolist()
    assert f[0] == "incorporated" and f[2] == "still_emerging"


def test_adopter_day_conserves_24h_and_moves_time():
    d = N.adopter_day(BASE, {"purchasing": 0.5, "phone_mail": 0.2})
    assert d.sum() == pytest.approx(BASE.sum())
    assert d["purchasing"] < BASE["purchasing"] and d["leisure"] > BASE["leisure"]
    assert d["work"] == BASE["work"] and d["personal_care"] == BASE["personal_care"]


def test_domain_spending_and_budget_close():
    pce = pd.Series([100.0, 200.0, 50.0], index=["a", "b", "c"])
    doms = {"x": {"sectors": {"a": 0.5}}, "y": {"sectors": {"a": 0.5, "b": 0.1}}}
    sp = N.domain_spending(pce, doms)
    assert sp.loc["x", "a"] == 50 and sp.loc["y", "b"] == 20
    with pytest.raises(AssertionError):
        N.domain_spending(pce, {"x": {"sectors": {"a": 0.7}}, "y": {"sectors": {"a": 0.5}}})
    dc = np.array([-10.0, 0.0, 0.0])
    assert N.budget_close(dc, pce, 0.0).sum() == pytest.approx(0.0)
    assert N.budget_close(dc, pce, 0.1).sum() == pytest.approx(-1.0)
    assert N.budget_close(np.array([0.0, 7.0, 0.0]), pce, 0.1).sum() == pytest.approx(0.0)


def test_demand_shift_signs():
    pce = pd.Series([100.0, 100.0], index=["s1", "s2"])
    doms = {"admin": {"atus": "phone_mail", "sectors": {"s1": 0.5}}, "fun": {"atus": "leisure", "sectors": {"s2": 0.5}}}
    sp = N.domain_spending(pce, doms)
    new = N.adopter_day(BASE, {"phone_mail": 0.3})
    draw = {"admin": {"psi": 0.0, "substitution": 0.2}, "fun": {"psi": 1.0, "substitution": 0.0}}
    ds = N.demand_shift(sp, BASE, new, doms, draw, adoption=1.0)
    assert ds.loc["admin", "s1"] == pytest.approx(-10.0) and ds.loc["fun", "s2"] > 0


def test_novelty_classifier():
    ok = NV.Evidence(0.4, 0.5, 4, 2, True, False)
    assert NV.classify(ok, 0.3, RULES)[0] == "novel"
    assert NV.classify(NV.Evidence(0.4, 0.95, 4, 2, True, False), 0.3, RULES)[0] == "renamed"
    assert NV.classify(NV.Evidence(0.4, 0.5, 4, 2, False, False, attention_evidence=True), 0.3, RULES)[0] == "hype"
    k, why = NV.classify(NV.Evidence(0.4, 0.5, 0.0, 1, False, False), 0.3, RULES)
    assert k == "unresolved" and "persistence" in why


def test_private_intensity_corrects_public_mix():
    sectors = ["54", "56", "61"]
    use = pd.DataFrame({"code": ["5411", "561", "61"], "gross_output": [100.0, 100.0, 100.0],
                        "compensation": [50.0, 50.0, 50.0]})
    staff = pd.DataFrame({"sector": sectors, "employment": [500.0, 500.0, 5000.0], "mean_wage": [100000.0] * 3})
    old = A.sector_intensity(use, staff, sectors)
    new = A.sector_intensity_private(use, staff, sectors)
    assert old["61"] == pytest.approx(50.0) and new["61"] == pytest.approx(new["54"]) and new["54"] == old["54"]


def test_atus_categorize_and_engel_identity():
    from hctm.needs import atus as AT
    df = pd.DataFrame({"t010101": [500.0, 520], "t020101": [60.0, 30], "t070101": [40.0, 20], "t120303": [200.0, 250],
                       "t120307": [30.0, 10], "t181201": [10.0, 0], "t020904": [5.0, 5], "t050101": [595.0, 605],
                       "TUYEAR": [2003, 2003], "w": [1.0, 1.0]})
    broad, sub = AT.categorize(df)
    assert broad.sum(axis=1).tolist() == [1440.0, 1440.0]
    assert broad.loc[0, "phone_mail"] == 5 and broad.loc[0, "household"] == 60 and broad.loc[0, "leisure"] == 240
    assert sub.loc[0, "leisure_travel"] == 10 and sub.loc[0, "tv"] == 200
    rng = np.random.default_rng(0)
    c = pd.DataFrame({"a": rng.uniform(10, 50, 40), "b": rng.uniform(10, 50, 40), "TUYEAR": [2003, 2004] * 20,
                      "cell_w": rng.uniform(1, 2, 40)})
    assert AT.engel(c, ["a", "b"])["beta"].sum() == pytest.approx(1.0)


def test_hindcast_rules_conserve_total():
    from hctm.needs import atus as AT
    ann = pd.DataFrame({"x": np.linspace(10, 20, 17), "y": np.linspace(30, 25, 17)}, index=range(2003, 2020))
    h = AT.hindcast(ann, ["x", "y"], pd.Series({"x": 0.7, "y": 0.3}))
    assert h["proportional"].sum() == pytest.approx(h["observed"].sum())
    assert h["engel"].sum() == pytest.approx(h["observed"].sum())
    assert AT.score(h)["trend_2003_07"] == pytest.approx(0.0, abs=1e-9)


def test_cex_elasticity_recovers_known_slope(tmp_path):
    from hctm.needs import cex as CX
    tot = np.array([30000.0, 45000, 60000, 80000, 120000])
    rows = [["Table 1101. Quintiles of income before taxes ... 2025"] + [None] * 6, ["Item", "All", 1, 2, 3, 4, 5],
            ["People", 2.5, 1.5, 2.2, 2.6, 2.8, 3.1], ["Average annual expenditures"] + [None] * 6,
            ["Mean", tot.mean(), *tot], ["Luxury"] + [None] * 6, ["Mean", 1, *(0.01 * tot ** 1.5 / 1000)]]
    p = tmp_path / "cu-income-quintiles-before-taxes-2025.xlsx"
    pd.DataFrame(rows).to_excel(p, header=False, index=False)
    p2 = tmp_path / "cu-income-quintiles-before-taxes-2024.xlsx"
    rows[0][0] = rows[0][0].replace("2025", "2024")
    pd.DataFrame(rows).to_excel(p2, header=False, index=False)
    e = CX.elasticities([p, p2])
    assert e.loc["Luxury", "elasticity"] == pytest.approx(1.5, abs=1e-6)


def test_network_replication_if_archive_present():
    from pathlib import Path
    from hctm.transitions import network as NET
    root = Path(__file__).resolve().parents[1]
    if not (root / "data" / "raw" / "manual" / "online_repository.zip").exists():
        pytest.skip("del Rio-Chanona archive not downloaded")
    r = NET.replicate(root)
    assert r["max_abs_diff_u"] < 1e-8 and r["max_abs_diff_ltu"] < 1e-8


def test_all_catalog_yaml_parse():
    import glob
    from pathlib import Path
    import yaml
    root = Path(__file__).resolve().parents[1]
    for f in glob.glob(str(root / "data" / "catalog" / "*.yaml")):
        yaml.safe_load(open(f))
