"""Step 3 runner: AI capability trend (METR) and the four-clock Monte Carlo."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from hctm.config import Paths  # noqa: E402
from hctm.forecast import clocks as C  # noqa: E402
from hctm.forecast.metr import horizons_with_external  # noqa: E402
from hctm.timeaxis import T0, end_of_year  # noqa: E402

SCEN_COLORS = {"slow": "#8c8c8c", "base": "#1f77b4", "fast": "#d62728", "all": "#000000"}


def _fmt_year(y):
    return "after 2035" if pd.isna(y) else f"{y:.1f}"


def run(paths: Paths, out_dir: Path | None = None, n: int = 20000, n_boot_metr: int = 200) -> dict:
    out_dir = out_dir or paths.root / "reports" / "step3"
    out_dir.mkdir(parents=True, exist_ok=True)
    params = yaml.safe_load((paths.catalog / "clock_parameters.yaml").read_text(encoding="utf-8"))

    # ---- Intelligence clock: our own reproduction of METR time horizons
    h, full, recent = horizons_with_external(paths.raw / "metr_runs_th11.jsonl", paths.raw / "metr_release_dates.yaml",
                                             params["intelligence"].get("external_measurements", []), n_boot=n_boot_metr)
    h.drop(columns="boot").to_csv(out_dir / "metr_horizons.csv", index=False)
    (out_dir / "metr_trend.json").write_text(json.dumps(
        {"since_2024": {k: v for k, v in recent.items() if k != "doubling_months_samples"}, "all_models": {k: v for k, v in full.items() if k != "doubling_months_samples"},
         "metr_published_nov_2026": params["intelligence"]["metr_published"]}, indent=2), encoding="utf-8")

    # ---- Prior on diffusion time: Phase 2 hierarchical model if available (v2), else Step 2 trend (v1)
    s2 = paths.root / "reports" / "step2" / "results.json"
    p2 = paths.root / "reports" / "phase2" / "adoption_prior.json"
    if p2.exists():
        pr = json.loads(p2.read_text(encoding="utf-8"))
        D_med, D_pi = pr["D_median"], pr["D_pi90"]
    elif s2.exists():
        st = json.loads(s2.read_text(encoding="utf-8"))["speed_trend"]
        D_med, D_pi = st["predicted_diffusion_years"], st["predicted_diffusion_years_pi90"]
    else:
        D_med, D_pi = 9.8, [5.1, 18.3]

    cfg = C.MCConfig(n=n)
    rng = np.random.default_rng(cfg.seed)
    scen = C.draw_scenarios(cfg, rng)
    t = C._grid(cfg)

    # Level and growth from ONE suite (TH1.1): our reproduction plus same-suite external points.
    # Start-level uncertainty = residual scatter of models around the trend (audit M3).
    pi = params["intelligence"]
    d_fit = h.dropna(subset=["release"])
    d_fit = d_fit[d_fit["release"] >= pd.Timestamp("2024-01-01")]
    tt = (d_fit["release"] - pd.Timestamp("2020-01-01")).dt.days.to_numpy() / 365.25
    resid = np.log2(d_fit["horizon_min"].to_numpy()) - (recent["intercept_log2_min_at_2020"] + recent["slope_doublings_per_year"] * tt)
    level_sd = float(np.std(resid, ddof=2))
    log2_h0 = recent["intercept_log2_min_at_2020"] + recent["slope_doublings_per_year"] * (cfg.t0 - 2020)
    intel = C.intelligence(cfg, rng, scen, log2_h0, recent["doubling_months_samples"], pi, level_sd=level_sd)
    econ = C.economic(cfg, rng, scen, params["economic"])
    stock, humanoid = C.physical(cfg, rng, scen, params["physical"])
    snap = pd.read_csv(paths.root / params["societal"]["snapshot"])
    soc = C.societal(cfg, rng, snap, D_med, D_pi)

    # ---- milestones
    ms = params["intelligence"]["milestones_hours"]
    rows = []
    for label, hrs in [("AI agent: 1 work-week task (40h) at 50%", ms["work_week"]),
                       ("AI agent: 1 work-month task (167h) at 50%", ms["work_month"]),
                       ("AI agent: 1 work-year task (2,000h) at 50%", ms["work_year"])]:
        rows += C.milestone_summary(label, C.first_crossing(t, intel, np.log2(hrs * 60)), scen)
    for drop in params["economic"]["milestones_cost_drop"]:
        rows += C.milestone_summary(f"AI cost of today's capability falls {drop}x", C.first_crossing(t, econ, np.log10(drop)), scen)
    yrs = np.array(stock.columns, float)
    rows += C.milestone_summary("Industrial robot stock reaches 7.5M",
                                C.first_crossing(yrs, stock.to_numpy(), params["physical"]["milestones"]["industrial_stock_units"]), scen)
    rows += C.milestone_summary("Humanoid robots: commercial inflection", np.where(humanoid <= 2035, humanoid, np.nan), scen)
    rows += C.milestone_summary("25% of US work hours AI-assisted",
                                C.first_crossing(t, soc["depth"]["paths"], params["societal"]["milestones"]["work_hours_assisted_pct"]), scen)
    milestones = pd.DataFrame(rows)
    milestones.to_csv(out_dir / "milestones.csv", index=False)

    # ---- the mismatch between clocks (per draw)
    y_intel = C.first_crossing(t, intel, np.log2(ms["work_week"] * 60))
    y_soc = C.first_crossing(t, soc["depth"]["paths"], params["societal"]["milestones"]["work_hours_assisted_pct"])
    both = ~np.isnan(y_soc) & ~np.isnan(y_intel)
    gap = y_soc[both] - y_intel[both]
    gap_q = np.quantile(gap, [0.1, 0.5, 0.9]) if both.any() else np.array([np.nan] * 3)
    societal_unreached_share = float(np.mean(np.isnan(y_soc)))

    # ---- fans for 2030 snapshot
    i2030 = np.argmin(np.abs(t - end_of_year(2030)))
    snap2030 = {
        "agent_horizon_hours_dec2030": np.quantile(2 ** intel[:, i2030] / 60, [0.1, 0.5, 0.9]).tolist(),
        "prob_horizon_dec2030_by_scenario": {sc: {k: float(np.mean(2 ** intel[scen == sc, i2030] / 60 >= v)) for k, v in ms.items()}
                                             for sc in C.SCENARIOS},
        "cost_drop_x_dec2030": np.quantile(10 ** econ[:, i2030], [0.1, 0.5, 0.9]).tolist(),
        "robot_stock_2030": np.quantile(stock[2030], [0.1, 0.5, 0.9]).tolist(),
        "adults_using_genai_pct_2030": np.quantile(soc["breadth"]["paths"][:, i2030], [0.1, 0.5, 0.9]).tolist(),
        "work_hours_assisted_pct_2030": np.quantile(soc["depth"]["paths"][:, i2030], [0.1, 0.5, 0.9]).tolist(),
    }
    trend_public = {k: v for k, v in recent.items() if k != "doubling_months_samples"}
    results = {"metr_trend_since_2024": trend_public, "start_level_hours_dec2026": float(2 ** log2_h0 / 60),
               "start_level_sd_doublings": level_sd, "dec2030": snap2030,
               "clock_gap_years_p10_p50_p90_among_reached": gap_q.tolist(),
               "share_paths_societal_milestone_not_reached_by_2035": societal_unreached_share,
               "posterior_ess": {k: v["ess"] for k, v in soc.items()}, "n_draws": n,
               "diffusion_prior_from_step2": {"median": D_med, "pi90": D_pi}}
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    charts(out_dir, h, recent, params, t, intel, econ, stock, soc, snap, scen, milestones)
    report(out_dir, h, recent, full, params, milestones, results)

    if paths.db_file.exists():
        con = duckdb.connect(str(paths.db_file))
        for name, frame in {"metr_horizons": h.drop(columns="boot"), "clock_milestones": milestones}.items():
            con.register("x", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM x")
            con.unregister("x")
        con.close()
    return results


def charts(out_dir, h, trend, params, t, intel, econ, stock, soc, snap, scen, milestones):
    # METR horizons
    d = h.dropna(subset=["release"]).sort_values("release")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.errorbar(d["release"], d["horizon_min"], yerr=[d["horizon_min"] - d["horizon_p10"], d["horizon_p90"] - d["horizon_min"]],
                fmt="o", color="#1f77b4", ecolor="#9ecae1", capsize=2)
    for _, r in d.iterrows():
        ax.annotate(r["model"], (r["release"], r["horizon_min"]), fontsize=6.5, xytext=(3, 3), textcoords="offset points")
    xs = pd.date_range("2024-01-01", "2027-01-01", freq="MS")
    yrs = (xs - pd.Timestamp("2020-01-01")).days / 365.25
    ax.plot(xs, 2 ** (trend["intercept_log2_min_at_2020"] + trend["slope_doublings_per_year"] * yrs), "k--", lw=1,
            label=f"trend since 2024: doubles every {trend['doubling_months']:.1f} months")
    ax.set_yscale("log")
    ax.set_yticks([1, 4, 15, 60, 240, 960])
    ax.set_yticklabels(["1 min", "4 min", "15 min", "1 hr", "4 hrs", "16 hrs"])
    ax.set_ylabel("Task length (human time) AI completes 50% of the time")
    ax.set_title("AI agent time horizons, reproduced from METR's public run data (TH1.1)")
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(out_dir / "metr_horizons.png", dpi=150)
    plt.close(fig)

    # Four clocks
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    def fanplot(ax, x, P, transform, title, ylabel, logy=False):
        for s in ("slow", "base", "fast"):
            k = scen == s
            q = np.quantile(transform(P[k]), [0.1, 0.5, 0.9], axis=0)
            ax.fill_between(x, q[0], q[2], color=SCEN_COLORS[s], alpha=0.12)
            ax.plot(x, q[1], color=SCEN_COLORS[s], label=s)
        ax.set_title(title, fontsize=10)
        ax.set_ylabel(ylabel, fontsize=8)
        if logy:
            ax.set_yscale("log")
        ax.legend(fontsize=7)
    fanplot(axes[0, 0], t, intel, lambda p: np.minimum(2 ** p / 60, 1e4), "Intelligence: AI task horizon (capped at 10,000 h)", "hours (log)", True)
    for hr, lab in [(40, "work-week"), (167, "work-month"), (2000, "work-year")]:
        axes[0, 0].axhline(hr, color="k", lw=0.5, ls=":")
        axes[0, 0].text(t[0], hr * 1.1, lab, fontsize=7)
    fanplot(axes[0, 1], t, econ, lambda p: 10 ** p, "Economic: cost of today's AI capability", "times cheaper than Dec 2026 (log)", True)
    yrs = np.array(stock.columns, float)
    fanplot(axes[1, 0], yrs, stock.to_numpy(), lambda p: p / 1e6, "Physical: industrial robots in operation", "million units")
    ax = axes[1, 1]
    for name, col, c in [("breadth", "adoption_all_pct", "#2ca02c"), ("depth", "work_hours_assisted_pct", "#9467bd")]:
        q = np.quantile(soc[name]["paths"], [0.1, 0.5, 0.9], axis=0)
        ax.fill_between(t, q[0], q[2], color=c, alpha=0.15)
        ax.plot(t, q[1], color=c, label={"breadth": "adults using gen AI", "depth": "work hours AI-assisted"}[name])
        o = snap.dropna(subset=[col])
        tt = pd.to_datetime(o["date"]).dt.year + (pd.to_datetime(o["date"]).dt.month - 1) / 12 + 1.5 / 12
        ax.scatter(tt, o[col], color=c, s=12)
    ax.set_xlim(2024.3, 2035)
    ax.set_title("Societal: how widely and how deeply AI is used (US)", fontsize=10)
    ax.set_ylabel("%", fontsize=8)
    ax.legend(fontsize=7)
    fig.suptitle("The four clocks: median and 80% range by scenario", fontsize=12)
    fig.tight_layout()
    fig.savefig(out_dir / "four_clocks.png", dpi=150)
    plt.close(fig)

    # Milestone timeline
    m = milestones[milestones["scenario"] == "base"].reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 0.6 * len(m) + 1.5))
    for i, r in m.iterrows():
        lo = r["p10"] if pd.notna(r["p10"]) else 2035.5
        hi = r["p90"] if pd.notna(r["p90"]) else 2035.5
        ax.plot([lo, hi], [i, i], color="#1f77b4", lw=6, alpha=0.35, solid_capstyle="butt")
        if pd.notna(r["median"]):
            ax.plot(r["median"], i, "o", color="#1f77b4")
        ax.text(2035.6, i, f"{r['prob_by_2030']:.0%} by 2030", va="center", fontsize=8)
    ax.set_yticks(range(len(m)))
    ax.set_yticklabels(m["milestone"], fontsize=8)
    ax.axvline(2030.99, color="k", ls=":", lw=0.8)
    ax.set_xlim(2026.5, 2037)
    ax.invert_yaxis()
    ax.set_title("Base scenario: when each clock hits its milestone\n(dot = median, bar = 80% range, bar to the edge = not reached by 2035)", fontsize=10)
    fig.tight_layout()
    fig.savefig(out_dir / "milestones.png", dpi=150)
    plt.close(fig)


def _phase2_section(out_dir) -> list[str]:
    f = out_dir.parent / "phase2" / "capability_forecast.csv"
    if not f.exists():
        return []
    fc = pd.read_csv(f)
    rows = [f"| {int(r.t)} | {r.prob_work_week:.0%} | {r.prob_work_month:.0%} | {r.prob_work_year:.0%} |"
            for r in fc.itertuples() if int(r.t) in (2027, 2028, 2030)]
    return ["## Data-driven alternative (Phase 2 ensemble, no scenario assumptions)", "",
            "Five growth models weighted by rolling-origin skill (see `reports/phase2/report.md`). Unlike the scenario",
            "paths above, this includes models in which growth saturates.", "",
            "| End of | P(≥ work-week) | P(≥ work-month) | P(≥ work-year) |", "|---|---|---|---|", *rows, ""]


def report(out_dir, h, recent, full, params, milestones, results):
    pub = params["intelligence"]["metr_published"]
    lo, hi = recent["doubling_months_ci90"]
    m = milestones[milestones["scenario"] == "base"].copy()
    table = pd.DataFrame({
        "Milestone": m["milestone"],
        "Median year": m["median"].map(_fmt_year),
        "80% range": [f"{_fmt_year(a)} – {_fmt_year(b)}" for a, b in zip(m["p10"], m["p90"])],
        "Chance by end-2030": m["prob_by_2030"].map("{:.0%}".format),
    })
    by_s = milestones[milestones["scenario"].isin(C.SCENARIOS)].pivot(index="milestone", columns="scenario", values="prob_by_2030")
    by_s = by_s[["slow", "base", "fast"]].map("{:.0%}".format)
    d = results["dec2030"]
    g = results["clock_gap_years_p10_p50_p90_among_reached"]
    ext = params["intelligence"].get("external_measurements", [])
    ph = d["prob_horizon_dec2030_by_scenario"]
    lines = [
        "# Step 3: The four clocks — AI and robotics forecasting (v2)",
        "",
        "All probabilities below are **conditional on a scenario**. Scenario weights are assumptions, so no",
        "unconditional probability is reported (audit C3).",
        "",
        "## Intelligence clock: one measurement suite (TH1.1)",
        "",
        f"Our reproduction of METR's public run data ({int(h['n_runs'].sum()):,} runs) plus "
        + (f"{len(ext)} same-suite published measurement(s) ({', '.join(e['model'] for e in ext)}) " if ext else "")
        + f"gives a 50% horizon doubling every **{recent['doubling_months']:.1f} months** since 2024 "
        f"(90% CI {lo:.1f}–{hi:.1f}). For comparison only: METR's combined TH1.1+TH2 estimate is "
        f"{pub['doubling_months']} months (95% CI {pub['ci95'][0]}–{pub['ci95'][1]}); it is not mixed into the projection.",
        "",
        f"Starting level (trend value at December 2026): **{results['start_level_hours_dec2026']:.0f} hours**, with "
        f"{results['start_level_sd_doublings']:.2f} doublings of model-to-model scatter as its uncertainty. "
        "Scenarios then bend the trend (slow: doubling time grows 50–200% a year; base: roughly steady; fast: shrinks 10–40% a year).",
        "",
        "Caution: TH1.1 becomes unreliable above about 16 hours (METR), so horizons beyond that are extrapolations of the metric.",
        "",
        "![METR horizons](metr_horizons.png)",
        "",
        "## Four clocks to 2035",
        "",
        "![Four clocks](four_clocks.png)",
        "",
        "### December 2030, by scenario",
        "",
        "| Milestone task length (50% success) | slow | base | fast |",
        "|---|---|---|---|",
        *[f"| {k.replace('_', '-')} | {ph['slow'][k]:.0%} | {ph['base'][k]:.0%} | {ph['fast'][k]:.0%} |" for k in ph["base"]],
        "",
        f"- Today's AI capability costs {d['cost_drop_x_dec2030'][1]:,.0f}× less (80% range {d['cost_drop_x_dec2030'][0]:,.0f}–{d['cost_drop_x_dec2030'][2]:,.0f}×, pooled over scenarios)",
        f"- {d['robot_stock_2030'][1] / 1e6:.1f}M industrial robots in operation ({d['robot_stock_2030'][0] / 1e6:.1f}–{d['robot_stock_2030'][2] / 1e6:.1f}M)",
        f"- {d['adults_using_genai_pct_2030'][1]:.0f}% of US adults 18–64 use gen AI ({d['adults_using_genai_pct_2030'][0]:.0f}–{d['adults_using_genai_pct_2030'][2]:.0f}%)",
        f"- {d['work_hours_assisted_pct_2030'][1]:.0f}% of US work hours are AI-assisted ({d['work_hours_assisted_pct_2030'][0]:.0f}–{d['work_hours_assisted_pct_2030'][2]:.0f}%)",
        "",
        "## Milestones (base scenario)",
        "",
        "![Milestones](milestones.png)",
        "",
        table.to_markdown(index=False),
        "",
        "Chance by end-2030, by scenario:",
        "",
        by_s.to_markdown(),
        "",
        "## The mismatch",
        "",
        f"In {results['share_paths_societal_milestone_not_reached_by_2035']:.0%} of paths, 25% of US work hours are not "
        "AI-assisted by 2035 (censored). Where both milestones are reached, the gap between AI handling a work-week task "
        f"and that level of use is {g[1]:.1f} years (80% range {g[0]:.1f}–{g[2]:.1f}).",
        "",
        *_phase2_section(out_dir),
        "## Caveats",
        "",
        "- METR's horizon measures mostly software and research tasks; it is not general intelligence.",
        "- Parameter classes (observed, estimated, literature, assumption, scenario) are in `docs/parameter_registry.csv`.",
        "- Societal curves are fitted to 9 quarters of survey data with a historical prior from Step 2.",
        f"- Monte Carlo draws: {results['n_draws']:,}; effective posterior samples: "
        + ", ".join(f"{k} {v:,.0f}" for k, v in results["posterior_ess"].items()) + ".",
    ]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
