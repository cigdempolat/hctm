"""Phase 8 runner: scientific corrections. Parts run separately: `hctm phase8 --part <name>`.
Outputs in reports/phase8/; each part writes its own CSV/JSON; `report` assembles reports/phase8/report.md."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.config import Paths
from hctm.labor_v2 import model as M
from hctm.labor_v2.phase3 import YEARS, aggregate, load_inputs, run_mc


def _out(paths: Paths) -> Path:
    o = paths.root / "reports" / "phase8"
    o.mkdir(parents=True, exist_ok=True)
    return o


def _emp_by_year(paths: Paths) -> dict:
    proc = paths.raw / "processed"
    return {y: pd.read_csv(proc / f"oews_national_{y}.csv").set_index("soc")["employment"] for y in range(2019, 2026)}


def part_counterfactuals(paths: Paths, quick: bool = False) -> dict:
    """8.2: AI effect (Phase 3 model, base scenario) measured against five reference scenarios."""
    from hctm.labor_v3 import counterfactuals as CF
    out = _out(paths)
    inp = load_inputs(paths)
    oews = inp["base"][["occupation", "employment", "mean_wage"]].reset_index()
    ep = pd.read_csv(paths.raw / "processed" / "ep_occupation.csv")
    refs = CF.build(oews, ep, _emp_by_year(paths), YEARS)
    rows = []
    n = 40 if quick else 150
    for name, ref in refs.items():
        ref = ref.copy()
        ref["openings_rate"] = inp["base"]["openings_rate"]
        i2 = {**inp, "base": ref}
        for scen in M.SCENARIOS:
            a = aggregate(run_mc(i2, n=n, scenarios=(scen,), seed=31)[scen], ref, 2030)
            rows.append({"reference": name, "scenario": scen, "reference_jobs_2030_m": ref[2030].sum() / 1e6,
                         "net_ai_effect_m": a["net"] / 1e6, "net_p10_m": a["net_p10"] / 1e6, "net_p90_m": a["net_p90"] / 1e6,
                         "displaced_m": a["displaced"] / 1e6})
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "counterfactual_effects.csv", index=False)
    spread = CF.baseline_spread(refs, 2030)
    spread.to_csv(out / "baseline_spread_2030.csv")
    base = tab[tab["scenario"] == "base"]
    import yaml
    cf = yaml.safe_load((paths.catalog / "counterfactuals.yaml").read_text(encoding="utf-8"))
    err = np.array(list(cf["bls_projection_track_record"]["cagr_error_pp"].values())) / 100
    tot = refs["bls_published"][2030].sum()
    band = tot / (1 + err) ** 5                          # actual = projected / (1 + error)^years
    agg = pd.DataFrame({"evaluation": list(cf["bls_projection_track_record"]["cagr_error_pp"]),
                        "cagr_error_pp": err * 100, "total_2030_if_same_error_m": band / 1e6})
    agg.to_csv(out / "aggregate_reference_band.csv", index=False)
    res = {"aggregate_reference_2030_m": {"bls": float(tot / 1e6), "min_if_past_error": float(band.min() / 1e6),
                                          "max_if_past_error": float(band.max() / 1e6)},
           "ai_effect_range_across_references_m": [float(base["net_ai_effect_m"].min()), float(base["net_ai_effect_m"].max())],
           "median_occupation_baseline_range_pp": float(spread["range_pp"].median()),
           "employment_weighted_baseline_range_pp": float(np.average(spread["range_pp"], weights=spread["employment"]))}
    (out / "counterfactuals.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return {"table": tab, **res}


def part_selection_bias(paths: Paths, quick: bool = False) -> dict:
    """8.9: censoring and competing outcomes in historical diffusion times (10% -> 50% of households)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import yaml
    from hctm.analysis import selection_bias as SB
    out = _out(paths)
    a = pd.read_csv(paths.raw / "tech_adoption_us.csv")
    vc = [c for c in a.columns if c not in ("Entity", "Code", "Year")][0]
    tm = yaml.safe_load((paths.catalog / "technology_map.yaml").read_text(encoding="utf-8"))["technologies"]
    r = SB.analyse(a, vc, tm)
    r["classified"].to_csv(out / "diffusion_outcomes.csv", index=False)
    r["km"].to_csv(out / "km_reach50.csv", index=False)
    r["cif"].to_csv(out / "cif_reach50.csv", index=False)
    res = {"counts": r["counts"], "naive_median_years": r["naive_median_years"], "km_median_years": r["km_median_years"],
           "weibull": r["weibull"], "trend": r["trend"], "cif_stalled_final": float(r["cif"]["cif_stalled"].iloc[-1])}
    (out / "selection_bias.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.step(r["km"]["t"], r["km"]["F"], where="post", label="Kaplan-Meier (competing = censored)")
    ax.step(r["cif"]["t"], r["cif"]["cif_reached"], where="post", label="cumulative incidence, reached 50%")
    ax.step(r["cif"]["t"], r["cif"]["cif_stalled"], where="post", label="cumulative incidence, stalled below 50%")
    ax.set_xlabel("years from 10% to 50% of households")
    ax.set_ylabel("share of technologies")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "selection_bias.png", dpi=150)
    plt.close(fig)
    return res


def part_calibration(paths: Paths, quick: bool = False) -> dict:
    """8.4: nested rolling-origin calibration of adoption forecasts (conformal, family-aware, scaled, bootstrap)."""
    from hctm.validation import calibration as CAL
    out = _out(paths)
    fc = pd.read_csv(paths.root / "reports" / "phase7" / "rolling_origin_all.csv")
    ev = CAL.evaluate(fc)
    ev.to_csv(out / "calibration_forecasts.csv", index=False)
    naive = fc[fc["model"] == "last_value"][["horizon", "origin", "technology", "median"]]
    sc = CAL.score(ev, naive)
    sc.to_csv(out / "calibration_scores.csv", index=False)
    leak = int((ev["n_cal"] <= 0).sum())
    best = {int(h): g.sort_values("interval_score").iloc[0][["model", "method", "coverage_80", "interval_score", "CRPS"]].to_dict()
            for h, g in sc.groupby("horizon")}
    gain = sc.pivot_table(index=["model", "horizon"], columns="method", values="interval_score")
    res = {"best_by_horizon": best, "conformal_beats_raw_interval_score": int((gain["conformal"] < gain["raw"]).sum()),
           "pairs": int(len(gain)), "family_beats_pooled": int((gain["conformal_fam"] < gain["conformal"]).sum()),
           "empty_calibration_sets": leak}
    (out / "calibration.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    return res


def part_causal(paths: Paths, quick: bool = False) -> dict:
    """8.8: event study robustness: alternative controls, placebo year, relative-magnitude sensitivity bounds."""
    from hctm.causal import did
    from hctm.causal import robustness as RB
    out = _out(paths)
    nb = 30 if quick else 120
    inp = load_inputs(paths)
    x = inp["shares"]["e1"] + 0.5 * inp["shares"]["e2"]
    eby = _emp_by_year(paths)
    proc = paths.raw / "processed"
    wage19 = pd.read_csv(proc / "oews_national_2019.csv").set_index("soc")["mean_wage"]
    df = did.panel(eby, x)
    Z = RB.sector_shares(pd.read_csv(proc / "oews_sector_2022.csv", dtype={"sector": str}))
    Z["log_wage_2019"] = np.log(wage19.reindex(Z.index)).fillna(np.log(wage19.median()))
    Z["log_wage_2019"] -= Z["log_wage_2019"].mean()
    df, zc = RB.add_controls(df, Z)
    sec = [c for c in zc if c.startswith("sec_")]
    specs = {"A group x year": {}, "A + industry mix x year": {"controls": sec},
             "A + wage level x year": {"controls": ["log_wage_2019"]},
             "A + industry mix + wage level": {"controls": zc},
             "B exposure pre-trend": {"trend": True}, "B + industry mix + wage level": {"trend": True, "controls": zc}}
    rows, bounds = [], []
    for name, kw in specs.items():
        b = did.event_study(df, **kw)
        bs = did.bootstrap(df, n=nb, seed=4, **kw)
        pt = did.pretrend_test(b, bs)
        rm, brk = RB.relative_magnitude_bounds(b, bs, 2025)
        rm.insert(0, "spec", name)
        bounds.append(rm)
        rows.append({"spec": name, "b2025_pct": b[2025] * 100, "ci_low": bs[2025].quantile(0.025) * 100,
                     "ci_high": bs[2025].quantile(0.975) * 100, "pretrend_p": pt["p"], "breakdown_M": brk})
    # placebo: treatment "in 2020" using 2019-2022 only
    dp = df[df["year"] <= 2022]
    for name, kw in (("placebo ref 2020, A", {}), ("placebo ref 2020, A + controls", {"controls": zc})):
        b = did.event_study(dp, ref=2020, **kw)
        bs = did.bootstrap(dp, n=nb, seed=5, ref=2020, **kw)
        rows.append({"spec": name, "b2025_pct": np.nan, "placebo_b2022_pct": b[2022] * 100,
                     "ci_low": bs[2022].quantile(0.025) * 100, "ci_high": bs[2022].quantile(0.975) * 100,
                     "pretrend_p": np.nan, "breakdown_M": np.nan})
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "causal_robustness.csv", index=False)
    pd.concat(bounds).to_csv(out / "causal_rm_bounds.csv", index=False)
    res = {"n_occupations": int(df["soc"].nunique()), "n_bootstrap": nb,
           "table": tab.round(3).to_dict("records")}
    (out / "causal.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    return res


def activity_inputs(paths: Paths, inp: dict) -> dict:
    import yaml
    from hctm.labor_v2.phase3 import SECTORS
    from hctm.labor_v3 import activity as A
    proc = paths.raw / "processed"
    par = yaml.safe_load((paths.catalog / "activity_parameters.yaml").read_text(encoding="utf-8"))
    use = pd.read_csv(proc / "bea_use_industry_2025.csv")
    sec = pd.read_csv(proc / "oews_sector_2025.csv", dtype={"sector": str})
    inten = A.sector_intensity(use, sec, SECTORS).to_numpy()
    staff = inp["staff"].to_numpy()
    share = staff / np.maximum(staff.sum(axis=0, keepdims=True), 1)
    return {"par": par, "intensity": inten, "staff_share": share, "gdp0": float(use["value_added"].sum()), "sectors": SECTORS}


def simulate_v3(inp: dict, ai: dict, draws: list, scen: str, seed: int = 0, year: int = 2030) -> pd.DataFrame:
    """v3 job accounting for one scenario: displacement and price-driven expansion (Phase 3 layer) plus
    independently formed new activity; no rho term. Returns one row per draw."""
    from hctm.labor_v3 import activity as A
    rng = np.random.default_rng(seed)
    base = inp["base"]
    staff = inp["staff"].to_numpy()
    yi = int(np.where(YEARS == year)[0][0])
    rows = []
    for d in draws:
        y = d["years"][year]
        b = base[year].to_numpy()
        target = b * y["demand"]
        S_occ = np.vstack([d["years"][int(t)]["S_ai"] + d["years"][int(t)]["S_rb"] for t in YEARS])
        S_sec = (S_occ @ staff) / np.maximum(staff.sum(axis=0), 1)
        inv = A.investment_demand(ai["par"], scen, YEARS, rng)
        prod = A.new_products_demand(ai["par"], scen, YEARS, ai["gdp0"], rng)
        F = A.to_sector_demand(inv, prod, ai["par"], ai["sectors"])
        F_inv = A.to_sector_demand(inv, np.zeros_like(prod), ai["par"], ai["sectors"])
        _, jo_all = A.jobs_from_demand(F, inp["Ls"].to_numpy(), ai["intensity"], S_sec, YEARS, 0.015, ai["staff_share"])
        _, jo_inv = A.jobs_from_demand(F_inv, inp["Ls"].to_numpy(), ai["intensity"], S_sec, YEARS, 0.015, ai["staff_share"])
        displaced = np.clip(b - target, 0, None).sum()
        expansion = np.clip(target - b, 0, None).sum()
        inv_jobs, prod_jobs = jo_inv[yi].sum(), jo_all[yi].sum() - jo_inv[yi].sum()
        rows.append({"displaced": displaced, "expansion_existing": expansion, "ai_investment_jobs": inv_jobs,
                     "new_products_jobs": prod_jobs, "net_v3": expansion + inv_jobs + prod_jobs - displaced,
                     "net_v2": y["gained"].sum() + y["new_work"] + y["self_employment"] - y["displaced"].sum(),
                     "v2_new_work": y["new_work"], "v2_self_employment": y["self_employment"]})
    return pd.DataFrame(rows)


def part_activity(paths: Paths, quick: bool = False) -> dict:
    """8.1: v3 new-work accounting vs v2 (rho x displaced)."""
    out = _out(paths)
    inp = load_inputs(paths)
    ai = activity_inputs(paths, inp)
    n = 40 if quick else 150
    rows = []
    for scen in M.SCENARIOS:
        draws = run_mc(inp, n=n, scenarios=(scen,), seed=41)[scen]
        d = simulate_v3(inp, ai, draws, scen, seed=42)
        for col in d.columns:
            rows.append({"scenario": scen, "component": col, "mean_m": d[col].mean() / 1e6,
                         "p10_m": d[col].quantile(0.1) / 1e6, "p90_m": d[col].quantile(0.9) / 1e6})
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "activity_2030.csv", index=False)
    piv = tab.pivot_table(index="component", columns="scenario", values="mean_m")
    # status split: share of new-activity jobs at newly born establishments if the 2023 BDS sector pattern holds
    from hctm.labor_v3 import activity as A
    bds = pd.read_csv(paths.raw / "processed" / "bds_sector.csv", dtype={"sector": str})
    b23 = bds[bds["year"] == bds["year"].max()].set_index("sector")
    births = (b23["job_creation_births"] / b23["job_creation"]).reindex(ai["sectors"]).fillna(0.0).to_numpy()
    rng = np.random.default_rng(1)
    F = A.to_sector_demand(A.investment_demand(ai["par"], "base", YEARS, rng),
                           A.new_products_demand(ai["par"], "base", YEARS, ai["gdp0"], rng), ai["par"], ai["sectors"])
    js, _ = A.jobs_from_demand(F, inp["Ls"].to_numpy(), ai["intensity"], np.zeros_like(F), YEARS, 0.015, ai["staff_share"])
    yi = int(np.where(YEARS == 2030)[0][0])
    split = float((js[yi] * births).sum() / max(js[yi].sum(), 1))
    bfs = pd.read_csv(paths.raw / "processed" / "bfs_national_annual.csv")
    res = {"net_v3_m": piv.loc["net_v3"].to_dict(), "net_v2_m": piv.loc["net_v2"].to_dict(),
           "new_activity_jobs_at_new_establishments_share": split,
           "bds_year": int(bds["year"].max()),
           "business_applications": {int(r.year): float(r.business_applications) for r in bfs.itertuples() if r.year >= 2017},
           "self_employment_share_note": "status split of the same jobs (CPS ~6% unincorporated self-employed), not added"}
    (out / "activity.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    return {"table": tab, **res}


def adoption_curve(params: dict, years: np.ndarray) -> np.ndarray:
    """Recompute a Phase 3 draw's AI adoption curve from its stored parameters (same formula as model.simulate_draw)."""
    r = np.log(81) / params["D"]
    logit = np.where(years > 2027, r * (2027 - params["t50"]) + params["accel"] * r * (years - 2027),
                     r * (years - params["t50"]))
    return 1 / (1 + np.exp(-logit))


def task_inputs(paths: Paths, inp: dict) -> dict:
    from hctm.labor_v3 import task_capability as TC
    proc = paths.raw / "processed"
    t = TC.build_table(inp["tasks"], pd.read_csv(proc / "onet_job_zones.csv"), pd.read_csv(proc / "onet_work_context.csv"),
                       pd.read_csv(proc / "bls_ai_exposure_2025.csv"), "v2026.12")
    fc = pd.read_csv(paths.root / "reports" / "phase2" / "capability_forecast.csv")
    r80 = float(pd.read_csv(paths.root / "reports" / "phase2" / "capability_reliability_supervision.csv")["h80_over_h50"].median())
    return {"table": t, "fc": fc, "r80": r80}


def v3_saving_for_draw(d: dict, inp: dict, ti: dict, rng) -> np.ndarray:
    """(T, n_occ) AI hours-saved share under the task-capability framework for one Phase 3 draw (robot part kept)."""
    from hctm.labor_v3 import task_capability as TC
    cy, cp = inp["ww"]
    ww = d["params"]["ww_year"]
    u = 1 - (float(np.interp(ww, cy, cp)) if np.isfinite(ww) else cp[-1] + (1 - cp[-1]) * rng.random())
    lh = TC.capability_path(ti["fc"], YEARS, u)
    feas = TC.feasibility(ti["table"], lh, ti["r80"])
    adopt = adoption_curve(d["params"], YEARS)
    S = TC.occupation_saving(ti["table"], feas, adopt, d["params"]["s_ai"], YEARS, rng.uniform(2, 5), inp["base"].index)
    return S.to_numpy()


def part_tasks(paths: Paths, quick: bool = False) -> dict:
    """8.5/8.6: task-specific feasibility vs v2's universal milestone; external check against BLS exposure categories."""
    from scipy.stats import spearmanr
    from hctm.labor_v3 import task_capability as TC
    out = _out(paths)
    inp = load_inputs(paths)
    ti = task_inputs(paths, inp)
    TC.save_version(ti["table"], paths.catalog / "task_capability", "v2026.12",
                    "initial: Eloundou labels, O*NET 31.0 job zones and work context, BLS AI exposure categories")
    rng = np.random.default_rng(81)
    n = 30 if quick else 100
    yi = int(np.where(YEARS == 2030)[0][0])
    emp = inp["base"]["employment"].to_numpy()
    rows, S3, S2 = [], [], []
    for scen in M.SCENARIOS:
        draws = run_mc(inp, n=n, scenarios=(scen,), seed=82)[scen]
        for d in draws:
            s3 = v3_saving_for_draw(d, inp, ti, rng)[yi]
            s2 = d["years"][2030]["S_ai"]
            rows.append({"scenario": scen, "ai_saved_v2_pct": np.average(s2, weights=emp) * 100,
                         "ai_saved_v3_pct": np.average(s3, weights=emp) * 100})
            if scen == "base":
                S3.append(s3)
                S2.append(s2)
    g = pd.DataFrame(rows).groupby("scenario")
    tab = pd.concat({"mean": g.mean(), "p10": g.quantile(0.1), "p90": g.quantile(0.9)}, axis=1)
    tab.columns = [f"{b}_{a}" for a, b in tab.columns]
    tab.to_csv(out / "tasks_aggregate_2030.csv")
    occ = inp["base"][["occupation", "employment"]].copy()
    occ["ai_saved_v2_pct"] = np.median(S2, axis=0) * 100
    occ["ai_saved_v3_pct"] = np.median(S3, axis=0) * 100
    bls = pd.read_csv(paths.raw / "processed" / "bls_ai_exposure_2025.csv").set_index("soc")["bls_ai_exposure"]
    occ["bls_ai_exposure"] = bls.reindex(occ.index)
    occ.to_csv(out / "tasks_occupations_2030.csv")
    order = {"Low": 0, "Moderate": 1, "High": 2, "Very high": 3}
    o = occ.dropna(subset=["bls_ai_exposure"])
    rank = o["bls_ai_exposure"].map(order)
    by_cat = o.groupby("bls_ai_exposure").apply(lambda g: pd.Series({
        "v2": np.average(g["ai_saved_v2_pct"], weights=g["employment"]),
        "v3": np.average(g["ai_saved_v3_pct"], weights=g["employment"]), "n": len(g)}), include_groups=False)
    by_cat = by_cat.loc[[c for c in order if c in by_cat.index]]
    by_cat.to_csv(out / "tasks_by_bls_category.csv")
    t = ti["table"]
    w = t["weight"] / t.groupby("soc")["weight"].transform("sum")
    res = {"spearman_v2_bls": float(spearmanr(o["ai_saved_v2_pct"], rank).correlation),
           "spearman_v3_bls": float(spearmanr(o["ai_saved_v3_pct"], rank).correlation),
           "monotone_v3": bool(np.all(np.diff(by_cat["v3"].to_numpy()) > 0)),
           "monotone_v2": bool(np.all(np.diff(by_cat["v2"].to_numpy()) > 0)),
           "regulated_task_share": float(np.average(t["regulated"], weights=w)), "r80": ti["r80"],
           "aggregate": tab.round(3).to_dict()}
    (out / "tasks.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    return res


def economy_draw_inputs(paths: Paths, inp: dict, scen: str, n: int, seed: int = 91, ti: dict | None = None,
                        ai: dict | None = None) -> dict:
    """Per-draw inputs for the multi-sector model from Phase 3 draws: task-level AI saving (8.5) plus robots,
    wage effects, pass-through, demand elasticity and AI investment (8.1). No rho."""
    from hctm.labor_v3 import activity as A
    ti = ti or task_inputs(paths, inp)
    ai = ai or activity_inputs(paths, inp)
    rng = np.random.default_rng(seed)
    draws = run_mc(inp, n=n, scenarios=(scen,), seed=seed)[scen]
    T, no, ns = len(YEARS), len(inp["base"]), len(ai["sectors"])
    S, dw, inv = np.zeros((n, T, no)), np.zeros((n, T, no)), np.zeros((n, T, ns))
    pt, eps = np.zeros(n), np.zeros(n)
    SR = np.zeros((n, T, no))
    for i, d in enumerate(draws):
        s_ai = v3_saving_for_draw(d, inp, ti, rng)
        s_rb = np.vstack([d["years"][int(t)]["S_rb"] for t in YEARS])
        SR[i] = s_rb
        S[i] = np.clip(s_ai + s_rb, 0, 0.95)
        dw[i] = np.vstack([d["years"][int(t)]["wage_change"] for t in YEARS])
        pt[i], eps[i] = d["params"]["pass_through"], d["params"]["elasticity"]
        invd = A.investment_demand(ai["par"], scen, YEARS, rng)
        inv[i] = A.to_sector_demand(invd, np.zeros(T), ai["par"], ai["sectors"])
    return {"S_occ": S, "dw_occ": dw, "pass_through": pt, "eps": eps, "ai_inv": inv, "S_robot": SR}


def part_economy(paths: Paths, quick: bool = False) -> dict:
    """8.3: multi-sector stock-flow model, AI scenarios x policies vs the no-AI run, compared with v2 Phase 4."""
    from hctm.economy import mcalib, msfc
    out = _out(paths)
    inp = load_inputs(paths)
    cal = mcalib.build(paths, inp)
    T, no = len(YEARS), len(inp["base"])
    b0 = msfc.run(cal, np.zeros((1, T, no)), np.zeros(1), np.ones(1))
    kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
    ti, ai = task_inputs(paths, inp), activity_inputs(paths, inp)
    n = 12 if quick else 40
    t30 = int(np.where(YEARS == 2030)[0][0])
    rows = []
    for scen in M.SCENARIOS:
        e = economy_draw_inputs(paths, inp, scen, n, ti=ti, ai=ai)
        base = msfc.run(cal, np.zeros((n, T, no)), e["pass_through"], e["eps"], **kw)
        for pol in msfc.POLICIES:
            for inv_on in (True, False) if pol == "status_quo" else (True,):
                r = msfc.run(cal, e["S_occ"], e["pass_through"], e["eps"], dw_occ=e["dw_occ"],
                             ai_inv=e["ai_inv"] if inv_on else None, policy=pol, **kw)
                yd = r["YDreal_q"][:, t30] / base["YDreal_q"][:, t30] - 1
                rows.append({"scenario": scen, "policy": pol, "ai_investment": inv_on,
                             "real_gdp_pct": float(np.mean(r["Yreal"][:, t30] / base["Yreal"][:, t30] - 1) * 100),
                             "jobs_change_m": float(np.mean(r["jobs"][:, t30] - base["jobs"][:, t30]) / 1e6),
                             "jobs_p10_m": float(np.quantile(r["jobs"][:, t30] - base["jobs"][:, t30], 0.1) / 1e6),
                             "jobs_p90_m": float(np.quantile(r["jobs"][:, t30] - base["jobs"][:, t30], 0.9) / 1e6),
                             "unemployment_rate": float(np.mean(r["unemployed"][:, t30] / r["LF"][t30]) * 100),
                             "labor_share": float(np.mean(r["WB"][:, t30] / r["Y"][:, t30]) * 100),
                             "hours_saved_pct": float(np.mean(np.average(e["S_occ"][:, t30], axis=1, weights=cal.staff.sum(axis=1))) * 100),
                             **{f"real_income_q{k + 1}_pct": float(np.mean(yd[:, k]) * 100) for k in range(5)},
                             "max_identity_error": float(max(np.abs(r["resid_flow"]).max(), np.abs(r["resid_stock"]).max(),
                                                             np.abs(r["resid_va"]).max()) / np.abs(r["Y"]).max()),
                             "max_iters": int(r["iters"].max())})
                if scen == "base" and pol == "status_quo" and inv_on:
                    sec = pd.DataFrame({"sector": cal_sectors(), "jobs_change_k": np.mean(r["jobs_sec"][:, t30] - base["jobs_sec"][:, t30], axis=0) / 1e3,
                                        "output_change_pct": np.mean(r["x"][:, t30] / base["x"][:, t30] - 1, axis=0) * 100,
                                        "price_change_pct": np.mean(r["p"][:, t30] - 1, axis=0) * 100})
                    sec.to_csv(out / "economy_sectors_2030.csv", index=False)
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "economy_2030.csv", index=False)
    v2 = pd.read_csv(paths.root / "reports" / "phase4" / "results.csv")
    v2 = v2[(v2["year"] == 2030)][["scenario", "policy", "real_gdp_pct", "employment_pct", "unemployment_rate"] +
                                  [f"real_income_q{k}_pct" for k in range(1, 6)]]
    v2.to_csv(out / "economy_v2_phase4_2030.csv", index=False)
    res = {"baseline_reproduces_bea_2025": {"G_2025_musd": float(b0["G_real_solved"][0]), "bea_government_musd": float(cal.g0.sum()),
                                            "unemployment_2025": float(b0["unemployed"][0, 0] / b0["LF"][0])},
           "max_identity_error": float(tab["max_identity_error"].max()), "n_draws": n}
    (out / "economy.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    return {"table": tab, **res}


def _msfc_outcomes(cal, e: dict, kw: dict, base=None) -> dict:
    from hctm.economy import msfc
    T, no = len(YEARS), cal.staff.shape[0]
    n = len(e["pass_through"])
    t30 = int(np.where(YEARS == 2030)[0][0])
    base = base or msfc.run(cal, np.zeros((n, T, no)), e["pass_through"], e["eps"], **kw)
    r = msfc.run(cal, e["S_occ"], e["pass_through"], e["eps"], dw_occ=e["dw_occ"], ai_inv=e["ai_inv"],
                 reinstatement=e.get("reinstatement"), **kw)
    return {"jobs_change_m": (r["jobs"][:, t30] - base["jobs"][:, t30]) / 1e6,
            "unemployment_rate": r["unemployed"][:, t30] / r["LF"][t30] * 100,
            "q1_income_pct": (r["YDreal_q"][:, t30, 0] / base["YDreal_q"][:, t30, 0] - 1) * 100,
            "real_gdp_pct": (r["Yreal"][:, t30] / base["Yreal"][:, t30] - 1) * 100,
            "max_err": float(max(np.abs(r["resid_flow"]).max(), np.abs(r["resid_stock"]).max()) / np.abs(r["Y"]).max())}


def part_structural(paths: Paths, quick: bool = False) -> dict:
    """8.10: alternative mechanisms, correlated vs independent sampling, Sobol including structural switches."""
    from hctm.economy import mcalib, msfc
    from hctm.sensitivity import sobol
    from hctm.sensitivity import structural as ST
    import hctm.phase8 as P8
    out = _out(paths)
    inp = load_inputs(paths)
    cal = mcalib.build(paths, inp)
    T, no = len(YEARS), len(inp["base"])
    b0 = msfc.run(cal, np.zeros((1, T, no)), np.zeros(1), np.ones(1))
    kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
    ti, ai = task_inputs(paths, inp), activity_inputs(paths, inp)
    names = list(ST.BOUNDS)
    rng = np.random.default_rng(101)
    n = 16 if quick else 60
    # A. alternative mechanisms on the same independent draws
    U0 = rng.random((n, len(names)))
    mech = {"v3 demand-only (default)": {"reinstatement": 0.0, "d_scale": 1.0},
            "reinstatement rho 0.3-0.8 (H)": {"reinstatement": None, "d_scale": 1.0},
            "slower diffusion (x1.47, from 8.9)": {"reinstatement": 0.0, "d_scale": 1.47},
            "low pass-through (0.5)": {"reinstatement": 0.0, "d_scale": 1.0, "pass_through": 0.5},
            "full pass-through (1.0)": {"reinstatement": 0.0, "d_scale": 1.0, "pass_through": 1.0},
            "inelastic demand (0.3)": {"reinstatement": 0.0, "d_scale": 1.0, "elasticity": 0.3},
            "elastic demand (1.5)": {"reinstatement": 0.0, "d_scale": 1.0, "elasticity": 1.5}}
    rows = []
    for label, over in mech.items():
        X = ST.to_values(U0, names)
        for k, v in over.items():
            j = names.index(k)
            X[:, j] = rng.uniform(0.3, 0.8, n) if v is None else v
        o = _msfc_outcomes(cal, ST.chain_inputs(X, names, inp, ti, ai, P8, seed=7), kw)
        rows.append({"mechanism": label, **{k: float(np.mean(v)) for k, v in o.items() if k != "max_err"},
                     "jobs_p10_m": float(np.quantile(o["jobs_change_m"], 0.1)),
                     "jobs_p90_m": float(np.quantile(o["jobs_change_m"], 0.9)), "max_err": o["max_err"]})
    mech_t = pd.DataFrame(rows)
    mech_t.to_csv(out / "structural_mechanisms.csv", index=False)
    # B. correlated vs independent sampling
    comp = []
    for label, U in (("independent", rng.random((n, len(names)))), ("Gaussian copula", ST.copula_uniforms(n, names, ST.CORR, rng))):
        X = ST.to_values(U, names)
        X[:, names.index("reinstatement")] = 0.0
        X[:, names.index("d_scale")] = 1.0
        o = _msfc_outcomes(cal, ST.chain_inputs(X, names, inp, ti, ai, P8, seed=8), kw)
        comp.append({"sampling": label, "jobs_mean_m": float(np.mean(o["jobs_change_m"])),
                     "jobs_p10_m": float(np.quantile(o["jobs_change_m"], 0.1)), "jobs_p90_m": float(np.quantile(o["jobs_change_m"], 0.9)),
                     "unemployment_mean": float(np.mean(o["unemployment_rate"]))})
    comp_t = pd.DataFrame(comp)
    comp_t.to_csv(out / "structural_sampling.csv", index=False)
    # C. Sobol over all inputs including structural switches
    N = 16 if quick else 48
    sm = sobol.sample(ST.BOUNDS, N, seed=3)
    Xs = sobol.stacked(sm)
    o = _msfc_outcomes(cal, ST.chain_inputs(Xs, names, inp, ti, ai, P8, seed=9), kw)
    sob = {}
    for k in ("jobs_change_m", "unemployment_rate", "q1_income_pct"):
        ind = sobol.indices(sm, o[k], n_boot=200)
        ind.to_csv(out / f"structural_sobol_{k}.csv")
        sob[k] = ind["ST"].round(3).to_dict()
    res = {"mechanisms": mech_t.round(3).to_dict("records"), "sampling": comp_t.round(3).to_dict("records"),
           "sobol_total": sob, "sobol_runs": int(len(Xs)), "max_identity_error": float(max(mech_t["max_err"].max(), o["max_err"]))}
    (out / "structural.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    return res


def part_adversarial(paths: Paths, quick: bool = False) -> dict:
    """8.11: stress scenarios on the full v3 chain; checks identities, bounds, convergence and expected signs."""
    import dataclasses
    from hctm.economy import mcalib, msfc
    out = _out(paths)
    inp = load_inputs(paths)
    cal = mcalib.build(paths, inp)
    T, no = len(YEARS), len(inp["base"])
    t30 = int(np.where(YEARS == 2030)[0][0])
    n = 6 if quick else 12
    e = economy_draw_inputs(paths, inp, "base", n, seed=111)
    ramp = np.clip((YEARS - 2025) / 5, 0, 1)[None, :, None]

    def run(c, **over):
        ee = {**e, **over}
        b0 = msfc.run(c, np.zeros((1, T, no)), np.zeros(1), np.ones(1))
        kw = dict(G_real=over.pop("G_scale", 1.0) * b0["G_real_solved"] if "G_scale" in over else b0["G_real_solved"],
                  k_mpc=b0["k_mpc"] * ee.pop("mpc_scale", 1.0))
        base = msfc.run(c, np.zeros((n, T, no)), ee["pass_through"], ee["eps"], G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
        r = msfc.run(c, ee["S_occ"], ee["pass_through"], ee["eps"], dw_occ=ee["dw_occ"], ai_inv=ee["ai_inv"],
                     policy=ee.get("policy", "status_quo"), **kw)
        return r, base

    zero = {"S_occ": np.zeros_like(e["S_occ"]), "ai_inv": np.zeros_like(e["ai_inv"]), "dw_occ": np.zeros_like(e["dw_occ"])}
    extreme = {"S_occ": np.full_like(e["S_occ"], 0.8) * ramp}
    e_robot = e.pop("S_robot")
    cases = {"baseline AI (base scenario)": ({}, cal), "zero AI progress": (zero, cal), "extreme AI (80% of hours by 2030)": (extreme, cal),
             "demand collapse (G -30%, consumption propensity -20%)": ({"G_scale": 0.7, "mpc_scale": 0.8}, cal),
             "robotics stagnation (no robot channel)": ({"S_occ": np.clip(e["S_occ"] - e_robot, 0, 1)}, cal),
             "rapid robotics (3x robot channel)": ({"S_occ": np.clip(e["S_occ"] + 2 * e_robot, 0, 0.95)}, cal),
             "very low demand elasticity (0.05)": ({"eps": np.full(n, 0.05)}, cal),
             "very high demand elasticity (3.0)": ({"eps": np.full(n, 3.0)}, cal),
             "equal ownership": ({}, dataclasses.replace(cal, equity_q=np.full(5, 0.2))),
             "concentrated ownership (top fifth 90%)": ({}, dataclasses.replace(cal, equity_q=np.array([0.01, 0.02, 0.03, 0.04, 0.9]))),
             "extreme AI, transfers fixed in dollars (v2)": (extreme, dataclasses.replace(cal, index_transfers=False)),
             "baseline AI, transfers fixed in dollars (v2)": ({}, dataclasses.replace(cal, index_transfers=False))}
    for pol in msfc.POLICIES:
        cases[f"extreme AI + {pol}"] = ({**extreme, "policy": pol}, cal)
    rows = []
    for name, (over, c) in cases.items():
        try:
            r, base = run(c, **dict(over))
            ok, err = True, ""
        except AssertionError as ex:
            ok, err, r, base = False, str(ex), None, None
        row = {"case": name, "identities_and_bounds_pass": ok, "error": err}
        if ok:
            row.update({"jobs_change_m": float(np.mean(r["jobs"][:, t30] - base["jobs"][:, t30]) / 1e6),
                        "unemployment_rate": float(np.mean(r["unemployed"][:, t30] / r["LF"][t30]) * 100),
                        "real_gdp_pct": float(np.mean(r["Yreal"][:, t30] / base["Yreal"][:, t30] - 1) * 100),
                        "q1_income_pct": float(np.mean(r["YDreal_q"][:, t30, 0] / base["YDreal_q"][:, t30, 0] - 1) * 100),
                        "q5_income_pct": float(np.mean(r["YDreal_q"][:, t30, 4] / base["YDreal_q"][:, t30, 4] - 1) * 100),
                        "max_identity_error": float(max(np.abs(r["resid_flow"]).max(), np.abs(r["resid_stock"]).max(),
                                                        np.abs(r["resid_va"]).max()) / np.abs(r["Y"]).max()),
                        "max_iters": int(r["iters"].max()), "min_price": float(r["p"].min()), "shortage_m": float(r["shortage"].max() / 1e6)})
        rows.append(row)
    t = pd.DataFrame(rows).set_index("case")
    g = lambda k, c: t.loc[k, c]  # noqa: E731
    expect = {"zero AI progress gives zero effect": abs(g("zero AI progress", "jobs_change_m")) < 1e-6,
              "extreme AI loses more jobs than baseline AI": g("extreme AI (80% of hours by 2030)", "jobs_change_m") < g("baseline AI (base scenario)", "jobs_change_m"),
              "demand collapse raises unemployment": g("demand collapse (G -30%, consumption propensity -20%)", "unemployment_rate") > g("baseline AI (base scenario)", "unemployment_rate"),
              "rapid robotics loses more jobs than stagnation": g("rapid robotics (3x robot channel)", "jobs_change_m") < g("robotics stagnation (no robot channel)", "jobs_change_m"),
              "indexing transfers removes the price windfall for the lowest fifth": g("extreme AI (80% of hours by 2030)", "q1_income_pct") < g("extreme AI, transfers fixed in dollars (v2)", "q1_income_pct"),
              "higher elasticity keeps more jobs": g("very high demand elasticity (3.0)", "jobs_change_m") > g("very low demand elasticity (0.05)", "jobs_change_m"),
              "equal ownership helps the lowest fifth more than concentrated": g("equal ownership", "q1_income_pct") > g("concentrated ownership (top fifth 90%)", "q1_income_pct"),
              "shorter week keeps more jobs under extreme AI": g("extreme AI + shorter_week", "jobs_change_m") > g("extreme AI + status_quo", "jobs_change_m"),
              "all cases pass identities and bounds": bool(t["identities_and_bounds_pass"].all())}
    t.to_csv(out / "adversarial.csv")
    res = {"expectations": {k: bool(v) for k, v in expect.items()}, "all_pass": bool(all(expect.values()))}
    (out / "adversarial.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return {"table": t, **res}


def cal_sectors():
    from hctm.labor_v2.phase3 import SECTORS
    return SECTORS


PARTS = {"counterfactuals": part_counterfactuals, "causal": part_causal, "activity": part_activity, "tasks": part_tasks,
         "economy": part_economy, "structural": part_structural, "adversarial": part_adversarial, "selection_bias": part_selection_bias, "calibration": part_calibration}


def run(paths: Paths, part: str = "all", quick: bool = False) -> dict:
    res = {}
    for name, fn in PARTS.items():
        if part in ("all", name):
            res[name] = fn(paths, quick)
    return res
