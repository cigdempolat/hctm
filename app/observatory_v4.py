"""HCTM Future Observatory V4: ten decision pages.

Run: streamlit run app/observatory_v4.py   (V3 views stay in app/observatory.py)

Each page opens with a decision summary (what changed, why, who benefits, who is vulnerable, opportunities, feasible actions, assumptions) built only from
saved Phase 23 insight records, then the evidence behind it, then confidence and unknowns. Unvalidated outputs are labelled; no composite score is shown as a probability."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports"
sys.path.insert(0, str(ROOT / "src"))

from hctm.observatory import provenance as PV  # noqa: E402
from hctm.observatory import v4 as V  # noqa: E402

PAGES = ["1 Civilization outlook", "2 Employment transformation", "3 Emerging occupations", "4 Future skills", "5 Emerging industries",
         "6 Business opportunity discovery", "7 Personal career navigator", "8 Life in 2030 and 2035", "9 Scenario comparison", "10 Research evidence and validation"]
ICON = {"validated": ":green[validated]", "partial": ":orange[partly validated]", "unvalidated": ":red[unvalidated]", "failed": ":red[failed backtest]", "illustrative": ":violet[illustrative]"}
TAGC = {"model": "blue", "assumption": "orange", "data": "green", "illustrative": "violet"}


@st.cache_data
def csv(rel: str, **kw):
    p = R / rel
    return pd.read_csv(p, **kw) if p.exists() else None


@st.cache_data
def js(rel: str):
    p = R / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def need(what: str, cmd: str):
    st.info(f"No saved outputs for {what}. Run `python -m hctm {cmd}` first.")


def sidebar():
    st.sidebar.title("HCTM Future Observatory V4")
    page = st.sidebar.radio("Page", PAGES, label_visibility="collapsed")
    st.sidebar.divider()
    h = st.sidebar.radio("Horizon", [2030, 2035], horizontal=True)
    sc = st.sidebar.radio("AI scenario", ["slow", "base", "fast"], index=1, horizontal=True)
    mech = st.sidebar.radio("New work created?", ["with_new_tasks", "demand_only"], format_func=lambda m: "Yes, some saved hours become new tasks" if m == "with_new_tasks" else "No, pessimistic bound")
    st.sidebar.caption("Conditional simulations: if AI follows this scenario, then... They are not predictions. Decision summaries show the 2030 base case with new tasks; the tables below follow the controls.")
    return page, h, sc, mech


def provenance(family: str, sc=None, mech=None, uncertainty: str = ""):
    c = PV.card(family, ROOT, sc, mech, uncertainty)
    st.caption(f"{c['type']} · data to {c['data_cutoff']} · {ICON[c['validation_status']]}")
    with st.expander("Confidence and unknowns: provenance"):
        st.markdown(f"- **Forecast:** {c['forecast']}\n- **Scenario:** {c['scenario']}" + (f"\n- **Mechanism:** {c['mechanism']}" if c["mechanism"] else "")
                    + (f"\n- **Uncertainty:** {c['uncertainty']}" if c["uncertainty"] else "") + f"\n- **Validation:** {c['validation']}")


def decision(insight_id: str):
    p = V.panel(ROOT, insight_id)
    if not p:
        return need("the insight engine", "phase23")
    with st.expander("Decision summary", expanded=True):
        for head, rows in p:
            st.markdown(f"**{head}**")
            for tag, text in rows:
                st.markdown(f":{TAGC[tag]}-background[{tag}] {text}")
        files = V.evidence_files(ROOT, insight_id)
        st.caption("Evidence: " + "; ".join(f"`{f['file']}`" for f in files))


# ---------------------------------------------------------------- 1
def civilization(h, sc, mech):
    st.header("Civilization outlook")
    decision("aggregate_employment")
    d = csv("phase23/scenario_comparison.csv")
    dc = csv("phase23/decomposition.csv")
    if d is None or dc is None:
        return need("Phase 23", "phase23")
    q = csv("phase16/decomposition_aggregate.csv")
    r = q[(q.horizon == h) & (q.scenario == sc) & (q.mechanism == mech)].iloc[0]
    c1, c2 = st.columns(2)
    c1.metric(f"Jobs vs no-AI path, {h}", f"{r.total_m_median:+.1f}M", help=f"10th to 90th percentile {r.total_m_p10:+.1f} to {r.total_m_p90:+.1f}M")
    c1.caption(f"range {r.total_m_p10:+.1f} to {r.total_m_p90:+.1f}M")
    c2.metric("Unemployment rate in the model", f"{r.unemployment_median:.1f}%", help=f"range {r.unemployment_p10:.1f} to {r.unemployment_p90:.1f}%")
    c2.caption(f"range {r.unemployment_p10:.1f} to {r.unemployment_p90:.1f}%")
    comp = [c for c in dc.columns if c.endswith("_m") and c not in ("total_m_median",) and not c.startswith("sum_") and c != "median_gap_m"]
    long = dc[(dc.horizon == h) & (dc.mechanism == mech)].melt(id_vars=["scenario"], value_vars=comp, var_name="channel", value_name="million jobs")
    st.subheader("Where the change comes from (median, million jobs vs no AI)")
    st.altair_chart(alt.Chart(long).mark_bar().encode(x=alt.X("scenario:N", sort=["slow", "base", "fast"]), y="million jobs:Q", color="channel:N", tooltip=["scenario", "channel", alt.Tooltip("million jobs:Q", format="+.2f")]), width="stretch")
    st.caption("Medians of channels do not add exactly to the median total (saved as `median_gap_m`). Fast 2035 with new tasks is an upper bound: investment demand with no labour-supply constraint.")
    provenance("macro", sc, mech, "10th to 90th percentile of 200 draws per scenario")
    st.subheader("Where we are today [data]")
    t = js("phase15/today.json")
    if t:
        a = t["genai_adoption"]
        st.markdown(f"- [data] {a['value']:.1f}{a['unit'].replace(' of US adults using generative AI', ' of US adults (series: generative AI use)')} as of {a['date']} ({a['source']}).\n- [data] No robust AI effect on US employment is visible through 2025 (Phase 8 event study; placebo of similar size).")
    res = csv("phase15/resources.csv")
    if res is not None:
        st.subheader("Resources: what stays scarce")
        st.dataframe(res.drop_duplicates("resource")[["resource", "status", "what_it_means_for_people", "validation"]], hide_index=True, width="stretch")
        provenance("resources")


# ---------------------------------------------------------------- 2
def employment(h, sc, mech):
    st.header("Employment transformation")
    decision("occupations")
    o = csv("phase16/occupation_outlook.csv", dtype={"soc": str})
    if o is None:
        return need("Phase 16", "phase16")
    pooled = o[(o.horizon == h) & (o.scenario == "pooled") & (o.mechanism == mech)].copy()
    c1, c2, c3 = st.columns(3)
    for c, cat in zip((c1, c2, c3), ["significantly less", "significantly more", "mixed / stable"]):
        g = pooled[pooled.category == cat]
        c.metric(cat.capitalize(), f"{len(g)} occupations"); c.caption(f"{g.emp_2025.sum()/1e6:.1f}M workers today; category uses all scenarios pooled")
    st.caption("Categories describe total job change including the pre-existing trend; 'AI effect' is the difference versus the no-AI path. No occupation gains much from AI demand alone (negative finding kept).")
    cols = ["occupation", "emp_2025", "change_median_pct", "change_p10_pct", "change_p90_pct", "vs_no_ai_median_pct", "bls_reference_pct", "main_driver"]
    sel = st.radio("Show", ["significantly less", "significantly more", "mixed / stable"], horizontal=True)
    t = pooled[pooled.category == sel].sort_values("change_median_pct", ascending=(sel != "significantly more"))
    st.dataframe(t[cols], hide_index=True, width="stretch", column_config={"emp_2025": st.column_config.NumberColumn("workers 2025", format="%d"),
                 "vs_no_ai_median_pct": st.column_config.NumberColumn("AI effect % vs no-AI", format="%.2f")})
    st.subheader("Why one occupation changes")
    pick = st.selectbox("Occupation", t.occupation.head(200).tolist() or pooled.occupation.tolist())
    row = pooled[pooled.occupation == pick].iloc[0]
    ch = pd.DataFrame({"channel": ["displaced", "new tasks", "product demand (direct)", "product demand (spillover)", "new activity (direct)", "new activity (spillover)"],
                       "thousand jobs": [row.displacement_k, row.new_tasks_k, row.product_demand_direct_k, row.product_demand_spillover_k, row.new_activity_direct_k, row.new_activity_spillover_k]})
    st.altair_chart(alt.Chart(ch).mark_bar().encode(y=alt.Y("channel:N", sort=None), x="thousand jobs:Q", color=alt.condition("datum['thousand jobs'] > 0", alt.value("#2e7d32"), alt.value("#c62828"))), width="stretch")
    provenance("occupations", None, mech, "ranges pool slow, base and fast draws")


# ---------------------------------------------------------------- 3
def emerging_occ(h, sc, mech):
    st.header("Emerging occupations")
    decision("emerging_occupations")
    st.warning("These are observed signals, not forecasts. The past-emergence ranking did not beat its null on the primary metric (Phase 18, Phase 24).")
    f = csv("phase18/emerging_hosts_2026.csv", dtype={"soc": str})
    if f is None:
        return need("Phase 18", "phase18")
    cols = [c for c in ["occupation", "new_titles_2026", "tech_titles", "examples", "tech_examples", "change_median_pct", "category", "hot_technologies"] if c in f.columns]
    st.dataframe(f.sort_values("new_titles_2026", ascending=False).head(40)[cols], hide_index=True, width="stretch")
    b = csv("phase18/dot_backtest_mean.csv")
    if b is not None:
        with st.expander("Backtest on historical DOT editions (kept visible)"):
            st.dataframe(b, hide_index=True, width="stretch")
    provenance("emergence")


# ---------------------------------------------------------------- 4
def skills(h, sc, mech):
    st.header("Future skills")
    decision("skills")
    fc = csv("phase19/element_outlook_2030.csv")
    if fc is None:
        return need("Phase 19", "phase19")
    cols = [c for c in ["element_name", "domain", "change_2020_25", "forecast_change_2025_30", "ai_relative_pp_median", "ai_relative_pp_p10", "ai_relative_pp_p90"] if c in fc.columns]
    c1, c2 = st.columns(2)
    c1.markdown("**Rising**"); c1.dataframe(fc.sort_values("forecast_change_2025_30", ascending=False).head(15)[cols], hide_index=True, width="stretch")
    c2.markdown("**Declining**"); c2.dataframe(fc.sort_values("forecast_change_2025_30").head(15)[cols], hide_index=True, width="stretch")
    st.caption("Direction to 2030 is half of the 2020 to 2025 change (validated). AI columns are scenario-conditioned and unvalidated.")
    tech = csv("phase19/technology_outlook.csv")
    if tech is not None:
        st.markdown("**Specific technologies gaining users** (weak validation: rank correlation about 0.19)")
        t = tech[tech["specific"] & tech["in_demand31"].fillna(False).astype(bool) & (tech["status"] == "listed both")]
        st.dataframe(t.sort_values("momentum_25_31", ascending=False).head(20)[["label", "r25", "r31", "momentum_25_31"]], hide_index=True, width="stretch")
    provenance("skills")


# ---------------------------------------------------------------- 5
def industries(h, sc, mech):
    st.header("Emerging industries")
    decision("industries")
    sj = csv("phase23/sector_jobs_named.csv", dtype={"sector": str})
    if sj is None:
        return need("Phase 23", "phase23")
    d = sj[(sj.horizon == h) & (sj.scenario == sc) & (sj.mechanism == mech)].sort_values("jobs_vs_no_ai_k_median")
    base = alt.Chart(d).encode(y=alt.Y("sector_name:N", sort=None, title=None))
    st.altair_chart(base.mark_bar(opacity=.3).encode(x="jobs_vs_no_ai_k_p10:Q", x2="jobs_vs_no_ai_k_p90:Q") + base.mark_tick(thickness=3, size=16, color="black").encode(x=alt.X("jobs_vs_no_ai_k_median:Q", title="thousand jobs vs no AI (bar = 80% range)")), width="stretch")
    bt = csv("phase20/bds_growth_backtest.csv")
    if bt is not None:
        with st.expander("Sector growth models: backtest (none beat the baseline)"):
            st.dataframe(bt.iloc[:, :6], hide_index=True, width="stretch")
    provenance("industries", sc, mech, "80% range over draws")


# ---------------------------------------------------------------- 6
def opportunities(h, sc, mech):
    st.header("Business opportunity discovery")
    decision("opportunities")
    st.warning("Records are unvalidated hypotheses. Market size, revenue, profitability and customer acquisition cost are unknown for every record; exposed labour cost is an upper bound on spend, not a market.")
    recs = csv("phase20/opportunity_records.csv")
    if recs is None:
        return need("Phase 20", "phase20")
    kinds = st.multiselect("Kind", sorted(recs.kind.unique()), default=sorted(recs.kind.unique()))
    q = st.text_input("Search service, problem or customer")
    v = recs[recs.kind.isin(kinds)]
    if q:
        m = v[["proposed_service", "problem", "target_customer"]].fillna("").agg(" ".join, axis=1).str.contains(q, case=False)
        v = v[m]
    v = v.sort_values("exposed_labor_comp_busd", ascending=False, na_position="last")
    st.dataframe(v[["id", "kind", "proposed_service", "target_customer", "exposed_labor_comp_busd", "validation_status"]].head(60), hide_index=True, width="stretch",
                 column_config={"exposed_labor_comp_busd": st.column_config.NumberColumn("exposed labour cost, $B (not market size)", format="%.1f")})
    if len(v):
        pick = st.selectbox("Record", v.id.head(60).tolist())
        r = v[v.id == pick].iloc[0]
        for f in ["target_customer", "problem", "proposed_service", "evidence", "exposed_labor_comp_busd", "market_size", "revenue", "profitability", "customer_acquisition_cost"]:
            if f in r.index:
                st.markdown(f"- **{f.replace('_', ' ')}** ({r.get(f + '_status', 'unknown')}): {r[f]}")
    provenance("industries")


# ---------------------------------------------------------------- 7
@st.cache_resource
def _career_ctx():
    from hctm.careers_v2 import run as RN
    from hctm.config import Paths
    return RN.build_context(Paths(ROOT))[0]


def navigator(h, sc, mech):
    st.header("Personal career navigator")
    st.caption("Moves that are feasible from your current occupation, with demand under all three scenarios. Outcomes are modelled, not observed; nothing here predicts your own result.")
    ex = csv("phase21/pathways_examples.csv", dtype={"soc": str})
    if ex is None:
        return need("Phase 21", "phase21")
    live = st.toggle("Use my own profile (runs the engine, about 10 s)", value=False)
    if not live:
        name = st.selectbox("Example profile", sorted(ex.profile.unique()))
        df = ex[ex.profile == name]
        insight = f"career_{name}"
    else:
        try:
            ctx = _career_ctx()
        except Exception as e:
            return st.warning(f"Live engine unavailable on this machine ({e}). Use the example profiles.")
        from hctm.careers_v2 import engine as EN
        occ = ctx.occ[ctx.ok]
        soc = st.selectbox("Your occupation", occ.index.tolist(), format_func=lambda s: f"{occ.loc[s, 'occupation']} ({s})")
        a, b, c = st.columns(3)
        mw = a.slider("Minimum wage ratio of new job vs current", 0.5, 1.5, 0.75, 0.05)
        mt = b.slider("Maximum training years", 0.0, 6.0, 4.0, 0.5)
        wts = {k: c.slider(f"weight: {k}", 0.0, 3.0, 1.0, 0.5) for k in ["income", "demand", "downside", "feasibility", "training"]}
        df = EN.pathways(ctx, EN.Profile2(soc, min_wage_ratio=mw, max_training_years=mt, weights=wts))
        insight = None
    st.subheader("Staying")
    stay = df[df.path_type == "stay"]
    if len(stay):
        s = stay.iloc[0]
        st.markdown(f"**{s.title}**: {s.stability_label}. Demand change to 2030 slow / base / fast: {s.demand_slow_pct:+.1f}% / {s.demand_base_pct:+.1f}% / {s.demand_fast_pct:+.1f}%." + (f" {s.justification}" if isinstance(s.justification, str) else ""))
    if insight:
        decision(insight)
    ok = df[df.feasible & df.robust_rank.notna() & (df.path_type != "stay")].sort_values("robust_rank")
    kind = st.radio("Move type", ["adjacent", "multi_step", "leadership"], horizontal=True, format_func=lambda k: {"adjacent": "Adjacent", "multi_step": "Multi-step", "leadership": "Leadership"}[k])
    t = ok[ok.path_type == kind].head(8)
    st.dataframe(t[["title", "via", "wage_ratio", "demand_slow_pct", "demand_base_pct", "demand_fast_pct", "downside_slow_pct", "edu_gap_years", "feasibility", "max_regret", "stability_label"]],
                 hide_index=True, width="stretch", column_config={"feasibility": st.column_config.NumberColumn("feasibility percentile", format="%.2f"), "max_regret": st.column_config.NumberColumn("max regret (rank units, not a probability)", format="%.2f"),
                                                                    "wage_ratio": st.column_config.NumberColumn("wage vs now", format="%.2f")})
    st.caption("Feasibility is a percentile of a leave-family-out validated move model (it beat similarity and destination size). Regret ranks options across slow, base and fast demand with your weights. Emerging specialties are not offered because no emergence model was promoted.")
    provenance("recommendations")


# ---------------------------------------------------------------- 8
def life(h, sc, mech):
    st.header("Life in 2030 and 2035")
    decision("daily_life")
    L = csv("phase22/life_days_scenarios.csv")
    if L is None:
        return need("Phase 22", "phase22")
    if h == 2035:
        st.info("2035 shows scenario composition only; technology time savings are modelled for 2030 only.")
    d = L[(L.horizon == h) & (L.scenario == sc) & (L.mechanism == mech) & (L.tech == L.tech.iloc[0])]
    d = d if len(d) else L[(L.horizon == h) & (L.scenario == sc) & (L.mechanism == mech)]
    acts = ["work", "household", "leisure", "personal_care", "eating", "education", "care_household", "purchasing", "phone_mail", "civic"]
    st.dataframe(d[["group", "share"] + [a for a in acts if a in d.columns]].round(2), hide_index=True, width="stretch")
    st.caption("Minutes per day by employment group (ATUS 2023 to 2024), reweighted by scenario shares. Observed associations, not causal: unemployed people report more leisure and less work than full-time workers.")
    bs = csv("phase22/budget_income_sweep.csv")
    if bs is not None:
        with st.expander("Household budgets under income changes (sweep, not a forecast)"):
            st.dataframe(bs.head(40), hide_index=True, width="stretch")
    from hctm.observatory import narrative as NV
    with st.expander("Illustrative day"):
        st.warning("Illustrative story assembled from model outputs; not a measured prediction about any person.")
        try:
            ps = NV.profiles(ROOT)
            pick = st.selectbox("Person", [p["profile"]["id"] for p in ps], format_func=lambda i: next(f"{p['profile']['name']}, {p['profile']['age']}" for p in ps if p["profile"]["id"] == i))
            lines = NV.day(ROOT, pick, h, sc, mech)
            shown = [(t_, x) for t_, x in lines if "chance" not in x.lower()]
            if len(shown) < len(lines):
                st.caption("Lines that express personal outcomes as percent chances are hidden: the model does not validate them for an individual.")
            for tag, text in shown:
                st.markdown(f":{TAGC.get(tag, 'violet')}-background[{tag}] {text}")
        except Exception as e:
            st.caption(f"Narrative unavailable ({e}).")
    provenance("narrative", sc, mech)


# ---------------------------------------------------------------- 9
def scenarios(h, sc, mech):
    st.header("Scenario comparison")
    decision("bottlenecks")
    s = csv("phase23/scenario_comparison.csv")
    if s is None:
        return need("Phase 23", "phase23")
    st.subheader("Slow, base and fast side by side")
    st.dataframe(s[s.horizon == h][["mechanism", "total_slow_m", "total_base_m", "total_fast_m", "total_spread_m", "u_slow", "u_base", "u_fast"]].round(2), hide_index=True, width="stretch")
    st.caption("Faster AI does not always mean more unemployment in the model: investment demand offsets displacement. Treat the spread as the planning input.")
    m = csv("phase23/mechanism_sensitivity.csv")
    if m is not None:
        st.subheader("How much one assumption matters: new-task creation")
        st.dataframe(m[m.horizon == h][["scenario", "total_demand_only_m", "total_with_new_tasks_m", "reinstatement_effect_m", "u_demand_only", "u_with_new_tasks"]].round(2), hide_index=True, width="stretch")
    se = csv("phase23/sensitivity.csv")
    if se is not None:
        out = st.selectbox("Output", sorted(se.output.unique()))
        d = se[se.output == out].sort_values("ST", ascending=False)
        st.altair_chart(alt.Chart(d).mark_bar().encode(y=alt.Y("assumption:N", sort=None), x=alt.X("ST:Q", title="total-effect index (share of output variance)")), width="stretch")
    b = csv("phase23/bottlenecks.csv")
    if b is not None:
        st.subheader("Resource bottlenecks")
        st.dataframe(b[["resource", "case", "required_pct", "capacity_p90_pct", "pressure", "binding"]].round(2), hide_index=True, width="stretch")
    st.caption("For a live run with your own assumptions use the V3 simulator: `streamlit run app/observatory.py`.")
    provenance("macro", sc, mech)


# ---------------------------------------------------------------- 10
def evidence(h, sc, mech):
    st.header("Research evidence and validation")
    st.markdown("A predictive model is **production** only if its improvement over the best named baseline has a 95% confidence interval above zero. Otherwise it is **experimental** and excluded from recommendations. Failures stay visible.")
    reg = csv("phase24/model_registry.csv")
    if reg is None:
        return need("Phase 24", "phase24")
    sm = js("phase24/summary.json")
    c1, c2, c3 = st.columns(3)
    c1.metric("Tests", sm["n_tests"]); c2.metric("Beat their baseline", sm["n_production"]); c3.metric("Experimental", sm["n_experimental"])
    st.dataframe(reg[["component", "model", "baseline", "metric", "gain", "ci_low", "ci_high", "result", "eligibility"]].round(4), hide_index=True, width="stretch")
    for rel, lab in [("phase24/calibration.csv", "Calibration of interval forecasts"), ("phase24/identities.csv", "Accounting and traceability identities"),
                     ("phase24/recommendation_eval.csv", "Recommendation evaluation across scenarios (modelled outcomes)"), ("phase24/failures_preserved.csv", "Failures and limits preserved"),
                     ("phase24/prospective_status.csv", "Forecasts registered in advance")]:
        d = csv(rel)
        if d is not None:
            with st.expander(lab):
                st.dataframe(d, hide_index=True, width="stretch")
    rows = [{"forecast": PV.FAMILY[k][0], "status": PV.STATUS[k], "evidence": PV.FAMILY[k][1]} for k in PV.FAMILY]
    with st.expander("Status of every forecast family"):
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    for rel, lab in [("reports/phase24/report.md", "Phase 24 validation report"), ("docs/v4/VALIDATION_LOG.md", "V4 validation log"), ("docs/MODEL_CARD.md", "Model card")]:
        p = ROOT / rel
        if p.exists():
            with st.expander(lab):
                st.markdown(p.read_text(encoding="utf-8")[:60000])


VIEWS = dict(zip(PAGES, [civilization, employment, emerging_occ, skills, industries, opportunities, navigator, life, scenarios, evidence]))


def main():
    st.set_page_config(page_title="HCTM Future Observatory V4", layout="wide")
    page, h, sc, mech = sidebar()
    VIEWS[page](h, sc, mech)
    st.sidebar.divider()
    st.sidebar.caption("Repo: github.com/cigdempolat/hctm")


main()
