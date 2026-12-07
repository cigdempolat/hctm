"""Phase 5 runner: causal evidence (event study), Sobol sensitivity, posterior predictive checks.

Parts can run separately (`hctm phase5 --part did|sobol|ppc`) so each stays short; `report` merges saved outputs.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from hctm.causal import did  # noqa: E402
from hctm.config import Paths  # noqa: E402
from hctm.economy import phase4 as P4  # noqa: E402
from hctm.economy import sfc  # noqa: E402
from hctm.labor_v2 import model as M  # noqa: E402
from hctm.labor_v2.phase3 import YEARS, aggregate, load_inputs, run_mc  # noqa: E402

YRS = range(2019, 2026)


def _out(paths: Paths) -> Path:
    o = paths.root / "reports" / "phase5"
    o.mkdir(parents=True, exist_ok=True)
    return o


# ------------------------------------------------------------------ A. event study
def part_did(paths: Paths, quick: bool = False) -> dict:
    out = _out(paths)
    proc = paths.raw / "processed"
    nb = 30 if quick else 150
    inp = load_inputs(paths)
    sh = inp["shares"]
    emp = {y: pd.read_csv(proc / f"oews_national_{y}.csv").set_index("soc")["employment"] for y in YRS}
    wage = {y: pd.read_csv(proc / f"oews_national_{y}.csv").set_index("soc")["mean_wage"] for y in YRS}
    human = M.occupation_shares(load_inputs(paths, exposure_col="human_exposure_agg")["tasks"])
    expo = {"GPT-4 labels, E1 + half E2": sh["e1"] + 0.5 * sh["e2"], "GPT-4 labels, E1 only": sh["e1"],
            "Human labels, E1 + half E2": human["e1"] + 0.5 * human["e2"]}
    main_x = expo["GPT-4 labels, E1 + half E2"]
    specs = {"A. group x year effects": {}, "B. + exposure-specific pre-trend": {"trend": True},
             "C. year effects only": {"group_year": False}}
    rows, coefs = [], {}
    df = did.panel(emp, main_x)
    for name, kw in specs.items():
        b = did.event_study(df, **kw)
        bs = did.bootstrap(df, n=nb, **kw)
        perm = did.permutation(df, n=nb, seed=3, **kw)
        t = did.summarize(b, bs, perm)
        coefs[name] = t
        pt = did.pretrend_test(b, bs)
        rows.append({"outcome": "employment", "exposure": "GPT-4 labels, E1 + half E2", "spec": name,
                     "b2025_pct": t.loc[2025, "beta"] * 100, "ci_low": t.loc[2025, "ci_low"] * 100,
                     "ci_high": t.loc[2025, "ci_high"] * 100, "perm_p_2025": t.loc[2025, "perm_p"],
                     "pretrend_p": pt["p"], "n_occ": df["soc"].nunique()})
    for ename, x in expo.items():
        if ename == "GPT-4 labels, E1 + half E2":
            continue
        d2 = did.panel(emp, x)
        for name in ("A. group x year effects", "B. + exposure-specific pre-trend"):
            kw = specs[name]
            b = did.event_study(d2, **kw)
            bs = did.bootstrap(d2, n=nb // 2, **kw)
            pt = did.pretrend_test(b, bs)
            rows.append({"outcome": "employment", "exposure": ename, "spec": name, "b2025_pct": b[2025] * 100,
                         "ci_low": bs[2025].quantile(0.025) * 100, "ci_high": bs[2025].quantile(0.975) * 100,
                         "perm_p_2025": np.nan, "pretrend_p": pt["p"], "n_occ": d2["soc"].nunique()})
    dw = did.panel(emp, main_x, outcome="log_wage", wage_by_year=wage)
    for name in ("A. group x year effects", "B. + exposure-specific pre-trend"):
        kw = specs[name]
        b = did.event_study(dw, **kw)
        bs = did.bootstrap(dw, n=nb // 2, **kw)
        pt = did.pretrend_test(b, bs)
        rows.append({"outcome": "mean wage", "exposure": "GPT-4 labels, E1 + half E2", "spec": name,
                     "b2025_pct": b[2025] * 100, "ci_low": bs[2025].quantile(0.025) * 100,
                     "ci_high": bs[2025].quantile(0.975) * 100, "perm_p_2025": np.nan, "pretrend_p": pt["p"],
                     "n_occ": dw["soc"].nunique()})
    # what the Phase 3 model implies for the same regression (cumulative AI effect by 2025, base scenario)
    mc = run_mc(inp, n=40 if quick else 120, scenarios=("base",), seed=9)["base"]
    dem = np.median([d["years"][2025]["demand"] for d in mc], axis=0)
    model_eff = pd.Series(np.log(dem), index=inp["base"].index)
    mdf = did.panel({2022: emp[2022], 2025: emp[2025]}, main_x)
    mdf = mdf[mdf["year"] == 2025].assign(y=lambda d: d["soc"].map(model_eff)).dropna(subset=["y"])
    for col in ("y", "x"):
        mdf[col + "_dm"] = mdf[col] - mdf.groupby("group")[col].transform(lambda v: np.average(v, weights=mdf.loc[v.index, "w"]))
    model_b = float(np.sum(mdf["w"] * mdf["x_dm"] * mdf["y_dm"]) / np.sum(mdf["w"] * mdf["x_dm"] ** 2))
    tab = pd.DataFrame(rows)
    tab.to_csv(out / "event_study.csv", index=False)
    pd.concat(coefs, names=["spec", "year"]).to_csv(out / "event_study_coefficients.csv")
    res = {"model_implied_b2025_pct": model_b * 100, "n_bootstrap": nb}
    (out / "did.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, (name, t) in enumerate(coefs.items()):
        t = pd.concat([t, pd.DataFrame({"beta": [0.0], "ci_low": [0.0], "ci_high": [0.0]}, index=[did.REF])]).sort_index()
        xs = t.index + (i - 1) * 0.12
        ax.errorbar(xs, t["beta"] * 100, yerr=[(t["beta"] - t["ci_low"]) * 100, (t["ci_high"] - t["beta"]) * 100],
                    fmt="o-", capsize=3, label=name, alpha=0.85)
    ax.axhline(0, color="k", lw=0.6)
    ax.axvline(2022.5, color="grey", ls="--", lw=0.8)
    ax.text(2022.55, ax.get_ylim()[1] * 0.85, "ChatGPT (Nov 2022)", fontsize=8)
    ax.scatter([2025.3], [model_b * 100], marker="*", s=150, color="k", label="Phase 3 model, 2025", zorder=5)
    ax.set_ylabel("Employment, % per 1 sd more exposure (vs 2022)")
    ax.set_title("Event study: AI-exposed occupations vs others (OEWS May surveys)")
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out / "event_study.png", dpi=150)
    plt.close(fig)
    return {"table": tab, **res}


# ------------------------------------------------------------------ B. Sobol sensitivity
def sobol_bounds() -> dict:
    P = M.Params()
    return {"s_ai": P.ai_saving, "robot_reach": P.robot_reach, "u_ww": (0.0, 1.0), "adopt_q": (0.02, 0.98),
            "accel": P.accel["base"], "robot_shift": (-2.0, 2.0), "robot_D": P.robot_D, "ls_scale": P.labor_share_scale,
            "pass_through": P.pass_through, "elasticity": P.elasticity, "wage_eta": P.wage_eta,
            "new_work": P.new_work["base"], "self_employment": P.self_employment}


LABELS = {"s_ai": "time saved per adopted AI task", "robot_reach": "share of physical tasks robots take",
          "u_ww": "when AI handles work-week tasks (capability)", "adopt_q": "AI adoption speed (fit to surveys)",
          "accel": "adoption acceleration after 2027", "robot_shift": "robot timing", "robot_D": "robot diffusion years",
          "ls_scale": "labor cost shares (BEA x scale)", "pass_through": "cost savings passed to prices",
          "elasticity": "demand response to prices", "wage_eta": "wage response", "new_work": "new work created",
          "self_employment": "new businesses started"}


def part_sobol(paths: Paths, quick: bool = False) -> dict:
    from hctm.sensitivity import sobol
    out = _out(paths)
    n = 64 if quick else 256
    inp = load_inputs(paths)
    s = sobol.sample(sobol_bounds(), n, seed=7)
    X = sobol.stacked(s)
    rng = np.random.default_rng(0)
    draws = [M.simulate_draw(rng, "base", M.Params(), inp["shares"], inp["base"], inp["staff"].to_numpy(),
                             inp["wage"].to_numpy(), inp["Ls"].to_numpy(), YEARS, inp["ww"], inp["obs"], inp["prior"],
                             inp.get("sector_ls"), inp.get("f_sec"), fixed=dict(zip(s["names"], row))) for row in X]
    net = np.array([aggregate([d], inp["base"], 2030)["net"] for d in draws]) / 1e6
    c, qmap = P4.calib(paths, inp["base"])
    T = len(YEARS)
    z = lambda m: {"S": np.zeros((m, T)), "S_q": np.zeros((m, T, 5)), "wage_q_change": np.zeros((m, T, 5)),  # noqa: E731
                   "rho": np.zeros(m), "pass_through": np.zeros(m)}
    b0 = sfc.run(c, **z(1))
    kw = dict(G_real=b0["G_real_solved"], k_mpc=b0["k_mpc"])
    pth = P4.draws_to_paths(draws, inp["base"], qmap)
    r = sfc.run(c, **pth, **kw)
    base = sfc.run(c, **z(len(draws)), **kw)
    t = int(np.where(YEARS == 2030)[0][0])
    unemp = r["U"][:, t] / base["LF"][t] * 100
    q1 = (r["YDreal_q"][:, t, 0] / base["YDreal_q"][:, t, 0] - 1) * 100
    res = {}
    for name, y in (("net_jobs_2030_m", net), ("unemployment_2030_pct", unemp), ("q1_real_income_2030_pct", q1)):
        ind = sobol.indices(s, y)
        ind.insert(0, "parameter", [LABELS[k] for k in ind.index])
        ind.to_csv(out / f"sobol_{name}.csv")
        res[name] = {"mean": float(np.mean(y)), "p10": float(np.quantile(y, 0.1)), "p90": float(np.quantile(y, 0.9))}
    res["n_runs"] = int(len(X))
    (out / "sobol.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    ind = pd.read_csv(out / "sobol_net_jobs_2030_m.csv", index_col=0).iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    yy = np.arange(len(ind))
    ax.barh(yy + 0.2, ind["ST"], 0.4, xerr=[ind["ST"] - ind["ST_low"], ind["ST_high"] - ind["ST"]], label="total (with interactions)")
    ax.barh(yy - 0.2, ind["S1"].clip(lower=0), 0.4, label="alone")
    ax.set_yticks(yy, ind["parameter"], fontsize=8)
    ax.set_xlabel("Share of variance in 2030 net jobs (base scenario)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "sobol_net_jobs.png", dpi=150)
    plt.close(fig)
    return res


# ------------------------------------------------------------------ C. posterior predictive checks
def part_ppc(paths: Paths, quick: bool = False) -> dict:
    out = _out(paths)
    inp = load_inputs(paths)
    draws = run_mc(inp, n=60 if quick else 200, scenarios=("base",), seed=13)["base"]
    t_obs, y_obs = inp["obs"]
    emp0 = inp["base"]["employment"].to_numpy()
    sh = inp["shares"].reindex(inp["base"].index).fillna(0.0)
    e1, e2 = sh["e1"].to_numpy(), sh["e2"].to_numpy()
    rng = np.random.default_rng(1)
    preds = []
    for d in draws:
        p = d["params"]
        f2 = np.array([M.logistic(tt, p["ww_year"], 0.5) if np.isfinite(p["ww_year"]) else 0.0 for tt in t_obs])
        pot = np.array([np.sum(emp0 * p["s_ai"] * (e1 + e2 * f)) / emp0.sum() for f in f2])
        r = np.log(81) / p["D"]
        preds.append(pot / (1 + np.exp(-r * (t_obs - p["t50"]))) + rng.normal(0, 0.0015, len(t_obs)))
    preds = np.array(preds) * 100
    lo, hi = np.quantile(preds, 0.1, axis=0), np.quantile(preds, 0.9, axis=0)
    cover = float(np.mean((y_obs * 100 >= lo) & (y_obs * 100 <= hi)))
    pit = [float(np.mean(preds[:, i] <= y_obs[i] * 100)) for i in range(len(t_obs))]
    tab = pd.DataFrame({"t": t_obs, "observed_pct": y_obs * 100, "pred_median": np.median(preds, axis=0),
                        "pred_p10": lo, "pred_p90": hi, "pit": pit})
    tab.to_csv(out / "ppc_hours_saved.csv", index=False)
    # leave-last-out: refit on all but the last two survey points, predict them
    held = 2
    inp2 = {**inp, "obs": (t_obs[:-held], y_obs[:-held])}
    d2 = run_mc(inp2, n=40 if quick else 150, scenarios=("base",), seed=17)["base"]
    p_h = []
    for d in d2:
        p = d["params"]
        f2 = np.array([M.logistic(tt, p["ww_year"], 0.5) if np.isfinite(p["ww_year"]) else 0.0 for tt in t_obs[-held:]])
        pot = np.array([np.sum(emp0 * p["s_ai"] * (e1 + e2 * f)) / emp0.sum() for f in f2])
        p_h.append(pot / (1 + np.exp(-np.log(81) / p["D"] * (t_obs[-held:] - p["t50"]))) * 100)
    p_h = np.array(p_h)
    holdout = {"observed": (y_obs[-held:] * 100).tolist(), "pred_median": np.median(p_h, axis=0).tolist(),
               "pred_p10": np.quantile(p_h, 0.1, axis=0).tolist(), "pred_p90": np.quantile(p_h, 0.9, axis=0).tolist()}
    res = {"coverage_80": cover, "n_points": int(len(t_obs)), "holdout_last_2": holdout}
    (out / "ppc.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.fill_between(t_obs, lo, hi, alpha=0.3, label="model 80% predictive")
    ax.plot(t_obs, np.median(preds, axis=0), label="model median")
    ax.plot(t_obs, y_obs * 100, "ko", label="observed (survey)")
    ax.set_ylabel("Share of all US work hours saved by gen AI, %")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "ppc_hours_saved.png", dpi=150)
    plt.close(fig)
    return res


# ------------------------------------------------------------------ report
def write_report(paths: Paths) -> None:
    out = _out(paths)
    lines = ["# Phase 5: Causal evidence, sensitivity and model checks", ""]
    if (out / "event_study.csv").exists():
        t = pd.read_csv(out / "event_study.csv")
        dj = json.loads((out / "did.json").read_text())
        main = t[(t["outcome"] == "employment") & (t["exposure"] == "GPT-4 labels, E1 + half E2")].set_index("spec")
        a, b = main.loc["A. group x year effects"], main.loc["B. + exposure-specific pre-trend"]
        tt = t.copy()
        for col in ("b2025_pct", "ci_low", "ci_high"):
            tt[col] = tt[col].round(2)
        tt["pretrend_p"] = tt["pretrend_p"].round(3)
        tt["perm_p_2025"] = tt["perm_p_2025"].round(3)
        lines += [
            "## A. Did AI-exposed occupations lose jobs after ChatGPT? (event study, OEWS May 2019–2025)", "",
            f"{int(a['n_occ'])} occupations present in all seven surveys. Exposure is standardized (1 sd = one "
            "employment-weighted standard deviation across occupations). Coefficients compare each year with May 2022.", "",
            tt.drop(columns=["n_occ"]).to_markdown(index=False), "",
            "**Reading:**", "",
            f"- Comparing occupations within the same major group (A), employment in 2025 is "
            f"{a['b2025_pct']:+.1f}% per sd of exposure (95% CI {a['ci_low']:+.1f} to {a['ci_high']:+.1f}): no detectable "
            f"effect. But the pre-2022 coefficients are not flat (pre-trend p = {a['pretrend_p']:.3f}): exposed "
            "occupations were growing faster in 2019–2022.",
            f"- Allowing each exposure level its own pre-2022 trend (B, pre-trend p = {b['pretrend_p']:.2f}), exposed "
            f"occupations fell below their trend after 2022: {b['b2025_pct']:+.1f}% per sd by 2025 (95% CI "
            f"{b['ci_low']:+.1f} to {b['ci_high']:+.1f}; permutation p = {b['perm_p_2025']:.3f}).",
            "- Which is right depends on whether the 2019–22 surge of exposed (office and tech) jobs would have "
            "continued. If it was a one-off (remote work, tech hiring boom), A is closer; if it would have continued, B is. "
            f"So the range for the AI effect so far is about 0% to {b['b2025_pct']:.0f}% per sd, not a single number.",
            "- Robustness: with E1-only exposure neither specification finds an effect, and with human labels B is "
            "weaker and its interval includes zero (see table).",
            f"- The Phase 3 model implies {dj['model_implied_b2025_pct']:+.2f}% per sd by 2025 in the same regression, "
            + ("inside" if a['ci_low'] <= dj['model_implied_b2025_pct'] <= a['ci_high'] else "outside")
            + " the interval of A and "
            + ("inside" if b['ci_low'] <= dj['model_implied_b2025_pct'] <= b['ci_high'] else "smaller than")
            + " the interval of B.", "",
            "![Event study](event_study.png)", ""]
    if (out / "sobol.json").exists():
        sj = json.loads((out / "sobol.json").read_text())
        lines += ["## B. Which assumptions drive the forecasts? (Sobol, base scenario, 2030)", "",
                  f"{sj['n_runs']} model runs over 13 uncertain inputs (ranges as in the Monte Carlo).", ""]
        for name, title in (("net_jobs_2030_m", "Net jobs, millions (Phase 3)"),
                            ("unemployment_2030_pct", "Unemployment rate, % (Phase 4)"),
                            ("q1_real_income_2030_pct", "Lowest-paid fifth real income vs no-AI, % (Phase 4)")):
            ind = pd.read_csv(out / f"sobol_{name}.csv", index_col=0)
            s = sj[name]
            lines += [f"**{title}** — mean {s['mean']:.2f}, 80% range {s['p10']:.2f} to {s['p90']:.2f}", "",
                      ind[["parameter", "ST", "S1"]].head(6).round(2).to_markdown(index=False), ""]
        lines += ["ST = share of variance this input is involved in (with interactions); S1 = alone.", "",
                  "![Sobol](sobol_net_jobs.png)", ""]
    if (out / "ppc.json").exists():
        pj = json.loads((out / "ppc.json").read_text())
        h = pj["holdout_last_2"]
        lines += ["## C. Does the fitted model reproduce the data? (posterior predictive checks)", "",
                  f"- Share of work hours saved by gen AI (survey series): {pj['coverage_80']:.0%} of "
                  f"{pj['n_points']} observed points fall inside the model's 80% predictive band.",
                  "- Holdout (fit without the last two survey points, then predict them): observed "
                  + ", ".join(f"{o:.2f}%" for o in h["observed"]) + "; predicted median "
                  + ", ".join(f"{m:.2f}%" for m in h["pred_median"]) + " (80%: "
                  + ", ".join(f"{a:.2f}–{b:.2f}" for a, b in zip(h["pred_p10"], h["pred_p90"])) + ").",
                  "- " + ("The model over-predicts the held-out points: the 2026 plateau in the survey is not in the fitted curve, "
                         "so the near-term adoption path may be too fast." if all(o < m for o, m in zip(h["observed"], h["pred_median"]))
                         else "The held-out points are close to the model's median."),
                  "- Capability and technology-adoption models were already scored out of sample in Phase 2.", "",
                  "![PPC](ppc_hours_saved.png)", ""]
    lines += ["## Limits", "",
              "- OEWS is a cross-section survey, not a panel; May 2021–2025 national totals are rebuilt from industry "
              "files. Small occupations are noisy (occupations under 1,000 workers dropped; regressions weighted).",
              "- Exposure labels are from 2023 and describe tasks, not adoption. An event study cannot separate AI "
              "from other 2023–25 shocks that hit exposed occupations differently (interest rates, tech layoffs).",
              "- Sobol indices hold the scenario at 'base'; the slow/base/fast scenario choice moves results by a similar amount and is not included."]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")


def run(paths: Paths, part: str = "all", quick: bool = False) -> dict:
    res = {}
    if part in ("all", "did"):
        res["did"] = part_did(paths, quick)
    if part in ("all", "sobol"):
        res["sobol"] = part_sobol(paths, quick)
    if part in ("all", "ppc"):
        res["ppc"] = part_ppc(paths, quick)
    write_report(paths)
    return res
