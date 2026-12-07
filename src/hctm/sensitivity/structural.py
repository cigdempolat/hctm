"""Phase 8.10: structural uncertainty for the v3 labor + multi-sector economy chain.

Parameter vector (all mapped from the unit interval so Sobol and copula sampling share one interface):
  labor-model inputs passed to labor_v2.model.simulate_draw(fixed=...): s_ai, robot_reach, u_ww, adopt_q, accel,
  robot_shift, robot_D, ls_scale, pass_through, elasticity, wage_eta
  inv_growth     AI investment growth after 2026, -15%..+20%/yr (8.1 scenario range as a continuum)
  reinstatement  rho in [0, 0.8]: alternative mechanism (new tasks inside occupations); 0 = demand-only (v3 default)
  d_scale        diffusion time multiplier in [1, 1.47]: 1.47 = censoring-aware / survivors-only speed ratio (8.9);
                 the curve is stretched around the last survey date (Feb 2026), so observed adoption is unchanged
Correlated sampling: Gaussian copula with stated correlations (assumptions, class X):
  u_ww ~ inv_growth 0.5 (faster capability attracts more investment); u_ww ~ adopt_q 0.3; s_ai ~ u_ww 0.3;
  pass_through ~ elasticity -0.2 (competitive markets pass on more and face elastic demand; sign uncertain)
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm

from hctm.labor_v2 import model as M

BOUNDS = {"s_ai": (0.25, 0.6), "robot_reach": (0.2, 0.5), "u_ww": (0.0, 1.0), "adopt_q": (0.02, 0.98),
          "accel": (0.9, 1.2), "robot_shift": (-2.0, 2.0), "robot_D": (8.0, 15.0), "ls_scale": (0.9, 1.1),
          "pass_through": (0.5, 1.0), "elasticity": (0.3, 1.5), "wage_eta": (0.1, 0.4),
          "inv_growth": (-0.15, 0.20), "reinstatement": (0.0, 0.8), "d_scale": (1.0, 1.47)}
CORR = {("u_ww", "inv_growth"): 0.5, ("u_ww", "adopt_q"): 0.3, ("s_ai", "u_ww"): 0.3, ("pass_through", "elasticity"): -0.2}
LABOR_KEYS = ["s_ai", "robot_reach", "u_ww", "adopt_q", "accel", "robot_shift", "robot_D", "ls_scale",
              "pass_through", "elasticity", "wage_eta"]


def copula_uniforms(n: int, names: list[str], corr: dict, rng) -> np.ndarray:
    d = len(names)
    R = np.eye(d)
    for (a, b), r in corr.items():
        if a in names and b in names:
            i, j = names.index(a), names.index(b)
            R[i, j] = R[j, i] = r
    Lc = np.linalg.cholesky(R)
    return norm.cdf(rng.standard_normal((n, d)) @ Lc.T)


def to_values(U: np.ndarray, names: list[str], bounds: dict = BOUNDS) -> np.ndarray:
    lo = np.array([bounds[k][0] for k in names])
    hi = np.array([bounds[k][1] for k in names])
    return lo + U * (hi - lo)


def chain_inputs(X: np.ndarray, names: list[str], inp: dict, ti: dict, ai: dict, phase8, seed: int = 0) -> dict:
    """Build msfc inputs for each parameter row (base scenario structure)."""
    from hctm.labor_v3 import activity as A
    from hctm.labor_v3 import task_capability as TC
    years = phase8.YEARS
    rng = np.random.default_rng(seed)
    n, T, no, ns = len(X), len(years), len(inp["base"]), len(ai["sectors"])
    S, dw, inv = np.zeros((n, T, no)), np.zeros((n, T, no)), np.zeros((n, T, ns))
    pt, eps, rho = np.zeros(n), np.zeros(n), np.zeros(n)
    for i, row in enumerate(X):
        p = dict(zip(names, row))
        fixed = {k: p[k] for k in LABOR_KEYS if k in p}
        d = M.simulate_draw(rng, "base", M.Params(), inp["shares"], inp["base"], inp["staff"].to_numpy(),
                            inp["wage"].to_numpy(), inp["Ls"].to_numpy(), years, inp["ww"], inp["obs"], inp["prior"],
                            inp.get("sector_ls"), inp.get("f_sec"), fixed=fixed)
        par = dict(d["params"])
        k = p.get("d_scale", 1.0)        # slower diffusion anchored at the last survey point (adoption there unchanged)
        t_a = 2026.1
        par["t50"] = t_a - k * (t_a - par["t50"])
        par["D"] = par["D"] * k
        lh = TC.capability_path(ti["fc"], years, 1 - p["u_ww"] if "u_ww" in p else 0.5)
        feas = TC.feasibility(ti["table"], lh, ti["r80"])
        s_ai = TC.occupation_saving(ti["table"], feas, phase8.adoption_curve(par, years), par["s_ai"], years, 3.5,
                                    inp["base"].index).to_numpy()
        s_rb = np.vstack([d["years"][int(t)]["S_rb"] for t in years])
        S[i] = np.clip(s_ai + s_rb, 0, 0.95)
        dw[i] = np.vstack([d["years"][int(t)]["wage_change"] for t in years])
        pt[i], eps[i] = par["pass_through"], par["elasticity"]
        rho[i] = p.get("reinstatement", 0.0)
        invd = A.investment_demand(ai["par"], "base", years, rng, growth=p.get("inv_growth"), u=(0.5, 0.5, 0.5))
        inv[i] = A.to_sector_demand(invd, np.zeros(T), ai["par"], ai["sectors"])
    return {"S_occ": S, "dw_occ": dw, "pass_through": pt, "eps": eps, "ai_inv": inv, "reinstatement": rho}
