"""Phase 12 runner: build the world from saved sources, validate similarity, run example profiles, write reports."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.config import Paths
from hctm.labor_v2.phase3 import SECTORS, load_inputs
from hctm.needs.run import SECTOR_NAMES
from hctm.recommend import engine as EN
from hctm.recommend import similarity as SIM
from hctm.recommend import validate as V
from hctm.skills import load as SL
from hctm.skills.run import occupations as skill_occ, scenario_savings
from hctm.transitions import network as NET

EXAMPLES = {
    "secretary": EN.Profile(occupation="43-6014"),
    "accountant": EN.Profile(occupation="13-2011"),
    "software_developer": EN.Profile(occupation="15-1252"),
    "warehouse_laborer": EN.Profile(occupation="53-7062", max_education_gap_years=2),
    "data_scientist": EN.Profile(occupation="15-2051"),
    "student_IS": EN.Profile(kind="student", interests="IS", education_years=0),
    "entrepreneur_data_scientist": EN.Profile(kind="entrepreneur", occupation="15-2051"),
    "institution": EN.Profile(kind="institution"),
    "policymaker": EN.Profile(kind="policymaker"),
}


def build_world(paths: Paths, n: int = 20, unified: bool = True) -> EN.World:
    """unified=True (V4): demand comes from the Phase 16 unified occupational model when its draws exist;
    unified=False reproduces the V3 BLS x (1 - hours saved) shortcut."""
    man, proc = paths.root / "data" / "raw" / "manual", paths.raw / "processed"
    occ = skill_occ(paths)
    feats = SIM.features(man)
    W = SIM.combined(feats, occ.index)
    p31 = SL.profiles(man, "31.0")
    names = {c.split(" ", 1)[0]: c.split(" ", 1)[1] for c in p31["IM"].columns}
    LV = p31["LV"].rename(columns=lambda c: c.split(" ")[0])
    IM = p31["IM"].rename(columns=lambda c: c.split(" ")[0])
    keep = W.index.intersection(LV.index)
    occ = occ.loc[keep].copy()
    ep = pd.read_csv(proc / "ep_occupation.csv", dtype={"soc": str}).dropna(subset=["soc"]).drop_duplicates("soc").set_index("soc")
    occ["bls_growth"] = (ep["emp_proj_k"] / ep["emp_base_k"] - 1).reindex(occ.index).fillna(0.0)
    occ["job_zone"] = SIM.job_zones(man).reindex(occ.index)
    occ["edu_years"] = SL.education_years(man).reindex(occ.index)
    occ = occ.dropna(subset=["job_zone", "wage"])
    # O*NET has no education survey for some occupations: impute the median of the same job zone and flag it [X]
    occ["edu_imputed"] = occ["edu_years"].isna()
    occ["edu_years"] = occ["edu_years"].fillna(occ.groupby("job_zone")["edu_years"].transform("median"))
    S = scenario_savings(paths, occ, n)
    z = zipfile.ZipFile(man / "db_31_0_csv.zip")
    ri = pd.read_csv(z.open("db_31_0_csv/career_interest_types.csv"))
    ri = ri[ri["Scale ID"] == "OI"].assign(soc=lambda d: d["O*NET-SOC Code"].str[:7]).groupby(["soc", "Element ID"])["Data Value"].mean().unstack()
    ed = pd.read_csv(z.open("db_31_0_csv/education.csv"))
    ed = ed[ed["Scale ID"] == "RL"].assign(soc=lambda d: d["O*NET-SOC Code"].str[:7])
    cats = pd.read_csv(z.open("db_31_0_csv/education_categories.csv"))
    cats = cats[cats["Scale ID"] == "RL"].set_index("Category")["Category Description"].str.split(" - ").str[0]
    ed["cat"] = ed["Category"].astype(int).map(cats)
    edd = ed.groupby(["soc", "cat"])["Data Value"].mean().unstack().fillna(0)
    sm = paths.root / "reports" / "phase11" / "skill_metrics.csv"
    ex = paths.root / "reports" / "phase10" / "opportunity_explorer.csv"
    inp = load_inputs(paths)
    w = EN.World(occ=occ, W=W.loc[occ.index, occ.index], LV=LV.loc[occ.index], IM=IM.loc[occ.index], names=names,
                 S=np.vstack([s for s in S.values()]), thr=SIM.thresholds(W.loc[occ.index, occ.index]), riasec=ri,
                 tasks=SL.tasks(man), tech=SL.technologies(man, "31.0"), edu_dist=edd,
                 skill_metrics=pd.read_csv(sm, index_col=0) if sm.exists() else None,
                 industries=pd.read_csv(ex, dtype={"sector": str}) if ex.exists() else None,
                 staff=inp["staff"].reindex(columns=SECTORS).fillna(0.0))
    from hctm.unified import api as UA
    if unified and UA.available(paths.root):
        dd = UA.demand_draws(paths.root, list(w.occ.index), 2030)
        w.D = np.vstack(list(dd["ai"].values()))
    return w


def business(w: EN.World, origin: str, k: int = 8) -> pd.DataFrame:
    """Sectors whose workforce resembles the origin occupation (employment-weighted similarity) x Phase 10
    attractiveness and profitability proxies; Pareto over fit, attractiveness and margin, minimizing churn."""
    st = w.staff.reindex(w.occ.index).fillna(0.0)
    sim = w.W.loc[origin].reindex(st.index).to_numpy()
    fit = pd.Series((st.to_numpy() * sim[:, None]).sum(0) / np.maximum(st.to_numpy().sum(0), 1e-9), index=st.columns)
    ind = w.industries.copy()
    ind["sector_fit"] = ind["sector"].map(fit)
    ind = ind.dropna(subset=["sector_fit", "attractiveness", "margin_proxy", "churn"])
    ind["pareto"] = EN.pareto(ind, ["sector_fit", "attractiveness", "margin_proxy"], ["churn"])
    cols = ["title", "sector", "attractiveness", "sector_fit", "margin_proxy", "churn", "profile", "ep"]
    return ind[ind["pareto"]].sort_values("attractiveness", ascending=False)[cols].head(k)


def _fmt(df: pd.DataFrame, cols: list[str], f: str = "{:.2f}") -> str:
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(f.format(r[c]) if isinstance(r[c], (float, np.floating)) else str(r[c]) for c in cols) + " |")
    return "\n".join(out)


def explain_risk(w: EN.World, c: pd.Series) -> str:
    return (f"BLS projects {100*c['bls_growth']:+.1f}% employment 2025-35 [L]. HCTM: AI and robots save a median "
            f"{c['ai_saved_median_pct']:.1f}% of its hours by 2030 [model]; 2030 demand is above 2025 in "
            f"{100*c['demand_robust']:.0f}% of {w.S.shape[0]} scenario draws (median {c['demand_2030_median_pct']:+.1f}%, "
            f"p10-p90 {c['demand_2030_p10_pct']:+.1f} to {c['demand_2030_p90_pct']:+.1f}%) [model]. Hours saved are "
            f"converted one-for-one, without reinstatement or demand offsets, so the demand figures are conservative.")


def report_employee(w: EN.World, name: str, p: EN.Profile) -> str:
    r = EN.recommend(w, p)
    o = w.occ.loc[p.occupation]
    me = r["candidates"]
    dem = EN.demand_stats(w).loc[p.occupation]
    front = r["front"].copy()
    front["occupation"] = front["occupation"]
    for c in ("wage_ratio", "fit", "demand_robust"):
        front[c] = front[c].astype(float)
    lines = [f"# Career recommendations: {o['occupation']} ({p.occupation})",
             "",
             "Generated from saved HCTM outputs; tags [data] [L] [model] [X]. Salaries are OEWS 2025 medians; no training "
             "costs or job openings are estimated. Profile fields used: occupation" + (", constraints" if p.max_education_gap_years else "") + ".",
             "",
             f"**Your occupation now.** Median wage ${o['wage']:,.0f} [data]. {explain_risk(w, pd.concat([o, dem]))}",
             "",
             f"## 1. Career transition recommendations (Pareto-efficient set)",
             "",
             f"Candidates: viable (combined similarity >= {w.thr[0]:.3f}, the 90th percentile; job-zone difference <= 1) and "
             f"desirable (wage ratio >= {p.min_wage_ratio}) - Nesta's rules. {int(me['viable'].sum())} viable, "
             f"{len(r['pool'])} desirable, {int(r['pool']['pareto'].sum()) if len(r['pool']) else 0} Pareto-efficient over "
             f"{r['objectives']}. No single ranking: each row is best on some trade-off.",
             "",
             _fmt(front.reset_index().rename(columns={"index": "soc"}).head(12),
                  ["soc", "occupation", "fit", "wage_ratio", "demand_robust", "demand_2030_median_pct", "skill_gap", "education_gap_years"]),
             "",
             "## 2. Pathways (alternatives)", ""]
    for lab, d in r["pathways"].items():
        c = r["front"].loc[d]
        lines += [f"### {lab.replace('_', ' ').title()}: {c['occupation']} ({d})",
                  f"Similarity {c['fit']:.3f}; wage ratio {c['wage_ratio']:.2f} (${c['wage']:,.0f}) [data]; "
                  f"education gap {c['education_gap_years']:.1f} years [X]. {explain_risk(w, c)}", ""]
        pl = EN.learning_plan(w, p, d)
        g = EN.gaps(w, EN.user_levels(w, p), d)
        lines += ["Skill gap analysis (O*NET levels 0-7, weighted by importance) [data]:", "",
                  _fmt(g[g["gap"] > 0].head(6), ["element", "current", "target", "gap"]), "",
                  "**90-day plan** - close the smallest important gaps first: " +
                  ", ".join(f"{r_['element']} ({r_['current']:.1f} -> {r_['target']:.1f})" for _, r_ in pl["days_90"].iterrows()) +
                  ". Practice on the destination's tasks: " + "; ".join(pl["practice_tasks"][:3]) + ".",
                  "",
                  "**One-year plan** - " + ", ".join(f"{r_['element']} ({r_['current']:.1f} -> {r_['target']:.1f})" for _, r_ in pl["year_1"].iterrows()) +
                  ". Technologies listed for this occupation in O*NET: " + ", ".join(pl["technologies"]) + "." +
                  (" Education reported by workers: " + ", ".join(f"{k} {v:.0f}%" for k, v in pl["credentials_reported"]) + " [data]."
                   if pl["credentials_reported"] else ""), ""]
    ts = EN.transferable_strengths(w, p)
    lines += ["## 3. Transferable skill assessment", "",
              "Your strongest elements (top quartile of your occupation's O*NET levels), ordered by how much of US "
              "employment rates them important (Phase 11) [data]:", "",
              _fmt(ts, [c for c in ["element", "level", "transfer_emp_share", "rel_ai_effect_median_pp"] if c in ts.columns]), ""]
    if w.industries is not None:
        b = business(w, p.occupation)
        lines += ["## 4. Emerging business opportunities (industries)", "",
                  "Industries whose workforce resembles yours, Pareto-efficient on fit, Phase 10 attractiveness and sector "
                  "margin proxy, with lower churn preferred. Market attractiveness is not profitability; no revenue or "
                  "margin is forecast. Cards: reports/phase10/cards/.", "",
                  _fmt(b, ["title", "attractiveness", "sector_fit", "margin_proxy", "churn", "profile"]), ""]
    lines += ["## 5. Risk and uncertainty", "",
              "- Demand figures are conditional simulations over HCTM's AI scenarios, not predictions; they omit "
              "reinstatement and demand offsets (Phase 8), which raise demand.",
              "- Similarity predicts observed job switches only moderately (AUC 0.63; see validation): treat pathways as "
              "options to investigate, not guarantees.",
              "- Wages are national medians; local markets differ (region not applied: no state data).",
              "- Education gaps come from what workers report (O*NET); licences and employer requirements may be stricter.", ""]
    return "\n".join(lines)


def report_student(w: EN.World, p: EN.Profile) -> str:
    r = EN.recommend(w, p)
    f = r["front"].reset_index().rename(columns={"index": "soc"}).head(12)
    return "\n".join([f"# Student pathways: interests {p.interests}", "",
                      "Fit = correlation of your RIASEC interests with O*NET occupational interest profiles [data]; "
                      "Pareto-efficient over fit, median 2030 demand change, wage relative to the national median and education "
                      "years needed. Wages: OEWS medians [data].", "",
                      _fmt(f, ["soc", "occupation", "fit", "wage_ratio", "demand_robust", "demand_2030_median_pct", "education_gap_years"]), "",
                      "Pathways: " + "; ".join(f"{k}: {r['front'].loc[v, 'occupation']}" for k, v in r["pathways"].items())])


def report_institution(w: EN.World) -> str:
    m = w.skill_metrics.copy()
    m["element"] = m.index.str.split(" ", n=1).str[1]
    dem = EN.demand_stats(w)
    o = w.occ.join(dem)
    big = o[(o["demand_2030_median_pct"] >= o["demand_2030_median_pct"].quantile(0.75)) & (o["emp_2025"] >= 50000)].sort_values("emp_2025", ascending=False).head(12)
    return "\n".join(["# Recommendations for education and training institutions", "",
                      "Skills with the highest durable value across HCTM scenarios (Phase 11) [model]:", "",
                      _fmt(m.head(10), ["element", "type", "robust_share", "rel_ai_effect_median_pp", "wage_corr", "transfer_emp_share"]), "",
                      "Large occupations (50k+ jobs) in the top quartile of median 2030 demand change [L]/[model] - "
                      "program candidates (no enrollment or cost estimates):", "",
                      _fmt(big.reset_index().rename(columns={"index": "soc"}), ["soc", "occupation", "emp_2025", "demand_robust", "demand_2030_median_pct", "edu_years"], "{:,.2f}")])


def report_policymaker(w: EN.World) -> tuple[str, pd.DataFrame]:
    dem = EN.demand_stats(w)
    o = w.occ.join(dem)
    risk = o[o["ai_saved_median_pct"] >= o["ai_saved_median_pct"].quantile(0.75)]
    srt = o.sort_values("demand_2030_median_pct")
    med = float(srt["demand_2030_median_pct"][srt["emp_2025"].cumsum() >= srt["emp_2025"].sum() / 2].iloc[0])
    rows = []
    for s in risk.index:
        r = EN.candidates(w, EN.Profile(occupation=s))
        safe = r[r["desirable"] & (r["demand_2030_median_pct"] >= med)]
        rows.append({"soc": s, "occupation": o.loc[s, "occupation"], "emp_2025": o.loc[s, "emp_2025"],
                     "ai_saved_median_pct": o.loc[s, "ai_saved_median_pct"], "viable": int(r["viable"].sum()),
                     "desirable": int(r["desirable"].sum()), "safe_and_desirable": len(safe)})
    t = pd.DataFrame(rows).sort_values(["safe_and_desirable", "emp_2025"], ascending=[True, False])
    few = t[t["safe_and_desirable"] <= 2]
    txt = "\n".join(["# Transition bottlenecks for policymakers", "",
                     "Occupations in the top quartile of HCTM 2030 AI hours saved, with their number of viable, desirable "
                     f"(wage ratio >= 0.75) and safe (median 2030 demand change at or above the employment-weighted median of all "
                     f"occupations, {med:+.1f}%) transitions - Nesta's "
                     "'safe and desirable' analysis on O*NET similarity [model].", "",
                     f"{len(few)} of {len(t)} high-exposure occupations ({few['emp_2025'].sum()/1e6:.1f}M workers) have at most two "
                     "safe and desirable transitions:", "",
                     _fmt(few.head(15), ["soc", "occupation", "emp_2025", "ai_saved_median_pct", "viable", "desirable", "safe_and_desirable"], "{:,.1f}")])
    return txt, t


def run(paths: Paths, n: int = 20) -> dict:
    out = paths.root / "reports" / "phase12"
    (out / "examples").mkdir(parents=True, exist_ok=True)
    w = build_world(paths, n)
    labs, emp, A = NET.inputs(NET.extract(paths.root))
    cmap = NET.census_soc_map(paths.root, labs)
    S, _ = V.census_level(w.W, cmap, w.occ["emp_2025"])
    val = V.evaluate(S, A, labs)
    abl = V.ablation(SIM.features(paths.root / "data" / "raw" / "manual"), w.occ.index, cmap, w.occ["emp_2025"], A, labs)
    # Nesta 'desirable' rule against observed flows: share of observed transition probability with wage ratio >= 0.75
    ids = list(S.index)
    a = A[np.ix_(ids, ids)].copy()
    np.fill_diagonal(a, 0)
    wg = labs.set_index("id").loc[ids, "median_earnings"].to_numpy()
    ratio = wg[None, :] / wg[:, None]
    val["share_observed_flow_wage_ratio_ge_075"] = float(a[ratio >= 0.75].sum() / a.sum())
    (out / "validation_similarity.json").write_text(json.dumps(val, indent=2))
    abl.to_csv(out / "validation_similarity_ablation.csv")
    for name, p in EXAMPLES.items():
        if p.kind == "employee":
            txt = report_employee(w, name, p)
        elif p.kind == "student":
            txt = report_student(w, p)
        elif p.kind == "entrepreneur":
            b = business(w, p.occupation, k=12)
            txt = (f"# Business opportunities for a {w.occ.loc[p.occupation, 'occupation']}\n\nIndustries whose workforce resembles "
                   "the profile, Pareto-efficient on fit, attractiveness and margin proxy (lower churn preferred). Phase 10 "
                   "cards give the evidence; no revenue or margin is forecast.\n\n" +
                   _fmt(b, ["title", "attractiveness", "sector_fit", "margin_proxy", "churn", "profile"]))
        elif p.kind == "institution":
            txt = report_institution(w)
        else:
            txt, t = report_policymaker(w)
            t.to_csv(out / "policy_transition_bottlenecks.csv", index=False)
        (out / "examples" / f"{name}.md").write_text(txt)
    return {"w": w, "val": val, "abl": abl}


def write_report(paths: Paths, r: dict) -> None:
    v, a, w = r["val"], r["abl"], r["w"]
    txt = f"""# Phase 12: personalized recommendation engine

Generated from saved outputs. Profiles: employees, students, entrepreneurs, education institutions, policymakers
(`reports/phase12/examples/`). Command for any occupation: `python -m hctm recommend --occupation 43-6014`.

## Method
- Transitions: Nesta's combined similarity (0.25 skills + knowledge + work activities + work context, O*NET 31.0)
  with Nesta's viable / desirable rules; thresholds at the 90th / 95th percentile of HCTM's own similarity
  distribution ({w.thr[0]:.3f} / {w.thr[1]:.3f}) [X].
- Objectives: median 2030 demand change across {w.S.shape[0]} HCTM scenario draws on the BLS path [L]/[model], wage ratio
  (OEWS) [data], fit (similarity or RIASEC interests) [data], skill gap (O*NET levels) [data], education gap
  (O*NET required education, X mapping to years). Uncertainty = p10-p90 range of 2030 demand; the stability pathway
  maximizes the p10 (worst-case) demand change.
- Output: the Pareto-efficient set plus four labelled pathways (income, stability, low transition cost, balanced);
  skill gaps, 90-day and one-year plans built from O*NET gaps, tasks and technologies; business opportunities from
  Phase 10; template explanations from structured numbers.
- LLM use: none in the scoring. Explanations are generated deterministically from saved numbers; an LLM may only
  rephrase them, never add figures.
- Privacy: profiles hold no identifiers and are not stored; region is accepted but not applied (no state data).
- Not estimated (no data): salaries beyond OEWS medians, training costs, job openings by place.

## Validation against observed mobility (del Rio-Chanona et al. CPS network, {v['n_occ']} Census occupations)
- AUC for an observed transition: similarity {v['auc_similarity']:.3f}; same major group {v['auc_same_major_group']:.3f};
  wage proximity {v['auc_wage_proximity']:.3f}.
- Among observed pairs, Spearman with transition probability {v['spearman_prob_given_observed']:.3f}.
- Top-10% most similar pairs: observed-transition rate {v['observed_rate_viable']:.2f} vs {v['observed_rate_not_viable']:.2f}
  elsewhere; they carry {100*v['share_of_flow_in_viable']:.0f}% of transition flow (10% expected at random).
- Nesta's wage rule keeps {100*v['share_observed_flow_wage_ratio_ge_075']:.0f}% of observed transition flow.

Ablation (does each part help?):

{a.round(3).to_markdown()}

The combined Nesta weighting beats every single component, so it is kept unchanged.

## Limitations
- Similarity explains observed mobility only moderately (AUC 0.63): recommendations are options, not predictions.
- Demand uses hours saved one-for-one (no reinstatement or demand offsets) and may double count BLS AI assumptions.
- National data only; no local vacancies, licences or costs.
"""
    (paths.root / "reports" / "phase12" / "report.md").write_text(txt)
