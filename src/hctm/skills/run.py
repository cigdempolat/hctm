"""Phase 11 runner: knowledge graph, skill metrics under HCTM scenarios, historical validation, report."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from hctm import phase8 as P8
from hctm.config import Paths
from hctm.emerging.backtest import load_crosswalk, oews_old
from hctm.labor_v2.phase3 import SECTORS, load_inputs
from hctm.needs.run import SECTOR_NAMES
from hctm.skills import graph as G
from hctm.skills import load as L
from hctm.skills import metrics as MT
from hctm.skills import validate as V


def occupations(paths: Paths) -> pd.DataFrame:
    proc = paths.raw / "processed"
    o = pd.read_csv(proc / "oews_national_2025.csv", dtype={"soc": str}).set_index("soc")
    ep = pd.read_csv(proc / "ep_occupation.csv", dtype={"soc": str}).dropna(subset=["soc"]).drop_duplicates("soc").set_index("soc")
    d = pd.DataFrame({"occupation": o["occupation"], "emp_2025": o["employment"], "wage": o["median_wage"]})
    ratio = (ep["emp_proj_k"] / ep["emp_base_k"]).reindex(d.index)
    d["emp_2035_bls"] = d["emp_2025"] * ratio.fillna(1.0)
    return d[d["emp_2025"] > 0]


def scenario_savings(paths: Paths, occ: pd.DataFrame, n: int) -> dict[str, np.ndarray]:
    inp = load_inputs(paths)
    ti, ai = P8.task_inputs(paths, inp), P8.activity_inputs(paths, inp)
    t30 = int(np.where(P8.YEARS == 2030)[0][0])
    order = list(inp["base"].index)
    out = {}
    for scen in ("slow", "base", "fast"):
        e = P8.economy_draw_inputs(paths, inp, scen, n, ti=ti, ai=ai)
        S = pd.DataFrame(e["S_occ"][:, t30, :], columns=order).reindex(columns=occ.index).fillna(0.0)
        out[scen] = S.to_numpy()
    return out


def run(paths: Paths, n: int = 20) -> dict:
    out = paths.root / "reports" / "phase11"
    out.mkdir(parents=True, exist_ok=True)
    man, proc = paths.root / "data" / "raw" / "manual", paths.raw / "processed"
    p31, p15 = L.profiles(man, "31.0"), L.profiles(man, "20.1")
    occ = occupations(paths)
    edu = L.education_years(man)
    S = scenario_savings(paths, occ, n)
    m = MT.rank_summary(MT.compute(p31["IM"], p31["LV"], occ, S, edu))
    m.to_csv(out / "skill_metrics.csv")
    # graph
    inp = load_inputs(paths)
    staff = inp["staff"].reindex(columns=SECTORS).fillna(0.0)
    occ_attr = occ.join(edu).join(pd.Series(np.median(np.vstack(list(S.values())), axis=0), index=occ.index, name="ai_saved_2030"))
    esco = pd.read_csv(paths.root / "data" / "external" / "nesta_esco_onet_crosswalk_Nov2020.csv")
    N, E = G.build(p31["IM"], p31["LV"], occ_attr, L.tasks(man), staff, L.technologies(man, "31.0"), esco, SECTOR_NAMES)
    N.to_csv(out / "graph_nodes.csv.gz", index=False)
    E.to_csv(out / "graph_edges.csv.gz", index=False)
    # validation
    cw = load_crosswalk(man / "soc_2010_to_2018_crosswalk.xlsx")
    e12, e15 = oews_old(man, 2012).set_index("soc"), oews_old(man, 2015).set_index("soc")
    e25 = V.map_2025_to_2010(occ["emp_2025"], cw)
    fc, fdet = V.skill_forecast(p15["IM"], e12["emp"], e15["emp"], e25)
    pr15 = V.premium(p15["IM"], e15["wage"], e15["emp"])
    pr25 = V.premium(p31["IM"], occ["wage"], occ["emp_2025"])
    rev = V.revisions(p15["IM"], p31["IM"])
    hot = V.hot_tech(L.technologies(man, "25.1"), L.technologies(man, "31.0"))
    fc.to_csv(out / "validation_skill_forecast.csv", index=False)
    fdet.to_csv(out / "validation_skill_intensity_change.csv")
    pd.DataFrame({"premium_2015": pr15, "premium_2025": pr25, "intensity_change_2015_25": fdet["realized"]}).to_csv(out / "validation_wage_premia.csv")
    rev.to_csv(out / "validation_onet_revisions.csv")
    hot.to_csv(out / "validation_hot_technologies.csv")
    return {"m": m, "N": N, "E": E, "fc": fc, "fdet": fdet, "pr15": pr15, "pr25": pr25, "rev": rev, "hot": hot, "n": n}


def _t(df, fmt="{:.2f}"):
    cols = [str(c) for c in df.columns]
    L_ = ["| | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for i, r in df.iterrows():
        L_.append(f"| {i} | " + " | ".join(fmt.format(v) if isinstance(v, (int, float, np.floating)) and not pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(L_)


def write_report(paths: Paths, r: dict) -> None:
    from scipy.stats import spearmanr
    m = r["m"].copy()
    m.index = [f"{k.split(' ', 1)[1]}{' [K]' if t == 'knowledge' else ''}" for k, t in zip(m.index, m["type"])]
    cols = ["type", "demand_growth_bls_2030_pct", "ai_effect_2030_median_pct", "rel_ai_effect_median_pp", "robust_share", "ai_substitution_pct",
            "complementarity", "wage_corr", "transfer_emp_share", "education_years_top_quartile_users", "durable_value"]
    fc = r["fc"].set_index("forecast")
    pr = pd.DataFrame({"2015": r["pr15"], "2025": r["pr25"]}).dropna()
    rho_pr = spearmanr(pr["2015"], pr["2025"]).correlation
    d = pd.DataFrame({"p": r["pr15"], "chg": r["fdet"]["realized"]}).dropna()
    rho_dem = spearmanr(d["p"], d["chg"]).correlation
    rev = r["rev"].copy()
    rev.index = rev.index.str.split(" ", n=1).str[1]
    hot = r["hot"]
    tc = r["N"]["type"].value_counts().to_dict()
    ec = r["E"]["type"].value_counts().to_dict()
    txt = f"""# Phase 11: future skill intelligence

Generated from saved outputs in `reports/phase11/`. Tags: [data], [L] official projection, [model] HCTM conditional
simulation, [X] assumption. Elements: O*NET's 35 skills and 33 knowledge areas ([K]; matched by element ID across 2015, 2020, 2026).

## 1. Knowledge graph [data]

`graph_nodes.csv.gz` / `graph_edges.csv.gz`. Nodes {tc}; edges {ec}. Sources: O*NET 31.0 (skills, knowledge, tasks,
technology, education), OEWS 2025 (employment, wages, industry staffing), BLS EP 2025-35, HCTM 2030 AI hours
saved, Nesta's O*NET-ESCO crosswalk (ESCO CC BY 4.0; Nesta MIT, see `data/external/`).

## 2. Skill metrics, 2030 [data]/[L]/[model]

Demand = employment-weighted importance. AI effect = 2030 demand with HCTM hours saved (3 scenarios x {r['n']}
draws, AI + robots) relative to the BLS path. Hours saved are similar across skills (about {-m['ai_effect_2030_median_pct'].median():.1f}%), so
the useful signal is relative: rel. AI effect = the skill's effect minus the all-skill mean; robust share = draws in
which the skill's share of remaining human work rises above its 2025 share. Absolute demand also depends on
reinstatement and demand effects (Phase 8), which this layer does not add.
Durable value = equal-weight percentile ranks of robustness, relative AI effect, wage correlation, complementarity and
transferability (descriptive, not a probability). Education years: what top-quartile users typically hold [X
mapping], not time to learn the skill. Training costs: **not estimated** (no cost data; see DATA_DOWNLOADS).

Top 15 by durable value:

{_t(m.head(15)[cols])}

Bottom 10:

{_t(m.tail(10)[cols])}

## 3. Historical validation [data]

**A. Skill-intensity forecast, as of 2015 -> realized 2015-25** (composition of employment only; {int(fc['n_occupations'].iloc[0])} occupations):

{_t(fc[['spearman', 'mae_x1000']])}

{_fc_reading(fc)}

**B. Wage premia.** Rank correlation of 2015 and 2025 premia across the 68 elements: {rho_pr:.2f} (stable).
Did elements with high 2015 premia gain employment intensity by 2025? Spearman {rho_dem:.2f}.

**C. O*NET revisions 2015 -> 2026** (mean within-occupation importance change, common SOC codes). Largest rises:
{", ".join(f"{k} ({v:+.2f})" for k, v in rev.tail(5).iloc[::-1].items())}. Largest falls:
{", ".join(f"{k} ({v:+.2f})" for k, v in rev.head(5).items())}.

**D. 'Hot' technologies (O*NET 25.1, 2020) six years later (31.0):**

{_t(hot)}

{_hot_reading(hot)}

## 4. Limitations
- Importance ratings are O*NET's occupational averages; workers within an occupation differ.
- AI effects use hours saved one-for-one; reinstatement and demand effects (Phase 8) are not in the skill layer.
- BLS projections embed BLS AI assumptions; adding HCTM savings may double count part of them.
- The 2025->2010 SOC mapping splits employment equally across matched codes [X].
- No ESCO skills (only occupation links); no training-cost data.
"""
    (paths.root / "reports" / "phase11" / "report.md").write_text(txt)


def _fc_reading(fc: pd.DataFrame) -> str:
    best = fc["mae_x1000"].idxmin()
    rho = fc.loc["momentum", "spearman"]
    gain = 1 - fc.loc["momentum", "mae_x1000"] / fc.loc["none", "mae_x1000"]
    return (f"Lowest error: {best} ({fc.loc[best, 'mae_x1000']:.2f} x1e-3, {100*gain:.0f}% below no-change); momentum Spearman {rho:.2f}. "
            + ("Momentum barely improves on no-change and has almost no rank information: 2012-15 composition shifts "
               "are a weak guide to 2015-25, so HCTM does not extrapolate skill-demand trends." if rho < 0.3
               else "Momentum carries rank information: recent composition shifts persisted."))


def _hot_reading(h: pd.DataFrame) -> str:
    if True in h.index and False in h.index:
        return (f"Hot-flagged technologies were still listed {100*h.loc[True,'still_listed']:.0f}% of the time vs "
                f"{100*h.loc[False,'still_listed']:.0f}% for others; median change in occupations listing them "
                f"{h.loc[True,'median_log_growth']:+.2f} vs {h.loc[False,'median_log_growth']:+.2f} (log points).")
    return ""
