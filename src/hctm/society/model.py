"""Agent-based household and business simulation, 2026-2035.

Agents: N working-age households, each with an occupation (drawn from US employment), a wage, and
wealth (matched to the Fed's wealth distribution). Businesses are represented by occupations: each
year AI (and later robots) cut the hours an occupation needs (Step 4), firms lay off accordingly,
and the cost savings are split between consumers (lower prices) and owners (profits).

Each household's real income = (wages + capital income + transfers) / its own price index, where
prices of AI-exposed services and robot-made goods fall while scarce goods (housing, energy) rise.

Vectorized with numpy rather than an agent framework: same agent logic, much faster, no extra
dependency.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

POLICIES = ("status_quo", "ubi", "shorter_week", "citizen_fund", "retraining")
CATS = ("shelter", "food", "energy", "medical", "goods", "services")
FUND_RETURN = 0.05


@dataclass
class Economy:
    """Fixed inputs shared by all runs."""
    occ: pd.DataFrame                 # soc, major_group, employment, median_wage
    years: np.ndarray                 # e.g. 2026..2035
    ai_saving: dict                   # scenario -> (n_years, n_occ) hours-saved share
    params: dict


@dataclass
class Population:
    occ_idx: np.ndarray
    wage0: np.ndarray
    wealth0: np.ndarray
    income_q: np.ndarray              # baseline income quintile (1..5)
    basket: np.ndarray                # (N, 6) spending shares
    extras: dict = field(default_factory=dict)


def wealth_from_shares(rng, n: int, shares: dict, wage_rank: np.ndarray, rho: float) -> np.ndarray:
    """Wealth values whose group shares match the published distribution, rank-correlated with wages."""
    z = rho * _norm_scores(wage_rank) + np.sqrt(1 - rho ** 2) * rng.standard_normal(n)
    order = np.argsort(np.argsort(z)) / (n - 1)  # wealth percentile in [0,1]
    w = np.empty(n)
    groups = [(0.0, 0.5, shares["bottom_50"]), (0.5, 0.9, shares["p50_p90"]),
              (0.9, 0.99, shares["p90_p99"]), (0.99, 1.0001, shares["top_1"])]
    for lo, hi, sh in groups:
        k = (order >= lo) & (order < hi)
        u = (order[k] - lo) / (min(hi, 1.0) - lo)       # position inside the group, 0..1
        if lo == 0.0:
            raw = 0.02 + 1.98 * u                       # near zero up to twice the group average
        elif lo >= 0.99:
            raw = (1 - np.minimum(u, 0.999)) ** -0.6    # heavy (Pareto-like) tail at the very top
        else:
            raw = 0.5 + u                               # increasing within the group
        w[k] = raw / raw.sum() * sh
    return w  # shares of total wealth; scaled to dollars later


def _norm_scores(rank01: np.ndarray) -> np.ndarray:
    from scipy.stats import norm
    return norm.ppf(np.clip(rank01, 1e-4, 1 - 1e-4))


def make_population(econ: Economy, n: int, rng) -> Population:
    o = econ.occ
    p = o["employment"].to_numpy(float)
    idx = rng.choice(len(o), n, p=p / p.sum())
    wage = o["median_wage"].to_numpy(float)[idx] * np.exp(rng.normal(0, 0.3, n))
    rank = np.argsort(np.argsort(wage)) / (n - 1)
    P = econ.params
    wshare = wealth_from_shares(rng, n, P["wealth_shares"], rank, P["wealth_wage_correlation"])
    # scale wealth so capital income (5% return) matches the capital share of income
    lab = P["labor_share_of_income"]["value"]
    cap_income_total = wage.sum() * (1 - lab) / lab
    wealth = wshare * cap_income_total / FUND_RETURN
    income0 = wage + FUND_RETURN * wealth
    q = np.minimum((np.argsort(np.argsort(income0)) / n * 5).astype(int) + 1, 5)
    base = np.array([P["basket_average"][c] for c in CATS], float)
    s1 = np.array([P["basket_shift_q1"].get(c, 0.0) for c in CATS])
    s5 = np.array([P["basket_shift_q5"].get(c, 0.0) for c in CATS])
    frac = (q - 1) / 4.0
    basket = base[None, :] + (1 - frac)[:, None] * s1[None, :] + frac[:, None] * s5[None, :]
    basket = basket / basket.sum(axis=1, keepdims=True)
    return Population(idx, wage, wealth, q, basket)


def gini(x: np.ndarray) -> float:
    x = np.sort(np.clip(x, 0, None))
    n = len(x)
    if n == 0 or x.sum() == 0:
        return 0.0
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def run_one(econ: Economy, pop: Population, scenario: str, policy: str, rng, draw: dict | None = None) -> dict:
    """Simulate one path. Returns yearly aggregates and the final household real incomes."""
    P = econ.params
    o = econ.occ
    years = econ.years
    ny, n = len(years), len(pop.wage0)
    d = draw or {}
    pt = d.get("pass_through", rng.uniform(0.5, 1.0))
    ls_firm = d.get("labor_share_cost", rng.uniform(0.4, 0.7))
    eps = d.get("elasticity")
    if eps is None:
        from hctm.labor.employment import DEFAULT_ELASTICITY, ELASTICITY
        eps = np.array([rng.uniform(*ELASTICITY.get(g, DEFAULT_ELASTICITY)) for g in o["major_group"]])
    h = rng.uniform(*P["reemployment_rate_per_year"][scenario])
    loss = rng.uniform(*P["displaced_worker_earnings_loss"])
    if policy == "retraining":
        h = min(h + 0.2, 0.95)
        loss = loss * 0.6
    ui = P["unemployment_insurance_replacement"]

    # occupation hours saved: AI (Step 4) + robots for physical work
    S_ai = econ.ai_saving[scenario]                       # (ny, n_occ)
    rb = P["robots"]
    phys = o["major_group"].isin(rb["physical_groups"]).to_numpy() * (1 - o["share_exposed"].to_numpy())
    infl = {"slow": 2034.0, "base": 2032.3, "fast": 2030.8}[scenario] + rng.normal(0, 1.0)
    D_r = rng.uniform(*rb["diffusion_years"])
    robot_adopt = 1 / (1 + np.exp(-np.log(81) / D_r * (years - infl)))
    S_rb = robot_adopt[:, None] * (phys * rng.uniform(*rb["max_saving_share"]))[None, :]
    S = np.clip(S_ai + S_rb, 0, 0.9)

    from hctm.labor.employment import employment_ratio
    m = employment_ratio(S, eps[None, :], ls_firm, pt)   # (ny, n_occ) jobs vs no-AI
    m = np.minimum(m, 1.0)  # demand-driven gains go to new hires; nobody is laid off where demand grows
    keep_share = 0.5 if policy == "shorter_week" else 0.0

    employed = np.ones(n, bool)
    wage = pop.wage0.copy()
    prior_wage = pop.wage0.copy()
    hours = np.ones(n)
    unemp_years = np.zeros(n)
    fund = 0.0
    occ = pop.occ_idx
    prices = np.ones(len(CATS))
    out = {k: [] for k in ("unemployment_rate", "labor_share", "gini_income", "price_index", "profit_gain_share",
                           "mean_hours")}
    baseline_wagebill = pop.wage0.sum()
    real_income = None
    snaps = {}
    prev_m = np.ones(m.shape[1])
    shelter_k = rng.uniform(*P["scarcity"]["shelter"])
    energy_x = rng.uniform(*P["scarcity"]["energy_extra_inflation_per_year"][scenario])
    for t in range(ny):
        # layoffs where the occupation needs fewer workers than last year
        drop = np.clip(1 - m[t] / np.maximum(prev_m, 1e-9), 0, 1) * (1 - keep_share)
        hit = employed & (rng.random(n) < drop[occ])
        employed[hit] = False
        prior_wage[hit] = wage[hit]
        unemp_years[hit] = 0
        if keep_share:
            hours = 1 - keep_share * S[t][occ]          # shorter week, same pay
        # re-employment into new work at a pay cut
        back = (~employed) & (~hit) & (rng.random(n) < h)
        employed[back] = True
        wage[back] = prior_wage[back] * (1 - loss)
        unemp_years[~employed] += 1
        prev_m = m[t]

        # cost savings: labor cost no longer paid by firms
        saved_cost = float((pop.wage0 * S[t][occ]).sum())
        if keep_share:
            saved_cost *= (1 - keep_share)               # firms keep paying shortened hours
        consumer_part = pt * saved_cost
        profit_gain = (1 - pt) * saved_cost

        # prices by category
        S_eff = S[t] * (1 - keep_share)                      # savings that actually lower costs

        def chan(groups):
            k = o["major_group"].isin(groups).to_numpy()
            w = o["employment"].to_numpy()[k]
            return float(np.average(S_eff[k], weights=w)) if k.any() else 0.0
        pc = P["price_channels"]
        prices = np.array([
            1.0,                                              # shelter set below
            1 - pt * ls_firm * chan(pc["food"]),
            (1 + energy_x) ** (years[t] - years[0]),
            1 - pt * ls_firm * chan(pc["medical"]),
            1 - pt * ls_firm * chan(pc["goods"]),
            1 - pt * ls_firm * chan(pc["services"]),
        ])

        # incomes
        labor = np.where(employed, wage, 0.0)
        ui_pay = np.where((~employed) & (unemp_years <= 1), ui * prior_wage, 0.0)
        transfer = np.zeros(n)
        if policy == "ubi":
            transfer += 0.5 * profit_gain / n
            profit_gain *= 0.5
        if policy == "retraining":
            profit_gain *= 0.9
        if policy == "citizen_fund":
            fund += 0.5 * profit_gain
            profit_gain *= 0.5
            transfer += FUND_RETURN * fund / n
        cap_income = FUND_RETURN * pop.wealth0 + profit_gain * pop.wealth0 / pop.wealth0.sum()
        nominal = labor + ui_pay + transfer + cap_income
        # scarce housing: price follows aggregate real income growth
        agg_growth = nominal.sum() / (pop.wage0.sum() + FUND_RETURN * pop.wealth0.sum()) - 1
        prices[0] = 1 + shelter_k * max(agg_growth + (consumer_part / (pop.wage0.sum() + 1e-9)), 0)
        pindex = pop.basket @ prices
        real_income = nominal / pindex
        if int(years[t]) in (2030, 2035):
            snaps[int(years[t])] = real_income.copy()
        out["unemployment_rate"].append(float((~employed).mean()))
        out["labor_share"].append(float(labor.sum() / max(labor.sum() + cap_income.sum(), 1e-9)))
        out["gini_income"].append(gini(real_income))
        out["price_index"].append(prices.tolist())
        out["profit_gain_share"].append(float(saved_cost / baseline_wagebill))
        out["mean_hours"].append(float(np.where(employed, hours, 0).sum() / max(employed.sum(), 1)))
    income0 = pop.wage0 + FUND_RETURN * pop.wealth0
    return {"yearly": out, "real_income": real_income, "snapshots": snaps, "income0": income0,
            "employed": employed, "years": years.tolist()}
