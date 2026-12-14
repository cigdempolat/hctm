"""Phase 21 runner: build context, fit feasibility model, validate, run example profiles, write reports."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from hctm.careers_v2 import engine as EN
from hctm.careers_v2 import feasibility as FE
from hctm.careers_v2 import plan as PL
from hctm.kg import store
from hctm.markets import records as MR
from hctm.recommend import run as RR
from hctm.recommend import validate as V
from hctm.transitions import network as NET
from hctm.unified import api as UA

EXAMPLES = {
    "secretary": EN.Profile2("43-6014"),
    "accountant": EN.Profile2("13-2011"),
    "software_developer": EN.Profile2("15-1252"),
    "warehouse_laborer": EN.Profile2("53-7062", max_training_years=2),
    "data_scientist": EN.Profile2("15-2051"),
    "data_scientist_income_first": EN.Profile2("15-2051", weights={"income": 3, "demand": 1, "downside": 1, "feasibility": 1, "training": 1}),
}


def build_context(paths):
    root = paths.root
    w = RR.build_world(paths, 20)
    labs, emp, A = NET.inputs(NET.extract(root))
    cmap = NET.census_soc_map(root, labs)
    S, ids = V.census_level(w.W, cmap, w.occ["emp_2025"])
    P = FE.aggregate(cmap, w.W.index, w.occ["emp_2025"], ids)
    F, cls = FE.pair_features(w.W, P, ids, labs, w.occ["job_zone"].to_numpy(float), w.occ["emp_2025"].to_numpy(float))
    res, meta = FE.evaluate(F, A, ids, cls)
    # final model on all census pairs
    n = len(ids); a = A[np.ix_(ids, ids)].copy(); np.fill_diagonal(a, 0); off = ~np.eye(n, dtype=bool)
    feats = ["sim", "same_group", "dlogwage", "abs_dlogwage", "dest_logsize", "dzone"]
    X = np.stack([F[f] for f in feats], -1)[off]; y = (a[off] > 0).astype(int)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    lr = LogisticRegression(C=1.0, max_iter=500).fit((X - mu) / sd, y)
    Sc = np.full((n, n), np.nan)
    Sc[off] = lr.decision_function((X - mu) / sd)
    rank = pd.DataFrame(Sc).rank(axis=1, pct=True).to_numpy()
    mapped = P.sum(0) > 0
    soc_cen = {s: int(np.argmax(P[:, j])) for j, s in enumerate(w.W.index) if mapped[j]}

    def feas(a_, b_):
        ca, cb = soc_cen.get(a_), soc_cen.get(b_)
        if ca is None or cb is None:
            return np.nan
        return 1.0 if ca == cb else float(rank[ca, cb])
    nd, ed = store.load(root)
    prereq = pd.read_csv(root / "reports/phase19/esco_skill_prerequisites.csv.gz")
    tech = pd.read_csv(root / "reports/phase19/technology_outlook.csv")
    pdata = PL.PlanData(nd, ed, prereq, tech, w.edu_dist)
    dd = UA.demand_draws(root, list(w.occ.index), 2030)["ai"]
    outlook = pd.read_csv(root / "reports/phase16/occupation_outlook.csv")
    sk = ed[(ed.relation == "requires_skill") & ed.src.str.startswith("occ:")]
    kg_skills = lambda soc: sk[sk.src == f"occ:{soc}"].sort_values("value", ascending=False).dst.head(8).tolist()
    ctx = EN.Context(w, dd, feas, pdata, outlook, None, kg_skills, soc_cen)
    ctx.ok &= pd.Series({s: s in soc_cen for s in ctx.occ.index})
    recs = json.loads((root / "reports/phase20/opportunity_records.json").read_text())
    return ctx, res, meta, recs, lr, feats


def run(paths, n_boot: int = 2000) -> dict:
    root = paths.root
    out = root / "reports/phase21"; (out / "examples").mkdir(parents=True, exist_ok=True)
    ctx, res, meta, recs, lr, feats = build_context(paths)
    res.to_csv(out / "feasibility_backtest.csv", index=False)
    coef = pd.DataFrame({"feature": feats, "standardised_coef": lr.coef_[0]}); coef.to_csv(out / "feasibility_model_coefficients.csv", index=False)
    elem = pd.read_csv(root / "reports/phase19/element_outlook_2030.csv")
    allrows, viol = [], []
    for name, p in EXAMPLES.items():
        df = EN.pathways(ctx, p)
        viol += [f"{name}: {v}" for v in EN.check_rules(df)]
        df.insert(0, "profile", name); allrows.append(df)
        top = df[df.feasible & df.robust_rank.notna()].sort_values("robust_rank")
        picks = {}
        for kind in ("adjacent", "multi_step", "leadership"):
            t = top[top.path_type == kind].head(1)
            if len(t): picks[kind] = t.iloc[0]
        plans = {k: {"soc": r.soc, "title": r.title, "plan": PL.learning_plan(ctx.plan, p.occupation, r.soc)} for k, r in picks.items()}
        adapt = EN.adapt_actions(ctx, p, elem)
        ent = EN.entrepreneurship(ctx, p, recs, MR) if p.include_entrepreneurship else []
        (out / "examples" / f"{name}.md").write_text(_profile_md(ctx, name, p, df, plans, adapt, ent), encoding="utf-8")
    pw = pd.concat(allrows); pw.to_csv(out / "pathways_examples.csv", index=False)
    summ = {"feasibility_meta": meta, "rule_violations": viol, "n_profiles": len(EXAMPLES), "candidates_covered": int(ctx.ok.sum()),
            "emerging_specialties": "excluded: no Phase 18 model passed out-of-sample promotion"}
    (out / "summary.json").write_text(json.dumps(summ, indent=1, default=float), encoding="utf-8")
    return {"res": res, "summ": summ, "pw": pw, "coef": coef}


def _fmt(df, cols, nd=1):
    d = df[cols].copy().fillna("-")
    for c in d.select_dtypes("number"):
        d[c] = d[c].round(2 if c in ("feasibility", "max_regret", "wage_ratio") else nd)
    return "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n" + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in d.itertuples(index=False))


def _profile_md(ctx, name, p, df, plans, adapt, ent) -> str:
    me = ctx.occ.loc[p.occupation]
    cols = ["path_type", "title", "via", "wage_ratio", "demand_slow_pct", "demand_base_pct", "demand_fast_pct", "downside_slow_pct", "edu_gap_years", "feasibility", "max_regret", "stability_label"]
    L = [f"# Career pathways for {me.occupation} ({p.occupation})", "",
         "Scenario demand = median change in jobs 2025-2030 under the Phase 16 unified model (pooled mechanisms). Feasibility is a percentile of the leave-family-out validated move model "
         "(1 = most likely among all occupations to be an observed move). Regret is rank-utility regret across slow/base/fast; weights are the user's. Nothing here is a prediction of the user's own outcome. "
         "Geography is not applied. Emerging specialties are not offered (no validated model).", ""]
    st = df[df.path_type == "stay"].iloc[0] if (df.path_type == "stay").any() else None
    if st is not None:
        L += [f"**Stay:** {st.stability_label}; outlook {st.outlook} (slow/base/fast {st.demand_slow_pct:.1f} / {st.demand_base_pct:.1f} / {st.demand_fast_pct:.1f}%)." + (f" Justification: {st.justification}" if st.justification else ""), ""]
    L += ["**Adapt in the current occupation** (rising competencies you already use at above-median level): " + "; ".join(f"{a['competency']} ({a['forecast_change_2025_30']:+.3f})" for a in adapt), ""]
    ok = df[df.feasible & df.robust_rank.notna()]
    for kind, title in (("adjacent", "Adjacent moves"), ("multi_step", "Multi-step (via a stepping stone)"), ("leadership", "Leadership")):
        t = ok[ok.path_type == kind].sort_values("robust_rank").head(5)
        if len(t):
            L += [f"## {title} (lowest max regret first)", "", _fmt(t, cols), ""]
    if (~df.feasible).any():
        L += [f"{int((~df.feasible).sum())} pathways excluded by your constraints.", ""]
    for k, v in plans.items():
        pl = v["plan"]
        L += [f"## Learning plan: {v['title']} ({k})", ""]
        if pl["status"] != "ok":
            L += [pl["status"], ""]; continue
        L += [f"Skills needed and not held: {pl['missing_skills']} (shared: {pl['shared_skills']}). Duration: {pl['duration']}. Licence/credential flag: {pl['licensed']}. Typical education: {pl['typical_education']}.", ""]
        for i, st_ in enumerate(pl["stages"], 1):
            L.append(f"- Stage {i}: " + "; ".join(s["skill"] + ("" if s["needed_for_destination"] else " (prerequisite)") for s in st_[:8]))
        if pl["technologies"]:
            L.append("- Technologies in the target role you do not yet use (rising first): " + ", ".join(pl["technologies"]))
        L.append("")
    if ent:
        L += ["## Entrepreneurship (outcomes unknown)", ""] + [f"- {e['service']} for {e['customer']} (skill overlap {e['skill_overlap']:.0%}). {e['outcomes']}" for e in ent] + [""]
    return "\n".join(L)
