"""Opportunity records. A record is a specific, falsifiable hypothesis about a service, built only from graph/official data.
Each field is a dict {value, status, source}; status in sourced | derived | model_output | hypothesis | unknown.
Market size, revenue, profitability and CAC are ALWAYS 'unknown' (no source in the repository); the only money figure is
`exposed_labor_comp_busd`, a labour-cost upper bound on substitutable spend computed from OEWS jobs x wage x exposure share
and labelled as such. Records are listed with their evidence, never scored or converted to probabilities."""
from __future__ import annotations

import numpy as np
import pandas as pd

UNKNOWN_REASON = "no source in the repository (not estimated)"
MIN_JOBS = 5000
TOP_PER_INDUSTRY = 4
N_TASKS = 3


def F(value, status, source=""):
    return {"value": value, "status": status, "source": source}


def unknown(reason=UNKNOWN_REASON):
    return {"value": "unknown", "status": "unknown", "source": reason}


def _occ_exposure(nd, ed):
    perf = ed[ed.relation == "performs"][["src", "dst", "strength"]].rename(columns={"src": "occ", "dst": "task", "strength": "core"})
    ex = ed[ed.relation == "exposed_to"][["src", "value"]].rename(columns={"src": "task", "value": "exposure"})
    t = perf.merge(ex, on="task", how="left").merge(nd[nd.type == "task"][["id", "label"]].rename(columns={"id": "task", "label": "statement"}), on="task")
    t["labelled"] = t.exposure.notna()
    return t


def build(nd, ed, outlook, bds23, explorer, hosts, tech, kg_version, phase16_vintage) -> list[dict]:
    t = _occ_exposure(nd, ed)
    g = t.groupby("occ")
    occ = pd.DataFrame({"exposed_share": g.exposure.sum() / g.size(), "labelled_share": g.labelled.mean(), "n_tasks": g.size()})
    out = outlook[(outlook.horizon == 2030) & (outlook.scenario == "pooled") & (outlook.mechanism == "with_new_tasks")].set_index("soc")
    emp = ed[ed.relation == "employs"][["src", "dst", "value"]].rename(columns={"src": "ind", "dst": "occ", "value": "jobs"})
    emp = emp[emp.ind != "ind:99"]
    emp["soc"] = emp.occ.str[4:]
    emp = emp.merge(occ, left_on="occ", right_index=True, how="inner").merge(out[["occupation", "wage", "change_median_pct", "vs_no_ai_median_pct"]], left_on="soc", right_index=True, how="inner")
    emp = emp[(emp.jobs >= MIN_JOBS) & (emp.labelled_share >= 0.5) & emp.wage.notna()]
    emp["exposed_labor_comp_busd"] = emp.jobs * emp.wage * emp.exposed_share / 1e9
    emp = emp.sort_values("exposed_labor_comp_busd", ascending=False).groupby("ind").head(TOP_PER_INDUSTRY)
    bd = bds23.assign(sector=bds23.sector.astype(str)).query("year == 2023").set_index("sector")
    cap = explorer.assign(sector=explorer.sector.astype(str)).groupby("sector").capital_share_va.median()
    bn = ed[ed.relation == "constrains"].merge(nd[["id", "label"]], left_on="src", right_on="id")
    horizon = nd.loc[nd.id == "cap:llm_text", "attrs"].iloc[0]
    reg_occ = set(ed[ed.relation == "subject_to"].src)
    sk = ed[(ed.relation == "requires_skill") & ed.dst.str.startswith("onet:")] if ed.dst.str.startswith("onet:").any() else ed[ed.relation == "requires_skill"]
    ind_label = nd.set_index("id").label
    recs = []
    for i, r in enumerate(emp.itertuples(), 1):
        ind = r.ind[4:]
        tt = t[(t.occ == r.occ) & t.exposure.notna()].sort_values(["exposure", "core"], ascending=[False, True]).head(N_TASKS)
        b = bd.loc[ind] if ind in bd.index else None
        brow = bn[bn.dst == r.ind]
        sksel = sk[sk.src == r.occ].sort_values("value", ascending=False).head(8).dst.tolist()
        rec = {
            "id": f"opp:{ind}:{r.soc}", "kind": "task_substitution",
            "target_customer": F(f"employers in {ind_label[r.ind]}", "derived", f"OEWS May 2025 via KG {kg_version}") if b is None else
            F(f"employers in {ind_label[r.ind]} ({int(b.firms):,} firms, {int(b.estabs):,} establishments, BDS 2023)", "derived", f"Census BDS 2023; OEWS via KG {kg_version}"),
            "problem": F(f"{r.occupation} ({int(r.jobs):,} jobs in the industry) perform tasks rated exposed to LLMs (Eloundou et al.): " + " | ".join(tt.statement), "sourced", "O*NET 31.0 tasks; Eloundou et al. 2024 labels"),
            "proposed_service": F("AI-performed or AI-assisted delivery of: " + tt.statement.iloc[0], "hypothesis", "template over the most exposed task; not a validated product"),
            "evidence": F({"occupation": r.occ, "industry": r.ind, "exposed_task_share": round(float(r.exposed_share), 3), "labelled_task_share": round(float(r.labelled_share), 3),
                           "e1_tasks": int((tt.exposure == 1).sum()), "model_change_2030_pct_vs_no_ai": round(float(r.vs_no_ai_median_pct), 2)}, "derived", f"KG {kg_version}; Phase 16 {phase16_vintage}"),
            "exposed_labor_comp_busd": F(round(float(r.exposed_labor_comp_busd), 3), "derived", "OEWS jobs x mean wage x exposed task share; labour-cost upper bound, NOT market size"),
            "capital_requirements": F({"industry_capital_share_of_value_added": None if ind not in cap.index else round(float(cap[ind]), 3),
                                       "median_establishment_employment": None if b is None else round(float(b.emp / b.estabs), 1),
                                       "startup_capital_usd": "unknown"}, "derived", "Phase 10 explorer (BEA); Census BDS 2023"),
            "competition": F({"firms_in_industry": None if b is None else int(b.firms), "establishment_entry_rate_pct": None if b is None else float(b.estabs_entry_rate),
                              "establishment_exit_rate_pct": None if b is None else float(b.estabs_exit_rate), "named_incumbents": "unknown", "concentration": "unknown"}, "derived", "Census BDS 2023 (industry level, not service level)"),
            "technology_readiness": F({"llm_capability_horizon": horizon, "task_exposure_label": "E1 (direct)" if (tt.exposure == 1).any() else "E2 (with tools)", "trl": "unknown"}, "derived", "Phase 7 capability forecast; Eloundou et al. 2024"),
            "regulatory_constraints": F("occupation flagged licensed/high-consequence (derived flag, not a legal source)" if r.occ in reg_occ else "no flag in graph; legal review required", "derived" if r.occ in reg_occ else "unknown", "KG subject_to edges"),
            "bottlenecks": F([{"resource": x.label, "pressure": round(float(x.value), 2), "status": x.strength} for x in brow.itertuples()] or "none measured for this industry", "model_output", "Phase 10"),
            "skills_to_deliver": F(sksel, "sourced", "O*NET skills of the occupation being served"),
            "market_size": unknown(), "revenue": unknown(), "profitability": unknown(), "customer_acquisition_cost": unknown(),
            "validation_status": "unvalidated hypothesis",
        }
        recs.append(rec)
    # household time-saving records
    for e in ed[ed.relation == "time_saved_by"].itertuples():
        need = nd.set_index("id").label.get(e.src, e.src)
        served = ed[(ed.relation == "served_by") & (ed.src == e.src)].sort_values("value", ascending=False).head(3)
        recs.append({
            "id": f"opp:household:{e.src[5:]}:{e.dst[5:]}", "kind": "household_time",
            "target_customer": F("households", "assumption", "human_needs.yaml"),
            "problem": F(f"household time spent on {need}", "assumption", "human_needs.yaml (X mapping; ATUS in Phase 8)"),
            "proposed_service": F(f"{ind_label.get(e.dst, e.dst)} for {need}", "hypothesis", "human_needs.yaml time_saved_by (H)"),
            "evidence": F({"served_by_sector_share": {s.dst: float(s.value) for s in served.itertuples()}}, "assumption", "human_needs.yaml"),
            "exposed_labor_comp_busd": unknown("not a labour-substitution record"),
            "capital_requirements": unknown(), "competition": unknown(), "technology_readiness": unknown(), "regulatory_constraints": unknown(),
            "bottlenecks": F("none measured", "unknown", ""), "skills_to_deliver": unknown(),
            "market_size": unknown(), "revenue": unknown(), "profitability": unknown(), "customer_acquisition_cost": unknown(),
            "validation_status": "unvalidated hypothesis"})
    # emerging-activity signals (new market discovery): only signals, customer and problem unknown
    h = hosts[hosts.tech_titles.fillna(0) > 0].sort_values("tech_titles", ascending=False).head(8)
    for r in h.itertuples():
        recs.append({
            "id": f"opp:emerging:{r.soc}", "kind": "emerging_activity_signal",
            "target_customer": unknown(), "problem": unknown("signal only: new work appears here; the problem it solves is not identified"),
            "proposed_service": unknown(),
            "evidence": F({"occupation": r.occupation, "new_titles_2026": int(r.new_titles_2026), "technology_titles": int(r.tech_titles), "examples": str(r.tech_examples)[:200]}, "derived", "Phase 18 O*NET 2015/2020/2026 titles (hype/curation not separable; not validated)"),
            "exposed_labor_comp_busd": unknown("signal record"), "capital_requirements": unknown(), "competition": unknown(), "technology_readiness": unknown(),
            "regulatory_constraints": unknown(), "bottlenecks": F("none measured", "unknown", ""), "skills_to_deliver": unknown(),
            "market_size": unknown(), "revenue": unknown(), "profitability": unknown(), "customer_acquisition_cost": unknown(),
            "validation_status": "unvalidated signal"})
    return recs


def flatten(recs: list[dict]) -> pd.DataFrame:
    rows = []
    for r in recs:
        row = {}
        for k, v in r.items():
            if isinstance(v, dict) and "status" in v:
                row[k] = str(v["value"]); row[k + "_status"] = v["status"]; row[k + "_source"] = v["source"]
            else:
                row[k] = v
        rows.append(row)
    return pd.DataFrame(rows)


def match(recs: list[dict], user_skills: list[str]) -> pd.DataFrame:
    """Entrepreneur-specific view: overlap between the user's skill ids and the skills needed to deliver the service. Overlap is a
    fit feature, not a probability of success."""
    us = set(user_skills)
    rows = []
    for r in recs:
        need = r["skills_to_deliver"]["value"]
        if isinstance(need, list) and need:
            rows.append({"id": r["id"], "kind": r["kind"], "skill_overlap": len(us & set(need)) / len(need), "missing_skills": [s for s in need if s not in us]})
    return pd.DataFrame(rows).sort_values("skill_overlap", ascending=False)
