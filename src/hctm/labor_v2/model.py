"""HCTM v2 labor market model (Phase 3).

Five separate stages per task and occupation (audit H6):

  exposure      could AI (E1/E2, Eloundou et al. 2023) or a robot (physical task) do part of this task?
  feasibility   can it actually do it at time t?  E1: from 2025.  E2: once AI agents handle work-week tasks
                (year drawn from the Phase 2 capability ensemble).  Physical: robot feasibility curve (scenario).
  adoption      have employers reorganized around it?  AI: diffusion fitted to the measured share of US work hours
                saved (FRED/Bick-Blandin-Deming), prior from the Phase 2 hierarchical model.  Robots: own diffusion.
  productivity  share of a task's time saved once adopted (range, assumption).
  displacement  jobs = baseline staffing x (1 - hours saved) x industry demand response, then mobility,
                new work and new businesses.

Task weights (audit H5): w = importance x relevance x frequency^gamma (O*NET 2025 ratings). O*NET has no task
duration, so frequency stands in for time share (documented limitation; gamma varied in sensitivity runs).

Each task belongs to at most ONE automation channel (AI if exposed, else robot if physical, else none), so
cognitive and physical automation cannot be double counted (Phase 3.9).

Industry layer (audit H7): occupation savings -> sector unit labor cost -> prices through the BEA total-requirements
matrix (cost push through supply chains) -> sector demand (price elasticity) -> cross-sector output (Leontief).
Labor shares and the final-demand weighting are provisional until the BEA Use table is added.

No-AI baseline (audit H8): BLS Employment Projections 2025-2035 by occupation, interpolated linearly.
Units: employment in workers, wages in dollars per year, time in decimal years.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

SCENARIOS = ("slow", "base", "fast")

PHYSICAL_RE = re.compile(
    r"\b(?:lift|load|unload|carry|move|stack|assemble|install|repair|clean|wash|sweep|mop|drive|operate|weld|cut|"
    r"drill|paint|package|pack|sort|pick|harvest|plant|dig|pour|mix|cook|prepare food|serve|deliver|mount|"
    r"position|align|fasten|tighten|grind|polish|sand|inspect equipment|maintain equipment|transport)\b", re.I)


@dataclass
class Params:
    """Ranges sampled in the Monte Carlo. Class in brackets: X assumption, S scenario, L literature."""
    gamma: float = 0.5                                   # frequency exponent in task weights [X]
    ai_saving: tuple = (0.25, 0.6)                       # time saved on an adopted AI task [X]
    robot_reach: tuple = (0.2, 0.5)                      # share of a physical task robots can take over [X]
    robot_center: dict = field(default_factory=lambda: {"slow": 2034.0, "base": 2032.3, "fast": 2030.8})  # [S, mode L]
    robot_D: tuple = (8.0, 15.0)                         # robot adoption 10->90% years [X]
    labor_share: tuple = (0.2, 0.4)                      # compensation / gross output [X]; only used without the BEA Use table
    labor_share_scale: tuple = (0.9, 1.1)                # uncertainty on BEA-observed sector labor shares [X]
    pass_through: tuple = (0.5, 1.0)                     # [X]
    elasticity: tuple = (0.3, 1.5)                       # sector price elasticity of demand [X]
    wage_eta: tuple = (0.1, 0.4)                         # wage response to labor demand gap [X]
    new_work: dict = field(default_factory=lambda: {"slow": (0.5, 1.0), "base": (0.3, 0.8), "fast": (0.15, 0.6)})  # [S]
    self_employment: tuple = (0.02, 0.08)                # share of displaced starting a business [X]
    accel: dict = field(default_factory=lambda: {"slow": (0.6, 0.9), "base": (0.9, 1.2), "fast": (1.3, 2.0)})  # [S]


# ------------------------------------------------------------------ task layer
def task_table(onet: pd.DataFrame, labels: pd.DataFrame, exposure_col: str = "gpt4_exposure", gamma: float = 0.5) -> pd.DataFrame:
    t = onet.merge(labels[["Task ID", exposure_col]].rename(columns={"Task ID": "task_id", exposure_col: "exposure"}),
                   on="task_id", how="left")
    t["soc"] = t["onet_soc"].str[:7]
    freq = t["freq_per_year"].fillna(t.groupby("onet_soc")["freq_per_year"].transform("median")).fillna(250)
    imp = t["importance"].fillna(3.0)
    rel = (t["relevance_pct"].fillna(50) / 100).clip(0.05, 1)
    t["weight"] = imp * rel * freq ** gamma
    t["exposed_ai"] = t["exposure"].isin(["E1", "E2"])
    t["physical"] = ~t["exposed_ai"] & t["Task"].str.contains(PHYSICAL_RE, na=False)
    t["channel"] = np.where(t["exposed_ai"], "ai", np.where(t["physical"], "robot", "none"))
    return t


def occupation_shares(tasks: pd.DataFrame) -> pd.DataFrame:
    """Per SOC-6 occupation: weighted share of task time in E1, E2, robot channel, none."""
    t = tasks.copy()
    t["w"] = t["weight"] / t.groupby("soc")["weight"].transform("sum")
    out = pd.DataFrame({
        "e1": t[t["exposure"] == "E1"].groupby("soc")["w"].sum(),
        "e2": t[t["exposure"] == "E2"].groupby("soc")["w"].sum(),
        "robot": t[t["channel"] == "robot"].groupby("soc")["w"].sum(),
    }).fillna(0.0)
    out["none"] = (1 - out.sum(axis=1)).clip(lower=0)
    return out


# ------------------------------------------------------------------ baseline
def baseline_paths(oews: pd.DataFrame, ep: pd.DataFrame, years: np.ndarray) -> pd.DataFrame:
    """No-AI baseline: OEWS 2025 employment grown at the BLS 2025-35 projected rate (linear in time)."""
    e = ep[ep["type"].eq("Line item")].set_index("soc")
    g = (e["emp_proj_k"] / e["emp_base_k"] - 1).rename("growth_10y")
    o = oews.set_index("soc").join(g, how="left")
    o["growth_10y"] = o["growth_10y"].fillna(float(ep.loc[ep["soc"] == "00-0000", "emp_proj_k"].iloc[0] /
                                                   ep.loc[ep["soc"] == "00-0000", "emp_base_k"].iloc[0] - 1))
    o["openings_rate"] = (e["openings_k_per_year"] / e["emp_base_k"]).reindex(o.index).fillna(0.1)
    cols = {int(y): o["employment"] * (1 + o["growth_10y"] * (y - 2025) / 10) for y in years}
    return pd.concat([o[["occupation", "employment", "mean_wage", "growth_10y", "openings_rate"]], pd.DataFrame(cols)], axis=1)


# ------------------------------------------------------------------ industry layer
BEA_TO_SECTOR = [("111CA", "11"), ("113FF", "11"), ("211", "21"), ("212", "21"), ("213", "21"), ("22", "22"), ("23", "23"),
                 ("3", "31-33"), ("42", "42"), ("44", "44-45"), ("45", "44-45"), ("4A0", "44-45"), ("48", "48-49"),
                 ("49", "48-49"), ("51", "51"), ("52", "52"), ("HS", "53"), ("ORE", "53"), ("53", "53"), ("54", "54"),
                 ("55", "55"), ("56", "56"), ("61", "61"), ("62", "62"), ("71", "71"), ("72", "72"), ("81", "81"),
                 ("G", "99")]


def bea_sector(code: str) -> str:
    for prefix, sec in BEA_TO_SECTOR:
        if code.startswith(prefix):
            return sec
    return "other"


def sector_leontief(L: pd.DataFrame, final_demand: pd.Series | None = None) -> pd.DataFrame:
    """Aggregate the 71x71 BEA total-requirements matrix to OEWS sectors: sum over rows in a group; columns in a group
    are averaged with final-demand weights when given (so x_sector = L_sector @ f_sector holds exactly), else equally."""
    sec = pd.Series([bea_sector(c) for c in L.index], index=L.index)
    rows = L.groupby(sec.values).sum()
    csec = pd.Series([bea_sector(c) for c in rows.columns], index=rows.columns)
    if final_demand is None:
        return rows.T.groupby(csec.values).mean().T
    f = final_demand.reindex(rows.columns).fillna(0.0).clip(lower=0)
    num = (rows * f).T.groupby(csec.values).sum().T
    den = f.groupby(csec.values).sum()
    return num / den.replace(0, np.nan)


def industry_final_demand(use_final: pd.DataFrame, make: pd.DataFrame) -> pd.Series:
    """Final demand by industry = market shares (Make / commodity output) x final demand by commodity (BEA)."""
    f = use_final.set_index("code")["total_final"]
    share = make / make.sum(axis=0).replace(0, np.nan)
    return share.fillna(0.0).reindex(columns=f.index, fill_value=0.0) @ f


def industry_response(S_occ: np.ndarray, staff: np.ndarray, wagebill: np.ndarray, Ls: np.ndarray,
                      labor_share, pass_through: float, elasticity: float, f: np.ndarray | None = None
                      ) -> tuple[np.ndarray, np.ndarray]:
    """Sector price and output change for occupation hours-saved shares S_occ.
    staff: (n_occ, n_sec) employment; wagebill: (n_occ, n_sec) wage bill; labor_share: scalar or per-sector
    compensation / gross output; f: sector final demand (BEA). Returns (dp, dx) as proportional changes.
      direct_j = -labor_share_j x (wage-bill-weighted hours saved in j)
      dp_j     = pass_through x sum_i L_ij direct_i          (cost push through supply chains)
      df_j     = -elasticity x dp_j                          (final demand response)
      dx_i     = sum_j L_ij f_j df_j / sum_j L_ij f_j        (Leontief output response)"""
    wb_sec = wagebill.sum(axis=0)
    direct = -np.asarray(labor_share) * (S_occ @ wagebill) / np.maximum(wb_sec, 1)
    dp = pass_through * (Ls.T @ direct)
    df = -elasticity * dp
    if f is None:
        Ln = Ls / Ls.sum(axis=1, keepdims=True)
        return dp, Ln @ df
    x = Ls @ f
    return dp, (Ls @ (f * df)) / np.maximum(x, 1e-9)


# ------------------------------------------------------------------ adoption
def logistic(t, center, width):
    return 1 / (1 + np.exp(-(np.asarray(t, float) - center) / width))


def fit_adoption(t_obs, y_obs, potential_at_obs, D_med, D_pi90, rng, n_prior=20000, noise_pp=0.15, q=None):
    """Importance-sampled logistic adoption so that adoption x potential matches measured hours saved."""
    sd = np.log(D_pi90[1] / D_med) / 1.645
    D = np.exp(rng.normal(np.log(D_med), sd, n_prior))
    t50 = rng.uniform(2026, 2060, n_prior)
    r = np.log(81) / D
    pred = potential_at_obs[None, :] / (1 + np.exp(-r[:, None] * (t_obs[None, :] - t50[:, None])))
    ll = -0.5 * np.sum(((pred - y_obs[None, :]) * 100 / noise_pp) ** 2, axis=1)
    w = np.exp(ll - ll.max())
    if q is not None:   # deterministic: weighted quantile q of the posterior, ordered by implied 2030 adoption
        a30 = 1 / (1 + np.exp(-r * (2030.0 - t50)))
        o = np.argsort(a30)
        cw = np.cumsum(w[o]) / w.sum()
        k = o[min(np.searchsorted(cw, q), n_prior - 1)]
        return float(t50[k]), float(D[k])
    k = rng.choice(n_prior, p=w / w.sum())
    return float(t50[k]), float(D[k])


# ------------------------------------------------------------------ one Monte Carlo draw
def simulate_draw(rng, scen: str, P: Params, shares: pd.DataFrame, base: pd.DataFrame, staff: np.ndarray,
                  wagebill: np.ndarray, Ls: np.ndarray, years: np.ndarray, ww_cdf: tuple, obs: tuple, prior: dict,
                  sector_ls: np.ndarray | None = None, f_sec: np.ndarray | None = None, fixed: dict | None = None) -> dict:
    """fixed: optional values replacing random draws (used by the Sobol analysis): s_ai, robot_reach, u_ww, adopt_q,
    accel, robot_shift, robot_D, ls_scale, pass_through, elasticity, wage_eta, new_work, self_employment."""
    fx = fixed or {}

    def draw(key, fn):
        return fx[key] if key in fx else fn()
    socs = base.index
    sh = shares.reindex(socs).fillna(0.0)
    e1, e2, rb = sh["e1"].to_numpy(), sh["e2"].to_numpy(), sh["robot"].to_numpy()
    s_ai = draw("s_ai", lambda: rng.uniform(*P.ai_saving))
    reach = draw("robot_reach", lambda: rng.uniform(*P.robot_reach))
    # E2 feasibility year from the capability ensemble's CDF (may be never)
    cdf_years, cdf_p = ww_cdf
    u = draw("u_ww", rng.random)
    ww_year = float(np.interp(u, cdf_p, cdf_years)) if u <= cdf_p[-1] else np.inf
    feas_e2 = logistic(years, ww_year, 0.5) if np.isfinite(ww_year) else np.zeros(len(years))
    # AI adoption fitted to the survey series
    t_obs, y_obs = obs
    emp0 = base["employment"].to_numpy()
    pot_obs = np.array([np.sum(emp0 * s_ai * (e1 + e2 * (logistic(tt, ww_year, 0.5) if np.isfinite(ww_year) else 0)))
                        / emp0.sum() for tt in t_obs])
    if "adopt_q" in fx:
        t50, D = fit_adoption(t_obs, y_obs, pot_obs, prior["D_median"], prior["D_pi90"], np.random.default_rng(123),
                              n_prior=4000, q=fx["adopt_q"])
    else:
        t50, D = fit_adoption(t_obs, y_obs, pot_obs, prior["D_median"], prior["D_pi90"], rng)
    r = np.log(81) / D
    acc = draw("accel", lambda: rng.uniform(*P.accel[scen]))
    logit = np.where(years > 2027, r * (2027 - t50) + acc * r * (years - 2027), r * (years - t50))
    adopt_ai = 1 / (1 + np.exp(-logit))
    # robots
    rc = P.robot_center[scen] + draw("robot_shift", lambda: rng.normal(0, 1.0))
    adopt_rb = 1 / (1 + np.exp(-np.log(81) / draw("robot_D", lambda: rng.uniform(*P.robot_D)) * (years - rc)))
    S_ai = adopt_ai[:, None] * s_ai * (e1[None, :] + e2[None, :] * feas_e2[:, None])     # (ny, n_occ)
    S_rb = adopt_rb[:, None] * reach * rb[None, :]
    S = np.clip(S_ai + S_rb, 0, 0.95)  # channels are disjoint task sets, so they add
    ls = sector_ls * draw("ls_scale", lambda: rng.uniform(*P.labor_share_scale)) if sector_ls is not None else rng.uniform(*P.labor_share)
    pt = draw("pass_through", lambda: rng.uniform(*P.pass_through))
    el = draw("elasticity", lambda: rng.uniform(*P.elasticity))
    eta = draw("wage_eta", lambda: rng.uniform(*P.wage_eta))
    rho = draw("new_work", lambda: rng.uniform(*P.new_work[scen]))
    se = draw("self_employment", lambda: rng.uniform(*P.self_employment))
    staff_share = staff / np.maximum(staff.sum(axis=1, keepdims=True), 1)
    out = {}
    for yi, y in enumerate(years):
        dp, dx = industry_response(S[yi], staff, wagebill, Ls, ls, pt, el, f=f_sec)
        demand = (staff_share @ (1 + dx)) * (1 - S[yi])          # labor demand vs baseline, per occupation
        b = base[int(y)].to_numpy()
        target = b * demand
        displaced = np.clip(b - target, 0, None)
        gained = np.clip(target - b, 0, None)
        new_work = rho * displaced.sum()
        self_emp = se * displaced.sum()
        wage_change = eta * (demand - 1)
        out[int(y)] = {"S_ai": S_ai[yi], "S_rb": S_rb[yi], "demand": demand, "displaced": displaced, "gained": gained,
                       "new_work": new_work, "self_employment": self_emp, "wage_change": wage_change, "dp": dp, "dx": dx,
                       "baseline_total": b.sum()}
    return {"years": out, "params": {"scenario": scen, "s_ai": s_ai, "robot_reach": reach, "ww_year": ww_year, "t50": t50,
                                     "D": D, "accel": acc, "labor_share": float(np.mean(ls)), "pass_through": pt, "elasticity": el,
                                     "wage_eta": eta, "new_work": rho, "self_employment": se}}
