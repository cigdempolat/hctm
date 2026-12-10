"""Multi-objective recommendation engine. Inputs are HCTM's saved, sourced numbers only: OEWS 2025 wages and
employment [data], BLS 2025-35 projections [L], HCTM 2030 AI hours saved by scenario draw [model], O*NET levels,
job zones and education [data], Phase 10/11 outputs. No salaries, training costs or job availability are
invented: training time is reported only as the formal-education gap implied by O*NET's required-education
distribution [X mapping], and skill gaps are reported as O*NET level differences.

Profiles hold no personal identifiers; nothing is stored. Geographic constraints need state-level OEWS (not in the
repository): the field is accepted and reported as 'not applied'.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

RIASEC = {"R": "1.B.1.a", "I": "1.B.1.b", "A": "1.B.1.c", "S": "1.B.1.d", "E": "1.B.1.e", "C": "1.B.1.f"}


@dataclass
class Profile:
    kind: str = "employee"                       # employee | student | entrepreneur | institution | policymaker
    occupation: str | None = None                # SOC 2018 code, e.g. "43-6014"
    skill_levels: dict[str, float] = field(default_factory=dict)   # optional overrides: element ID -> O*NET level 0-7
    education_years: float | None = None         # years after high school; default = occupation's typical
    interests: str | None = None                 # RIASEC letters for students, e.g. "IA"
    max_education_gap_years: float | None = None
    min_wage_ratio: float = 0.75                 # Nesta 'desirable' rule
    allow_stretch: bool = False                  # allow job-zone difference of 2
    region: str | None = None                    # accepted, not applied (no state data)


@dataclass
class World:
    occ: pd.DataFrame          # soc -> title, emp_2025, wage, bls_growth, job_zone, edu_years
    W: pd.DataFrame            # combined similarity soc x soc
    LV: pd.DataFrame           # soc x element level (skills + knowledge, 0-7)
    IM: pd.DataFrame           # soc x element importance (1-5)
    names: dict                # element ID -> name
    S: np.ndarray              # (draws, n_occ) 2030 hours saved aligned to occ.index
    thr: tuple[float, float]   # viable, highly viable similarity
    riasec: pd.DataFrame | None = None
    tasks: pd.DataFrame | None = None
    tech: pd.DataFrame | None = None
    edu_dist: pd.DataFrame | None = None
    skill_metrics: pd.DataFrame | None = None
    industries: pd.DataFrame | None = None
    staff: pd.DataFrame | None = None
    D: np.ndarray | None = None  # V4: unified forecast, (draws, n_occ) 2030 jobs / 2025 jobs (all scenarios, mechanisms)


def demand_stats(w: World) -> pd.DataFrame:
    if w.D is not None:      # V4 unified occupational model (Phase 16); occupations it does not cover fall back below
        d = w.D - 1
        if np.isnan(d).any():
            e25 = w.occ["emp_2025"].to_numpy()
            fb = (e25 * np.sqrt(1 + w.occ["bls_growth"].to_numpy()))[None, :] * (1 - w.S) / e25[None, :] - 1
            d = np.where(np.isnan(d), np.median(fb, 0)[None, :], d)
    else:                    # V3 shortcut: BLS path x (1 - hours saved)
        e25 = w.occ["emp_2025"].to_numpy()
        e30 = e25 * np.sqrt(1 + w.occ["bls_growth"].to_numpy())
        d = e30[None, :] * (1 - w.S) / e25[None, :] - 1
    return pd.DataFrame({"demand_2030_median_pct": 100 * np.median(d, 0), "demand_2030_p10_pct": 100 * np.quantile(d, 0.1, 0),
                         "demand_2030_p90_pct": 100 * np.quantile(d, 0.9, 0), "demand_robust": (d > 0).mean(0),
                         "ai_saved_median_pct": 100 * np.median(w.S, 0)}, index=w.occ.index)


def pareto(df: pd.DataFrame, maximize: list[str], minimize: list[str]) -> pd.Series:
    X = np.column_stack([df[c].to_numpy() for c in maximize] + [-df[c].to_numpy() for c in minimize])
    n = len(X)
    eff = np.ones(n, bool)
    for i in range(n):
        if eff[i]:
            dom = np.all(X >= X[i], axis=1) & np.any(X > X[i], axis=1)
            if dom.any():
                eff[i] = False
    return pd.Series(eff, index=df.index)


def user_levels(w: World, p: Profile) -> pd.Series:
    base = w.LV.loc[p.occupation].copy() if p.occupation in w.LV.index else pd.Series(0.0, index=w.LV.columns)
    for k, v in p.skill_levels.items():
        if k in base.index:
            base[k] = v
    return base


def gaps(w: World, lv_user: pd.Series, dest: str) -> pd.DataFrame:
    tgt, imp = w.LV.loc[dest], w.IM.loc[dest]
    g = pd.DataFrame({"element": [w.names.get(k, k) for k in tgt.index], "current": lv_user.reindex(tgt.index).fillna(0).to_numpy(),
                      "target": tgt.to_numpy(), "importance": imp.reindex(tgt.index).to_numpy()}, index=tgt.index)
    g["gap"] = (g["target"] - g["current"]).clip(lower=0)
    g["weighted_gap"] = g["gap"] * g["importance"] / 5
    return g.sort_values("weighted_gap", ascending=False)


def candidates(w: World, p: Profile) -> pd.DataFrame:
    if p.occupation is not None and p.occupation not in w.occ.index:
        raise KeyError(f"occupation {p.occupation} not covered (needs OEWS 2025 wage and O*NET 31.0 profile)")
    dem = demand_stats(w)
    o = w.occ.join(dem)
    lv = user_levels(w, p)
    edu_u = p.education_years if p.education_years is not None else float(w.occ.loc[p.occupation, "edu_years"]) if p.occupation else 0.0
    if p.kind == "student" or p.occupation is None:
        if p.interests and w.riasec is not None:
            v = np.array([1.0 if L in p.interests.upper() else 0.0 for L in RIASEC])
            R = w.riasec.reindex(o.index)[[RIASEC[L] for L in RIASEC]].fillna(0).to_numpy()
            R = R - R.mean(1, keepdims=True)
            vv = v - v.mean()
            o["fit"] = (R @ vv) / np.maximum(np.linalg.norm(R, axis=1) * np.linalg.norm(vv), 1e-12)
        else:
            o["fit"] = np.nan
        o["wage_ratio"] = o["wage"] / np.nanmedian(w.occ["wage"])
        o["skill_gap"] = np.nan
        o["viable"] = True
    else:
        sim = w.W.loc[p.occupation].reindex(o.index)
        o["fit"] = sim
        o["wage_ratio"] = o["wage"] / w.occ.loc[p.occupation, "wage"]
        jz = (o["job_zone"] - w.occ.loc[p.occupation, "job_zone"]).abs()
        o["viable"] = (sim >= w.thr[0]) & (jz <= (2 if p.allow_stretch else 1))
        o["highly_viable"] = sim >= w.thr[1]
        o = o.drop(index=p.occupation, errors="ignore")
        o["skill_gap"] = [float(gaps(w, lv, d)["weighted_gap"].sum()) if v else np.nan for d, v in zip(o.index, o["viable"])]
    o["education_gap_years"] = (o["edu_years"] - edu_u).clip(lower=0)
    o["desirable"] = o["viable"] & (o["wage_ratio"] >= p.min_wage_ratio)
    if p.max_education_gap_years is not None:
        o = o[o["education_gap_years"] <= p.max_education_gap_years]
    o["uncertainty_pp"] = o["demand_2030_p90_pct"] - o["demand_2030_p10_pct"]
    return o


def recommend(w: World, p: Profile, k: int = 8) -> dict:
    o = candidates(w, p)
    pool = o[o["desirable"]].copy() if p.occupation else o.copy()
    # demand objective: median 2030 demand change across scenario draws (robustness is reported; with hours saved
    # converted one-for-one it is near zero for most occupations, so it cannot separate candidates)
    maxi, mini = ["demand_2030_median_pct", "wage_ratio"], ["education_gap_years"]
    if pool["fit"].notna().any():
        maxi.append("fit")
    if p.occupation:
        mini.append("skill_gap")
    pool = pool.dropna(subset=maxi + mini)
    pool["pareto"] = pareto(pool, maxi, mini) if len(pool) else []
    front = pool[pool["pareto"]].copy()
    r = lambda s, asc=True: s.rank(pct=True, ascending=asc)
    if len(front):
        front["balanced"] = sum(r(front[c]) for c in maxi) + sum(r(front[c], False) for c in mini)
    paths = {}
    if len(front):
        paths["income"] = front.sort_values(["wage_ratio", "demand_robust"], ascending=False).index[0]
        paths["stability"] = front.sort_values(["demand_2030_p10_pct", "uncertainty_pp"], ascending=[False, True]).index[0]
        paths["low_transition_cost"] = front.sort_values(mini).index[0]
        paths["balanced"] = front.sort_values("balanced", ascending=False).index[0]
    front = front.sort_values("balanced", ascending=False) if len(front) else front
    return {"profile": p, "candidates": o, "pool": pool, "front": front,
            "pathways": paths, "objectives": {"maximize": maxi, "minimize": mini}}


def transferable_strengths(w: World, p: Profile, n: int = 6) -> pd.DataFrame:
    lv = user_levels(w, p)
    m = w.skill_metrics
    d = pd.DataFrame({"element": [w.names.get(k, k) for k in lv.index], "level": lv.to_numpy()}, index=lv.index)
    if m is not None:
        mm = m.copy()
        mm.index = mm.index.str.split(" ").str[0]
        d = d.join(mm[["transfer_emp_share", "rel_ai_effect_median_pp", "wage_corr"]])
    d = d[d["level"] >= d["level"].quantile(0.75)]
    return d.sort_values(["transfer_emp_share", "level"], ascending=False).head(n)


def learning_plan(w: World, p: Profile, dest: str) -> dict:
    g = gaps(w, user_levels(w, p), dest)
    g = g[g["gap"] > 0]
    quick = g[g["gap"] <= 1.0].head(3)
    deep = g[g["gap"] > 1.0].head(4)
    first = (quick if len(quick) else g.head(3))
    later = pd.concat([deep, g.drop(first.index, errors="ignore").head(6)]).drop_duplicates().head(6)
    tasks = w.tasks[w.tasks["soc"] == dest]["task"].head(5).tolist() if w.tasks is not None else []
    tech = []
    if w.tech is not None:   # rank the destination's technologies by how many occupations use them (breadth)
        breadth = w.tech.groupby("example")["soc"].nunique()
        mine = w.tech[w.tech["soc"] == dest]["example"].unique()
        tech = breadth.reindex(mine).sort_values(ascending=False).head(6).index.tolist()
    cred = None
    if w.edu_dist is not None and dest in w.edu_dist.index:
        e = w.edu_dist.loc[dest].sort_values(ascending=False)
        cred = [(k, float(v)) for k, v in e.head(2).items()]
    return {"days_90": first[["element", "current", "target", "gap"]], "year_1": later[["element", "current", "target", "gap"]],
            "practice_tasks": tasks, "technologies": tech, "credentials_reported": cred}
