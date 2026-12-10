"""Horizon outlooks for the Observatory, computed from the v3 models (no new assumptions):

macro       multi-sector SFC model (Phase 8.3) vs its no-AI run, 3 scenarios x 2 mechanisms x n draws, 2026-2035
sectors     real output and jobs by BEA sector, same runs
occupations BLS 2025-35 path interpolated to the horizon x (1 - HCTM hours saved, AI + robots), all scenario draws
            (one-for-one conversion: conservative; the macro run adds demand and reinstatement offsets)
skills      Phase 11 metrics recomputed at the horizon
Categories: 'significantly less' = median change <= -10% and the 90th percentile < 0; 'significantly more' =
median >= +5% and the 10th percentile > 0; 'mixed' otherwise. These are conditional simulations, not predictions."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from hctm import phase8 as P8
from hctm.config import Paths
from hctm.economy import mcalib, msfc
from hctm.labor_v2.phase3 import SECTORS, load_inputs

HORIZONS = (2030, 2035)
LESS, MORE = -10.0, 5.0


def _q(a, axis=0):
    return np.median(a, axis), np.quantile(a, 0.1, axis), np.quantile(a, 0.9, axis)


def run_models(paths: Paths, n: int = 200, seed: int = 0) -> dict:
    inp = load_inputs(paths)
    cal = mcalib.build(paths, inp)
    T, no = len(P8.YEARS), len(inp["base"])
    b0 = msfc.run(cal, np.zeros((1, T, no)), np.zeros(1), np.ones(1))
    kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
    ti, ai = P8.task_inputs(paths, inp), P8.activity_inputs(paths, inp)
    rng = np.random.default_rng(seed)
    macro, sect, S_all = [], [], {}
    for scen in ("slow", "base", "fast"):
        e = P8.economy_draw_inputs(paths, inp, scen, n, ti=ti, ai=ai, seed=seed)
        S_all[scen] = e["S_occ"]
        base = msfc.run(cal, np.zeros((n, T, no)), e["pass_through"], e["eps"], **kw)
        for mech, rho in (("demand_only", np.zeros(n)), ("with_new_tasks", rng.uniform(0.3, 0.8, n))):
            r = msfc.run(cal, e["S_occ"], e["pass_through"], e["eps"], dw_occ=e["dw_occ"], ai_inv=e["ai_inv"], reinstatement=rho, **kw)
            for h in HORIZONS:
                t = int(np.where(P8.YEARS == h)[0][0])
                vals = {"jobs_change_m": (r["jobs"][:, t] - base["jobs"][:, t]) / 1e6,
                        "unemployment_rate": r["unemployed"][:, t] / r["LF"][t] * 100,
                        "unemployment_reference": base["unemployed"][:, t] / base["LF"][t] * 100,
                        "real_gdp_pct": (r["Yreal"][:, t] / base["Yreal"][:, t] - 1) * 100}
                for k in range(5):
                    vals[f"real_income_q{k+1}_pct"] = (r["YDreal_q"][:, t, k] / base["YDreal_q"][:, t, k] - 1) * 100
                for m, v in vals.items():
                    md, lo, hi = _q(v)
                    macro.append({"horizon": h, "scenario": scen, "mechanism": mech, "metric": m, "median": md, "p10": lo, "p90": hi})
                dx = (r["x"][:, t] / base["x"][:, t] - 1) * 100
                dj = (r["jobs_sec"][:, t] - base["jobs_sec"][:, t]) / 1e3
                for k, s in enumerate(SECTORS):
                    md, lo, hi = _q(dx[:, k])
                    sect.append({"horizon": h, "scenario": scen, "mechanism": mech, "sector": s, "output_pct_median": md,
                                 "output_pct_p10": lo, "output_pct_p90": hi, "jobs_change_k_median": float(np.median(dj[:, k]))})
    return {"macro": pd.DataFrame(macro), "sectors": pd.DataFrame(sect), "S": S_all, "order": list(inp["base"].index),
            "titles": inp["base"]["occupation"]}


def occupations(paths: Paths, S_all: dict, order: list[str], seed: int = 0) -> pd.DataFrame:
    """Mechanisms as in the macro runs: demand_only uses hours saved S; with_new_tasks uses S (1 - rho),
    rho ~ U(0.3, 0.8) per draw (hypothesis H: a share of saved hours turns into new tasks in the same occupation)."""
    from hctm.skills.run import occupations as occ_table
    occ = occ_table(paths)
    occ = occ[occ.index.isin(order)]
    idx = [order.index(s) for s in occ.index]
    g10 = (occ["emp_2035_bls"] / occ["emp_2025"]).to_numpy()
    rows = []
    rng = np.random.default_rng(seed)
    n_all = sum(S.shape[0] for S in S_all.values())
    rho = rng.uniform(0.3, 0.8, n_all)[:, None]
    for h in HORIZONS:
      for mech in ("demand_only", "with_new_tasks"):
        t = int(np.where(P8.YEARS == h)[0][0])
        bls = g10 ** ((h - 2025) / 10)
        allS = np.vstack([S[:, t, :][:, idx] for S in S_all.values()])
        if mech == "with_new_tasks":
            allS = allS * (1 - rho)
        d = 100 * (bls[None, :] * (1 - allS) - 1)
        md, lo, hi = _q(d)
        per, k0 = {}, 0
        for sc, S in S_all.items():  # per-scenario median uses that scenario's own draws (and rho draws)
            per[sc] = np.median(d[k0:k0 + S.shape[0]], 0)
            k0 += S.shape[0]
        df = pd.DataFrame({"horizon": h, "mechanism": mech, "soc": occ.index, "occupation": occ["occupation"].to_numpy(), "emp_2025": occ["emp_2025"].to_numpy(),
                           "wage": occ["wage"].to_numpy(), "bls_change_pct": 100 * (bls - 1), "ai_hours_saved_pct": 100 * np.median(allS, 0),
                           "change_median_pct": md, "change_p10_pct": lo, "change_p90_pct": hi,
                           **{f"change_{sc}_pct": v for sc, v in per.items()}, "share_draws_growth": (d > 0).mean(0)})
        df["category"] = np.select([(df["change_median_pct"] <= LESS) & (df["change_p90_pct"] < 0),
                                    (df["change_median_pct"] >= MORE) & (df["change_p10_pct"] > 0)],
                                   ["significantly less", "significantly more"], "mixed / stable")
        df["jobs_change_k"] = df["emp_2025"] * df["change_median_pct"] / 100 / 1e3
        rows.append(df)
    return pd.concat(rows, ignore_index=True)


def skills(paths: Paths, S_all: dict, order: list[str], horizon: int) -> pd.DataFrame:
    from hctm.skills import load as SL
    from hctm.skills import metrics as MT
    from hctm.skills.run import occupations as occ_table
    man = paths.root / "data" / "raw" / "manual"
    p31 = SL.profiles(man, "31.0")
    occ = occ_table(paths)
    occ = occ[occ.index.isin(order)].copy()
    t = int(np.where(P8.YEARS == horizon)[0][0])
    idx = [order.index(s) for s in occ.index]
    # compute() interpolates BLS to 2030 with sqrt(); for 2035 pass the full 10-year path by squaring the ratio
    if horizon == 2035:
        occ["emp_2035_bls"] = occ["emp_2025"] * (occ["emp_2035_bls"] / occ["emp_2025"]) ** 2
    S = {sc: v[:, t, :][:, idx] for sc, v in S_all.items()}
    m = MT.rank_summary(MT.compute(p31["IM"], p31["LV"], occ, S, SL.education_years(man)))
    m.columns = [c.replace("_2030", "_horizon") for c in m.columns]  # metrics.compute names columns _2030; values are at `horizon`
    m.insert(0, "horizon", horizon)
    return m


# ---------------------------------------------------------------- resources: abundance vs limits
NEED = {"energy": "home power, cooling, EV charging; electricity bills",
        "infrastructure": "housing, roads, grid build-out",
        "health care capacity": "access to nurses and doctors as the population ages",
        "attention": "time and focus; protection from content overload",
        "distribution / customer access": "reaching customers as a small business",
        "intelligence (AI capability)": "advice, tutoring, analysis, coding at low cost",
        "free time": "rest, family, learning, community",
        "household admin & shopping": "paperwork, bills, errands",
        "trust": "telling real from fake; safe transactions",
        "land": "housing, data-center sites",
        "regulation": "permits, licences, compliance",
        "compute (intelligence supply)": "cheap AI services for every household and firm",
        "physical/care labor: construction and extraction": "builders for housing and grid",
        "physical/care labor: installation, maintenance and repair": "electricians, HVAC, repair at home",
        "physical/care labor: healthcare support": "home care and aides for aging parents",
        "physical/care labor: healthcare practitioners": "nurses and clinicians",
        "physical/care labor: transportation and material moving": "deliveries and logistics"}


def resources(paths: Paths) -> pd.DataFrame:
    """Every row is read from a saved Phase 6/9b/10 output; status rules are stated in `rule`."""
    import json
    r10 = paths.root / "reports" / "phase10"
    rows = []
    bm = pd.read_csv(r10 / "bottlenecks_measured.csv")
    for res, g in bm.groupby("resource"):
        pr = g["pressure"].astype(float)
        med, hi = float(pr.min()), float(pr.max())
        rows.append({"resource": res, "status": "constrained" if med > 1 else ("watch" if hi > 0.9 else "adequate"),
                     "metric": "required growth / historical p90 capacity growth (2025-35)", "value": f"{med:.2f}" + (f" (p90 case {hi:.2f})" if hi > med else ""),
                     "rule": ">1 constrained; p90 case >0.9 watch", "evidence": "data + model", "source": "Phase 10 bottlenecks", "validation": "partial (capacity history only)"})
    m6 = json.load(open(paths.root / "reports" / "phase6" / "modules.json"))
    h = m6["health"]
    rows.append({"resource": "health care capacity", "status": "constrained" if h["capacity_gap_no_ai_pct"] < 0 else "adequate",
                 "metric": "staff growth minus aging-driven demand growth by 2030, % (no AI / with AI hours saved)",
                 "value": f"{h['capacity_gap_no_ai_pct']:.1f} / {h['capacity_gap_with_ai_pct']:.1f}",
                 "rule": "<0 means demand outgrows staff without AI; AI hours saved close the gap if the 'with AI' value is more negative",
                 "evidence": "data + model", "source": "Phase 6 health module", "validation": "unvalidated"})
    e = m6["electricity"]["base"]
    rows.append({"resource": "energy", "status": "constrained", "metric": "household electricity price change by 2030 (base scenario), %",
                 "value": f"{e['price_change_pct']:.1f} ({e['price_change_range'][0]:.1f} to {e['price_change_range'][1]:.1f})",
                 "rule": "consistent with the Phase 10 pressure > 1", "evidence": "model", "source": "Phase 6 electricity module", "validation": "unvalidated"})
    for o in json.load(open(r10 / "bottlenecks_other.json")):
        st = o["status"]
        status = ("abundant" if st.startswith("abundant") else "unmeasured" if st.startswith("unvalidated") else
                  "constrained" if o["resource"] in ("attention", "distribution / customer access") else "watch")
        val = (f"content per leisure hour x{o['content_per_leisure_hour_x']:.1f}" if "content_per_leisure_hour_x" in o else
               f"applications per establishment x{o['change_x']:.1f} ({o['years']})" if "change_x" in o else o.get("note", ""))
        rows.append({"resource": o["resource"], "status": status, "metric": st, "value": val,
                     "rule": "measured trend direction" if status != "unmeasured" else "no data - interface only",
                     "evidence": "data" if "measured" in st else ("model" if status == "abundant" else "none"),
                     "source": "Phase 10 bottlenecks_other", "validation": "unvalidated" if status != "unmeasured" else "no data"})
    tu = pd.read_csv(paths.root / "reports" / "phase9b" / "time_use_change_2030_minutes.csv", index_col=0)
    rows.append({"resource": "free time", "status": "abundant" if tu.loc["leisure", "p5"] > 0 else "watch",
                 "metric": "leisure minutes/day change by 2030 for the average person (p5 to p95)",
                 "value": f"+{tu.loc['leisure','median']:.1f} ({tu.loc['leisure','p5']:.1f} to {tu.loc['leisure','p95']:.1f})",
                 "rule": "p5 > 0 abundant", "evidence": "data + model", "source": "Phase 9b needs engine", "validation": "hindcast passed (leisure Engel)"})
    dd = pd.read_csv(paths.root / "reports" / "phase9b" / "domain_demand_2030.csv", index_col=0)
    adm = dd.loc[["admin_communication", "shopping"], "median_pct"].mean()
    rows.append({"resource": "household admin & shopping", "status": "abundant", "metric": "spending on admin/shopping time-goods by 2030, % (AI substitutes)",
                 "value": f"{adm:.1f}", "rule": "falling cost = more abundant", "evidence": "model", "source": "Phase 9b needs engine", "validation": "unvalidated"})
    df = pd.DataFrame(rows)
    df["what_it_means_for_people"] = df["resource"].map(NEED).fillna("")
    return df.drop_duplicates(["resource", "metric"])


def today(paths: Paths) -> dict:
    """Observed 'as of today' facts, each with its source and date (no model numbers)."""
    snap = paths.root / "data" / "snapshots"
    out = {}
    g = pd.read_csv(snap / "fred_genai_adoption.csv")
    dcol, vcol = g.columns[0], g.columns[-1]
    out["genai_adoption"] = {"value": float(g[vcol].iloc[-1]), "date": str(g[dcol].iloc[-1]), "unit": "% of US adults using generative AI",
                             "source": "FRED / St. Louis Fed Real-Time Population Survey", "evidence": "data"}
    cap = pd.read_csv(paths.root / "reports" / "phase2" / "capability_forecast.csv")
    out["capability_horizon_median_hours_2030"] = {"value": float(cap.iloc[(cap["t"] - 2030).abs().argmin()]["median_hours"]),
                                                   "p10": float(cap.iloc[(cap["t"] - 2030).abs().argmin()]["p10_hours"]),
                                                   "p90": float(cap.iloc[(cap["t"] - 2030).abs().argmin()]["p90_hours"]),
                                                   "source": "Phase 2 ensemble on METR task-horizon data", "evidence": "model"}
    return out


def build(paths: Paths, n: int = 200) -> dict:
    out = paths.root / "reports" / "phase15"
    out.mkdir(parents=True, exist_ok=True)
    r = run_models(paths, n=n)
    r["macro"].to_csv(out / "macro_outlook.csv", index=False)
    r["sectors"].to_csv(out / "sector_outlook.csv", index=False)
    occ = occupations(paths, r["S"], r["order"])
    occ.to_csv(out / "occupation_outlook.csv", index=False)
    for h in HORIZONS:
        skills(paths, r["S"], r["order"], h).to_csv(out / f"skills_{h}.csv")
    res = resources(paths)
    res.to_csv(out / "resources.csv", index=False)
    import json
    json.dump(today(paths), open(out / "today.json", "w"), indent=1)
    return {"macro": r["macro"], "occ": occ, "res": res}
