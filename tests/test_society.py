import numpy as np
import pandas as pd
import pytest
import yaml

from hctm.config import get_paths
from hctm.society.model import Economy, gini, make_population, run_one, wealth_from_shares

PARAMS = yaml.safe_load((get_paths().catalog / "society_parameters.yaml").read_text(encoding="utf-8"))


def test_gini_extremes():
    assert gini(np.ones(100)) == pytest.approx(0.0)
    x = np.zeros(1000)
    x[-1] = 1
    assert gini(x) == pytest.approx(1.0, abs=0.01)


def test_wealth_shares_match_targets():
    rng = np.random.default_rng(0)
    n = 20000
    w = wealth_from_shares(rng, n, PARAMS["wealth_shares"], rng.random(n), 0.5)
    w = np.sort(w)
    assert w[: n // 2].sum() / w.sum() == pytest.approx(0.025, abs=0.002)
    assert w[int(n * 0.99):].sum() / w.sum() == pytest.approx(0.325, abs=0.01)


def _toy_economy():
    occ = pd.DataFrame({"soc": ["43-0001", "47-0001", "15-0001"], "major_group": ["43", "47", "15"],
                        "employment": [1e6, 1e6, 1e6], "median_wage": [40000, 50000, 100000],
                        "share_exposed": [1.0, 0.0, 1.0]})
    years = np.arange(2026, 2036)
    ramp = np.linspace(0, 0.3, len(years))
    sav = {s: np.column_stack([ramp, np.zeros_like(ramp), ramp * 0.5]) for s in ("slow", "base", "fast")}
    return Economy(occ=occ, years=years, ai_saving=sav, params=PARAMS)


def test_run_one_and_ubi_helps_the_bottom():
    e = _toy_economy()
    pop = make_population(e, 3000, np.random.default_rng(1))
    draw = {"pass_through": 0.7, "labor_share_cost": 0.55, "elasticity": np.array([0.2, 0.3, 1.0])}
    base = run_one(e, pop, "base", "status_quo", np.random.default_rng(2), draw)
    ubi = run_one(e, pop, "base", "ubi", np.random.default_rng(2), draw)
    q1 = pop.income_q == 1
    assert np.median(ubi["snapshots"][2035][q1]) > np.median(base["snapshots"][2035][q1])
    assert max(base["yearly"]["unemployment_rate"]) > 0
    # shorter work week keeps more people employed
    sw = run_one(e, pop, "base", "shorter_week", np.random.default_rng(2), draw)
    assert sw["yearly"]["unemployment_rate"][-1] < base["yearly"]["unemployment_rate"][-1]
