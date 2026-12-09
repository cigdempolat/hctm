"""HCTM scenario deltas by sector for 2030: the multi-sector SFC model (Phase 8.3) re-run for each AI scenario
(slow/base/fast, status-quo policy, with AI investment) under two mechanisms - demand-only (default) and
reinstatement rho ~ U(0.3, 0.8) (H) - versus the no-AI run. Output: per-draw real output change by sector, so the
explorer can report medians, ranges and the share of draws with growth (scenario robustness)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from hctm import phase8 as P8
from hctm.labor_v2.phase3 import SECTORS, load_inputs
from hctm.economy import mcalib, msfc


def sector_deltas(paths, n: int = 20, seed: int = 0) -> pd.DataFrame:
    inp = load_inputs(paths)
    cal = mcalib.build(paths, inp)
    T, no = len(P8.YEARS), len(inp["base"])
    t30 = int(np.where(P8.YEARS == 2030)[0][0])
    b0 = msfc.run(cal, np.zeros((1, T, no)), np.zeros(1), np.ones(1))
    kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
    ti, ai = P8.task_inputs(paths, inp), P8.activity_inputs(paths, inp)
    rng = np.random.default_rng(seed)
    rows = []
    for scen in ("slow", "base", "fast"):
        e = P8.economy_draw_inputs(paths, inp, scen, n, ti=ti, ai=ai, seed=seed)
        base = msfc.run(cal, np.zeros((n, T, no)), e["pass_through"], e["eps"], **kw)
        for mech, rho in (("demand_only", np.zeros(n)), ("reinstatement", rng.uniform(0.3, 0.8, n))):
            r = msfc.run(cal, e["S_occ"], e["pass_through"], e["eps"], dw_occ=e["dw_occ"], ai_inv=e["ai_inv"],
                         reinstatement=rho, **kw)
            dx = r["x"][:, t30] / base["x"][:, t30] - 1
            dj = r["jobs_sec"][:, t30] - base["jobs_sec"][:, t30]
            for i in range(n):
                for k, s in enumerate(SECTORS):
                    rows.append({"scenario": scen, "mechanism": mech, "draw": i, "sector": s,
                                 "output_change_pct": 100 * dx[i, k], "jobs_change_k": dj[i, k] / 1e3})
    return pd.DataFrame(rows)


def summarize(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby("sector")["output_change_pct"]
    out = pd.DataFrame({"ai_delta_median_pct": g.median(), "ai_delta_p10_pct": g.quantile(0.1),
                        "ai_delta_p90_pct": g.quantile(0.9), "share_draws_positive": g.apply(lambda x: (x > 0).mean())})
    by = d.groupby(["sector", "scenario", "mechanism"])["output_change_pct"].median().unstack(["scenario", "mechanism"])
    by.columns = [f"{a}_{b}" for a, b in by.columns]
    return out.join(by)
