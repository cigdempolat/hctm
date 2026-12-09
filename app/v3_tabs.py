"""V3 dashboard screens (Phases 8-12). Each screen reads saved outputs in reports/ only; the career planner also
runs the recommendation engine live (cached) on the user's machine. Tags follow the reports:
[data] observed, [L] official projection, [model] HCTM conditional simulation, [X] assumption."""
from __future__ import annotations

from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

SECTOR_NAMES = {"11": "Agriculture", "21": "Mining", "22": "Utilities", "23": "Construction", "31-33": "Manufacturing",
                "42": "Wholesale", "44-45": "Retail", "48-49": "Transportation", "51": "Information", "52": "Finance",
                "53": "Real estate", "54": "Professional services", "55": "Management", "56": "Admin and support",
                "61": "Education", "62": "Health and social assistance", "71": "Arts and recreation",
                "72": "Accommodation and food", "81": "Other services", "99": "Government"}


def _report(R: Path, rel: str, label: str = "Full report"):
    p = R / rel
    if p.exists():
        with st.expander(label):
            st.markdown(p.read_text(encoding="utf-8"))


def _note(text: str):
    st.caption(text)


# ------------------------------------------------------------------ Phase 8
def phase8(R: Path, csv, js, missing):
    eco, mech, sob = csv("phase8/economy_2030.csv"), csv("phase8/structural_mechanisms.csv"), csv("phase8/structural_sobol_jobs_change_m.csv")
    if eco is None:
        return missing("Phase 8")
    st.subheader("Scientific audit: corrected 2030 economy, uncertainty and early evidence")
    _note("[model] Multi-sector stock-flow model; 2030 vs a no-AI run. Conditional simulations, not predictions.")
    base = eco[(eco["policy"] == "status_quo") & (eco["ai_investment"] == True)]  # noqa: E712
    cols = st.columns(len(base))
    for c, (_, r) in zip(cols, base.iterrows()):
        c.metric(f"{r['scenario']} scenario: jobs vs no-AI", f"{r['jobs_change_m']:+.1f}M",
                 help=f"80% range {r['jobs_p10_m']:+.1f} to {r['jobs_p90_m']:+.1f}M")
        c.caption(f"Unemployment {r['unemployment_rate']:.1f}% | real GDP {r['real_gdp_pct']:+.1f}%")
    st.markdown("**Policies compared** (real income change by income fifth, 2030) [model]")
    sc = st.selectbox("Scenario", list(eco["scenario"].unique()), index=1, key="p8s")
    q = eco[(eco["scenario"] == sc) & (eco["ai_investment"] == True)].melt(  # noqa: E712
        id_vars=["policy"], value_vars=[f"real_income_q{k}_pct" for k in range(1, 6)], var_name="quintile", value_name="pct")
    q["quintile"] = q["quintile"].str.extract(r"q(\d)")[0].map(lambda k: f"Q{k}")
    st.altair_chart(alt.Chart(q).mark_bar().encode(x=alt.X("quintile:N", title="income fifth (Q1 lowest)"), y=alt.Y("pct:Q", title="% change"),
                                                   color="policy:N", xOffset="policy:N", tooltip=["policy", "quintile", alt.Tooltip("pct:Q", format=".2f")]),
                    width="stretch")
    c1, c2 = st.columns(2)
    if mech is not None:
        c1.markdown("**Which mechanism? (base scenario)** [model]")
        c1.altair_chart(alt.Chart(mech).mark_bar().encode(
            y=alt.Y("mechanism:N", sort="-x", title=None, axis=alt.Axis(labelLimit=320)), x=alt.X("jobs_change_m:Q", title="jobs vs no-AI, millions"),
            tooltip=["mechanism", alt.Tooltip("jobs_change_m:Q", format=".1f"), alt.Tooltip("unemployment_rate:Q", format=".1f")]),
            width="stretch")
    if sob is not None:
        s = sob.rename(columns={sob.columns[0]: "input"})
        c2.markdown("**What drives the uncertainty? (total Sobol index, jobs)** [model]")
        c2.altair_chart(alt.Chart(s).mark_bar().encode(y=alt.Y("input:N", sort="-x", title=None), x=alt.X("ST:Q", title="share of variance"),
                                                      tooltip=["input", alt.Tooltip("ST:Q", format=".2f")]), width="stretch")
        c2.caption("The new-tasks (reinstatement) hypothesis dominates; it is class H until estimated from data.")
    cr = csv("phase8/causal_robustness.csv")
    if cr is not None:
        st.markdown("**Early evidence: has AI already changed employment? (event study, % per sd of exposure, 2025)** [data]")
        st.dataframe(cr, hide_index=True, width="stretch")
        st.caption("Confidence intervals include zero; a 2020 placebo shows effects of similar size - no robust AI employment effect through 2025.")
    cal = csv("phase8/calibration_scores.csv")
    if cal is not None:
        with st.expander("Forecast calibration (80% interval coverage by method)"):
            st.dataframe(cal, hide_index=True, width="stretch")
    adv = csv("phase8/adversarial.csv")
    if adv is not None:
        with st.expander(f"Stress tests: {int(adv['identities_and_bounds_pass'].sum())} of {len(adv)} pass accounting identities and bounds"):
            st.dataframe(adv[["case", "identities_and_bounds_pass", "jobs_change_m", "unemployment_rate", "q1_income_pct"]], hide_index=True, width="stretch")
    _report(R, "phase8/report.md", "Phase 8 audit report")


# ------------------------------------------------------------------ Phase 9 / 9b
def phase9(R: Path, csv, js, missing):
    cand = csv("phase9/candidates.csv")
    if cand is None:
        return missing("Phase 9")
    st.subheader("Emerging work and future human needs")
    t1, t2, t3, t4 = st.tabs(["Emerging occupations", "Household needs 2030", "Time use 2003-2024", "Network unemployment"])
    with t1:
        _note("[data]/[model] Candidates from O*NET emerging tasks. The index is a descriptive ranking, not a probability. "
              "Backtest: these text signals did NOT anticipate the 2018 occupation reclassification (AUC about 0.5).")
        top = cand[cand["part_of"].isna()].copy()
        st.altair_chart(alt.Chart(top.head(15)).mark_bar().encode(
            y=alt.Y("label:N", sort="-x", title=None), x=alt.X("index:Q", title="Emerging Occupation Index"),
            tooltip=["label", "n_evidence", alt.Tooltip("novelty:Q", format=".2f"), "host_occupations"]), width="stretch")
        cls = csv("phase9b/phase9_candidate_classes.csv")
        if cls is not None:
            st.markdown("**Novel, renamed or hype?** (evidence-gated rules)")
            st.dataframe(cls, hide_index=True, width="stretch")
        auc = csv("phase9/backtest/auc.csv")
        if auc is not None:
            with st.expander("Historical backtest: 2015 signals vs 2018 SOC restructuring (AUC, 95% interval)"):
                st.dataframe(auc, hide_index=True, width="stretch")
    with t2:
        dom = csv("phase9b/domain_demand_2030.csv")
        if dom is None:
            missing("Phase 9b")
        else:
            dom = dom.rename(columns={dom.columns[0]: "domain"})
            _note("[model]/[assumption] 2030 change in household spending by need domain, $M (median and 90% range). "
                  "Total spending is held fixed: savings from AI are re-spent elsewhere. Not yet validated against history.")
            base = alt.Chart(dom).encode(y=alt.Y("domain:N", sort="x", title=None))
            st.altair_chart(base.mark_rule().encode(x=alt.X("p5:Q", title="$M per year"), x2="p95:Q") +
                            base.mark_point(filled=True, size=80).encode(x="median:Q", tooltip=["domain", alt.Tooltip("median:Q", format=",.0f")]),
                            width="stretch")
            hrs = csv("phase9b/time_use_change_2030_minutes.csv")
            if hrs is not None:
                st.markdown("**Minutes per day, population average, 2030 vs today** [model]")
                st.dataframe(hrs.rename(columns={hrs.columns[0]: "activity"}).round(1), hide_index=True, width="stretch")
            jobs = csv("phase9b/sector_jobs_2030.csv")
            if jobs is not None:
                with st.expander("Jobs by sector from the needs engine"):
                    st.dataframe(jobs.rename(columns={jobs.columns[0]: "sector"}).round(0), hide_index=True, width="stretch")
    with t3:
        lei = csv("phase9b/atus_leisure_minutes_2003_2024.csv")
        if lei is None:
            missing("ATUS history")
        else:
            _note("[data] American Time Use Survey microdata, minutes per day, all persons 15+. Technology changed what people do "
                  "with the same free time (games up, socializing and reading down).")
            long = lei.melt(id_vars="TUYEAR", var_name="activity", value_name="minutes")
            pick = st.multiselect("Activities", sorted(long["activity"].unique()), default=["games", "computer_leisure", "socializing", "reading"])
            st.altair_chart(alt.Chart(long[long["activity"].isin(pick)]).mark_line(point=True).encode(
                x=alt.X("TUYEAR:O", title=None), y=alt.Y("minutes:Q"), color="activity:N", tooltip=["TUYEAR", "activity", alt.Tooltip("minutes:Q", format=".1f")]),
                width="stretch")
            hc = csv("phase9b/hindcast_leisure.csv")
            if hc is not None:
                with st.expander("Hindcast 2003-07 -> 2015-19: can reallocation rules predict leisure composition? (minutes per day)"):
                    st.dataframe(hc.rename(columns={hc.columns[0]: "activity"}).round(1), hide_index=True, width="stretch")
    with t4:
        net = csv("phase9b/network_unemployment_2030.csv")
        if net is None:
            missing("network model")
        else:
            _note("[model] del Rio-Chanona et al. occupational mobility network (exact replication) driven by HCTM's 2030 AI shock. "
                  "Total demand constant: a reallocation, not a level shock. Complete network = no mobility frictions.")
            g = net.groupby("classification")[["du_network_pp", "du_complete_pp"]].mean().reset_index()
            st.altair_chart(alt.Chart(g).mark_bar().encode(
                y=alt.Y("classification:N", sort="-x", title=None), x=alt.X("du_network_pp:Q", title="unemployment change, pp (with network)"),
                tooltip=["classification", alt.Tooltip("du_network_pp:Q", format=".2f"), alt.Tooltip("du_complete_pp:Q", format=".3f")]),
                width="stretch")
            st.dataframe(net.sort_values("du_network_pp", ascending=False)[["label", "demand_change_pct", "du_network_pp", "du_complete_pp"]].head(20).round(2),
                         hide_index=True, width="stretch")
    _report(R, "phase9b/report.md", "Phase 9b report")


# ------------------------------------------------------------------ Phase 10
def phase10(R: Path, csv, js, missing):
    ex = csv("phase10/opportunity_explorer.csv")
    if ex is None:
        return missing("Phase 10")
    st.subheader("Industry and business opportunity explorer")
    _note("Attractiveness (size, BLS growth, long-run growth, HCTM AI effect, robustness) is shown separately from sector "
          "profitability and competition proxies. No revenue or margin is forecast. [data]/[L]/[model]")
    ex["sector_name"] = ex["sector"].astype(str).map(SECTOR_NAMES)
    c1, c2 = st.columns([1, 2])
    secs = c1.multiselect("Sectors", sorted(ex["sector_name"].dropna().unique()))
    prof = c1.multiselect("Profile", sorted(ex["profile"].unique()))
    mask = pd.Series(True, index=ex.index)
    if secs:
        mask &= ex["sector_name"].isin(secs)
    if prof:
        mask &= ex["profile"].isin(prof)
    d = ex[mask]
    c2.altair_chart(alt.Chart(d).mark_circle().encode(
        x=alt.X("attractiveness:Q"), y=alt.Y("margin_proxy:Q", title="sector margin proxy (GOS / output)"),
        size=alt.Size("output_2025_musd:Q", legend=None), color="profile:N",
        tooltip=["title", "sector_name", alt.Tooltip("attractiveness:Q", format=".2f"), alt.Tooltip("bls_real_cagr_2025_35:Q", format=".1%"),
                 alt.Tooltip("ai_delta_median_pct:Q", format=".1f"), alt.Tooltip("churn:Q", format=".1f")]).properties(height=380),
        width="stretch")
    st.dataframe(d[["title", "sector_name", "output_2025_musd", "bls_real_cagr_2025_35", "real_cagr_1997_2025", "ai_delta_median_pct",
                    "share_draws_positive", "margin_proxy", "churn", "attractiveness", "profile"]].round(3), hide_index=True, width="stretch")
    st.markdown("**Bottlenecks: required growth / growth sustained in good decades** (>1 = faster than ever sustained) [data]/[L]/[model]")
    b = csv("phase10/bottlenecks_measured.csv")
    if b is not None:
        b["label"] = b["resource"] + " - " + b["case"]
        st.altair_chart(alt.Chart(b).mark_bar().encode(
            y=alt.Y("label:N", sort="-x", title=None, axis=alt.Axis(labelLimit=420)), x=alt.X("pressure:Q"), color=alt.condition("datum.pressure > 1", alt.value("#c0392b"), alt.value("#7f8c8d")),
            tooltip=["label", alt.Tooltip("required_cagr:Q", format=".2%"), alt.Tooltip("capacity_cagr_p90:Q", format=".2%"), alt.Tooltip("pressure:Q", format=".2f")]),
            width="stretch")
    other = js("phase10/bottlenecks_other.json")
    if other:
        with st.expander("Attention, distribution, intelligence; unvalidated: trust, land, regulation"):
            st.json(other)
    cards = sorted((R / "phase10" / "cards").glob("*.md"))
    if cards:
        pick = st.selectbox("Opportunity card", [c.stem for c in cards], format_func=lambda s: (R / "phase10" / "cards" / f"{s}.md").read_text().splitlines()[0][2:])
        st.markdown((R / "phase10" / "cards" / f"{pick}.md").read_text(encoding="utf-8"))
    _report(R, "phase10/report.md", "Phase 10 report")


# ------------------------------------------------------------------ Phase 11
def phase11(R: Path, csv, js, missing):
    m = csv("phase11/skill_metrics.csv")
    if m is None:
        return missing("Phase 11")
    st.subheader("Future skill intelligence")
    m = m.rename(columns={m.columns[0]: "id"})
    m["element"] = m["id"].str.split(" ", n=1).str[1] + m["type"].map({"knowledge": " [K]", "skill": ""})
    _note("[model] Relative AI effect = change in the skill's weight in remaining human work by 2030 (HCTM scenarios), "
          "robust share = share of scenario draws in which its weight rises. Wage correlation and transferability [data].")
    kind = st.radio("Show", ["all", "skill", "knowledge"], horizontal=True)
    d = m if kind == "all" else m[m["type"] == kind]
    st.altair_chart(alt.Chart(d).mark_circle(size=90).encode(
        x=alt.X("rel_ai_effect_median_pp:Q", title="relative AI effect, pp (right = gains weight)"),
        y=alt.Y("wage_corr:Q", title="wage correlation"), color=alt.Color("robust_share:Q", scale=alt.Scale(scheme="redyellowgreen")),
        tooltip=["element", alt.Tooltip("rel_ai_effect_median_pp:Q", format=".2f"), alt.Tooltip("robust_share:Q", format=".2f"),
                 alt.Tooltip("wage_corr:Q", format=".2f"), alt.Tooltip("transfer_emp_share:Q", format=".2f")]).properties(height=420),
        width="stretch")
    st.dataframe(d[["element", "durable_value", "rel_ai_effect_median_pp", "robust_share", "complementarity", "wage_corr",
                    "transfer_emp_share", "education_years_top_quartile_users"]].round(3), hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    fc = csv("phase11/validation_skill_forecast.csv")
    if fc is not None:
        c1.markdown("**Backtest: forecasting 2015-25 skill-intensity change** [data]")
        c1.dataframe(fc, hide_index=True, width="stretch")
        c1.caption("Trend extrapolation has almost no rank skill, so HCTM does not extrapolate skill trends.")
    hot = csv("phase11/validation_hot_technologies.csv")
    if hot is not None:
        c2.markdown("**Did O*NET 'hot' technologies (2020) last longer?** [data]")
        c2.dataframe(hot, hide_index=True, width="stretch")
        c2.caption("No: the hot flag is not used as a demand signal.")
    nodes, edges = R / "phase11" / "graph_nodes.csv.gz", R / "phase11" / "graph_edges.csv.gz"
    if nodes.exists():
        st.markdown("**Knowledge graph: look up an occupation**")
        N = _graph_nodes(str(nodes))
        E = _graph_edges(str(edges))
        occ = N[N["type"] == "occupation"].sort_values("label")
        o = st.selectbox("Occupation", occ["id"], format_func=lambda i: occ.set_index("id").loc[i, "label"], key="g_occ")
        lab = N.set_index("id")["label"]
        sk = E[(E["source"] == o) & (E["type"] == "requires")].sort_values("weight", ascending=False).head(10)
        tk = E[(E["source"] == o) & (E["type"] == "performs")].head(8)
        te = E[(E["source"] == o) & (E["type"] == "uses")].head(12)
        ind = E[(E["source"] == o) & (E["type"] == "employed_in")].sort_values("weight", ascending=False)
        a, b = st.columns(2)
        a.markdown("Top skills/knowledge (importance 1-5): " + ", ".join(f"{lab[t]} ({w:.1f})" for t, w in zip(sk["target"], sk["weight"])))
        a.markdown("Industries: " + ", ".join(f"{lab[t]} ({100*w:.0f}%)" for t, w in zip(ind["target"], ind["weight"])))
        b.markdown("Tasks: " + "; ".join(lab[t] for t in tk["target"]))
        b.markdown("Technologies: " + ", ".join(lab[t] for t in te["target"]))
    _report(R, "phase11/report.md", "Phase 11 report")


@st.cache_data
def _graph_nodes(p: str) -> pd.DataFrame:
    return pd.read_csv(p, usecols=["id", "type", "label"])


@st.cache_data
def _graph_edges(p: str) -> pd.DataFrame:
    return pd.read_csv(p, usecols=["source", "target", "type", "weight"])


# ------------------------------------------------------------------ Phase 12
@st.cache_resource(show_spinner="Building the recommendation engine (first time only)...")
def _world():
    from hctm.config import Paths
    from hctm.recommend.run import build_world
    root = Path(__file__).resolve().parents[1]
    return build_world(Paths(root))


def phase12(R: Path, csv, js, missing):
    st.subheader("Career planner")
    _note("Pick an occupation (or enter interests as a student). Results are Pareto-efficient options, not one ranking. "
          "Wages are OEWS 2025 national medians; no training costs or job openings are estimated; nothing you enter is stored.")
    mode = st.radio("I am", ["working in an occupation", "a student", "a policymaker"], horizontal=True)
    if mode == "a policymaker":
        pb = csv("phase12/policy_transition_bottlenecks.csv")
        if pb is None:
            return missing("Phase 12")
        st.markdown("**High-AI-exposure occupations and their safe, wage-preserving transitions** [model]")
        st.dataframe(pb, hide_index=True, width="stretch")
        few = pb[pb["safe_and_desirable"] <= 2]
        st.metric("Workers in high-exposure occupations with at most two safe and desirable moves", f"{few['emp_2025'].sum()/1e6:.1f}M")
        _report(R, "phase12/examples/institution.md", "For education and training institutions")
        return
    try:
        w = _world()
    except Exception as e:  # raw data missing on this machine: show the saved examples instead
        st.warning(f"Live engine unavailable ({e}). Showing saved example reports.")
        ex = sorted((R / "phase12" / "examples").glob("*.md"))
        if ex:
            pick = st.selectbox("Example", [p.stem for p in ex])
            st.markdown((R / "phase12" / "examples" / f"{pick}.md").read_text(encoding="utf-8"))
        return
    from hctm.recommend import engine as EN
    from hctm.recommend.run import report_employee, report_student
    if mode == "a student":
        c1, c2 = st.columns(2)
        letters = c1.multiselect("Interests (RIASEC)", list("RIASEC"), default=["I", "S"],
                                 help="R realistic, I investigative, A artistic, S social, E enterprising, C conventional")
        edu = c2.slider("Years of education after high school so far", 0.0, 8.0, 0.0, 0.5)
        if letters:
            st.markdown(report_student(w, EN.Profile(kind="student", interests="".join(letters), education_years=edu)))
        return
    occ = w.occ.sort_values("occupation")
    c1, c2, c3 = st.columns([3, 1, 1])
    soc = c1.selectbox("Current occupation", occ.index, format_func=lambda s: f"{occ.loc[s, 'occupation']} ({s})",
                       index=list(occ.index).index("43-6014") if "43-6014" in occ.index else 0)
    gap = c2.slider("Max extra education (years)", 0.0, 8.0, 8.0, 0.5)
    stretch = c3.checkbox("Allow bigger jumps (job zone +2)")
    p = EN.Profile(occupation=soc, max_education_gap_years=gap, allow_stretch=stretch)
    r = EN.recommend(w, p)
    f = r["front"]
    if len(f):
        st.altair_chart(alt.Chart(f.reset_index().rename(columns={"index": "soc"})).mark_circle().encode(
            x=alt.X("demand_2030_median_pct:Q", title="2030 demand change, % (median of scenarios)"),
            y=alt.Y("wage_ratio:Q", title="wage ratio vs current"), size=alt.Size("fit:Q", title="similarity", scale=alt.Scale(zero=False)),
            color=alt.Color("education_gap_years:Q", scale=alt.Scale(scheme="blues"), title="education gap (yrs)"),
            tooltip=["occupation", alt.Tooltip("fit:Q", format=".3f"), alt.Tooltip("wage_ratio:Q", format=".2f"),
                     alt.Tooltip("demand_2030_median_pct:Q", format=".1f"), alt.Tooltip("skill_gap:Q", format=".2f")]).properties(height=360),
            width="stretch")
    st.markdown(report_employee(w, "ui", p))
