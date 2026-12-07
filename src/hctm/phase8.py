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


PARTS = {"counterfactuals": part_counterfactuals, "causal": part_causal, "selection_bias": part_selection_bias, "calibration": part_calibration}


def run(paths: Paths, part: str = "all", quick: bool = False) -> dict:
    res = {}
    for name, fn in PARTS.items():
        if part in ("all", name):
            res[name] = fn(paths, quick)
    return res
