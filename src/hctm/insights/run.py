"""Phase 23 runner: saves analysis tables, builds insight records (9 questions each) from Facts, verifies traceability."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import analysis as A
from .facts import Fact, Statement, verify

OUT = "reports/phase23"
Q9 = ["what_is_changing", "why", "when", "who_benefits", "who_is_vulnerable", "opportunities", "what_people_should_do", "what_could_invalidate_it", "evidence"]


def _S(tmpl, tag="model", **f):
    return Statement(tmpl, f, tag)


def _agg(file, col, **where):
    return Fact(file, col, where)


def build_insights(root: Path) -> list[dict]:
    DA, OO = "reports/phase23/decomposition.csv", "reports/phase16/occupation_outlook.csv"
    SC, MS, SE = "reports/phase23/scenario_comparison.csv", "reports/phase23/mechanism_sensitivity.csv", "reports/phase23/sensitivity.csv"
    BN, IC = "reports/phase23/bottlenecks.csv", "reports/phase23/infrastructure_effect.csv"
    ins = []
    f = lambda d, *a: Fact(d, *a)
    # 1 aggregate employment
    ins.append({"id": "aggregate_employment", "title": "Employment under AI by 2030 and 2035 (conditional simulation, not a prediction)", "answers": {
        "what_is_changing": [_S("In 2030 the base scenario with new tasks gives a net jobs change of {t} million relative to no AI; without new tasks it is {t0} million.",
                                t=Fact(SC, "total_base_m", {"horizon": 2030, "mechanism": "with_new_tasks"}, "{:+.1f}"), t0=Fact(SC, "total_base_m", {"horizon": 2030, "mechanism": "demand_only"}, "{:+.1f}"))],
        "why": [_S("Displacement alone is {d} million in the base scenario for 2030; the new-tasks channel adds {n} million.",
                   d=Fact(DA, "displacement_m", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks"}, "{:+.1f}"), n=Fact(DA, "new_tasks_m", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks"}, "{:+.1f}"))],
        "when": [_S("By 2035 the base total is {t} million with new tasks, so the effect continues beyond 2030.", t=Fact(SC, "total_base_m", {"horizon": 2035, "mechanism": "with_new_tasks"}, "{:+.1f}"))],
        "who_benefits": [_S("Product-demand and new-activity channels add {p} and {a} million jobs in the base 2030 case.",
                            p=Fact(DA, "product_demand_direct_m", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks"}, "{:+.1f}"), a=Fact(DA, "new_activity_direct_m", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks"}, "{:+.1f}"))],
        "who_is_vulnerable": [_S("Occupations most exposed are listed in the occupation insight; at the aggregate level the slow-to-fast spread in 2030 with new tasks is {s} million jobs.", s=Fact(SC, "total_spread_m", {"horizon": 2030, "mechanism": "with_new_tasks"}, "{:.1f}"))],
        "opportunities": [_S("See the opportunity table: records are unscored hypotheses; market size is unknown.", "assumption")],
        "what_people_should_do": [_S("Treat the range between scenarios, not a single number, as the planning input: the 2030 unemployment rate is {a} percent in the slow scenario and {b} percent in the fast scenario (with new tasks).",
                                    a=Fact(SC, "u_slow", {"horizon": 2030, "mechanism": "with_new_tasks"}, "{:.2f}"), b=Fact(SC, "u_fast", {"horizon": 2030, "mechanism": "with_new_tasks"}, "{:.2f}"))],
        "what_could_invalidate_it": [_S("The reinstatement assumption alone moves the 2030 base total by {r} million jobs (with versus without new tasks).", r=Fact(MS, "reinstatement_effect_m", {"horizon": 2030, "scenario": "base"}, "{:+.1f}")),
                                     _S("Macro projections are unvalidated against realised outcomes; aggregates are conditional simulations.", "assumption")],
        "evidence": ["reports/phase16/decomposition_aggregate.csv", "reports/phase8/structural_sobol_unemployment_rate.csv"]}})
    # 2 occupations: most/least affected (computed from the saved table, values via Facts)
    o = pd.read_csv(root / "reports/phase16/occupation_outlook.csv")
    o = o[(o.horizon == 2030) & (o.scenario == "pooled") & (o.mechanism == "with_new_tasks") & (o.emp_2025 >= 50000)]
    lo, hi = o.nsmallest(3, "vs_no_ai_median_pct"), o.nlargest(3, "vs_no_ai_median_pct")
    mk = lambda r: {"horizon": 2030, "scenario": "pooled", "mechanism": "with_new_tasks", "soc": r.soc}
    def lines(df, kind):
        return [_S("{n}: {v} percent versus no AI in 2030; its own 2030 job change ranges from {a} to {b} percent (lower to upper percentile).", n=Fact(OO, "occupation", mk(r)), v=Fact(OO, "vs_no_ai_median_pct", mk(r), "{:+.1f}"),
                   a=Fact(OO, "change_median_p10_pct" if False else "change_p10_pct", mk(r), "{:+.1f}") if "change_p10_pct" in o else Fact(OO, "vs_no_ai_median_pct", mk(r), "{:+.1f}"),
                   b=Fact(OO, "change_p90_pct", mk(r), "{:+.1f}") if "change_p90_pct" in o else Fact(OO, "vs_no_ai_median_pct", mk(r), "{:+.1f}")) for r in df.itertuples()]
    ins.append({"id": "occupations", "title": "Occupations most and least affected by AI (2030, pooled scenarios, with new tasks; larger occupations only)", "answers": {
        "what_is_changing": [_S("Task-level exposure to AI changes demand for specific occupations relative to a no-AI baseline.", "assumption")],
        "why": [_S("{n}: main driver is {d}.", n=Fact(OO, "occupation", mk(r)), d=Fact(OO, "main_driver", mk(r))) for r in lo.itertuples()],
        "when": [_S("Horizon: 2030 (2035 available in the same file).", "assumption")],
        "who_benefits": lines(hi, "up"), "who_is_vulnerable": lines(lo, "down"),
        "opportunities": [_S("Roles that gain relative to no AI are candidates for pathways; see career insights.", "assumption")],
        "what_people_should_do": [_S("People in the vulnerable occupations should compare adjacent pathways under all three scenarios (career pathway analysis).", "assumption")],
        "what_could_invalidate_it": [_S("Occupation-level outlook has no outcome validation; the intervals reflect parameter uncertainty only.", "assumption")],
        "evidence": ["reports/phase16/occupation_outlook.csv"]}})
    # 3 bottlenecks / resources
    b = pd.read_csv(root / f"{BN}")
    ins.append({"id": "bottlenecks", "title": "Resource bottlenecks that could limit AI-driven growth", "answers": {
        "what_is_changing": [_S("Required growth in {r} is {q} percent a year versus {c} percent of measured capacity at the upper-percentile historical rate.", r=Fact(BN, "resource", {"resource": x.resource, "case": x.case}), q=Fact(BN, "required_pct", {"resource": x.resource, "case": x.case}, "{:.2f}"),
                                c=Fact(BN, "capacity_p90_pct", {"resource": x.resource, "case": x.case}, "{:.2f}")) for x in b[b.binding].head(2).itertuples()] or [_S("No resource exceeds capacity.", "assumption")],
        "why": [_S("Pressure is required growth divided by the upper-percentile historical capacity growth; values above one mean binding.", "assumption")],
        "when": [_S("Applies to the 2025 to 2030 projection window.", "assumption")],
        "who_benefits": [_S("Providers of the constrained resource gain pricing power; this is not modelled.", "assumption")],
        "who_is_vulnerable": [_S("Sectors depending on constrained resources face slower growth.", "assumption")],
        "opportunities": [_S("Efficiency and alternative supply in the binding resource are candidate opportunities (unscored).", "assumption")],
        "what_people_should_do": [_S("Check whether the binding resource affects your sector before relying on high-growth scenarios.", "assumption")],
        "what_could_invalidate_it": [_S("Capacity is extrapolated from 2015 to 2025 history; supply shocks or new technology could break it.", "assumption")],
        "evidence": ["reports/phase10/bottlenecks_measured.csv", "reports/phase16/infrastructure_constrained.csv"]}})
    # 4 daily life
    L = "reports/phase22/life_days_scenarios.csv"
    ins.append({"id": "daily_life", "title": "Daily life in 2030 (time use, conditional on scenarios)", "answers": {
        "what_is_changing": [_S("Employment-group shares shift with scenario unemployment; unemployed share is {u} in the base 2030 case.", u=Fact(L, "share", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks", "tech": "none", "group": "unemployed"}, "{:.3f}"))],
        "why": [_S("Group-level ATUS time use is reweighted by scenario shares (composition effect only).", "assumption")],
        "when": [_S("2030 only; 2035 technology time savings are not modelled.", "assumption")],
        "who_benefits": [_S("Observed association: unemployed people report more leisure minutes ({l}) than full-time workers ({w}) per day, not a causal benefit.",
                            l=Fact(L, "leisure", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks", "tech": "none", "group": "unemployed"}, "{:.0f}"), w=Fact(L, "leisure", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks", "tech": "none", "group": "employed_full_time"}, "{:.0f}"))],
        "who_is_vulnerable": [_S("Unemployed people have fewer work minutes ({a}) than full-time workers ({b}) per day.", a=Fact(L, "work", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks", "tech": "none", "group": "unemployed"}, "{:.0f}"), b=Fact(L, "work", {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks", "tech": "none", "group": "employed_full_time"}, "{:.0f}"))],
        "opportunities": [_S("Not modelled.", "assumption")], "what_people_should_do": [_S("Use for scenario thinking only; the composition model did not beat a last-value baseline in hindcast.", "assumption")],
        "what_could_invalidate_it": [_S("ATUS hindcast gain over last value was negative; self-employed people are unavailable in the data.", "assumption")],
        "evidence": ["reports/phase22/life_days_scenarios.csv", "reports/phase22/hindcast_atus_2019_2023.csv"]}})
    # ---- V4 observatory pages -------------------------------------------------------------------------------------------------------
    SJ = "reports/phase23/sector_jobs_named.csv"
    sj = pd.read_csv(root / SJ, dtype={"sector": str}); sj = sj[(sj.horizon == 2030) & (sj.scenario == "base") & (sj.mechanism == "with_new_tasks")]
    up, dn = sj.loc[sj.jobs_vs_no_ai_k_median.idxmax()], sj.loc[sj.jobs_vs_no_ai_k_median.idxmin()]
    ks = lambda r: {"horizon": 2030, "scenario": "base", "mechanism": "with_new_tasks", "sector": r.sector}
    ins.append({"id": "industries", "title": "Industries: where AI adds or removes jobs (2030, base, with new tasks)", "answers": {
        "what_is_changing": [_S("Jobs versus the no-AI path differ by sector; the largest gain is {u} ({a} thousand) and the largest loss is {d} ({b} thousand).", u=Fact(SJ, "sector_name", ks(up)), a=Fact(SJ, "jobs_vs_no_ai_k_median", ks(up), "{:+,.0f}"), d=Fact(SJ, "sector_name", ks(dn)), b=Fact(SJ, "jobs_vs_no_ai_k_median", ks(dn), "{:+,.0f}"))],
        "why": [_S("Sector effects come from displacement, new tasks, product demand and AI-investment demand on shared draws that close to the economy total.", "assumption")],
        "when": [_S("Horizon 2030; the 2035 table is in the same file.", "assumption")],
        "who_benefits": [_S("Workers and firms in {u}: range {lo} to {hi} thousand jobs.", u=Fact(SJ, "sector_name", ks(up)), lo=Fact(SJ, "jobs_vs_no_ai_k_p10", ks(up), "{:+,.0f}"), hi=Fact(SJ, "jobs_vs_no_ai_k_p90", ks(up), "{:+,.0f}"))],
        "who_is_vulnerable": [_S("Workers in {d}: range {lo} to {hi} thousand jobs.", d=Fact(SJ, "sector_name", ks(dn)), lo=Fact(SJ, "jobs_vs_no_ai_k_p10", ks(dn), "{:+,.0f}"), hi=Fact(SJ, "jobs_vs_no_ai_k_p90", ks(dn), "{:+,.0f}"))],
        "opportunities": [_S("Sector-level demand gains point to where services are likely needed; they do not size any market.", "assumption")],
        "what_people_should_do": [_S("Check the sector you work in against the range, not the median alone.", "assumption")],
        "what_could_invalidate_it": [_S("Sector growth models did not beat an expanding-mean baseline in backtests (BDS 1992 to 2018 origins); this is a conditional simulation.", "assumption")],
        "evidence": ["reports/phase16/sector_jobs.csv", "reports/phase20/bds_growth_backtest.csv"]}})
    EL = "reports/phase19/element_outlook_2030.csv"
    el = pd.read_csv(root / EL); r_up, r_dn = el.loc[el.forecast_change_2025_30.idxmax()], el.loc[el.forecast_change_2025_30.idxmin()]
    ke = lambda r: {"Element ID": r["Element ID"]}
    ins.append({"id": "skills", "title": "Skills: which competencies are rising or declining to 2030", "answers": {
        "what_is_changing": [_S("The competency with the largest forecast rise in employment-weighted importance is {u} ({a}); the largest decline is {d} ({b}).", u=Fact(EL, "element_name", ke(r_up)), a=Fact(EL, "forecast_change_2025_30", ke(r_up), "{:+.3f}"), d=Fact(EL, "element_name", ke(r_dn)), b=Fact(EL, "forecast_change_2025_30", ke(r_dn), "{:+.3f}"))],
        "why": [_S("Direction is half of the 2020 to 2025 change in importance (half momentum), a rule that beat the no-change baseline out of sample.", "assumption")],
        "when": [_S("Horizon 2030.", "assumption")],
        "who_benefits": [_S("People whose work already uses {u}.", u=Fact(EL, "element_name", ke(r_up)))],
        "who_is_vulnerable": [_S("People whose value rests mainly on {d}.", d=Fact(EL, "element_name", ke(r_dn)))],
        "opportunities": [_S("Rising competencies with high transferability are the learning targets in the career pathway plans.", "assumption")],
        "what_people_should_do": [_S("Prefer building rising competencies that your occupation already touches.", "assumption")],
        "what_could_invalidate_it": [_S("Momentum rank correlation on the held-out period is {s}; effects specific to AI are unvalidated.", s=Fact("reports/phase19/element_backtest.csv", "spearman", {"method": "momentum"}, "{:.2f}"))],
        "evidence": ["reports/phase19/element_outlook_2030.csv", "reports/phase19/element_backtest.csv"]}})
    HO = "reports/phase18/emerging_hosts_2026.csv"
    ho = pd.read_csv(root / HO, dtype={"soc": str}).sort_values("new_titles_2026", ascending=False).iloc[0]; kh = {"soc": ho.soc}
    DB = "reports/phase18/dot_backtest_mean.csv"
    ins.append({"id": "emerging_occupations", "title": "Emerging occupations: where new job titles are appearing", "answers": {
        "what_is_changing": [_S("The occupation with the most job titles first appearing in O*NET since 2020 is {o} ({n} new titles).", o=Fact(HO, "occupation", kh), n=Fact(HO, "new_titles_2026", kh, "{:.0f}"))],
        "why": [_S("New titles cluster where technology changes tasks; titles are observed data, not a forecast of new occupations.", "assumption")],
        "when": [_S("Observed through 2026.", "assumption")],
        "who_benefits": [_S("Workers in hosts with many new titles have visible specialisation routes.", "assumption")],
        "who_is_vulnerable": [_S("Occupations without new titles show no sign of renewal in this data.", "assumption")],
        "opportunities": [_S("New titles are early signals of services or roles that employers are starting to name.", "assumption")],
        "what_people_should_do": [_S("Treat these as signals to read job postings for, not as a ranking of future occupations.", "assumption")],
        "what_could_invalidate_it": [_S("The past-emergence ranking reached top-k precision of {a} against {b} for a permutation null, so it does not predict new titles.", a=Fact(DB, "precision_at_20", {"method": "host_past_emergence"}, "{:.2f}"), b=Fact(DB, "precision_at_20", {"method": "permutation_null"}, "{:.2f}"))],
        "evidence": [HO, DB]}})
    OP = "reports/phase23/opportunities.csv"
    op = pd.read_csv(root / OP).iloc[0]; ko = {"id": op["id"]}
    ins.append({"id": "opportunities", "title": "Business opportunity records (unscored hypotheses)", "answers": {
        "what_is_changing": [_S("The largest exposed labour cost in the records is {t} in industry {i} (about {c} billion dollars a year of labour cost, an upper bound on spend, not a market size); that occupation changes by {j} percent versus no AI by 2030.", t=Fact(OP, "occupation_title", ko), i=Fact(OP, "industry", ko), c=Fact(OP, "labor_cost_busd", ko, "{:.0f}"), j=Fact(OP, "occupation_jobs_vs_no_ai_pct", ko, "{:+.2f}"))],
        "why": [_S("Tasks rated exposed to language models are performed by many workers, so assisted delivery is a candidate service.", "assumption")],
        "when": [_S("Exposure is today; adoption timing follows the scenarios.", "assumption")],
        "who_benefits": [_S("Employers who buy assisted delivery and entrepreneurs who build it, if demand exists (unknown).", "assumption")],
        "who_is_vulnerable": [_S("Incumbent providers of the same task.", "assumption")],
        "opportunities": [_S("Market size, revenue, profitability and acquisition cost are unknown for every record: {m}.", m=Fact(OP, "market_size", ko))],
        "what_people_should_do": [_S("Use records as a starting list for customer discovery; validate demand before investing.", "assumption")],
        "what_could_invalidate_it": [_S("Records carry the status {v}; sector growth models did not beat a baseline.", v=Fact(OP, "validation_status", ko))],
        "evidence": ["reports/phase20/opportunity_records.json", OP]}})
    # 5 career
    E = "reports/phase23/explanations.csv"
    ex = pd.read_csv(root / E)
    pers = []
    for prof, g in ex.groupby("profile"):
        st = g[g.path_type == "stay"]
        top = g[g.path_type != "stay"].sort_values("max_regret").head(1)
        a = {"what_is_changing": [], "why": [], "opportunities": [], "who_is_vulnerable": []}
        key = lambda r: {"profile": prof, "path_type": r.path_type}
        if len(st):
            r = st.iloc[0]
            a["who_is_vulnerable"].append(_S("Staying in {t}: worst-scenario 2030 demand change is {w} percent; label: {l}.", t=Fact(E, "title", key(r)), w=Fact(E, "worst_scenario_demand_pct", key(r), "{:+.1f}"), l=Fact(E, "stability_label", key(r))))
        if len(top):
            r = top.iloc[0]
            a["opportunities"].append(_S("Lowest-regret move: {t} ({p}); wage ratio {w}, worst-scenario demand {d} percent, feasibility {f}, education gap {e} years.",
                                         t=Fact(E, "title", key(r)), p=Fact(E, "path_type", key(r)), w=Fact(E, "wage_ratio", key(r), "{:.2f}"), d=Fact(E, "worst_scenario_demand_pct", key(r), "{:+.1f}"), f=Fact(E, "feasibility", key(r), "{:.2f}"), e=Fact(E, "edu_gap_years", key(r), "{:.1f}")))
            a["why"].append(_S("It ranks at the {p} level (share of feasible options at or below it) on wage and {q} on demand.", p=Fact(E, "wage_pct_among_feasible", key(r), "{:.0%}"), q=Fact(E, "demand_pct_among_feasible", key(r), "{:.0%}")))
        pers.append({"id": f"career_{prof}", "title": f"Career insight for example profile: {prof}", "answers": {
            "what_is_changing": a["what_is_changing"] or [_S("Demand for the current occupation differs by scenario (occupational demand model).", "assumption")], "why": a["why"] or [_S("See pathway table.", "assumption")],
            "when": [_S("Demand shown for 2030.", "assumption")], "who_benefits": a["opportunities"] or [_S("None identified.", "assumption")], "who_is_vulnerable": a["who_is_vulnerable"] or [_S("See stay option.", "assumption")],
            "opportunities": a["opportunities"] or [_S("None identified.", "assumption")], "what_people_should_do": [_S("Compare the lowest-regret move with staying; check the learning plan (ESCO prerequisites, no durations).", "assumption")],
            "what_could_invalidate_it": [_S("Feasibility is Census-level; outcomes after a move are not validated; profile is a worked example.", "assumption")],
            "evidence": ["reports/phase21/pathways_examples.csv", "reports/phase21/feasibility_backtest.csv"]}})
    return ins + pers


def render(insights: list[dict], root: Path) -> tuple[list[dict], list[dict]]:
    out, audits = [], []
    for i in insights:
        rec = {"id": i["id"], "title": i["title"], "answers": {}}
        for q in Q9:
            v = i["answers"][q]
            if q == "evidence":
                rec["answers"][q] = [{"file": x, "exists": (root / x).exists()} for x in v]; continue
            rec["answers"][q] = []
            for s in v:
                a = s.audit(root); audits.append(a); rec["answers"][q].append({"text": a["text"], "tag": a["tag"]})
        out.append(rec)
    return out, audits


def run(root: Path = Path("."), n_sim: int = 1000, n_rep: int = 200) -> dict:
    root = Path(root); o = root / OUT; o.mkdir(parents=True, exist_ok=True)
    A.scenario_comparison(root).to_csv(o / "scenario_comparison.csv", index=False)
    A.decomposition(root).to_csv(o / "decomposition.csv", index=False)
    A.sensitivity(root).to_csv(o / "sensitivity.csv", index=False)
    A.mechanism_sensitivity(root).to_csv(o / "mechanism_sensitivity.csv", index=False)
    b, ic = A.bottlenecks(root)
    b = b.rename(columns={"required_cagr": "required_raw", "capacity_cagr_p90": "capacity_raw"}); b["required_pct"] = b.required_raw * 100; b["capacity_p90_pct"] = b.capacity_raw * 100
    b.to_csv(o / "bottlenecks.csv", index=False); ic.to_csv(o / "infrastructure_effect.csv", index=False)
    A.opportunities(root).to_csv(o / "opportunities.csv", index=False)
    A.sector_jobs_named(root).to_csv(o / "sector_jobs_named.csv", index=False)
    A.explanations(root).to_csv(o / "explanations.csv", index=False)
    cp = A.change_points(root, n_sim); cp.to_csv(o / "change_points.csv", index=False)
    chk = A.changepoint_check(n_rep=n_rep, n_sim=300); json.dump(chk, open(o / "changepoint_check.json", "w"), indent=2)
    idx = A.evidence_index(root); idx.to_csv(o / "evidence_index.csv", index=False)
    A.retrieve  # noqa
    ins, audits = render(build_insights(root), root)
    json.dump(ins, open(o / "insights.json", "w"), indent=1); json.dump(audits, open(o / "insight_audit.json", "w"), indent=1)
    problems = verify(audits, root)
    summ = {"n_insights": len(ins), "n_statements": len(audits), "n_facts": sum(len(a["facts"]) for a in audits), "traceability_problems": problems,
            "n_changepoint_series": len(cp), "n_significant_fdr10": int(cp.significant_fdr10.sum()), "changepoint_check": chk, "evidence_rows": len(idx)}
    json.dump(summ, open(o / "summary.json", "w"), indent=2)
    from .report import write
    write(root, summ, ins, cp)
    return summ
