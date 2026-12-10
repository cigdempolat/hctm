"""Skill metrics for 68 O*NET elements (35 skills + 33 knowledge areas). All are descriptive or conditional:

demand_2025       employment-weighted importance: sum_o emp_o * w_ok, w = (IM - 1) / 4                    [data]
demand_2030_bls   same with BLS 2025-35 projected employment interpolated to 2030                         [L]
ai_effect_2030    demand with HCTM AI hours saved, sum_o emp_o (1 - S_o) w_ok, relative to the BLS path, per
                  scenario draw (slow/base/fast; S = AI + robots, Phase 8 task-capability layer)          [model]
rel_ai_effect     ai_effect minus the all-element mean in the same draw: does the skill gain or lose weight in
                  the human work that remains? (hours saved are uniform-ish, ~6%; the absolute level depends
                  on macro offsets - reinstatement, demand - modeled in Phase 8, not in this layer)       [model]
robust_share      share of all scenario draws in which the skill's share of remaining human work in 2030
                  exceeds its 2025 share                                                                  [model]
ai_substitution   importance-weighted mean AI hours saved of the occupations using the skill              [model]
complementarity   minus the employment-weighted correlation, across occupations, between importance and
                  AI hours saved (positive = the skill concentrates where AI saves less)                  [model]
wage_premium      employment-weighted correlation of importance with log median wage (OEWS 2025), and a
                  ridge coefficient on all 68 standardized elements (associational, not causal)           [data]
transferability   share of employment in occupations rating the skill important (IM >= 3) and number of
                  SOC major groups (of 22) whose mean importance is >= 3                                   [data]
education_years   employment-weighted post-secondary years (O*NET RL, X mapping) of occupations using the
                  skill at a top-quartile level - the education typically held, not the time to learn it  [data/X]
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV


def wcorr(x: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    mx, my = np.average(x, weights=w), np.average(y, weights=w)
    c = np.average((x - mx) * (y - my), weights=w)
    return float(c / np.sqrt(np.average((x - mx) ** 2, weights=w) * np.average((y - my) ** 2, weights=w)))


def weights(IM: pd.DataFrame) -> pd.DataFrame:
    return ((IM - 1) / 4).clip(0, 1)


def compute(IM: pd.DataFrame, LV: pd.DataFrame, occ: pd.DataFrame, S_draws: dict[str, np.ndarray],
            edu: pd.Series, unified: dict | None = None) -> pd.DataFrame:
    """occ: index soc with columns emp_2025, emp_2035_bls, wage; S_draws: scenario -> (n, n_occ) 2030 hours saved
    aligned to occ.index. unified (V4): {'ai': {scen: (n, n_occ)}, 'no_ai': {...}} jobs ratios vs 2025 from the
    Phase 16 model (unified.api.demand_draws); when given, the AI effect is AI run vs no-AI run of the same draw
    instead of BLS x (1 - S). Occupations missing from the unified model keep the V3 formula."""
    socs = occ.index.intersection(IM.index)
    o = occ.loc[socs]
    W = weights(IM.loc[socs]).fillna(0)
    e25 = o["emp_2025"].to_numpy()
    e30 = e25 * np.sqrt(o["emp_2035_bls"].to_numpy() / e25)
    d25, d30 = W.T @ e25, W.T @ e30
    idx = [occ.index.get_loc(s) for s in socs]
    eff, rel, grow = [], [], []
    sh25 = d25 / d25.sum()
    if unified is not None:   # one entry per unified draw: pair each with an S row (S only feeds fallbacks)
        S_draws = {sc: np.resize(S_draws[sc], (unified["ai"][sc].shape[0], S_draws[sc].shape[1])) for sc in unified["ai"]}
    for scen, S in S_draws.items():
        Ss = S[:, idx]
        for i in range(Ss.shape[0]):
            if unified is not None:
                ra, rn = unified["ai"][scen][i, idx], unified["no_ai"][scen][i, idx]
                miss = np.isnan(ra) | np.isnan(rn)
                ea = np.where(miss, e30 * (1 - Ss[i]), e25 * np.nan_to_num(ra))
                en = np.where(miss, e30, e25 * np.nan_to_num(rn))
                dai, dno = W.T @ ea, W.T @ en
                ef = dai / dno - 1
            else:
                dai = W.T @ (e30 * (1 - Ss[i]))
                ef = dai / d30 - 1
            eff.append(ef)
            rel.append(ef - ef.mean())
            grow.append(dai / dai.sum() > sh25)
    eff, rel, grow = pd.DataFrame(eff), pd.DataFrame(rel), pd.DataFrame(grow)
    S_med = np.median(np.vstack([S[:, idx] for S in S_draws.values()]), axis=0)
    lw = np.log(o["wage"].to_numpy())
    ok = np.isfinite(lw)
    Z = (W - W.mean()) / W.std().replace(0, 1)
    ridge = RidgeCV(alphas=np.logspace(-2, 3, 30)).fit(Z[ok], lw[ok], sample_weight=e25[ok])
    out = pd.DataFrame(index=W.columns)
    out["type"] = ["knowledge" if k.startswith("2.C") else "skill" for k in W.columns]
    out["demand_2025_mjobs"] = d25 / 1e6
    out["demand_growth_bls_2030_pct"] = 100 * (d30 / d25 - 1)
    out["ai_effect_2030_median_pct"] = 100 * eff.median().to_numpy()
    out["ai_effect_2030_p10_pct"] = 100 * eff.quantile(0.1).to_numpy()
    out["ai_effect_2030_p90_pct"] = 100 * eff.quantile(0.9).to_numpy()
    out["rel_ai_effect_median_pp"] = 100 * rel.median().to_numpy()
    out["robust_share"] = grow.mean().to_numpy()
    out["ai_substitution_pct"] = [100 * np.average(S_med, weights=W[k] * e25 + 1e-12) for k in W.columns]
    out["complementarity"] = [-wcorr(W[k].to_numpy(), S_med, e25) for k in W.columns]
    out["wage_corr"] = [wcorr(W[k].to_numpy()[ok], lw[ok], e25[ok]) for k in W.columns]
    out["wage_ridge_coef"] = ridge.coef_
    imp = IM.loc[socs] >= 3
    out["transfer_emp_share"] = [float(e25[imp[k].to_numpy()].sum() / e25.sum()) for k in W.columns]
    maj = pd.Series(socs.str[:2], index=socs)
    gm = IM.loc[socs].groupby(maj.values).apply(lambda g: g.apply(lambda c: np.average(c, weights=o.loc[g.index, "emp_2025"])))
    out["transfer_major_groups"] = (gm >= 3).sum().to_numpy()
    ey = edu.reindex(socs)
    L = LV.loc[socs]
    out["education_years_top_quartile_users"] = [
        float(np.average(ey[(L[k] >= L[k].quantile(0.75)) & ey.notna()], weights=o.loc[(L[k] >= L[k].quantile(0.75)) & ey.notna(), "emp_2025"]))
        for k in W.columns]
    return out


def rank_summary(m: pd.DataFrame) -> pd.DataFrame:
    """Descriptive 'durable value' ranking: equal-weight percentile ranks of robustness, AI effect, wage premium,
    complementarity and transferability. Not a probability."""
    r = lambda s: s.rank(pct=True)
    m = m.copy()
    m["durable_value"] = (r(m["robust_share"]) + r(m["rel_ai_effect_median_pp"]) + r(m["wage_corr"]) +
                          r(m["complementarity"]) + r(m["transfer_emp_share"])) / 5
    return m.sort_values("durable_value", ascending=False)
