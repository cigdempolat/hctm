from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _t(df, nd=1):
    d = df.copy()
    for c in d.select_dtypes("number"):
        d[c] = d[c].round(nd)
    d = d.reset_index()
    return "| " + " | ".join(map(str, d.columns)) + " |\n|" + "---|" * len(d.columns) + "\n" + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in d.itertuples(index=False))


def write(root: Path) -> None:
    R = root / "reports/phase22"
    s = json.loads((R / "summary.json").read_text())
    gd = pd.read_csv(R / "group_days_2023_24.csv", index_col=0)
    gs = pd.read_csv(R / "group_shares_2023_24.csv", index_col=0)["share"]
    sim = pd.read_csv(R / "life_days_scenarios.csv")
    sw = pd.read_csv(R / "budget_income_sweep.csv")
    h = s["atus_hindcast"]; c = s["cex_hindcast"]["summary"]
    keep = ["work", "personal_care", "household", "care_household", "care_nonhousehold", "purchasing", "education", "eating", "leisure"]
    day = (gd[keep] / 60).round(2)
    day.insert(0, "share_of_people_15+", gs.round(3))
    diff = (gd.loc["unemployed", keep] - gd.loc["employed_full_time", keep]).round(0).to_frame("minutes_per_day")
    p = sim[(sim.group == "population") & (sim.mechanism == "with_new_tasks") & (sim.tech == "none")].copy()
    p["unemployment_%"] = p["horizon"].map(lambda x: x)  # placeholder replaced below
    dec = pd.read_csv(root / "reports/phase16/decomposition_aggregate.csv")
    dec = dec[dec.mechanism == "with_new_tasks"].set_index(["horizon", "scenario"]).unemployment_median
    p["unemployment_%"] = [dec[(r.horizon, r.scenario)] for r in p.itertuples()]
    tbl = p.set_index(["horizon", "scenario"])[["unemployment_%", "work", "leisure", "household", "education"]]
    tech = sim[(sim.group == "population") & (sim.mechanism == "with_new_tasks") & (sim.horizon == 2030) & (sim.scenario == "base")].set_index("tech")[["household", "purchasing", "leisure", "eating"]]
    q = sw[(sw.income_change == -0.3) & sw.quintile.isin(["q1", "q3", "q5"])].pivot(index="category", columns="quintile", values="share_new").round(3)
    q0 = sw[(sw.income_change == 0.0) & sw.quintile.isin(["q1", "q3", "q5"])].pivot(index="category", columns="quintile", values="share_base").round(3)
    L = ["# Phase 22: scenario-conditioned life simulation", "",
         "Conditional accounting of how a day and a household budget change when the labour market and technology change, on one common basis: scenario, horizon, "
         "mechanism and Phase 16 vintage. **Not a forecast of any person's life.** Where no model exists nothing is estimated.", "",
         "## Identities (hold by construction and are tested)", "",
         f"- 24 hours: every group day and every scenario day sums to 1440 minutes (max error {s['identity_24h_scenario_days_max_abs_min']:.1e}).",
         f"- Group shares sum to the 15+ population in every scenario (max error {s['identity_shares_max_abs']:.1e}); budget categories sum to total expenditure (max error ${s['identity_budget_max_abs_usd']:.1e}).", "",
         "## Who spends time how (ATUS 2023-24, hours per day, people 15+)", "", _t(day, 2), "",
         "Unemployed people are a separate group: their larger leisure is not comparable to an employed person's leisure. Self-employed workers are **unavailable** "
         "(class of worker is not in the ATUS summary file; not imputed). Retired is a proxy: not in the labour force and 65+.", "",
         "Difference between the unemployed and full-time employed day (minutes per day, observed group difference, **not** the causal effect of losing a job):", "", _t(diff, 0), "",
         "## Population day by scenario and horizon (with new tasks; unemployment from Phase 16)", "", _t(tbl, 1), "",
         "Minutes per day. Participation, age structure, FT/PT split and hours of employed people are held at 2023-24 values, so the population-level change is small; "
         "the heterogeneity between groups is the larger fact. The fast 2035 scenario's 1.7% unemployment is the Phase 16 upper bound (no labour-supply constraint on AI-investment demand). 2035 carries composition effects only (no technology time-savings inputs beyond 2030).", "",
         "Technology channel (Phase 9b conditional simulation, 2030 base, median / 5th / 95th percentile of each activity separately, so p5 and p95 rows are not one coherent draw; minutes per day):", "", _t(tech, 1), "",
         "## Household budgets (CEX 2025 income quintiles)", "",
         "Income change is a **sweep**, not a forecast: no model of displaced households' income exists. Budget shares at baseline and after a 30% income fall "
         f"(total expenditure elasticity to income {s['income_elasticity_of_expenditure']:.2f}, estimated here across quintiles):", "",
         "Baseline shares:", "", _t(q0, 3), "", "After -30% income:", "", _t(q, 3), "",
         "## Hindcasts", "",
         f"- ATUS 2019 -> 2023: composition model MAE {h['mae_composition_min']:.2f} min vs last value {h['mae_last_value_min']:.2f}; gain {h['gain_min']:+.2f} min, 95% CI [{h['gain_ci'][0]:.2f}, {h['gain_ci'][1]:.2f}]. "
         "Group composition explains almost none of the 2019-2023 change; the change is within groups (e.g. remote work). **Not promoted** as a predictor of the day; kept as accounting.",
         f"- CEX 2024 -> 2025 (Engel elasticities from 2023-24 only): share MAE Engel {c['Engel (2023-24)']['mae_share_pp']:.2f} pp, proportional {c['proportional']['mae_share_pp']:.2f} pp, last value {c['last value (levels)']['mae_share_pp']:.2f} pp. "
         "Engel curves do **not** beat proportional growth over one year, so category shifts in the sweep are illustrative. (The protocol's 2019->2023 CEX window is unavailable: tables cover 2023-25.)", "",
         "## Not modelled (stated, not estimated)", ""] + [f"- {x}" for x in s["not_modelled"]] + [""]
    (R / "report.md").write_text("\n".join(L), encoding="utf-8")
