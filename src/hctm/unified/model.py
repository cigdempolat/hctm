"""Unified occupational demand model (V4 Phase 16).

For each scenario and draw (one shared draw set) the multi-sector stock-flow model (Phase 8.3, `economy.msfc`) is run
with dynamic staffing (unified.staffing, promoted only if it beat static shares out of sample) and the occupation x
sector jobs are kept. Occupational jobs therefore include, in one accounting-consistent system:

  displacement      labour coefficient falls by the hours AI/robots save (S), output held at the no-AI path
  new_tasks         a share rho of saved hours becomes new tasks in the same occupation (mechanism 'with_new_tasks',
                    rho ~ U(0.3, 0.8), class H; rho = 0 under 'demand_only')
  product_demand    output change from lower prices and changed incomes (AI run without AI investment), split into
                    the sector's own final-demand change (direct) and input-output spillover
  new_activity      output change from AI investment demand (data centres, equipment, software), direct + spillover
  staffing_drift    within-sector composition trend (technology-neutral baseline, not an AI effect)

Sequential decomposition (order stated above) telescopes exactly: no-AI jobs + components = AI-run jobs.
Baselines: (1) technology-neutral = no-AI run (aggregate jobs calibrated to the BLS total; sector jobs calibrated to
BLS industry employment projections, class L) with 2025 staffing x estimated within-sector drift;
(2) BLS reference = BLS 2024-34 occupational path, kept separate (BLS embeds its own technology judgements, so it is
never multiplied by HCTM effects). Labour force and hours are exogenous (BLS-consistent path; no participation
response) - stated as an assumption, not modelled."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from hctm import phase8 as P8
from hctm.config import Paths
from hctm.economy import mcalib, msfc
from hctm.labor_v2.phase3 import SECTORS, load_inputs

SCENARIOS = ("slow", "base", "fast")
MECHANISMS = ("demand_only", "with_new_tasks")
COMPONENTS = ("displacement", "new_tasks", "product_demand_direct", "product_demand_spillover",
              "new_activity_direct", "new_activity_spillover")


@dataclass
class World:
    paths: Paths
    inp: dict
    cal: msfc.MCalib
    kw: dict
    shift: np.ndarray | None
    scale: np.ndarray | None
    staffing: dict
    ti: dict
    ai: dict


def world(paths: Paths) -> World:
    from hctm.unified import staffing as ST
    inp = load_inputs(paths)
    cal = mcalib.build(paths, inp)
    E = ST.load(paths.raw / "processed", list(SECTORS), list(inp["base"].index))
    bt = ST.backtest(E)
    shift = ST.shift_path(E, P8.YEARS, bt["lambda"], bt["promoted_model"]) if bt["promoted"] else None
    T, no = len(P8.YEARS), len(inp["base"])
    # fixed point: sector multipliers and government purchases solved jointly so the no-AI run follows BLS industry
    # growth by sector and the BLS total (labour changes feed back through incomes, so one pass is not enough)
    target = bls_sector_target(paths, cal)
    scale = np.ones((T, len(SECTORS)))
    for _ in range(50):
        b0 = msfc.run(cal, np.zeros((1, T, no)), np.zeros(1), np.ones(1), staff_shift=shift, sector_scale=scale)
        js = b0["jobs_sec"][0]
        tgt = target * js.sum(axis=1, keepdims=True) / target.sum(axis=1, keepdims=True)
        err = float(np.abs(js / tgt - 1).max())
        if err < 1e-8:
            break
        scale = scale * tgt / js
    assert err < 1e-6, f"sector calibration did not converge ({err})"
    kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"], staff_shift=shift, sector_scale=scale)
    return World(paths, inp, cal, kw, shift, scale, bt, P8.task_inputs(paths, inp), P8.activity_inputs(paths, inp))


def bls_sector_growth(paths: Paths) -> pd.Series:
    """BLS 2025-35 employment ratio by HCTM sector (industry projections, class L)."""
    from hctm.opportunities import data as OD
    t = OD.industries(paths.raw / "processed").dropna(subset=["jobs_2025_k"])
    g = t.groupby("sector")[["jobs_2025_k", "bls_jobs_2035_k"]].sum()
    return (g["bls_jobs_2035_k"] / g["jobs_2025_k"]).reindex(SECTORS).fillna(1.0)


def bls_sector_target(paths: Paths, cal: msfc.MCalib) -> np.ndarray:
    """(T, ns) target sector jobs shape: 2025 OEWS sector jobs x BLS industry growth (geometric interpolation)."""
    r = bls_sector_growth(paths).to_numpy()
    yrs = cal.years - cal.years[0]
    return cal.staff.sum(axis=0)[None, :] * r[None, :] ** (yrs[:, None] / 10)


def _lab(w: World, ti: int, S: np.ndarray) -> np.ndarray:
    """(n, no, ns) jobs per $M at year index ti for hours-saved S (n, no)."""
    c = w.cal
    sx = c.staff / c.x0[None, :]
    if w.shift is not None:
        sx = msfc.shifted_staff(sx, w.shift[ti])
    if w.scale is not None:
        sx = sx * w.scale[ti][None, :]
    decay = (1 + c.g_prod) ** -(c.years[ti] - c.years[0])
    return sx[None] * decay * (1 - S)[:, :, None]


def simulate(w: World, scen: str, n: int, seed: int, horizons=(2030, 2035), constrained: float = 1.0) -> dict:
    """Returns per mechanism: jobs_occ (n, H, no) for no-AI and AI runs, components (n, H, no) each, plus the
    aggregate checks. constrained: factor on AI investment (infrastructure-constrained variant, class X)."""
    c, inp = w.cal, w.inp
    T, no = len(P8.YEARS), len(inp["base"])
    e = P8.economy_draw_inputs(w.paths, inp, scen, n, seed=seed, ti=w.ti, ai=w.ai)
    rho_draw = np.random.default_rng(seed + 7).uniform(0.3, 0.8, n)
    base = msfc.run(c, np.zeros((n, T, no)), e["pass_through"], e["eps"], **w.kw)
    hi = [int(np.where(P8.YEARS == h)[0][0]) for h in horizons]
    res = {"horizons": horizons, "no_ai": base["jobs_occ"][:, hi], "no_ai_total": base["jobs"][:, hi], "S": e["S_occ"][:, hi],
           "rho": rho_draw}
    for mech in MECHANISMS:
        rho = np.zeros(n) if mech == "demand_only" else rho_draw
        r3 = msfc.run(c, e["S_occ"], e["pass_through"], e["eps"], dw_occ=e["dw_occ"], ai_inv=None, reinstatement=rho, **w.kw)
        r4 = msfc.run(c, e["S_occ"], e["pass_through"], e["eps"], dw_occ=e["dw_occ"], ai_inv=e["ai_inv"] * constrained,
                      reinstatement=rho, **w.kw)
        comp = {k: np.zeros((n, len(hi), no)) for k in COMPONENTS}
        for j, t in enumerate(hi):
            S = e["S_occ"][:, t]
            L0, L1, L2 = _lab(w, t, np.zeros_like(S)), _lab(w, t, S), _lab(w, t, S * (1 - rho[:, None]))
            x0, f0 = base["x"][:, t], base["f"][:, t]
            x3, f3, x4, f4 = r3["x"][:, t], r3["f"][:, t], r4["x"][:, t], r4["f"][:, t]
            J = lambda L, x: np.einsum("nos,ns->no", L, x)
            comp["displacement"][:, j] = J(L1, x0) - J(L0, x0)
            comp["new_tasks"][:, j] = J(L2, x0) - J(L1, x0)
            comp["product_demand_direct"][:, j] = J(L2, f3 - f0)
            comp["product_demand_spillover"][:, j] = J(L2, (x3 - x0) - (f3 - f0))
            comp["new_activity_direct"][:, j] = J(L2, f4 - f3)
            comp["new_activity_spillover"][:, j] = J(L2, (x4 - x3) - (f4 - f3))
        res[mech] = {"jobs_occ": r4["jobs_occ"][:, hi], "jobs_sec": r4["jobs_sec"][:, hi], "jobs_total": r4["jobs"][:, hi],
                     "unemployment_rate": 100 * r4["unemployed"][:, hi] / r4["LF"][hi], "components": comp,
                     "resid_stock": float(np.abs(r4["resid_stock"]).max() / np.abs(r4["Y"]).max())}
    res["no_ai_sec"] = base["jobs_sec"][:, hi]
    return res


def reconcile(res: dict) -> dict:
    """Max relative errors of the three accounting checks for one scenario result."""
    out = {}
    for mech in MECHANISMS:
        m = res[mech]
        occ_sum = m["jobs_occ"].sum(axis=2)
        out[f"{mech}_occ_vs_total"] = float(np.abs(occ_sum - m["jobs_total"]).max() / m["jobs_total"].max())
        out[f"{mech}_sec_vs_total"] = float(np.abs(m["jobs_sec"].sum(axis=2) - m["jobs_total"]).max() / m["jobs_total"].max())
        tele = res["no_ai"] + sum(m["components"].values()) - m["jobs_occ"]
        out[f"{mech}_decomposition"] = float(np.abs(tele).max() / m["jobs_total"].max())
        out[f"{mech}_stock_flow"] = m["resid_stock"]
    out["no_ai_occ_vs_total"] = float(np.abs(res["no_ai"].sum(axis=2) - res["no_ai_total"]).max() / res["no_ai_total"].max())
    return out
