"""Step 4 runner: occupational task automation model with demand elasticity (Monte Carlo)."""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from hctm.config import Paths  # noqa: E402
from hctm.forecast.clocks import DEFAULT_WEIGHTS, SCENARIOS  # noqa: E402
from hctm.labor import employment as E  # noqa: E402
from hctm.labor import tasks as T  # noqa: E402
from hctm.timeaxis import end_of_year, quarter_mid  # noqa: E402

# (T_OBS removed: observation dates are read from the survey data, audit M5)
OBS_NOISE_PP = 0.15  # survey noise on the hours-saved share, percentage points
INTENSITY = {"slow": (0.0, 0.3), "base": (0.0, 0.6), "fast": (0.3, 1.0)}
DIFFUSION_MULT = {"slow": 1.25, "base": 1.0, "fast": 0.8}  # nudges the prior; the survey data decide
# After 2027 adoption can speed up or slow down relative to the fitted trend (agents make reorganizing
# easier, or backlash/regulation slows it). Multiplier on the adoption speed from 2027 on.
ACCEL = {"slow": (0.6, 0.9), "base": (0.9, 1.2), "fast": (1.3, 2.0)}
T_BREAK = 2027.0
YEARS = np.round(np.arange(2024.5, 2036.0, 1 / 12), 4)
SCEN_COLORS = {"slow": "#8c8c8c", "base": "#1f77b4", "fast": "#d62728"}


def _inputs(paths: Paths):
    tasks = T.load_tasks(paths.raw / "eloundou_task_labels.tsv")
    oews = T.load_oews(paths.raw / "bls_oews_may2021.csv")
    occ = T.occupation_exposure(tasks, oews)
    snap = pd.read_csv(paths.root / "data" / "snapshots" / "fred_genai_adoption.csv")
    s2 = paths.root / "reports" / "step2" / "results.json"
    p2 = paths.root / "reports" / "phase2" / "adoption_prior.json"
    if p2.exists():  # v2: hierarchical Bayesian prior (Phase 2)
        pr = json.loads(p2.read_text())
        st = {"predicted_diffusion_years": pr["D_median"], "predicted_diffusion_years_pi90": pr["D_pi90"]}
    else:
        st = json.loads(s2.read_text())["speed_trend"] if s2.exists() else {"predicted_diffusion_years": 9.8,
                                                                              "predicted_diffusion_years_pi90": [5.1, 18.3]}
    m3 = paths.root / "reports" / "step3" / "milestones.csv"
    if m3.exists():
        ms = pd.read_csv(m3)
        ww = ms[ms["milestone"].str.contains("work-week")].set_index("scenario")["median"].to_dict()
    else:
        ww = {"slow": 2027.4, "base": 2027.3, "fast": 2027.3}
    return tasks, occ, snap, st, ww


def simulate(tasks, occ, snap, st, ww, n: int = 2000, seed: int = 7, econ: E.EconParams | None = None) -> dict:
    econ = econ or E.EconParams()
    rng = np.random.default_rng(seed)
    socs = occ["soc"].tolist()
    emp = occ["employment"].to_numpy(float)
    groups = occ["major_group"].to_numpy()
    o_df = snap.dropna(subset=["time_saved_pct"])
    t_obs = quarter_mid(o_df["date"]).to_numpy()
    y_obs = o_df["time_saved_pct"].to_numpy() / 100
    obs = float(y_obs[-4:].mean())
    p = np.array([DEFAULT_WEIGHTS[s] for s in SCENARIOS])
    scen = rng.choice(np.array(SCENARIOS), n, p=p / p.sum())
    D_sd = np.log(st["predicted_diffusion_years_pi90"][1] / st["predicted_diffusion_years"]) / 1.645

    # precompute the two saving components at a few intensity levels and interpolate
    grid_u = np.linspace(0, 1, 6)
    comps = [T.occupation_savings_components(tasks, socs, u) for u in grid_u]
    S1 = np.array([c[0] for c in comps])  # (6, n_occ)
    S2 = np.array([c[1] for c in comps])

    sav = np.empty((n, len(YEARS), len(socs)), dtype=np.float32)
    ratio30 = np.empty((n, len(socs)), dtype=np.float32)
    ratio35 = np.empty((n, len(socs)), dtype=np.float32)
    agg = np.empty((n, len(YEARS)))
    rows = []
    i30, i35 = np.argmin(np.abs(YEARS - end_of_year(2030))), np.argmin(np.abs(YEARS - end_of_year(2035)))
    for i in range(n):
        s = scen[i]
        u = rng.uniform(*INTENSITY[s])
        s1 = np.array([np.interp(u, grid_u, S1[:, j]) for j in range(S1.shape[1])])
        s2 = np.array([np.interp(u, grid_u, S2[:, j]) for j in range(S2.shape[1])])
        center = ww.get(s, 2027.3) + rng.normal(0, 0.5)
        feas = T.logistic(YEARS, center, 1.0)
        # Bayesian fit of the adoption curve to the measured hours-saved series, given this draw's
        # potential (prior on diffusion time from Step 2; uniform prior on the midpoint year)
        pot = (emp[None, :] * (s1[None, :] + s2[None, :] * T.logistic(t_obs, center, 1.0)[:, None])).sum(axis=1) / emp.sum()
        Dp = np.exp(rng.normal(np.log(st["predicted_diffusion_years"]), D_sd, 20000)) * DIFFUSION_MULT[s]
        t50p = rng.uniform(2026, 2050, 20000)
        pred = T.adoption_curve(t_obs[None, :], t50p[:, None], Dp[:, None]) * pot[None, :]
        ll = -0.5 * np.sum(((pred - y_obs[None, :]) * 100 / OBS_NOISE_PP) ** 2, axis=1)
        wts = np.exp(ll - ll.max())
        k = rng.choice(len(wts), p=wts / wts.sum())
        D, t50 = float(Dp[k]), float(t50p[k])
        r = np.log(81) / D
        acc = rng.uniform(*ACCEL[s])
        logit = r * (YEARS - t50)
        logit = np.where(YEARS > T_BREAK, r * (T_BREAK - t50) + acc * r * (YEARS - T_BREAK), logit)
        adopt = 1 / (1 + np.exp(-logit))
        S = adopt[:, None] * (s1[None, :] + s2[None, :] * feas[:, None])
        sav[i] = S
        agg[i] = (S * emp).sum(axis=1) / emp.sum()
        eps = np.array([rng.uniform(*E.ELASTICITY.get(g, E.DEFAULT_ELASTICITY)) for g in groups])
        ls = rng.uniform(*econ.labor_share)
        pt = rng.uniform(*econ.pass_through)
        rho = rng.uniform(*econ.reinstatement[s])
        for idx, store in ((i30, ratio30), (i35, ratio35)):
            store[i] = E.employment_ratio(S[idx], eps, ls, pt)
        m = ratio30[i]
        change = emp * (m - 1)
        displaced = -change[change < 0].sum()
        gained = change[change > 0].sum()
        rows.append({"draw": i, "scenario": s, "D": D, "t50": t50, "intensity": u, "labor_share": ls,
                     "pass_through": pt, "reinstatement": rho, "saving_2030": agg[i, i30],
                     "displaced_2030": displaced, "gained_existing_2030": gained, "new_work_2030": rho * displaced,
                     "net_2030": gained + rho * displaced - displaced})
    return {"scen": scen, "sav": sav, "agg": agg, "ratio30": ratio30, "ratio35": ratio35,
            "draws": pd.DataFrame(rows), "obs": obs}


def summarize(occ: pd.DataFrame, sim: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    o = occ.copy()
    r = sim["ratio30"]
    o["jobs_change_pct_2030_median"] = (np.median(r, axis=0) - 1) * 100
    o["jobs_change_pct_2030_p10"] = (np.quantile(r, 0.1, axis=0) - 1) * 100
    o["jobs_change_pct_2030_p90"] = (np.quantile(r, 0.9, axis=0) - 1) * 100
    i30 = np.argmin(np.abs(YEARS - end_of_year(2030)))
    o["hours_saved_pct_2030_median"] = np.median(sim["sav"][:, i30, :], axis=0) * 100
    for s in SCENARIOS:
        k = sim["scen"] == s
        o[f"jobs_change_pct_2030_{s}"] = (np.median(r[k], axis=0) - 1) * 100
    o["jobs_change_pct_2035_median"] = (np.median(sim["ratio35"], axis=0) - 1) * 100
    # wage quintiles, employment-weighted
    o = o.sort_values("median_wage").reset_index(drop=True)
    cum = o["employment"].cumsum() / o["employment"].sum()
    o["wage_quintile"] = np.minimum((cum * 5).apply(np.ceil).astype(int), 5)
    o.loc[o["median_wage"].isna(), "wage_quintile"] = np.nan
    qrows = []
    for wq, g in o.dropna(subset=["wage_quintile"]).groupby("wage_quintile"):
        w = g["employment"]
        qrows.append({"wage_quintile": int(wq), "employment_m": w.sum() / 1e6,
                      "median_wage_range": f"${g['median_wage'].min():,.0f}-${g['median_wage'].max():,.0f}",
                      "avg_exposed_share": np.average(g["share_exposed"], weights=w),
                      "hours_saved_pct_2030": np.average(g["hours_saved_pct_2030_median"], weights=w),
                      "jobs_change_pct_2030": np.average(g["jobs_change_pct_2030_median"], weights=w)})
    q = pd.DataFrame(qrows)
    d = sim["draws"]
    # Means of the joint draws, so components add up: net = gained + new work - displaced (audit M6).
    cols = ["saving_2030", "displaced_2030", "gained_existing_2030", "new_work_2030", "net_2030"]
    agg = d.groupby("scenario")[cols].mean()
    agg["net_2030_p10"] = d.groupby("scenario")["net_2030"].quantile(0.1)
    agg["net_2030_p90"] = d.groupby("scenario")["net_2030"].quantile(0.9)
    return o, q, agg.reindex(["slow", "base", "fast"])


def run(paths: Paths, out_dir: Path | None = None, n: int = 2000) -> dict:
    out_dir = out_dir or paths.root / "reports" / "step4"
    out_dir.mkdir(parents=True, exist_ok=True)
    tasks, occ, snap, st, ww = _inputs(paths)
    sim = simulate(tasks, occ, snap, st, ww, n=n)
    o, q, agg = summarize(occ, sim)
    o.to_csv(out_dir / "occupations_2030.csv", index=False)
    q.to_csv(out_dir / "wage_quintiles.csv", index=False)
    agg.to_csv(out_dir / "aggregate_2030.csv")

    ds = tasks[tasks["soc"] == "15-2051"][["task", "task_type", "exposure", "auto_degree"]].copy()
    ds.to_csv(out_dir / "data_scientist_tasks.csv", index=False)

    total_emp = occ["employment"].sum()
    res = {
        "occupations": int(len(occ)), "employment_covered_m": float(total_emp / 1e6),
        "observed_hours_saved_pct_mid2026": sim["obs"] * 100,
        "aggregate_2030": {k: {c: float(v) for c, v in row.items()} for k, row in agg.iterrows()},
        "employment_weighted_exposed_share": float(np.average(occ["share_exposed"], weights=occ["employment"])),
    }
    (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    charts(out_dir, o, q, sim, snap)
    report(out_dir, o, q, agg, res, ds)
    if paths.db_file.exists():
        con = duckdb.connect(str(paths.db_file))
        for name, frame in {"occupation_forecast_2030": o, "wage_quintile_forecast": q}.items():
            con.register("x", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM x")
            con.unregister("x")
        con.close()
    return res


def charts(out_dir, o, q, sim, snap):
    # 1. realized hours saved, model vs survey
    fig, ax = plt.subplots(figsize=(9, 5))
    for s in SCENARIOS:
        k = sim["scen"] == s
        qq = np.quantile(sim["agg"][k] * 100, [0.1, 0.5, 0.9], axis=0)
        ax.fill_between(YEARS, qq[0], qq[2], color=SCEN_COLORS[s], alpha=0.12)
        ax.plot(YEARS, qq[1], color=SCEN_COLORS[s], label=s)
    obs = snap.dropna(subset=["time_saved_pct"])
    tt = quarter_mid(obs["date"])
    ax.scatter(tt, obs["time_saved_pct"], color="k", s=14, zorder=5, label="measured (Bick, Blandin & Deming via FRED)")
    ax.set_ylabel("% of all US work hours saved by AI")
    ax.set_title("Hours saved by AI across the US economy: calibrated to survey data")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out_dir / "hours_saved.png", dpi=150)
    plt.close(fig)

    # 2. biggest movers (by employment change, jobs)
    o2 = o.copy()
    o2["jobs_change_2030"] = o2["employment"] * o2["jobs_change_pct_2030_median"] / 100
    big = o2[o2["employment"] > 100_000]
    lo = big.nsmallest(12, "jobs_change_pct_2030_median")
    hi = big[big["jobs_change_pct_2030_median"] > 0].nlargest(8, "jobs_change_pct_2030_median")
    sel = pd.concat([lo, hi]).sort_values("jobs_change_pct_2030_median")
    fig, ax = plt.subplots(figsize=(10, 7))
    colors = ["#d62728" if v < 0 else "#2ca02c" for v in sel["jobs_change_pct_2030_median"]]
    ax.barh(sel["occupation"].str.slice(0, 55), sel["jobs_change_pct_2030_median"], color=colors)
    ax.errorbar(sel["jobs_change_pct_2030_median"], range(len(sel)),
                xerr=[sel["jobs_change_pct_2030_median"] - sel["jobs_change_pct_2030_p10"],
                      sel["jobs_change_pct_2030_p90"] - sel["jobs_change_pct_2030_median"]],
                fmt="none", ecolor="k", lw=0.7, capsize=2)
    ax.axvline(0, color="k", lw=0.6)
    ax.tick_params(axis="y", labelsize=7)
    ax.set_xlabel("Jobs vs. a no-AI world by end-2030, % (median, 80% range)")
    ax.set_title("Occupations with 100k+ workers: biggest expected losses (red) and gains (green)")
    fig.tight_layout()
    fig.savefig(out_dir / "occupation_movers.png", dpi=150)
    plt.close(fig)

    # 3. wage quintiles
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(q["wage_quintile"].astype(int).astype(str), q["jobs_change_pct_2030"],
           color=["#d62728" if v < 0 else "#2ca02c" for v in q["jobs_change_pct_2030"]])
    ax2 = ax.twinx()
    ax2.plot(q["wage_quintile"].astype(int).astype(str), q["avg_exposed_share"] * 100, "ko-", label="% of tasks exposed")
    ax.set_xlabel("Wage quintile (1 = lowest-paid fifth of workers)")
    ax.set_ylabel("Jobs change by 2030, %")
    ax2.set_ylabel("% of tasks exposed to AI")
    ax2.legend(fontsize=8, loc="upper left")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_title("Who is exposed: AI reaches higher-paid work first")
    fig.tight_layout()
    fig.savefig(out_dir / "wage_quintiles.png", dpi=150)
    plt.close(fig)


def report(out_dir, o, q, agg, res, ds):
    a = agg.loc["base"]
    b = agg.loc["base"]
    top_loss = o[o["employment"] > 100_000].nsmallest(10, "jobs_change_pct_2030_median")
    top_gain = o[(o["employment"] > 100_000) & (o["jobs_change_pct_2030_median"] > 0.5)].nlargest(10, "jobs_change_pct_2030_median")
    least = o[(o["employment"] > 500_000)].nsmallest(8, "share_exposed")
    cols = ["occupation", "employment", "share_exposed", "hours_saved_pct_2030_median", "jobs_change_pct_2030_median",
            "jobs_change_pct_2030_p10", "jobs_change_pct_2030_p90"]

    def fmt(df):
        d = df[cols].copy()
        d["employment"] = (d["employment"] / 1000).round(0).astype(int).astype(str) + "k"
        d["share_exposed"] = (d["share_exposed"] * 100).round(0).astype(int).astype(str) + "%"
        for c in cols[3:]:
            d[c] = d[c].round(1)
        d.columns = ["Occupation", "Workers (2021)", "Tasks exposed", "Hours saved 2030 %", "Jobs 2030 %", "p10", "p90"]
        return d.to_markdown(index=False)

    sc = agg[["saving_2030", "displaced_2030", "gained_existing_2030", "new_work_2030", "net_2030"]].copy()  # means
    sc["saving_2030"] = (sc["saving_2030"] * 100).round(1)
    for c in sc.columns[1:]:
        sc[c] = (sc[c] / 1e6).round(1)
    sc.columns = ["Hours saved %", "Jobs displaced (M)", "Jobs gained in same occupations (M)", "New work (M)", "Net (M)"]
    dsx = ds.copy()
    dsx["auto_degree"] = (dsx["auto_degree"] * 100).astype(int).astype(str) + "%"
    lines = [
        "# Step 4: Occupational task automation model",
        "",
        f"{res['occupations']} US occupations ({res['employment_covered_m']:.0f}M workers, BLS May 2021) broken into "
        "O*NET tasks with AI exposure labels from Eloundou et al. (2023). "
        f"Employment-weighted, {res['employment_weighted_exposed_share']:.0%} of tasks are exposed to LLMs or LLM-based tools.",
        "",
        "## How it works",
        "",
        "1. **Feasible**: tasks an LLM alone speeds up (E1) count from now; tasks needing agents and tools (E2) phase in "
        "as AI agents reach work-week tasks (timed by Step 3).",
        "2. **Adopted**: organizations reorganize along an S-curve. Its speed starts from Step 2's history and is then "
        f"fitted (Bayesian) to the survey series of US work hours saved by gen AI (about {res['observed_hours_saved_pct_mid2026']:.1f}% in mid-2026).",
        "3. **Jobs**: saved hours cut labor per unit of output, but cheaper output raises demand (elasticity by occupation group), "
        "and new kinds of work appear (a share of displaced jobs).",
        "",
        "![Hours saved](hours_saved.png)",
        "",
        "## Economy-wide by end-2030 (mean of 2,000 joint simulations per scenario, relative to a no-AI world at 2021 employment)",
        "",
        sc.to_markdown(),
        "",
        f"Base scenario (means of joint draws, so the parts add up): **{a['displaced_2030'] / 1e6:.1f}M jobs displaced**, "
        f"{a['gained_existing_2030'] / 1e6:.1f}M added back in the same occupations by higher demand, "
        f"{a['new_work_2030'] / 1e6:.1f}M in new kinds of work, net **{a['net_2030'] / 1e6:+.1f}M** "
        f"(80% range {a['net_2030_p10'] / 1e6:+.1f}M to {a['net_2030_p90'] / 1e6:+.1f}M). Scenarios are reported separately; "
        "no cross-scenario average is given because scenario weights are assumptions.",
        "",
        "## Biggest expected losses (occupations with 100k+ workers)",
        "",
        fmt(top_loss),
        "",
        "## Occupations where cheaper output raises demand enough to add jobs",
        "",
        fmt(top_gain) if len(top_gain) else "None among large occupations in the median case; job growth comes from new kinds of work.",
        "",
        "## Least exposed large occupations (500k+ workers)",
        "",
        fmt(least),
        "",
        "![Movers](occupation_movers.png)",
        "",
        "## By wage level",
        "",
        q.round(2).to_markdown(index=False),
        "",
        "![Wage quintiles](wage_quintiles.png)",
        "",
        "## Example: Data Scientists (15-2051)",
        "",
        dsx.rename(columns={"task": "Task", "task_type": "Type", "exposure": "Exposure", "auto_degree": "Automatable"}).to_markdown(index=False),
        "",
        "## Caveats",
        "",
        "- Exposure labels are GPT-4 ratings from 2023; agents today can do more than those labels assume.",
        "- Demand elasticities, labor share, pass-through and the new-work ratio are assumption ranges (see `labor/employment.py`).",
        "- Physical automation by robots is not in this step; Step 5 adds it.",
        "- Employment is 2021 levels; results are changes versus a world without AI, not forecasts of total jobs.",
    ]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
