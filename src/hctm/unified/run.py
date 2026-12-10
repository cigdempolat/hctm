"""Phase 16 runner: shared draws, all scenarios x mechanisms, outputs, comparisons, vintage."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.config import Paths
from hctm.labor_v2.phase3 import SECTORS
from hctm.unified import model as UM

LESS, MORE = -10.0, 5.0
SEED = 16


def _q(a, axis=0):
    return np.median(a, axis), np.quantile(a, 0.1, axis), np.quantile(a, 0.9, axis)


def build(paths: Paths, n: int = 200, constrained_factor: float | None = None) -> dict:
    out = paths.root / "reports" / "phase16"
    out.mkdir(parents=True, exist_ok=True)
    w = UM.world(paths)
    w.staffing["table"].to_csv(out / "staffing_backtest.csv", index=False)
    base_occ = w.inp["base"]
    socs = list(base_occ.index)
    e25 = w.cal.staff.sum(axis=1)
    bls35 = base_occ[2035].to_numpy() / base_occ[2025].to_numpy()
    rows, agg, sect, checks, pooled = [], [], [], {}, {}
    res_all = {}
    for scen in UM.SCENARIOS:
        r = UM.simulate(w, scen, n, seed=SEED)
        res_all[scen] = r
        checks[scen] = UM.reconcile(r)
        for j, h in enumerate(r["horizons"]):
            for mech in UM.MECHANISMS:
                m = r[mech]
                pooled.setdefault((h, mech), []).append(m["jobs_occ"][:, j] / e25[None, :] - 1)
                pooled.setdefault((h, mech, "comp"), []).append({k: v[:, j] for k, v in m["components"].items()})
                pooled.setdefault((h, mech, "vs_noai"), []).append(m["jobs_occ"][:, j] / r["no_ai"][:, j] - 1)
                d = 100 * (m["jobs_occ"][:, j] / e25[None, :] - 1)
                md, lo, hi = _q(d)
                comp_med = {k: np.median(v[:, j], 0) for k, v in m["components"].items()}
                rows.append(pd.DataFrame({"horizon": h, "scenario": scen, "mechanism": mech, "soc": socs,
                                          "change_median_pct": md, "change_p10_pct": lo, "change_p90_pct": hi,
                                          "vs_no_ai_median_pct": 100 * np.median(m["jobs_occ"][:, j] / r["no_ai"][:, j] - 1, 0),
                                          "no_ai_change_pct": 100 * np.median(r["no_ai"][:, j] / e25[None, :] - 1, 0),
                                          **{f"{k}_k": v / 1e3 for k, v in comp_med.items()}}))
                tot = m["jobs_total"][:, j] - r["no_ai_total"][:, j]
                a = {"horizon": h, "scenario": scen, "mechanism": mech}
                for k, v in m["components"].items():
                    s = v[:, j].sum(axis=1) / 1e6
                    a.update({f"{k}_m_median": float(np.median(s)), f"{k}_m_p10": float(np.quantile(s, .1)), f"{k}_m_p90": float(np.quantile(s, .9))})
                a.update({"total_m_median": float(np.median(tot) / 1e6), "total_m_p10": float(np.quantile(tot, .1) / 1e6),
                          "total_m_p90": float(np.quantile(tot, .9) / 1e6),
                          "unemployment_median": float(np.median(m["unemployment_rate"][:, j])),
                          "unemployment_p10": float(np.quantile(m["unemployment_rate"][:, j], .1)),
                          "unemployment_p90": float(np.quantile(m["unemployment_rate"][:, j], .9))})
                agg.append(a)
                ds = (m["jobs_sec"][:, j] - r["no_ai_sec"][:, j]) / 1e3
                for k, s in enumerate(SECTORS):
                    sect.append({"horizon": h, "scenario": scen, "mechanism": mech, "sector": s,
                                 "jobs_vs_no_ai_k_median": float(np.median(ds[:, k])), "jobs_vs_no_ai_k_p10": float(np.quantile(ds[:, k], .1)),
                                 "jobs_vs_no_ai_k_p90": float(np.quantile(ds[:, k], .9))})
    occ = pd.concat(rows, ignore_index=True)
    # pooled over scenarios (categories use the pooled distribution, as in V3, for comparability)
    prow = []
    for (h, mech), lst in [(k, v) for k, v in pooled.items() if len(k) == 2]:
        d = 100 * np.vstack(lst)
        md, lo, hi = _q(d)
        comps = pooled[(h, mech, "comp")]
        cm = {k: np.median(np.vstack([c[k] for c in comps]), 0) for k in UM.COMPONENTS}
        vs = 100 * np.median(np.vstack(pooled[(h, mech, "vs_noai")]), 0)
        noai = occ[(occ.horizon == h) & (occ.mechanism == mech) & (occ.scenario == "base")]["no_ai_change_pct"].to_numpy()
        bls = 100 * (bls35 ** ((h - 2025) / 10) - 1)
        S = np.vstack([res_all[s]["S"][:, 0 if h == 2030 else 1] for s in UM.SCENARIOS])
        v3 = 100 * ((1 + bls / 100)[None, :] * (1 - (S if mech == "demand_only" else S * (1 - np.concatenate([res_all[s]["rho"] for s in UM.SCENARIOS])[:, None]))) - 1)
        df = pd.DataFrame({"horizon": h, "scenario": "pooled", "mechanism": mech, "soc": socs, "occupation": base_occ["occupation"].to_numpy(),
                           "emp_2025": e25, "wage": base_occ["mean_wage"].to_numpy(), "change_median_pct": md, "change_p10_pct": lo,
                           "change_p90_pct": hi, "vs_no_ai_median_pct": vs, "no_ai_change_pct": noai, "bls_reference_pct": bls,
                           "v3_shortcut_pct": np.median(v3, 0), "ai_hours_saved_pct": 100 * np.median(S, 0),
                           **{f"{k}_k": v / 1e3 for k, v in cm.items()}})
        df["category"] = np.select([(df.change_median_pct <= LESS) & (df.change_p90_pct < 0), (df.change_median_pct >= MORE) & (df.change_p10_pct > 0)],
                                   ["significantly less", "significantly more"], "mixed / stable")
        comp_cols = [f"{k}_k" for k in UM.COMPONENTS]
        drivers = df[comp_cols].copy()
        drivers["staffing_and_baseline_k"] = df["emp_2025"] * df["no_ai_change_pct"] / 100 / 1e3
        df["main_driver"] = drivers.abs().idxmax(axis=1).str.replace("_k", "")
        prow.append(df)
    pooled_df = pd.concat(prow, ignore_index=True)
    occ = occ.merge(pooled_df[["horizon", "mechanism", "soc", "occupation"]].drop_duplicates(["soc"]).drop(columns=["horizon", "mechanism"]), on="soc")
    occ.to_csv(out / "occupations_by_scenario.csv.gz", index=False)
    pooled_df.to_csv(out / "occupation_outlook.csv", index=False)
    pd.DataFrame(agg).to_csv(out / "decomposition_aggregate.csv", index=False)
    pd.DataFrame(sect).to_csv(out / "sector_jobs.csv", index=False)
    summary = {"n_draws_per_scenario": n, "seed": SEED, "staffing": {k: w.staffing[k] for k in ("promoted", "promoted_model", "lambda")},
               "reconciliation": checks, "max_reconciliation_error": max(v for c in checks.values() for v in c.values())}
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
    # shared draw object for downstream modules (per scenario x mechanism: occupation demand ratio vs 2025 at horizons)
    np.savez_compressed(out / "unified_draws.npz", socs=np.array(socs), horizons=np.array(res_all["base"]["horizons"]),
                        emp_2025=e25, **{f"{s}_{m}": res_all[s][m]["jobs_occ"] for s in UM.SCENARIOS for m in UM.MECHANISMS},
                        **{f"{s}_no_ai": res_all[s]["no_ai"] for s in UM.SCENARIOS},
                        **{f"{s}_S": res_all[s]["S"] for s in UM.SCENARIOS})
    return {"occ": pooled_df, "agg": pd.DataFrame(agg), "summary": summary, "res": res_all, "world": w}


def compare(root: Path) -> pd.DataFrame:
    """V4 unified vs V3 shortcut vs BLS reference, same occupations, pooled scenarios."""
    from scipy.stats import spearmanr
    o = pd.read_csv(root / "reports" / "phase16" / "occupation_outlook.csv")
    rows = []
    for (h, mech), g in o.groupby(["horizon", "mechanism"]):
        w = g["emp_2025"]
        v3cat = np.select([(g.v3_shortcut_pct <= LESS), (g.v3_shortcut_pct >= MORE)], ["less", "more"], "mixed")
        rows.append({"horizon": h, "mechanism": mech, "spearman_v4_v3": spearmanr(g.change_median_pct, g.v3_shortcut_pct).correlation,
                     "spearman_v4_bls": spearmanr(g.change_median_pct, g.bls_reference_pct).correlation,
                     "jobs_change_m_v4": float((g.change_median_pct / 100 * w).sum() / 1e6),
                     "jobs_change_m_v3_shortcut": float((g.v3_shortcut_pct / 100 * w).sum() / 1e6),
                     "jobs_change_m_bls": float((g.bls_reference_pct / 100 * w).sum() / 1e6),
                     "n_more_v4": int((g.category == "significantly more").sum()), "n_less_v4": int((g.category == "significantly less").sum()),
                     "n_more_v3_median_rule": int((v3cat == "more").sum()), "n_less_v3_median_rule": int((v3cat == "less").sum()),
                     "n_more_driven_by_ai_demand": int(((g.category == "significantly more") & g.main_driver.str.contains("demand|activity|new_tasks")).sum())})
    t = pd.DataFrame(rows)
    t.to_csv(root / "reports" / "phase16" / "comparison_v3_bls.csv", index=False)
    return t


def constrained(paths: Paths, n: int = 200) -> pd.DataFrame:
    """Infrastructure-constrained variant (class X): AI investment demand scaled by 1 / electricity pressure
    (Phase 10 median case: required electricity growth / historical p90 capacity growth). Same shared draws."""
    bm = pd.read_csv(paths.root / "reports" / "phase10" / "bottlenecks_measured.csv")
    pr = float(bm[bm["resource"] == "energy"]["pressure"].min())
    factor = 1 / max(pr, 1.0)
    w = UM.world(paths)
    rows = []
    for scen in ("base", "fast"):
        for lab, f in (("unconstrained", 1.0), ("electricity_constrained", factor)):
            r = UM.simulate(w, scen, n, seed=SEED, constrained=f)
            for j, h in enumerate(r["horizons"]):
                for mech in UM.MECHANISMS:
                    m = r[mech]
                    rows.append({"scenario": scen, "variant": lab, "factor": f, "horizon": h, "mechanism": mech,
                                 "new_activity_m": float(np.median((m["components"]["new_activity_direct"][:, j] + m["components"]["new_activity_spillover"][:, j]).sum(1)) / 1e6),
                                 "total_m": float(np.median(m["jobs_total"][:, j] - r["no_ai_total"][:, j]) / 1e6),
                                 "unemployment": float(np.median(m["unemployment_rate"][:, j]))})
    t = pd.DataFrame(rows)
    t.to_csv(paths.root / "reports" / "phase16" / "infrastructure_constrained.csv", index=False)
    return t


def mobility(paths: Paths) -> pd.DataFrame:
    from hctm.unified import mobility as MB
    rows, occs = [], []
    for mech in UM.MECHANISMS:
        r = MB.run(paths.root, "base", mech, 2030)
        o = r["occ"].assign(mechanism=mech)
        occs.append(o)
        for net in ("network", "complete"):
            a = r["agg"][f"{net}_agg"]
            rows.append({"mechanism": mech, "network": net, "u_start": a["u_0"], "u_2030": a["u_2030"]})
    pd.concat(occs).to_csv(paths.root / "reports" / "phase16" / "mobility_occupations.csv", index=False)
    t = pd.DataFrame(rows)
    t.to_csv(paths.root / "reports" / "phase16" / "mobility_aggregate.csv", index=False)
    return t
