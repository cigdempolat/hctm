"""Future Human Needs Prediction Engine.

Channels (each traceable to an established framework; see data/catalog/human_needs.yaml):
  1 time saving       adopters save a share of time in a home-production activity (H range)          [Becker 1965]
  2 reallocation      freed hours are re-spent across discretionary activities: proportional (X) or by
                      leisure Engel elasticities (L, unvalidated until transcribed)                    [Aguiar et al. 2021]
  3 complementarity   spending on a domain's goods moves with time in the domain: s1 = s0 * (t1/t0)^psi (X)
  4 substitution      adopters replace a share of purchased domain services with AI (H) - negative demand
  5 budget            total household spending is fixed: savings from substitution are re-spent in PCE proportions
                      (minus a saved share, X); extra pull from complementarity is financed proportionally
  6 production        dPCE by sector -> output via the Leontief inverse -> jobs via 2025 jobs per $M
                      (labor_v3.activity), -> occupations via the 2025 staffing pattern
Population-average day = adoption * adopter day + (1 - adoption) * baseline day. Results are conditional
simulations over the stated ranges, not forecasts; the AI value chain and new-product demand are in Phase 8.1
(activity.py) and are not added here, to avoid double counting.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def adopter_day(base: pd.Series, savings: dict[str, float], weights: pd.Series | None = None) -> pd.Series:
    """Cut each activity by its saving share; re-spend the freed hours over discretionary activities.
    weights: optional per-activity multipliers (leisure Engel elasticities); default proportional to base."""
    d = base.copy()
    freed = 0.0
    for act, s in savings.items():
        cut = d[act] * s
        d[act] -= cut
        freed += cut
    disc = [a for a in d.index if a not in ("personal_care", "work")]
    w = d[disc] * (weights.reindex(disc).fillna(1.0) if weights is not None else 1.0)
    d[disc] += freed * w / w.sum()
    assert abs(d.sum() - base.sum()) < 1e-9
    return d


def population_day(base: pd.Series, adopter: pd.Series, adoption: float) -> pd.Series:
    return adoption * adopter + (1 - adoption) * base


def domain_spending(pce_sector: pd.Series, domains: dict) -> pd.DataFrame:
    """Domain x sector 2025 spending ($M): mapping weight = share of the sector's PCE serving the domain (X).
    Shares claimed by all domains in one sector must not exceed 1."""
    M = pd.DataFrame(0.0, index=list(domains), columns=pce_sector.index)
    for k, v in domains.items():
        for s, w in v["sectors"].items():
            if s in M.columns:
                M.loc[k, s] = w
    assert (M.sum(axis=0) <= 1 + 1e-9).all(), "domain shares of a sector exceed 1"
    return M * pce_sector


def budget_close(dc: np.ndarray, pce_sector: pd.Series, saved_share: float) -> np.ndarray:
    """Fixed household budget: a net saving (dc sums < 0) is re-spent in PCE proportions except `saved_share`;
    a net extra pull (dc sums > 0) is financed by proportional cuts elsewhere."""
    w = (pce_sector / pce_sector.sum()).to_numpy()
    tot = dc.sum()
    return dc + (-tot) * (1 - saved_share) * w if tot < 0 else dc - tot * w


def demand_shift(spend: pd.DataFrame, base: pd.Series, new: pd.Series, domains: dict, draw: dict, adoption: float) -> pd.DataFrame:
    """Change in domain x sector spending ($M) from complementarity and substitution."""
    out = spend * 0.0
    for k, v in domains.items():
        t0, t1 = base[v["atus"]], new[v["atus"]]
        ratio = t1 / t0 if t0 > 0 else 1.0
        comp = ratio ** draw[k]["psi"] - 1.0
        sub = -adoption * draw[k]["substitution"]
        out.loc[k] = spend.loc[k] * ((1 + comp) * (1 + sub) - 1)
    return out


def sample(domains: dict, rng: np.random.Generator) -> dict:
    return {k: {p: float(rng.uniform(*v[p])) for p in ("time_saving", "psi", "substitution")} for k, v in domains.items()}


def simulate(base: pd.Series, pce_sector: pd.Series, domains: dict, adoption_range, Ls: np.ndarray, intensity: np.ndarray,
             n: int = 500, seed: int = 0, weights: pd.Series | None = None, saved_range=(0.0, 0.1)) -> dict:
    """Monte Carlo over the ranges. Returns per-draw domain spending change, sector spending change, jobs by sector."""
    rng = np.random.default_rng(seed)
    spend = domain_spending(pce_sector, domains)
    dom, sec, jobs, hours, direct_l = [], [], [], [], []
    for _ in range(n):
        draw = sample(domains, rng)
        a = float(rng.uniform(*adoption_range))
        sav = {v["atus"]: draw[k]["time_saving"] for k, v in domains.items() if draw[k]["time_saving"] > 0}
        new = population_day(base, adopter_day(base, sav, weights), a)
        ds = demand_shift(spend, base, new, domains, draw, a)
        direct = ds.sum(axis=0).to_numpy()
        dc = budget_close(direct, pce_sector, float(rng.uniform(*saved_range)))
        dx = Ls @ dc
        dom.append(ds.sum(axis=1))
        sec.append(pd.Series(dc, index=pce_sector.index))
        direct_l.append(pd.Series(direct, index=pce_sector.index))
        jobs.append(pd.Series(dx * intensity, index=pce_sector.index))
        hours.append(new - base)
    return {"domain": pd.DataFrame(dom), "sector": pd.DataFrame(sec), "jobs": pd.DataFrame(jobs),
            "hours": pd.DataFrame(hours), "spend0": spend,
            "direct": pd.DataFrame(direct_l)}


def summarize(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"p5": df.quantile(0.05), "median": df.median(), "p95": df.quantile(0.95)})
