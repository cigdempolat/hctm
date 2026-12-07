"""The four clocks: Monte Carlo projections to 2035.

  intelligence  50% task horizon of frontier AI agents (METR metric), in hours
  economic      cost of a fixed level of AI capability, relative to today
  physical      global industrial robot stock; humanoid inflection year
  societal      breadth (% of US adults using gen AI) and depth (% of work hours AI-assisted)

Every draw picks one scenario (slow / base / fast) with the dashboard's starting odds, so
results can be read overall or per scenario. Units: time is decimal years.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

SCENARIOS = ("slow", "base", "fast")
DEFAULT_WEIGHTS = {"slow": 0.25, "base": 0.50, "fast": 0.25}


@dataclass
class MCConfig:
    n: int = 20000
    t0: float = 2026.92          # December 2026
    horizon_end: float = 2035.0
    seed: int = 42
    weights: dict | None = None


def _grid(cfg: MCConfig) -> np.ndarray:
    return np.round(np.arange(cfg.t0, cfg.horizon_end + 1e-9, 1 / 12), 4)


def first_crossing(t: np.ndarray, paths: np.ndarray, level: float) -> np.ndarray:
    """Year each path first reaches `level` (NaN if never within the grid)."""
    hit = paths >= level
    idx = hit.argmax(axis=1)
    out = t[idx].astype(float)
    out[~hit.any(axis=1)] = np.nan
    return out


def draw_scenarios(cfg: MCConfig, rng) -> np.ndarray:
    w = cfg.weights or DEFAULT_WEIGHTS
    p = np.array([w[s] for s in SCENARIOS], float)
    return rng.choice(np.array(SCENARIOS), size=cfg.n, p=p / p.sum())


# ---------------------------------------------------------------- intelligence
def intelligence(cfg: MCConfig, rng, scen, log2_h0_min: float, doubling_samples, params, level_sd: float = 0.5) -> np.ndarray:
    """log2 horizon (minutes) paths. Doubling time d(t) = d0 * m^(t - t0)."""
    t = _grid(cfg)
    tau = t - cfg.t0
    d0 = rng.choice(np.asarray(doubling_samples, float), cfg.n)
    drift = params["doubling_time_drift_per_year"]
    m = np.empty(cfg.n)
    for s in SCENARIOS:
        lo, hi = drift[s]
        k = scen == s
        m[k] = np.exp(rng.uniform(np.log(lo), np.log(hi), k.sum()))
    start = log2_h0_min + rng.normal(0, level_sd, cfg.n)  # uncertainty in today's level, in doublings
    lnm = np.log(m)[:, None]
    with np.errstate(divide="ignore", invalid="ignore"):
        integral = np.where(np.abs(lnm) < 1e-9, tau[None, :], (1 - np.exp(-lnm * tau[None, :])) / lnm)
    return start[:, None] + (12.0 / d0)[:, None] * integral


# ---------------------------------------------------------------- economic
def economic(cfg: MCConfig, rng, scen, params) -> np.ndarray:
    """log10 of the cost drop factor (today's cost / cost at t). Decline rate halves every h years."""
    t = _grid(cfg)
    tau = t - cfg.t0
    med = params["cost_decline_per_year_median"]
    lo = params["cost_decline_per_year_range"][0]
    sd = np.log(med / lo) / 1.645
    r0 = np.exp(rng.normal(np.log(med), sd, cfg.n))
    h0 = params["rate_halving_years"]
    h = rng.uniform(0.75 * h0, 2.0 * h0, cfg.n)
    h = np.where(scen == "slow", h * 0.75, np.where(scen == "fast", h * 1.5, h))
    ln2 = np.log(2)
    total_ln = np.log(r0)[:, None] * (h / ln2)[:, None] * (1 - np.exp(-ln2 * tau[None, :] / h[:, None]))
    return total_ln / np.log(10)


# ---------------------------------------------------------------- physical
def physical(cfg: MCConfig, rng, scen, params) -> tuple[pd.DataFrame, np.ndarray]:
    """Annual industrial robot stock paths (2025..2035) and humanoid inflection years."""
    years = np.arange(2025, int(cfg.horizon_end) + 1)
    inst25 = params["ifr_installations"][2025]
    f = params["ifr_forecast"]
    g_mid = (f[2029] / inst25) ** (1 / 4) - 1
    g = rng.normal(g_mid, 0.03, cfg.n) + np.where(scen == "slow", -0.03, np.where(scen == "fast", 0.03, 0.0))
    life = rng.uniform(*params["robot_service_life_years"], cfg.n)
    stock = np.empty((cfg.n, len(years)))
    stock[:, 0] = params["ifr_stock_2025"]
    inst = np.full(cfg.n, float(inst25))
    for i in range(1, len(years)):
        inst = inst * (1 + g)
        stock[:, i] = stock[:, i - 1] * (1 - 1 / life) + inst
    hm = params["humanoid"]["inflection_year"]
    infl = rng.triangular(hm["low"], hm["mode"], hm["high"], cfg.n)
    infl = infl + np.where(scen == "slow", 1.5, np.where(scen == "fast", -1.5, 0.0))
    return pd.DataFrame(stock, columns=years), infl


# ---------------------------------------------------------------- societal
def _logistic(t, K, t50, D):
    r = np.log(81) / D
    return K / (1 + np.exp(-r * (t - t50)))


def fit_adoption_posterior(t_obs, y_obs, rng, n_prior: int, K_range, t50_range, D_median, D_pi90,
                           noise_sd: float) -> pd.DataFrame:
    """Bayesian logistic fit by importance sampling.
    Prior on diffusion time D (10%->90% of ceiling) comes from Step 2's historical trend."""
    sd = np.log(D_pi90[1] / D_median) / 1.645
    K = rng.uniform(*K_range, n_prior)
    t50 = rng.uniform(*t50_range, n_prior)
    D = np.exp(rng.normal(np.log(D_median), sd, n_prior))
    pred = _logistic(np.asarray(t_obs)[None, :], K[:, None], t50[:, None], D[:, None])
    ll = -0.5 * np.sum(((np.asarray(y_obs)[None, :] - pred) / noise_sd) ** 2, axis=1)
    w = np.exp(ll - ll.max())
    w /= w.sum()
    ess = 1.0 / np.sum(w ** 2)
    post = pd.DataFrame({"K": K, "t50": t50, "D": D, "w": w})
    post.attrs["ess"] = float(ess)
    return post


def societal(cfg: MCConfig, rng, snapshot: pd.DataFrame, D_median: float, D_pi90) -> dict:
    s = snapshot.copy()
    s["t"] = pd.to_datetime(s["date"]).dt.year + (pd.to_datetime(s["date"]).dt.month - 1) / 12 + 1.5 / 12
    out = {}
    specs = {
        "breadth": ("adoption_all_pct", (55, 100), (2018, 2032), 1.5),
        "depth": ("work_hours_assisted_pct", (8, 90), (2024, 2060), 0.5),
    }
    t = _grid(cfg)
    for name, (col, Kr, tr, noise) in specs.items():
        d = s.dropna(subset=[col])
        post = fit_adoption_posterior(d["t"].to_numpy(), d[col].to_numpy(), rng, 200_000, Kr, tr, D_median, D_pi90, noise)
        idx = rng.choice(len(post), cfg.n, p=post["w"].to_numpy())
        p = post.iloc[idx].reset_index(drop=True)
        paths = _logistic(t[None, :], p["K"].to_numpy()[:, None], p["t50"].to_numpy()[:, None], p["D"].to_numpy()[:, None])
        out[name] = {"paths": paths, "posterior": p, "ess": post.attrs["ess"]}
    return out


# ---------------------------------------------------------------- summary helpers
def fan(t: np.ndarray, paths: np.ndarray, qs=(0.1, 0.5, 0.9)) -> pd.DataFrame:
    q = np.nanquantile(paths, qs, axis=0)
    return pd.DataFrame({"t": t} | {f"p{int(x * 100)}": q[i] for i, x in enumerate(qs)})


MIXTURE = "mixture_assumed_weights"


def milestone_summary(name: str, years: np.ndarray, scen: np.ndarray, by: float = 2030.999) -> list[dict]:
    """Milestone timing per scenario. Paths that never reach the milestone by the end of the grid are
    right-censored: they count as 'later than the horizon' in quantiles (audit M7). Probabilities are
    conditional on each scenario; the mixture row uses the assumed scenario weights and is
    illustrative only (audit C3)."""
    rows = []
    for s in SCENARIOS + (MIXTURE,):
        y = years if s == MIXTURE else years[scen == s]
        reached = ~np.isnan(y)
        # unreached paths count as "later than 2035" so the median isn't biased toward early years
        ys = np.sort(np.where(reached, y, np.inf))
        q = [ys[max(int(np.ceil(p * len(ys))) - 1, 0)] if len(ys) else np.inf for p in (0.1, 0.5, 0.9)]
        q = [np.nan if np.isinf(v) else float(v) for v in q]
        rows.append({"milestone": name, "scenario": s, "p10": q[0], "median": q[1], "p90": q[2],
                     "prob_by_2030": float(np.mean(np.nan_to_num(y, nan=9e9) <= by)),
                     "prob_by_2035": float(np.mean(reached)),
                     **{f"prob_by_{yr}": float(np.mean(np.nan_to_num(y, nan=9e9) <= yr + 0.999)) for yr in range(2027, 2036)}})
    return rows
