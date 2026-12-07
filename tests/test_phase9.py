"""Phase 9: emerging occupation engine."""
import numpy as np
import pandas as pd
import pytest

from hctm.emerging import candidates as C
from hctm.emerging import engine as E
from hctm.emerging import history as H

TEXTS = ["Operate drones to inspect bridges and roofs.", "Use drone technology for aerial surveys of farmland.",
         "Pilot uncrewed aircraft systems to map construction sites.", "Prepare monthly budget reports for managers.",
         "Review budget reports and financial statements.", "Teach reading to elementary students.",
         "Grade student reading assignments.", "Install solar panels on residential roofs.",
         "Inspect solar photovoltaic systems for safety.", "Clean and sanitize kitchen equipment."]


def test_embedder_and_dedupe():
    emb = E.Embedder(dim=5).fit(TEXTS * 2)
    Z = emb.transform(TEXTS + [TEXTS[0]])
    assert np.allclose(np.linalg.norm(Z, axis=1), 1)
    df = pd.DataFrame({"t": [2020.0] * 10 + [2021.0]})
    keep = E.dedupe(df, Z)
    assert not keep[-1] and keep[0]


def test_novelty_excludes_own_original():
    ts = pd.DataFrame({"task_id": [1, 2], "soc": ["11-1111", "22-2222"], "Title": ["A", "B"],
                       "text": ["Prepare monthly budget reports.", "Operate drones for surveys."]})
    em = pd.DataFrame({"em_id": [0], "soc": ["11-1111"], "original_task_id": [1.0], "text": ["Prepare monthly budget reports."]})
    emb = E.Embedder(dim=1).fit(TEXTS)
    nv = E.novelty(em, emb.transform(em["text"]), ts, emb.transform(ts["text"]))
    assert nv["nearest_task_id"].item() == 2


def test_term_bursts_find_new_terms():
    recent = ["operate drones for mapping"] * 4 + ["prepare reports"] * 4
    older = ["prepare reports"] * 10
    b = E.term_bursts(recent, older, min_recent=3)
    assert b.iloc[0]["term"] in ("drones", "operate drones", "drones mapping", "operate", "mapping")
    assert b.set_index("term").loc["drones", "tech_term"]


def test_topic_groups_fold_plurals():
    b = pd.DataFrame({"term": ["drones", "drone", "solar"], "older_docs": [0, 0, 0]})
    g = C.topic_groups(b, ["operate drones", "a drone", "solar panel"])
    assert ["drones", "drone"] in g and ["solar"] in g


def test_index_is_mean_of_standardized_features():
    df = pd.DataFrame({f: [0.0, 1.0] for f in C.FEATURES})
    idx = C.index(df)
    assert idx.iloc[1] == pytest.approx(1.0) and idx.iloc[0] == pytest.approx(-1.0)


def test_crosswalk_classification():
    cw = pd.DataFrame({"o": ["15-1199", "15-1199", "15-1131", "43-9011", "43-9011", "11-1011"],
                       "ot": ["Computer Occupations, All Other", "Computer Occupations, All Other", "Computer Programmers",
                              "Computer Operators", "Computer Operators", "Chief Executives"],
                       "n": ["15-1211", "15-1299", "15-1251", "43-9011", "43-9022", "11-1011"],
                       "nt": ["Computer Systems Analysts", "Computer Occupations, All Other", "Computer Programmers",
                              "Computer Operators", "Word Processors", "Chief Executives"]})
    k = H.classify_crosswalk(cw, "o", "ot", "n", "nt").set_index("new_code")["kind"]
    assert k["15-1211"] == "carved_from_residual" and k["43-9022"] == "split"
    assert k["11-1011"] == "unchanged" and k["15-1251"] == "renamed"


def test_emergence_backtest_scores():
    emb = E.Embedder(dim=5).fit(TEXTS * 2 + ["drone pilots", "solar installers"])
    sig = pd.DataFrame({"label": ["drones", "budget"], "text": ["operate drones aerial surveys", "budget reports"],
                        "first_date": [2015.0, 2015.0], "rank": [1, 2]})
    new = pd.DataFrame({"new_title": ["Drone Pilots operate drones aerial", "Solar Installers"], "kind": ["carved_from_residual", "split"]})
    r = H.emergence_backtest(sig, new, 2018.0, emb, k=2, sim_thr=0.5)
    assert r["recall"] == pytest.approx(0.5) and r["median_lead_years"] == pytest.approx(3.0)
