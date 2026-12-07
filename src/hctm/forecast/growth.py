"""Competing growth models for a capability series, combined by rolling-origin validation (Phase 2.1-2.2).

Target: z(t) = log2(50% time horizon in minutes) of frontier AI models against release date t (decimal years).
Every model returns predictive SAMPLES of z at future dates, so they can be scored with CRPS.

  exponential   z = a + b t                                  (constant doubling time)
  piecewise     z = a + b t + c max(0, t - tau)              (doubling time changes once, at tau)
  logistic      z = L / (1 + exp(-k (t - m))) + c            (growth that saturates in log space)
  gompertz      z = c + L exp(-exp(-k (t - m)))              (asymmetric saturation)
  random_walk   z(t+h) = z(t) + mu h + sigma sqrt(h) e        (stochastic; drift per year from data)

Parameter uncertainty: residual bootstrap (refit on resampled residuals) plus observation noise.
Units: t in years, z in doublings (log2 minutes).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import curve_fit

MODELS = ("exponential", "piecewise", "logistic", "gompertz", "random_walk")


def _lin(t, a, b):
    return a + b * t


def _logistic(t, L, k, m, c):
    return L / (1 + np.exp(-k * (t - m))) + c


def _gompertz(t, L, k, m, c):
    return c + L * np.exp(-np.exp(-k * (t - m)))


@dataclass
class Fitted:
    name: str
    predict_fn: object
    params: np.ndarray
    resid_sd: float
    t: np.ndarray
    z: np.ndarray


def _fit_curve(name, t, z):
    tc = t - 2020.0
    if name == "exponential":
        p = np.polyfit(tc, z, 1)[::-1]
        return (lambda x, p=p: _lin(x - 2020.0, *p)), p
    if name == "piecewise":
        best = None
        for tau in np.linspace(tc.min() + 1.0, tc.max() - 0.5, 25):
            X = np.column_stack([np.ones_like(tc), tc, np.maximum(0, tc - tau)])
            coef, *_ = np.linalg.lstsq(X, z, rcond=None)
            sse = float(np.sum((X @ coef - z) ** 2))
            if best is None or sse < best[0]:
                best = (sse, tau, coef)
        _, tau, coef = best

        def f(x, tau=tau, coef=coef):
            xc = np.asarray(x, float) - 2020.0
            return coef[0] + coef[1] * xc + coef[2] * np.maximum(0, xc - tau)
        return f, np.r_[coef, tau]
    fn = _logistic if name == "logistic" else _gompertz
    span = z.max() - z.min()
    p0 = [span * 2, 1.0, tc.max(), z.min()]
    lo = [span * 0.5, 0.05, tc.min(), z.min() - 10]
    hi = [span * 20, 5.0, tc.max() + 15, z.min() + 5]
    try:
        p, _ = curve_fit(fn, tc, z, p0=p0, bounds=(lo, hi), maxfev=20000)
    except (RuntimeError, ValueError):
        p = np.polyfit(tc, z, 1)[::-1]
        return (lambda x, p=p: _lin(np.asarray(x, float) - 2020.0, *p)), p
    return (lambda x, p=p, fn=fn: fn(np.asarray(x, float) - 2020.0, *p)), p


def fit(name: str, t: np.ndarray, z: np.ndarray) -> Fitted:
    t, z = np.asarray(t, float), np.asarray(z, float)
    o = np.argsort(t)
    t, z = t[o], z[o]
    if name == "random_walk":
        dt = np.diff(t)
        ok = dt > 1e-3
        rate = np.diff(z)[ok] / dt[ok]
        mu = float(np.sum(np.diff(z)[ok]) / np.sum(dt[ok]))
        sigma = float(np.std((np.diff(z)[ok] - mu * dt[ok]) / np.sqrt(dt[ok]), ddof=1)) if ok.sum() > 2 else 1.0
        return Fitted(name, None, np.array([mu, sigma, float(np.max(z[-3:])) if len(z) >= 3 else z[-1], t[-1]]),
                      sigma, t, z)
    f, p = _fit_curve(name, t, z)
    resid = z - f(t)
    k = len(p)
    sd = float(np.sqrt(np.sum(resid ** 2) / max(len(z) - k, 1)))
    return Fitted(name, f, p, sd, t, z)


def predict_samples(m: Fitted, t_new: np.ndarray, n: int = 1000, rng=None) -> np.ndarray:
    """(n, len(t_new)) predictive samples of z. Residual bootstrap for parameter uncertainty + noise."""
    rng = rng or np.random.default_rng(0)
    t_new = np.atleast_1d(np.asarray(t_new, float))
    if m.name == "random_walk":
        mu, sigma, z_last, t_last = m.params
        # frontier level: best of the last few models; random walk from there
        h = np.maximum(t_new - t_last, 0)
        mus = rng.normal(mu, sigma / np.sqrt(max(t_last - m.t[0], 0.5)), (n, 1))
        return z_last + mus * h[None, :] + rng.normal(0, 1, (n, len(t_new))) * sigma * np.sqrt(h)[None, :]
    base = m.predict_fn(m.t)
    resid = m.z - base
    out = np.empty((n, len(t_new)))
    n_boot = min(n, 200)
    reps = int(np.ceil(n / n_boot))
    k = 0
    for _ in range(n_boot):
        z_b = base + rng.choice(resid, len(resid), replace=True)
        try:
            mb = fit(m.name, m.t, z_b)
            mean = mb.predict_fn(t_new)
        except Exception:  # noqa: BLE001 - fall back to the original fit
            mean = m.predict_fn(t_new)
        for _ in range(reps):
            if k < n:
                out[k] = mean + rng.normal(0, m.resid_sd, len(t_new))
                k += 1
    return out


def frontier(t: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Keep models that set a new record when released (the frontier)."""
    o = np.argsort(t)
    t, z = np.asarray(t, float)[o], np.asarray(z, float)[o]
    keep, best = [], -np.inf
    for i, v in enumerate(z):
        if v > best:
            keep.append(i)
            best = v
    return t[keep], z[keep]


def rolling_origin(t: np.ndarray, z: np.ndarray, min_train: int = 6, horizon_years: float = 1.0,
                   n: int = 400, models=MODELS, seed: int = 0):
    """Expanding-window evaluation: at each origin, fit on models released up to the origin and forecast the
    next models released within `horizon_years`. Returns per-forecast CRPS, PIT and absolute error."""
    from hctm.validation.metrics import crps_sample, pit
    rng = np.random.default_rng(seed)
    o = np.argsort(t)
    t, z = np.asarray(t, float)[o], np.asarray(z, float)[o]
    rows = []
    for i in range(min_train, len(t)):
        origin = t[i - 1]
        tr = slice(0, i)
        test = (t > origin) & (t <= origin + horizon_years)
        if not test.any():
            continue
        for name in models:
            try:
                m = fit(name, t[tr], z[tr])
                S = predict_samples(m, t[test], n=n, rng=rng)
            except Exception:  # noqa: BLE001
                continue
            for j, (tt, zz) in enumerate(zip(t[test], z[test])):
                s = S[:, j]
                rows.append({"origin": origin, "target_t": tt, "model": name, "actual": zz,
                             "median": float(np.median(s)), "p10": float(np.quantile(s, 0.1)),
                             "p90": float(np.quantile(s, 0.9)), "crps": crps_sample(s, zz), "pit": pit(s, zz),
                             "abs_error": abs(float(np.median(s)) - zz)})
    return rows


def ensemble_weights(scores, temperature: float = 1.0) -> dict:
    """Weights from mean rolling-origin CRPS: w_m ∝ exp(-mean_CRPS_m / temperature), normalized.
    (A softmax on skill; temperature in doublings. Documented choice, tested in the report.)"""
    import pandas as pd
    d = pd.DataFrame(scores).groupby("model")["crps"].mean()
    w = np.exp(-(d - d.min()) / temperature)
    return (w / w.sum()).to_dict()


def ensemble_samples(t: np.ndarray, z: np.ndarray, t_new: np.ndarray, weights: dict, n: int = 4000, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    names = list(weights)
    counts = rng.multinomial(n, [weights[k] for k in names])
    parts = []
    for name, c in zip(names, counts):
        if c == 0:
            continue
        parts.append(predict_samples(fit(name, t, z), t_new, n=int(c), rng=rng))
    return np.vstack(parts)


def rolling_origin_ensemble(t: np.ndarray, z: np.ndarray, min_train: int = 6, horizon_years: float = 1.0,
                            n: int = 400, models=MODELS, seed: int = 0, warmup_scores: int = 3):
    """Evaluate the ENSEMBLE honestly: at each origin, weights come only from forecasts already scored by then
    (targets released on or before the origin). Until enough past scores exist, weights are equal."""
    from hctm.validation.metrics import crps_sample, pit
    rng = np.random.default_rng(seed)
    o = np.argsort(t)
    t, z = np.asarray(t, float)[o], np.asarray(z, float)[o]
    past: list[dict] = []
    rows = []
    for i in range(min_train, len(t)):
        origin = t[i - 1]
        test = (t > origin) & (t <= origin + horizon_years)
        if not test.any():
            continue
        scored = [r for r in past if r["target_t"] <= origin]
        if len({r["origin"] for r in scored}) >= warmup_scores:
            w = ensemble_weights(scored)
        else:
            w = {m: 1 / len(models) for m in models}
        S = ensemble_samples(t[:i], z[:i], t[test], w, n=n, seed=int(rng.integers(1e9)))
        for j, (tt, zz) in enumerate(zip(t[test], z[test])):
            s = S[:, j]
            rows.append({"origin": origin, "target_t": tt, "model": "ensemble", "actual": zz,
                         "median": float(np.median(s)), "p10": float(np.quantile(s, 0.1)), "p90": float(np.quantile(s, 0.9)),
                         "crps": crps_sample(s, zz), "pit": pit(s, zz), "abs_error": abs(float(np.median(s)) - zz)})
        # score each single model at this origin, for use in later weights
        for name in models:
            try:
                Sm = predict_samples(fit(name, t[:i], z[:i]), t[test], n=200, rng=rng)
            except Exception:  # noqa: BLE001
                continue
            for j, (tt, zz) in enumerate(zip(t[test], z[test])):
                past.append({"origin": origin, "target_t": tt, "model": name, "crps": crps_sample(Sm[:, j], zz)})
    return rows
