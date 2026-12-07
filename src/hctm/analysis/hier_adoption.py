"""Hierarchical Bayesian technology adoption model (Phase 2.4-2.6).

For technology i (US households) with observed shares y_ij (%) at years t_ij:

    y_ij ~ StudentT(nu=4, mu = K_i / (1 + exp(-r_i (t_ij - t0_i))), sigma)
    K_i      = 100 * logistic(kappa_i),        kappa_i ~ Normal(mu_kappa, sd_kappa)        ceiling
    log r_i  = alpha_f(i) + beta * (t0_i - 1950)/50 + eps_i,  eps_i ~ Normal(0, sd_r)    speed
    alpha_f  ~ Normal(mu_alpha, tau_alpha)                                              family effect
    t0_i     ~ Normal(first_year_i + 15, 25)                                            midpoint

Units: y in %, t in years, r per year. Diffusion time 10->90% of the ceiling D_i = ln(81) / r_i.

Why hierarchical: technologies in the same family (appliances, media, computing, ...) share a speed
effect; a new technology borrows strength from its family, or from the population if its family is new.
Every household technology is included, including ones that never got far (podcasting, e-readers),
so the model is not trained only on successes (audit H1). Unreached milestones are not dropped: the
model is fitted to the curves themselves, and milestone dates come from the posterior (censoring).

Country-level factors from the brief are NOT included: the available long-run adoption data is US-only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LN81 = np.log(81.0)


def prepare(adoption: pd.DataFrame, value_col: str, tech_map: dict, max_year: float | None = None) -> pd.DataFrame:
    d = adoption.copy()
    if max_year is not None:
        d = d[d["Year"] <= max_year]
    keep = [t for t, m in tech_map.items() if (m or {}).get("scope") == "household"]
    d = d[d["Entity"].isin(keep)].dropna(subset=[value_col])
    # need at least 3 observations to inform a curve
    n = d.groupby("Entity")["Year"].transform("size")
    d = d[n >= 3].copy()
    d["family"] = d["Entity"].map(lambda e: tech_map[e].get("group") or "other")
    d = d.rename(columns={value_col: "share"})
    return d[["Entity", "family", "Year", "share"]].reset_index(drop=True)


def fit(d: pd.DataFrame, draws: int = 800, tune: int = 800, chains: int = 2, seed: int = 1, progressbar: bool = False):
    import pymc as pm

    techs = sorted(d["Entity"].unique())
    fams = sorted(d["family"].unique())
    ti = d["Entity"].map({t: i for i, t in enumerate(techs)}).to_numpy()
    fam_of_tech = np.array([fams.index(d.loc[d["Entity"] == t, "family"].iloc[0]) for t in techs])
    first = d.groupby("Entity")["Year"].min().reindex(techs).to_numpy(float)
    with pm.Model() as model:
        mu_kappa = pm.Normal("mu_kappa", 2.0, 1.5)
        sd_kappa = pm.HalfNormal("sd_kappa", 1.5)
        kappa = pm.Normal("kappa", mu_kappa, sd_kappa, shape=len(techs))
        K = pm.Deterministic("K", 100 * pm.math.sigmoid(kappa))
        mu_alpha = pm.Normal("mu_alpha", np.log(0.2), 1.0)
        tau_alpha = pm.HalfNormal("tau_alpha", 0.5)
        alpha = pm.Normal("alpha", mu_alpha, tau_alpha, shape=len(fams))
        beta = pm.Normal("beta", 0.0, 1.0)
        sd_r = pm.HalfNormal("sd_r", 0.5)
        t0 = pm.Normal("t0", first + 15, 25, shape=len(techs))
        eps = pm.Normal("eps", 0, 1, shape=len(techs))
        log_r = alpha[fam_of_tech] + beta * (t0 - 1950) / 50 + sd_r * eps
        r = pm.Deterministic("r", pm.math.exp(log_r))
        pm.Deterministic("D", LN81 / r)
        mu = K[ti] / (1 + pm.math.exp(-r[ti] * (d["Year"].to_numpy(float) - t0[ti])))
        sigma = pm.HalfNormal("sigma", 5.0)
        pm.StudentT("y", nu=4, mu=mu, sigma=sigma, observed=d["share"].to_numpy(float))
        idata = pm.sample(draws=draws, tune=tune, chains=chains, random_seed=seed, target_accept=0.95,
                          progressbar=progressbar, compute_convergence_checks=False)
    return {"idata": idata, "techs": techs, "families": fams, "fam_of_tech": fam_of_tech}


def _post(fitres, name):
    v = fitres["idata"].posterior[name].values
    return v.reshape(-1, *v.shape[2:])


def summary(fitres) -> pd.DataFrame:
    K, D, t0 = _post(fitres, "K"), _post(fitres, "D"), _post(fitres, "t0")
    rows = []
    for i, t in enumerate(fitres["techs"]):
        rows.append({"technology": t, "family": fitres["families"][fitres["fam_of_tech"][i]],
                     "K_median": float(np.median(K[:, i])), "D_median": float(np.median(D[:, i])),
                     "D_p10": float(np.quantile(D[:, i], 0.1)), "D_p90": float(np.quantile(D[:, i], 0.9)),
                     "t0_median": float(np.median(t0[:, i]))})
    return pd.DataFrame(rows)


def diagnostics(fitres) -> dict:
    import arviz as az
    s = az.summary(fitres["idata"], var_names=["mu_alpha", "tau_alpha", "beta", "sd_r", "mu_kappa", "sd_kappa", "sigma"])
    return {"max_rhat": float(s["r_hat"].max()), "min_ess_bulk": float(s["ess_bulk"].min()),
            "divergences": int(fitres["idata"].sample_stats["diverging"].values.sum())}


def new_technology_D(fitres, t0_new: float, family: str | None = None, n: int = 4000, seed: int = 0) -> np.ndarray:
    """Posterior predictive diffusion time (10->90%) for a NEW technology with midpoint t0_new.
    If its family is in the data, use that family's effect; otherwise draw a new family from the population."""
    rng = np.random.default_rng(seed)
    mu_a, tau_a = _post(fitres, "mu_alpha"), _post(fitres, "tau_alpha")
    beta, sd_r = _post(fitres, "beta"), _post(fitres, "sd_r")
    idx = rng.integers(0, len(beta), n)
    if family is not None and family in fitres["families"]:
        a = _post(fitres, "alpha")[idx, fitres["families"].index(family)]
    else:
        a = rng.normal(mu_a[idx], tau_a[idx])
    log_r = a + beta[idx] * (t0_new - 1950) / 50 + rng.normal(0, sd_r[idx])
    return LN81 / np.exp(log_r)


def predict_share(fitres, tech: str, years, n: int = 2000, seed: int = 0) -> np.ndarray:
    """Posterior predictive shares (n, len(years)) for a technology in the fit, with observation noise."""
    rng = np.random.default_rng(seed)
    i = fitres["techs"].index(tech)
    K, r, t0, sig = _post(fitres, "K")[:, i], _post(fitres, "r")[:, i], _post(fitres, "t0")[:, i], _post(fitres, "sigma")
    idx = rng.integers(0, len(K), n)
    yrs = np.asarray(years, float)
    mu = K[idx, None] / (1 + np.exp(-r[idx, None] * (yrs[None, :] - t0[idx, None])))
    noise = sig[idx, None] * rng.standard_t(4, size=(n, len(yrs)))
    return np.clip(mu + noise, 0, 100)
