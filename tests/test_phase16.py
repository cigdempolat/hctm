"""V4 Phase 16: unified occupational demand model - accounting, decomposition, baselines, downstream."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
P16 = ROOT / "reports" / "phase16"
need = pytest.mark.skipif(not (P16 / "summary.json").exists(), reason="run python -m hctm phase16")


def test_shifted_staff_keeps_sector_totals():
    from hctm.economy.msfc import shifted_staff
    rng = np.random.default_rng(0)
    sx, sh = rng.random((30, 5)), rng.uniform(0.5, 1.5, (30, 5))
    out = shifted_staff(sx, sh)
    assert np.allclose(out.sum(0), sx.sum(0)) and (out >= 0).all()


def test_drift_projection_shares_sum_to_one():
    from hctm.unified import staffing as ST
    E = pd.DataFrame(np.random.default_rng(1).integers(0, 5000, (40, 4)).astype(float), index=[f"11-{i:04d}" for i in range(40)], columns=list("abcd"))
    E2 = E * np.random.default_rng(2).uniform(0.8, 1.2, E.shape)
    for k in ST.KINDS:
        d = ST._drift_variant(E, E2, 2022, 2023, k)
        assert np.allclose(ST.project(E2, d, 2, 0.5).sum(0), 1)


@need
def test_accounting_gate():
    s = json.loads((P16 / "summary.json").read_text())
    assert s["max_reconciliation_error"] < 1e-6
    for scen, c in s["reconciliation"].items():
        assert all(v < 1e-6 for v in c.values()), scen


@need
def test_decomposition_sums_to_total():
    a = pd.read_csv(P16 / "decomposition_aggregate.csv")
    comp = [c for c in a.columns if c.endswith("_m_median") and not c.startswith("total")]
    assert (a["displacement_m_median"] <= 0).all()
    assert (a[a.mechanism == "demand_only"]["new_tasks_m_median"].abs() < 1e-9).all()
    assert (a[a.mechanism == "with_new_tasks"]["new_tasks_m_median"] > 0).all()
    # medians are not additive; check order of magnitude instead (exact additivity is tested per draw in the gate)
    assert np.allclose(a[comp].sum(axis=1), a["total_m_median"], atol=1.0)


@need
def test_staffing_drift_promotion_rule():
    s = json.loads((P16 / "summary.json").read_text())
    t = pd.read_csv(P16 / "staffing_backtest.csv").set_index("model")
    if s["staffing"]["promoted"]:
        assert t.loc[s["staffing"]["promoted_model"], "ci_low"] > 0
    assert t.loc["static_2023", "abs_error_share_of_jobs"] > 0


@need
def test_outlook_categories_and_baselines():
    o = pd.read_csv(P16 / "occupation_outlook.csv")
    less, more = o[o.category == "significantly less"], o[o.category == "significantly more"]
    assert (less.change_median_pct <= -10).all() and (less.change_p90_pct < 0).all()
    assert (more.change_median_pct >= 5).all() and (more.change_p10_pct > 0).all()
    for c in ("bls_reference_pct", "v3_shortcut_pct", "no_ai_change_pct", "vs_no_ai_median_pct", "main_driver"):
        assert c in o.columns and o[c].notna().all()
    g = o[o.horizon == 2030].pivot_table(index="soc", columns="mechanism", values="vs_no_ai_median_pct")
    assert (g["with_new_tasks"] >= g["demand_only"] - 1e-6).mean() > 0.99


@need
def test_no_ai_baseline_matches_bls_aggregate():
    o = pd.read_csv(P16 / "occupation_outlook.csv")
    g = o[(o.horizon == 2030) & (o.mechanism == "demand_only")]
    assert abs(np.average(g.no_ai_change_pct, weights=g.emp_2025) - np.average(g.bls_reference_pct, weights=g.emp_2025)) < 0.5


@need
def test_downstream_reads_unified():
    from hctm.unified import api as UA
    z = np.load(P16 / "unified_draws.npz")
    socs = list(z["socs"][:5]) + ["99-9999"]
    d = UA.demand_draws(ROOT, socs, 2030)
    assert np.isnan(d["ai"]["base"][:, -1]).all() and np.isfinite(d["ai"]["base"][:, :5]).all()
    assert (P16 / "skills_2030.csv").exists() and (P16 / "skills_2035.csv").exists()


@need
def test_vintage_saved():
    v = sorted((ROOT / "forecasts" / "vintages").glob("*_v4_phase16"))
    assert v and "phase16/occupation_outlook.csv" in json.loads((v[-1] / "manifest.json").read_text())["outputs"]
