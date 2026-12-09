"""HCTM interactive dashboard.  Run:  streamlit run app/streamlit_app.py

Reads the outputs that `python -m hctm run-all` writes to reports/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from hctm.labor.employment import breakeven_elasticity, employment_ratio, workforce_simulator  # noqa: E402

R = ROOT / "reports"
st.set_page_config(page_title="HCTM: Human Civilization Transition Model", layout="wide")


@st.cache_data
def csv(rel: str) -> pd.DataFrame | None:
    p = R / rel
    return pd.read_csv(p) if p.exists() else None


@st.cache_data
def js(rel: str) -> dict:
    p = R / rel
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def missing(name: str):
    st.info(f"No results yet for {name}. Run `python -m hctm run-all` first.")


st.title("Human Civilization Transition Model")
st.caption("Learning from past technology revolutions to explore AI and robotics futures, 2027–2035. "
           "Scenario estimates, not predictions.")

tabs = st.tabs(["Overview", "History", "AI capability", "Jobs", "Households & policy", "Backtests", "Simulator", "v2 validation",
                "v2 jobs & economy", "v2 day in 2030", "V3 audit (Ph. 8)", "Emerging work & needs (Ph. 9)",
                "Opportunities (Ph. 10)", "Skills (Ph. 11)", "Career planner (Ph. 12)"])

# ------------------------------------------------------------------ Overview
with tabs[0]:
    s3, s4, s2 = js("step3/results.json"), js("step4/results.json"), js("step2/results.json")
    c = st.columns(4)
    if s3:
        t = s3["metr_trend_since_2024"]
        c[0].metric("AI task length doubles every", f"{t['doubling_months']:.1f} months")
        c[1].metric("Today's AI cost by end-2030", f"{s3['dec2030']['cost_drop_x_dec2030'][1]:,.0f}x cheaper")
        c[2].metric("US work hours AI-assisted, 2030", f"{s3['dec2030']['work_hours_assisted_pct_2030'][1]:.0f}%")
    if s4:
        a = s4["aggregate_2030"]["base"]
        c[3].metric("Net jobs vs no-AI world, 2030 (base)", f"{a['net_2030'] / 1e6:+.1f}M")
    ms = csv("step3/milestones.csv")
    if ms is not None:
        st.subheader("When each clock hits its milestone")
        scen = st.radio("Scenario (probabilities are conditional on the scenario)", ["slow", "base", "fast"],
                        index=1, horizontal=True, key="ms_scen")
        d = ms[ms["scenario"] == scen].copy()
        d["median"] = d["median"].map(lambda v: "after 2035" if pd.isna(v) else f"{v:.1f}")
        d["chance by 2030"] = (d["prob_by_2030"] * 100).round(0).astype(int).astype(str) + "%"
        st.dataframe(d[["milestone", "median", "chance by 2030"]], hide_index=True, width="stretch")
    if (R / "step3/four_clocks.png").exists():
        st.image(str(R / "step3/four_clocks.png"))
    else:
        missing("the four clocks")

# ------------------------------------------------------------------ History
with tabs[1]:
    al, fits = csv("step2/adoption_aligned.csv"), csv("step2/adoption_fits.csv")
    if al is None:
        missing("adoption history")
    else:
        if s2:
            t = s2["speed_trend"]
            st.markdown(f"Each decade, new technologies spread **{-t['pct_change_per_decade']:.1f}% faster**. "
                        f"Projected for generative AI: **{t['predicted_diffusion_years']:.0f} years** from 10% to 90% "
                        f"adoption ({t['predicted_diffusion_years_pi90'][0]:.0f}–{t['predicted_diffusion_years_pi90'][1]:.0f}).")
        techs = sorted(al["technology"].unique())
        default = [t for t in ["Electric power", "Radio", "Colour TV", "Microcomputer", "Internet", "Smartphone usage"] if t in techs]
        pick = st.multiselect("Technologies", techs, default=default)
        d = al[al["technology"].isin(pick)]
        st.altair_chart(alt.Chart(d).mark_line(point=True).encode(
            x=alt.X("years_from_50:Q", title="Years from reaching 50% of US households", scale=alt.Scale(domain=[-40, 40])),
            y=alt.Y("share:Q", title="% of households"), color="technology:N",
            tooltip=["technology", "Year", "share"]).properties(height=420), width="stretch")
        f = fits[fits["fitted"] & (fits["scope"] == "household") & (fits["r2"] >= 0.9)].dropna(subset=["diffusion_years"])
        f = f[f["diffusion_years"] < 150]
        st.altair_chart(alt.Chart(f).mark_circle(size=70).encode(
            x=alt.X("t10:Q", title="Takeoff year (10% of eventual adoption)", scale=alt.Scale(zero=False)),
            y=alt.Y("diffusion_years:Q", title="Years from 10% to 90%", scale=alt.Scale(type="log")),
            color="group:N", tooltip=["technology", "t10", "diffusion_years"]).properties(height=380), width="stretch")

# ------------------------------------------------------------------ AI capability
with tabs[2]:
    h = csv("step3/metr_horizons.csv")
    if h is None:
        missing("AI capability")
    else:
        h = h.dropna(subset=["release"])
        h["release"] = pd.to_datetime(h["release"])
        h["hours"] = h["horizon_min"] / 60
        st.markdown("Length of task (in human time) that each AI model completes 50% of the time, "
                    "reproduced from METR's public run data.")
        st.altair_chart(alt.Chart(h).mark_circle(size=80).encode(
            x=alt.X("release:T", title="Release date"),
            y=alt.Y("hours:Q", title="Hours (log scale)", scale=alt.Scale(type="log")),
            tooltip=["model", alt.Tooltip("hours:Q", format=".2f"), "release"]).properties(height=420),
            width="stretch")
        if (R / "step3/milestones.png").exists():
            st.image(str(R / "step3/milestones.png"))

# ------------------------------------------------------------------ Jobs
with tabs[3]:
    o = csv("step4/occupations_2030.csv")
    if o is None:
        missing("jobs")
    else:
        occs = sorted(o["occupation"].unique())
        sel = st.selectbox("Look up an occupation", occs,
                           index=occs.index("Data Scientists") if "Data Scientists" in occs else 0)
        r = o[o["occupation"] == sel].iloc[0]
        c = st.columns(4)
        c[0].metric("Workers (2021)", f"{r['employment']:,.0f}")
        c[1].metric("Tasks exposed to AI", f"{r['share_exposed']:.0%}")
        c[2].metric("Hours saved by 2030", f"{r['hours_saved_pct_2030_median']:.1f}%")
        c[3].metric("Jobs vs no-AI world, 2030", f"{r['jobs_change_pct_2030_median']:+.1f}%",
                    help=f"80% range {r['jobs_change_pct_2030_p10']:+.1f}% to {r['jobs_change_pct_2030_p90']:+.1f}%")
        st.caption(" · ".join(f"{s}: {r[f'jobs_change_pct_2030_{s}']:+.1f}%" for s in ("slow", "base", "fast")))
        big = o[o["employment"] > 100_000].sort_values("jobs_change_pct_2030_median")
        st.subheader("Large occupations (100k+ workers)")
        st.dataframe(big[["occupation", "employment", "share_exposed", "hours_saved_pct_2030_median",
                          "jobs_change_pct_2030_median", "median_wage"]].round(2),
                     hide_index=True, width="stretch", height=360)
        q = csv("step4/wage_quintiles.csv")
        if q is not None:
            st.altair_chart(alt.Chart(q).mark_bar().encode(
                x=alt.X("wage_quintile:O", title="Wage quintile (1 = lowest paid)"),
                y=alt.Y("jobs_change_pct_2030:Q", title="Jobs change by 2030, %"),
                tooltip=["median_wage_range", "avg_exposed_share", "jobs_change_pct_2030"]).properties(height=280),
                width="stretch")

# ------------------------------------------------------------------ Households & policy
with tabs[4]:
    sm, pr = csv("step5/summary.csv"), csv("step5/prices.csv")
    if sm is None:
        missing("households")
    else:
        c = st.columns(2)
        scen = c[0].selectbox("Scenario", ["slow", "base", "fast"], index=1)
        year = c[1].selectbox("Year", [2030, 2035], index=1)
        d = sm[(sm["scenario"] == scen) & (sm["year"] == year)]
        long = d.melt(id_vars=["policy"], value_vars=[f"q{i}_median_change" for i in range(1, 6)],
                      var_name="group", value_name="change")
        long["group"] = long["group"].map({f"q{i}_median_change": n for i, n in
                                           enumerate(["1 lowest 20%", "2", "3 middle", "4", "5 top 20%"], 1)})
        long["change"] *= 100
        st.altair_chart(alt.Chart(long).mark_bar().encode(
            x=alt.X("group:N", title="Income group"), xOffset="policy:N",
            y=alt.Y("change:Q", title="Median real income change vs 2026, % (AI effect only)"),
            color="policy:N", tooltip=["policy", "group", alt.Tooltip("change:Q", format=".1f")]).properties(height=400),
            width="stretch")
        t = d[["policy", "share_worse_off", "unemployment_rate", "gini_after", "labor_share"]].copy()
        t.columns = ["Policy", "Lose >5% income", "AI-unemployed", "Gini", "Labor share"]
        st.dataframe(t.round(3), hide_index=True, width="stretch")
        if pr is not None:
            p = pr[pr["scenario"] == scen].melt(id_vars=["scenario", "year"], var_name="category", value_name="price")
            p["change"] = (p["price"] - 1) * 100
            st.subheader("Value migration: what gets cheaper, what stays scarce")
            st.altair_chart(alt.Chart(p).mark_line(point=True).encode(
                x="year:O", y=alt.Y("change:Q", title="Price change vs 2026, %"), color="category:N",
                tooltip=["category", "year", alt.Tooltip("change:Q", format=".1f")]).properties(height=340),
                width="stretch")

# ------------------------------------------------------------------ Backtests
with tabs[5]:
    b = js("backtest/results.json")
    if not b:
        missing("backtests")
    else:
        p = b["partial_curve"]
        st.markdown(f"**Pretend it's the year a technology hit 25%** and predict when it reaches 50% and 75%: "
                    f"median error {p['median_abs_error_years']:.1f} years; the true year fell in the 80% range "
                    f"{p['coverage_80']:.0%} of the time. A straight-line extrapolation: {p['naive_median_abs_error_years']:.1f} years.")
        s = b["speed_trend"]
        st.markdown(f"**'Faster every decade' trend**, trained before {s['split']}: {s['median_abs_pct_error']:.0f}% median error "
                    f"on later technologies; {s['coverage_90']:.0%} inside the 90% range.")
        if "metr" in b:
            m = b["metr"]
            st.markdown(f"**AI capability trend**, trained on models before mid-2025: later models landed within one "
                        f"doubling of the trend {m['within_1_doubling']:.0%} of the time "
                        f"(average {m['mean_error_doublings']:+.2f} doublings: models beat the trend).")
        if (R / "backtest/backtest_curves.png").exists():
            st.image(str(R / "backtest/backtest_curves.png"))

# ------------------------------------------------------------------ Simulator
with tabs[6]:
    st.subheader("Company workforce simulator")
    c = st.columns(4)
    n = c[0].number_input("Employees", 1, 1_000_000, 100)
    sv = c[1].slider("Labor-hour savings from AI", 0, 90, 50, format="%d%%") / 100
    dm = c[2].slider("Increase in demand for output", 0, 200, 30, format="%d%%") / 100
    rd = c[3].slider("Displaced workers redeployed", 0, 100, 20, format="%d%%") / 100
    res = workforce_simulator(n, sv, dm, rd)
    k = st.columns(4)
    k[0].metric("Existing work", f"{res['existing_work']:,.0f}")
    k[1].metric("New internal roles", f"{res['new_internal_roles']:,.0f}")
    k[2].metric("Final workforce", f"{res['final_workforce']:,.0f}")
    k[3].metric("Net change", f"{res['net_change_pct']:+.0f}%")
    st.subheader("Does cheaper work create more jobs? (demand elasticity)")
    c = st.columns(4)
    s = c[0].slider("Hours saved", 0, 90, 30, format="%d%%", key="e_s") / 100
    ls = c[1].slider("Labor share of cost", 10, 90, 60, format="%d%%") / 100
    pt = c[2].slider("Savings passed to prices", 0, 100, 80, format="%d%%") / 100
    e = c[3].slider("Demand elasticity", 0.0, 4.0, 1.0, 0.1)
    st.metric("Employment change", f"{(employment_ratio(s, e, ls, pt) - 1) * 100:+.1f}%")
    if s > 0 and pt > 0:
        st.caption(f"Break-even elasticity: {breakeven_elasticity(s, ls, pt):.2f}. Above it, cheaper output adds jobs.")

# ------------------------------------------------------------------ v2 validation
with tabs[7]:
    fc, cs, ad = csv("phase2/capability_forecast.csv"), csv("phase2/capability_rolling_origin.csv"), csv("phase2/adoption_scores.csv")
    if fc is None:
        missing("Phase 2 validation")
    else:
        st.markdown("**AI capability: 5-model ensemble** (weights from rolling-origin skill; no scenario assumptions).")
        d = fc.copy()
        d["year"] = d["t"].round().astype(int)
        long = d.melt(id_vars="year", value_vars=["prob_work_week", "prob_work_month", "prob_work_year"],
                      var_name="milestone", value_name="probability")
        st.altair_chart(alt.Chart(long).mark_line(point=True).encode(
            x="year:O", y=alt.Y("probability:Q", scale=alt.Scale(domain=[0, 1])), color="milestone:N",
            tooltip=["year", "milestone", alt.Tooltip("probability:Q", format=".0%")]).properties(height=300), width="stretch")
        if cs is not None:
            g = cs.groupby("model").agg(CRPS=("crps", "mean"), coverage_80=("covered_80", "mean")).reset_index()
            st.dataframe(g.round(2), hide_index=True, width="stretch")
        if (R / "phase2/capability_ensemble.png").exists():
            st.image(str(R / "phase2/capability_ensemble.png"))
        if ad is not None:
            st.markdown("**Technology adoption forecasts, rolling origin** (MASE < 1 beats 'share stays the same').")
            st.dataframe(ad.round(2), hide_index=True, width="stretch")


# ------------------------------------------------------------------ v2 jobs & economy (Phases 3-5, 7)
with tabs[8]:
    agg, p4, occ = csv("phase3/aggregate.csv"), csv("phase4/results.csv"), csv("phase3/occupations_2030_base.csv")
    if agg is None:
        missing("Phase 3")
    else:
        st.markdown("**Jobs vs the BLS no-AI projection** (Phase 3, millions; means of joint simulations).")
        a = agg.copy()
        for c in ("baseline", "displaced", "gained", "new_work", "self_employment", "net", "net_p10", "net_p90"):
            a[c] = a[c] / 1e6
        st.dataframe(a[["scenario", "year", "baseline", "displaced", "new_work", "net", "net_p10", "net_p90"]].round(2),
                     hide_index=True, width="stretch")
    if p4 is not None:
        st.markdown("**Economy with feedback** (Phase 4, stock-flow consistent; 2030 vs no-AI).")
        pick = st.radio("Scenario", ["slow", "base", "fast"], index=1, horizontal=True, key="v2scen")
        d = p4[(p4["year"] == 2030) & (p4["scenario"] == pick)]
        cols = ["policy", "real_gdp_pct", "unemployment_rate", "labor_share"] + [f"real_income_q{k}_pct" for k in range(1, 6)]
        st.dataframe(d[cols].round(2), hide_index=True, width="stretch")
    if occ is not None:
        st.markdown("**Occupation lookup** (base scenario, end-2030).")
        q = st.text_input("Search occupation", "nurse", key="occq")
        hit = occ[occ["occupation"].str.contains(q, case=False, na=False)]
        st.dataframe(hit[["occupation", "employment", "ai_hours_saved_pct", "robot_hours_saved_pct", "ai_effect_jobs_pct",
                          "ai_effect_p10", "ai_effect_p90"]].round(1).head(25), hide_index=True, width="stretch")
    ev, inv, promo = csv("phase5/event_study.csv"), csv("phase7/invariants.csv"), csv("phase7/promotion_decisions.csv")
    if ev is not None:
        st.markdown("**Early evidence: event study** (Phase 5, % per sd of AI exposure in 2025 vs 2022).")
        st.dataframe(ev.round(3), hide_index=True, width="stretch")
    if promo is not None:
        st.markdown("**Model promotion decisions** (Phase 7).")
        st.dataframe(promo, hide_index=True, width="stretch")
    if inv is not None:
        st.dataframe(inv, hide_index=True, width="stretch")

# ------------------------------------------------------------------ v2 day in 2030 (Phase 6)
with tabs[9]:
    hours, prof = csv("phase6/profile_hours.csv"), js("phase6/profiles_2030.json")
    if hours is None:
        missing("Phase 6")
    else:
        st.caption("Fictional composite households. Numbers come from the simulation; clock ordering is illustrative.")
        ids = list(hours["profile"].unique())
        who = st.selectbox("Household", ids, key="who")
        long = hours[hours["profile"] == who].melt(id_vars=["profile", "year"], var_name="activity", value_name="hours")
        st.altair_chart(alt.Chart(long).mark_bar().encode(
            y="year:O", x=alt.X("sum(hours):Q", title="hours", scale=alt.Scale(domain=[0, 24])), color="activity:N",
            tooltip=["activity", alt.Tooltip("hours:Q", format=".2f")]).properties(height=160), width="stretch")
        rec = next((p for p in prof if p["profile"]["id"] == who), None) if isinstance(prof, list) else None
        if rec:
            c1, c2, c3 = st.columns(3)
            c1.metric("Uses AI chatbots (2030)", f"{rec['ai_use_prob']:.0%}")
            if rec["profile"]["soc"]:
                c2.metric("Still in same job, end-2030", f"{rec['same_job']:.0%}")
                c3.metric("Unemployed, end-2030", f"{rec['unemployed']:.0%}")
        if (R / "phase6/report.md").exists():
            with st.expander("Narratives and modules (report)"):
                st.markdown((R / "phase6/report.md").read_text(encoding="utf-8"))

# ------------------------------------------------------------------ V3 screens (Phases 8-12)
sys.path.insert(0, str(ROOT / "app"))
import v3_tabs  # noqa: E402

for _i, _fn in enumerate([v3_tabs.phase8, v3_tabs.phase9, v3_tabs.phase10, v3_tabs.phase11, v3_tabs.phase12]):
    with tabs[10 + _i]:
        _fn(R, csv, js, missing)

