"""HCTM Future Observatory (Phase 15): today -> 2030 -> 2035.

Run: streamlit run app/observatory.py   (the research dashboard stays at app/streamlit_app.py)

Every number comes from a saved output in reports/ (or a live model run on the simulator page). Every forecast block
shows a provenance card: data cutoff, scenario assumptions, uncertainty, evidence and validation status. Tags:
[data] observed, [model] conditional simulation, [assumption] scenario input, [illustrative] storytelling."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "reports"
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from hctm.observatory import narrative as NV  # noqa: E402
from hctm.observatory import provenance as PV  # noqa: E402

PAGES = ["Today", "Outlook 2030-2035", "Future of work", "Emerging industries", "Skills", "Resources: abundance vs limits",
         "A day in 2030 / 2035", "Your direction", "Scenario simulator", "Evidence & methodology", "Forecast revisions"]
TAG_COLOR = {"data": "green", "model": "blue", "assumption": "orange", "illustrative": "violet"}
STATUS_ICON = {"validated": ":green[validated]", "partial": ":orange[partly validated]", "unvalidated": ":red[unvalidated]",
               "failed": ":red[failed backtest - exploratory]", "illustrative": ":violet[illustrative]"}


@st.cache_data
def csv(rel: str, **kw):
    p = R / rel
    return pd.read_csv(p, **kw) if p.exists() else None


@st.cache_data
def js(rel: str):
    p = R / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def missing(what: str):
    st.info(f"No saved outputs for {what}. Run `python -m hctm phase15` first.")


def provenance(family: str, scenario: str | None = None, mechanism: str | None = None, uncertainty: str = ""):
    c = PV.card(family, ROOT, scenario, mechanism, uncertainty)
    st.caption(f"{c['type']} · data to {c['data_cutoff']} · {STATUS_ICON[c['validation_status']]}")
    with st.expander("Provenance"):
        st.markdown(f"- **Forecast:** {c['forecast']}\n- **Data cutoff:** {c['data_cutoff']}\n- **Scenario:** {c['scenario']}"
                    + (f"\n- **Mechanism:** {c['mechanism']}" if c["mechanism"] else "")
                    + (f"\n- **Uncertainty:** {c['uncertainty']}" if c["uncertainty"] else "")
                    + f"\n- **Validation:** {c['validation']}")


def sidebar():
    st.sidebar.title("HCTM Future Observatory")
    page = st.sidebar.radio("Page", PAGES, label_visibility="collapsed")
    st.sidebar.divider()
    h = st.sidebar.radio("Horizon", [2030, 2035], horizontal=True)
    sc = st.sidebar.radio("AI scenario", ["slow", "base", "fast"], index=1, horizontal=True)
    mech = st.sidebar.radio("New work created?", ["with_new_tasks", "demand_only"],
                            format_func=lambda m: "Yes - some saved hours become new tasks" if m == "with_new_tasks" else "No - pessimistic bound")
    st.sidebar.caption("These are conditional simulations: *if* AI follows this scenario, *then*... They are not predictions.")
    return page, h, sc, mech


# ------------------------------------------------------------------ pages
def today(h, sc, mech):
    st.header("Where we are today")
    t = js("phase15/today.json")
    if t is None:
        return missing("Phase 15")
    a = t["genai_adoption"]
    c1, c2, c3 = st.columns(3)
    c1.metric("US adults using generative AI [data]", f"{a['value']:.1f}%", help=f"{a['source']}, {a['date']}")
    c1.caption(f"as of {a['date']}")
    ad = csv("phase8/causal_robustness.csv")
    c2.metric("Measured AI effect on US employment so far [data]", "not detectable", help="Phase 8 event study through 2025: intervals include zero, placebo of similar size")
    p14 = csv("phase14/capability.csv")
    if p14 is not None:
        e = p14[p14.model == "ensemble"].iloc[0]
        c3.metric("Capability forecast hit rate [data]", f"{e['coverage']*100:.0f}%", help="share of new METR points inside the 80% band")
    st.subheader("What the record shows")
    bm = csv("phase10/bottlenecks_measured.csv")
    lines = [f"- [data] {a['value']:.0f}% of US adults used generative AI as of {a['date']} ({a['source']})."]
    if p14 is not None:
        lines.append(f"- [data] The capability ensemble covered {e['coverage']*100:.0f}% of {int(e['n'])} held-out METR points; CUSUM raised "
                     f"{int(e['cusum_alarms'])} drift alarms (first at {e['first_alarm_t']:.1f}).")
    lines.append("- [data] No robust AI effect on US employment is visible through 2025 (Phase 8 event study; placebo of similar size).")
    if bm is not None:
        en = bm[bm.resource == "energy"]["pressure"]
        lines.append(f"- [data + model] Electricity is the only resource whose required growth exceeds its historical capacity growth "
                     f"(pressure {en.min():.2f}-{en.max():.2f}; >1 means constrained).")
    st.markdown("\n".join(lines))
    provenance("capability", None, None, "80% band of the Phase 2 ensemble")
    if ad is not None:
        with st.expander("Early-evidence table (event study)"):
            st.dataframe(ad, hide_index=True, width="stretch")
    reg = ROOT / "forecasts" / "prospective_registry.yaml"
    if reg.exists():
        with st.expander("Forecasts registered in advance (scored as data arrives)"):
            st.code(reg.read_text(encoding="utf-8")[:3000], language="yaml")


def outlook(h, sc, mech):
    st.header(f"Civilization outlook {h}")
    m, s = csv("phase15/macro_outlook.csv"), csv("phase15/sector_outlook.csv")
    if m is None:
        return missing("Phase 15")
    q = m[(m.horizon == h) & (m.scenario == sc) & (m.mechanism == mech)].set_index("metric")
    cols = st.columns(4)
    for c, (k, lab, f) in zip(cols, [("jobs_change_m", "Jobs vs no-AI path", "{:+.1f}M"), ("unemployment_rate", "Unemployment", "{:.1f}%"),
                                     ("real_gdp_pct", "Real GDP vs no-AI", "{:+.1f}%"), ("real_income_q1_pct", "Real income, poorest fifth", "{:+.1f}%")]):
        r = q.loc[k]
        c.metric(lab, f.format(r["median"]), help=f"80% range {f.format(r['p10'])} to {f.format(r['p90'])}")
        c.caption(f"80%: {f.format(r['p10'])} to {f.format(r['p90'])}")
    provenance("macro", sc, mech, "10th-90th percentile of 20 draws of capability, adoption, prices and elasticities")
    st.subheader("All scenarios side by side")
    u = m[(m.horizon == h) & (m.metric == "unemployment_rate")]
    st.altair_chart(alt.Chart(u).mark_bar(opacity=.35).encode(x=alt.X("scenario:N", sort=["slow", "base", "fast"]), y=alt.Y("p10:Q", title="unemployment %"),
                                                              y2="p90:Q", color="mechanism:N", xOffset="mechanism:N")
                    + alt.Chart(u).mark_tick(thickness=3, size=22).encode(x=alt.X("scenario:N", sort=["slow", "base", "fast"]), y="median:Q",
                                                                          color="mechanism:N", xOffset="mechanism:N"), width="stretch")
    st.caption(f"Reference unemployment without AI in the model: {q.loc['unemployment_reference','median']:.1f}%. Bars = 80% range, ticks = median.")
    st.subheader("Which sectors grow or shrink (real output vs no-AI)")
    from v3_tabs import SECTOR_NAMES
    ss = s[(s.horizon == h) & (s.scenario == sc) & (s.mechanism == mech)].copy()
    ss["sector"] = ss["sector"].astype(str).map(lambda c: SECTOR_NAMES.get(c, c))
    st.altair_chart(alt.Chart(ss).mark_bar().encode(y=alt.Y("sector:N", sort="-x", title=None), x=alt.X("output_pct_median:Q", title="% vs no-AI"),
                                                    color=alt.condition("datum.output_pct_median > 0", alt.value("#2e7d32"), alt.value("#c62828")),
                                                    tooltip=["sector", alt.Tooltip("output_pct_median:Q", format=".1f"), alt.Tooltip("output_pct_p10:Q", format=".1f"),
                                                             alt.Tooltip("output_pct_p90:Q", format=".1f"), alt.Tooltip("jobs_change_k_median:Q", format=",.0f")]),
                    width="stretch")
    provenance("macro", sc, mech)


def work(h, sc, mech):
    st.header(f"Future of work {h}")
    v4 = (R / "phase16" / "occupation_outlook.csv").exists()
    o = csv("phase16/occupation_outlook.csv" if v4 else "phase15/occupation_outlook.csv", dtype={"soc": str})
    if o is None:
        return missing("Phase 15/16")
    o = o[(o.horizon == h) & (o.mechanism == mech)].copy()
    col = f"change_{sc}_pct"
    if v4:
        bs = csv("phase16/occupations_by_scenario.csv.gz", dtype={"soc": str})
        if bs is not None:
            o = o.merge(bs[(bs.horizon == h) & (bs.mechanism == mech) & (bs.scenario == sc)][["soc", "change_median_pct"]]
                        .rename(columns={"change_median_pct": col}), on="soc", how="left")
        o["bls_change_pct"] = o["bls_reference_pct"]
        o["ai_demand_k"] = o[[c for c in o.columns if c.startswith(("product_demand", "new_activity"))]].sum(axis=1)
    else:
        o["main_driver"] = (o.ai_hours_saved_pct > o.bls_change_pct.abs()).map({True: "AI", False: "pre-existing trend (BLS)"})
    c1, c2, c3 = st.columns(3)
    for c, cat in zip((c1, c2, c3), ["significantly less", "significantly more", "mixed / stable"]):
        g = o[o.category == cat]
        c.metric(cat.capitalize(), f"{len(g)} occupations", help="categories use all scenarios pooled")
        c.caption(f"{g.emp_2025.sum()/1e6:.1f}M workers today")
    if v4:
        st.caption("V4 unified model: jobs come from the economy model (displacement, new tasks, product demand, AI investment, "
                   "supply chains) on the same draws as the outlook page. Columns in thousands of jobs vs the no-AI path.")
    provenance("occupations", None, mech, "categories require the whole 80% range on one side of zero; ranges pool slow/base/fast draws")
    t1, t2, t3 = st.tabs(["Significantly fewer jobs", "Significantly more jobs", "New kinds of work"])
    cols = ["occupation", "emp_2025", "change_median_pct", "change_p10_pct", "change_p90_pct", col, "bls_change_pct", "ai_hours_saved_pct", "main_driver"]
    if v4:
        cols += ["vs_no_ai_median_pct", "displacement_k", "new_tasks_k", "ai_demand_k"]
    cols = [c for c in cols if c in o.columns]
    cfg = {"emp_2025": st.column_config.NumberColumn("workers 2025", format="%d"), "change_median_pct": st.column_config.NumberColumn("median % vs 2025", format="%.0f"),
           "change_p10_pct": st.column_config.NumberColumn("p10 %", format="%.0f"), "change_p90_pct": st.column_config.NumberColumn("p90 %", format="%.0f"),
           col: st.column_config.NumberColumn(f"{sc} scenario %", format="%.0f"), "bls_change_pct": st.column_config.NumberColumn("BLS reference %", format="%.0f"),
           "ai_hours_saved_pct": st.column_config.NumberColumn("AI hours saved %", format="%.0f"),
           "vs_no_ai_median_pct": st.column_config.NumberColumn("AI effect % (vs no-AI)", format="%.1f"),
           "displacement_k": st.column_config.NumberColumn("displaced (k)", format="%.1f"), "new_tasks_k": st.column_config.NumberColumn("new tasks (k)", format="%.1f"),
           "ai_demand_k": st.column_config.NumberColumn("AI demand (k)", format="%.1f")}
    key = "change_median_pct"
    with t1:
        st.caption("[model] Median change <= -10% and even the optimistic end (p90) below zero.")
        st.dataframe(o[o.category == "significantly less"].sort_values(key)[cols], hide_index=True, width="stretch", column_config=cfg)
    with t2:
        st.caption("[model] Median change >= +5% and even the pessimistic end (p10) above zero.")
        st.dataframe(o[o.category == "significantly more"].sort_values(key, ascending=False)[cols], hide_index=True, width="stretch", column_config=cfg)
    with t3:
        fw = csv("phase18/emerging_hosts_2026.csv")
        if fw is not None:
            st.caption("[data] Job titles that first appear in O*NET between 2020 and 2026, by host occupation; technology-linked "
                       "titles by keyword. [model] Phase 16 outlook alongside. Ranking rule (past emergence predicts next emergence) "
                       "did not validate on its primary metric with sentence embeddings (an earlier run did: not robust) and is inconclusive on recent O*NET data: read as where new titles "
                       "are appearing now, not as a forecast of new occupations.")
            st.dataframe(fw.head(40)[[c for c in ["occupation", "new_titles_2026", "tech_titles", "tech_examples", "examples",
                                                   "change_median_pct", "category", "hot_technologies"] if c in fw.columns]],
                         hide_index=True, width="stretch")
        else:
            c = csv("phase9/candidates.csv")
            if c is None:
                return missing("Phase 9/18")
            st.warning("Emerging-occupation detection FAILED its 2015-18 backtest. Treat this list as signals, not forecasts.")
            st.dataframe(c[["rank", "label", "host_occupations", "demand_outlook", "hot_technologies_in_hosts"]].head(25), hide_index=True, width="stretch")
        provenance("emergence")


def industries(h, sc, mech):
    st.header("Emerging industries and business opportunities 2030-2035")
    ex = csv("phase10/opportunity_explorer.csv", dtype={"sector": str})
    if ex is None:
        return missing("Phase 10")
    st.caption("[data] growth history 1997-2025 · [L] BLS output projections to 2035 · [model] HCTM AI demand effect to 2030")
    prof = st.multiselect("Profile", sorted(ex["profile"].dropna().unique()), default=[p for p in ex["profile"].dropna().unique() if p.startswith("attractive")])
    v = ex[ex["profile"].isin(prof)] if prof else ex
    st.altair_chart(alt.Chart(v).mark_circle(opacity=.7).encode(
        x=alt.X("bls_real_cagr_2025_35:Q", title="real output growth to 2035 (BLS, per year)", axis=alt.Axis(format="%")),
        y=alt.Y("ai_delta_median_pct:Q", title="extra demand from AI by 2030, % [model]"),
        size=alt.Size("output_2025_musd:Q", title="size 2025 ($M)"), color=alt.Color("profile:N", legend=alt.Legend(orient="bottom", columns=2)),
        tooltip=["title", alt.Tooltip("bls_real_cagr_2025_35:Q", format=".1%"), alt.Tooltip("real_cagr_2015_2025:Q", format=".1%"),
                 alt.Tooltip("ai_delta_median_pct:Q", format=".1f"), alt.Tooltip("estabs_entry_rate:Q", format=".1f"), "profile"]).properties(height=420),
        width="stretch")
    st.dataframe(v.sort_values("attractiveness", ascending=False)[["title", "profile", "bls_real_cagr_2025_35", "real_cagr_2015_2025", "ai_delta_median_pct",
                                                                   "estabs_entry_rate", "margin_proxy", "attractiveness"]].head(30),
                 hide_index=True, width="stretch")
    provenance("industries", None, None, "AI effect: 80% range per industry in the table's p10/p90 columns (CSV)")
    cards = sorted((R / "phase10" / "cards").glob("*.md")) if (R / "phase10" / "cards").exists() else []
    if cards:
        with st.expander("Opportunity cards"):
            pick = st.selectbox("Card", [p.stem for p in cards])
            st.markdown((R / "phase10" / "cards" / f"{pick}.md").read_text(encoding="utf-8"))


def skills(h, sc, mech):
    st.header(f"Skills that matter in {h}")
    fc = csv("phase19/element_outlook_2030.csv")
    if fc is not None:
        st.caption("[data + validated rule] Direction to 2030 = half of the 2020-2025 change in employment-weighted importance "
                   "(beat 'no change' and composition-only momentum out of sample). [model] AI columns: relative effect from the Phase 16 "
                   "economy draws, scenario-conditioned and unvalidated.")
        c1, c2 = st.columns(2)
        cols = [c for c in ["element_name", "domain", "change_2020_25", "forecast_change_2025_30", "ai_relative_pp_median",
                            "ai_relative_pp_p10", "ai_relative_pp_p90"] if c in fc.columns]
        c1.markdown("**Rising competencies**")
        c1.dataframe(fc.sort_values("forecast_change_2025_30", ascending=False).head(15)[cols], hide_index=True, width="stretch")
        c2.markdown("**Declining competencies**")
        c2.dataframe(fc.sort_values("forecast_change_2025_30").head(15)[cols], hide_index=True, width="stretch")
        tech = csv("phase19/technology_outlook.csv")
        lk = csv("phase19/element_specific_competencies.csv")
        if tech is not None:
            st.markdown("**Specific technologies gaining users** (in demand in job postings, not ubiquitous office tools)")
            t = tech[tech["specific"] & tech["in_demand31"].fillna(False).astype(bool) & (tech["status"] == "listed both")]
            st.dataframe(t.sort_values("momentum_25_31", ascending=False).head(25)[["label", "r25", "r31", "momentum_25_31", "hot31"]],
                         hide_index=True, width="stretch")
        if lk is not None:
            el = st.selectbox("Specific competencies behind a broad skill", sorted(lk["element_name"].unique()))
            st.dataframe(lk[lk["element_name"] == el][["technology", "lift", "occupations"]], hide_index=True, width="stretch")
        provenance("skills", None, None, "AI columns: 10th-90th percentile over pooled scenario draws")
        return
    s = csv(f"phase15/skills_{h}.csv", index_col=0)
    if s is None:
        return missing("Phase 15/19")
    st.dataframe(s.head(30), width="stretch")
    provenance("skills")


def resources(h, sc, mech):
    st.header("Resources: what becomes abundant, what stays scarce")
    r = csv("phase15/resources.csv")
    if r is None:
        return missing("Phase 15")
    order = ["abundant", "adequate", "watch", "constrained", "unmeasured"]
    cols = st.columns(len(order))
    for c, stt in zip(cols, order):
        g = r[r.status == stt]
        c.markdown(f"**{stt.capitalize()}**")
        for _, x in g.drop_duplicates("resource").iterrows():
            c.markdown(f"- {x['resource']}  \n  <small>{x['what_it_means_for_people']}</small>", unsafe_allow_html=True)
    provenance("resources", None, None, "see each row's metric and value")
    st.dataframe(r[["resource", "status", "metric", "value", "rule", "what_it_means_for_people", "evidence", "source", "validation"]], hide_index=True, width="stretch")
    st.caption("Horizon: measured pressures compare required growth to 2035 with historical capacity growth; household effects are for 2030 (Phase 6/9b).")


def day(h, sc, mech):
    st.header(f"A day in {h}")
    st.warning("This is an illustrative story assembled from model outputs. It is not a measured prediction about any real person.")
    ps = NV.profiles(ROOT)
    pick = st.selectbox("Person", [p["profile"]["id"] for p in ps],
                        format_func=lambda i: next(f"{p['profile']['name']}, {p['profile']['age']} - {p.get('occupation') or 'not in the labor force'}"
                                                   for p in ps if p["profile"]["id"] == i))
    if not (R / "phase15" / "occupation_outlook.csv").exists():
        return missing("Phase 15")
    for tag, text in NV.day(ROOT, pick, h, sc, mech):
        st.markdown(f":{TAG_COLOR[tag]}-background[{tag}] {text}")
    provenance("narrative", sc, mech)
    if h == 2030:
        ph = csv("phase6/profile_hours.csv")
        if ph is not None and "profile" in ph.columns:
            with st.expander("Hours by activity, 2025 vs 2030 [model]"):
                st.dataframe(ph[ph["profile"] == pick], hide_index=True, width="stretch")


def direction(h, sc, mech):
    st.header("Your direction")
    st.caption("Career navigator: moves that are similar to your current work, keep your wage, and face rising demand. 2030 horizon (the engine's validated range).")
    provenance("recommendations", None, None, "demand ranges pool all scenario draws")
    import v3_tabs
    v3_tabs.phase12(R, lambda rel, **k: csv(rel, **k), js, missing)


@st.cache_resource
def _sim_world():
    import numpy as np  # noqa: F401
    from hctm import phase8 as P8
    from hctm.config import Paths
    from hctm.economy import mcalib
    from hctm.labor_v2.phase3 import load_inputs
    p = Paths(ROOT)
    inp = load_inputs(p)
    return p, inp, mcalib.build(p, inp), P8.task_inputs(p, inp), P8.activity_inputs(p, inp)


def simulator(h, sc, mech):
    st.header("Interactive scenario simulator")
    st.caption("[model] Runs the multi-sector stock-flow model live (about 5-20 s). Every slider is an assumption, shown in the provenance card.")
    c1, c2, c3 = st.columns(3)
    scen = c1.selectbox("AI scenario", ["slow", "base", "fast"], index=["slow", "base", "fast"].index(sc))
    rho = c2.slider("Share of saved hours that become new tasks", 0.0, 1.0, 0.5 if mech == "with_new_tasks" else 0.0, 0.05)
    n = c3.slider("Draws", 5, 30, 10, 5)
    if not st.button("Run simulation", type="primary"):
        return
    try:
        import numpy as np
        from hctm import phase8 as P8
        from hctm.economy import msfc
        p, inp, cal, ti, ai = _sim_world()
    except Exception as e:  # raw data not on this machine
        return st.warning(f"Live model unavailable ({e}).")
    T, no = len(P8.YEARS), len(inp["base"])
    with st.spinner("Simulating 2025-2035..."):
        b0 = msfc.run(cal, np.zeros((1, T, no)), np.zeros(1), np.ones(1))
        kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
        e = P8.economy_draw_inputs(p, inp, scen, n, ti=ti, ai=ai)
        base = msfc.run(cal, np.zeros((n, T, no)), e["pass_through"], e["eps"], **kw)
        r = msfc.run(cal, e["S_occ"], e["pass_through"], e["eps"], dw_occ=e["dw_occ"], ai_inv=e["ai_inv"], reinstatement=np.full(n, rho), **kw)
    u = r["unemployed"] / r["LF"][None, :] * 100
    j = (r["jobs"] - base["jobs"]) / 1e6
    df = pd.DataFrame({"year": np.tile(P8.YEARS, 2), "metric": ["unemployment %"] * T + ["jobs vs no-AI (M)"] * T,
                       "median": np.r_[np.median(u, 0), np.median(j, 0)], "p10": np.r_[np.quantile(u, .1, 0), np.quantile(j, .1, 0)],
                       "p90": np.r_[np.quantile(u, .9, 0), np.quantile(j, .9, 0)]})
    for met in df.metric.unique():
        d = df[df.metric == met]
        st.altair_chart((alt.Chart(d).mark_area(opacity=.25).encode(x="year:O", y=alt.Y("p10:Q", title=met), y2="p90:Q")
                         + alt.Chart(d).mark_line(point=True).encode(x="year:O", y="median:Q")).properties(height=240), width="stretch")
    st.caption(f"Accounting check: max stock-flow residual {float(np.abs(r['resid_stock']).max()):.2e}")
    provenance("macro", scen, None, f"80% band of {n} draws; reinstatement fixed at {rho:.2f} (class H assumption)")


def evidence(h, sc, mech):
    st.header("Research evidence and methodology")
    rows = [{"forecast": PV.FAMILY[k][0], "status": PV.STATUS[k], "evidence": PV.FAMILY[k][1]} for k in PV.FAMILY]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.markdown("**How to read this site**\n- *Validated*: scored against held-out history and beat simple baselines.\n"
                "- *Partly validated*: inputs validated, the combination not.\n- *Unvalidated*: no comparable history exists; read as 'if-then'.\n"
                "- *Failed*: we kept it visible so you can see what does not work.")
    for rel, lab in [("phase14/VALIDATION_REPORT.md", "Validation report (Phase 14)")]:
        p = R / rel
        if p.exists():
            with st.expander(lab):
                st.markdown(p.read_text(encoding="utf-8"))
    for rel, lab in [("docs/MODEL_CARD.md", "Model card"), ("docs/validation/UNSUCCESSFUL_AND_OPEN.md", "What failed and what is open"),
                     ("docs/ASSUMPTION_REGISTRY.md", "Assumption registry"), ("docs/research/METHODOLOGY_COMPARISON.md", "Methodology vs literature")]:
        p = ROOT / rel
        if p.exists():
            with st.expander(lab):
                st.markdown(p.read_text(encoding="utf-8")[:60000])


def revisions(h, sc, mech):
    st.header("Historical forecast revisions")
    vs = sorted((ROOT / "forecasts" / "vintages").glob("*/manifest.json"))
    st.markdown(f"**{len(vs)} saved forecast vintages**: " + ", ".join(v.parent.name for v in vs))
    revs = sorted((R / "phase13").glob("revision_*.md"))
    for p in revs:
        with st.expander(p.stem.replace("_", " ")):
            st.markdown(p.read_text(encoding="utf-8"))
    d = csv("phase13/drift_capability.csv")
    if d is not None:
        st.markdown("**Capability forecast drift (CUSUM)** [data vs model]")
        st.dataframe(d, hide_index=True, width="stretch")
    pr = csv("phase14/prospective.csv")
    if pr is not None:
        st.markdown("**Forecasts registered in advance** - scored automatically when data arrives")
        st.dataframe(pr, hide_index=True, width="stretch")
    provenance("capability")


VIEWS = dict(zip(PAGES, [today, outlook, work, industries, skills, resources, day, direction, simulator, evidence, revisions]))


def main():
    st.set_page_config(page_title="HCTM Future Observatory", layout="wide")
    page, h, sc, mech = sidebar()
    VIEWS[page](h, sc, mech)
    st.sidebar.divider()
    st.sidebar.caption("Research views: `streamlit run app/streamlit_app.py`  ·  Repo: github.com/cigdempolat/hctm")


main()
