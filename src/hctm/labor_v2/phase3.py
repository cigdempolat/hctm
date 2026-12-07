"""Phase 3 runner: labor market rebuild, sensitivity, early evidence and v1-vs-v2 comparison."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from hctm.config import Paths  # noqa: E402
from hctm.labor_v2 import model as M  # noqa: E402
from hctm.timeaxis import quarter_mid  # noqa: E402

YEARS = np.arange(2025, 2036)
SECTORS = ["11", "21", "22", "23", "31-33", "42", "44-45", "48-49", "51", "52", "53", "54", "55", "56", "61", "62", "71",
           "72", "81", "99"]


def load_inputs(paths: Paths, exposure_col: str = "gpt4_exposure", gamma: float = 0.5) -> dict:
    proc = paths.raw / "processed"
    onet = pd.read_csv(proc / "onet_task_weights.csv")
    labels = pd.read_csv(paths.raw / "eloundou_task_labels.tsv", sep="\t")
    tasks = M.task_table(onet, labels, exposure_col=exposure_col, gamma=gamma)
    shares = M.occupation_shares(tasks)
    oews = pd.read_csv(proc / "oews_national_2025.csv").dropna(subset=["employment"])
    oews = oews[oews["soc"].isin(shares.index)]
    ep = pd.read_csv(proc / "ep_occupation.csv")
    base = M.baseline_paths(oews, ep, YEARS)
    sec = pd.read_csv(proc / "oews_sector_2025.csv", dtype={"sector": str})
    sec = sec[sec["soc"].isin(base.index)]
    staff = sec.pivot_table(index="soc", columns="sector", values="employment", aggfunc="sum").reindex(
        index=base.index, columns=SECTORS).fillna(0.0)
    wage = sec.assign(wb=sec["employment"] * sec["mean_wage"].fillna(sec["mean_wage"].median())).pivot_table(
        index="soc", columns="sector", values="wb", aggfunc="sum").reindex(index=base.index, columns=SECTORS).fillna(0.0)
    # occupations with no sector rows: spread by national total in an "average" pattern
    missing = staff.sum(axis=1) == 0
    if missing.any():
        avg = staff.sum(axis=0) / staff.sum().sum()
        staff.loc[missing] = np.outer(base.loc[missing, "employment"], avg)
        wage.loc[missing] = staff.loc[missing] * base.loc[missing, "mean_wage"].fillna(50000).to_numpy()[:, None]
    L = pd.read_csv(proc / "bea_total_requirements_2025.csv", index_col=0)
    sector_ls = f_sec = None
    if (proc / "bea_use_industry_2025.csv").exists() and (proc / "bea_make_2025.csv").exists():
        use = pd.read_csv(proc / "bea_use_industry_2025.csv")
        f_ind = M.industry_final_demand(pd.read_csv(proc / "bea_use_final_2025.csv"),
                                        pd.read_csv(proc / "bea_make_2025.csv", index_col=0))
        Ls = M.sector_leontief(L, f_ind).reindex(index=SECTORS, columns=SECTORS).fillna(0.0)
        use["sector"] = use["code"].map(M.bea_sector)
        g = use.groupby("sector")[["compensation", "gross_output"]].sum()
        sector_ls = (g["compensation"] / g["gross_output"]).reindex(SECTORS).fillna(
            g["compensation"].sum() / g["gross_output"].sum()).to_numpy()
        f_sec = f_ind.groupby(f_ind.index.map(M.bea_sector)).sum().reindex(SECTORS).fillna(0.0).clip(lower=1.0).to_numpy()
    else:
        Ls = M.sector_leontief(L).reindex(index=SECTORS, columns=SECTORS).fillna(0.0)
    for s in SECTORS:  # sectors without a BEA counterpart: identity
        if Ls.loc[s, s] == 0:
            Ls.loc[s, s] = 1.0
    fc = pd.read_csv(paths.root / "reports" / "phase2" / "capability_forecast.csv")
    ww = (np.r_[2025.5, fc["t"].to_numpy()], np.r_[0.0, fc["prob_work_week"].to_numpy()])
    prior = json.loads((paths.root / "reports" / "phase2" / "adoption_prior.json").read_text())
    snap = pd.read_csv(paths.root / "data" / "snapshots" / "fred_genai_adoption.csv").dropna(subset=["time_saved_pct"])
    obs = (quarter_mid(snap["date"]).to_numpy(), snap["time_saved_pct"].to_numpy() / 100)
    return {"tasks": tasks, "shares": shares, "base": base, "staff": staff, "wage": wage, "Ls": Ls, "ww": ww,
            "sector_ls": sector_ls, "f_sec": f_sec,
            "prior": prior, "obs": obs, "ep": ep}


def run_mc(inp: dict, n: int = 400, seed: int = 11, P: M.Params | None = None, scenarios=M.SCENARIOS) -> dict:
    P = P or M.Params()
    rng = np.random.default_rng(seed)
    out = {}
    for s in scenarios:
        out[s] = [M.simulate_draw(rng, s, P, inp["shares"], inp["base"], inp["staff"].to_numpy(), inp["wage"].to_numpy(),
                                  inp["Ls"].to_numpy(), YEARS, inp["ww"], inp["obs"], inp["prior"],
                                  inp.get("sector_ls"), inp.get("f_sec")) for _ in range(n)]
    return out


def aggregate(draws: list, base: pd.DataFrame, year: int) -> dict:
    emp = base["employment"].to_numpy()
    rows = []
    for d in draws:
        y = d["years"][year]
        disp, gain = y["displaced"].sum(), y["gained"].sum()
        rows.append({"baseline": y["baseline_total"], "displaced": disp, "gained": gain, "new_work": y["new_work"],
                     "self_employment": y["self_employment"],
                     "net": gain + y["new_work"] + y["self_employment"] - disp,
                     "hours_saved_ai": float(np.average(y["S_ai"], weights=emp)),
                     "hours_saved_robot": float(np.average(y["S_rb"], weights=emp)),
                     "wage_change": float(np.average(y["wage_change"], weights=emp))})
    df = pd.DataFrame(rows)
    res = {k: float(df[k].mean()) for k in df.columns}
    res.update({f"{k}_p10": float(df[k].quantile(0.1)) for k in ("net", "displaced")})
    res.update({f"{k}_p90": float(df[k].quantile(0.9)) for k in ("net", "displaced")})
    return res


def occupation_table(draws: list, base: pd.DataFrame, year: int) -> pd.DataFrame:
    dem = np.array([d["years"][year]["demand"] for d in draws])
    ai = np.array([d["years"][year]["S_ai"] for d in draws])
    rb = np.array([d["years"][year]["S_rb"] for d in draws])
    wc = np.array([d["years"][year]["wage_change"] for d in draws])
    t = base[["occupation", "employment", "mean_wage", "growth_10y"]].copy()
    t["baseline_change_pct"] = t["growth_10y"] * (year - 2025) / 10 * 100
    t["ai_hours_saved_pct"] = np.median(ai, axis=0) * 100
    t["robot_hours_saved_pct"] = np.median(rb, axis=0) * 100
    t["ai_effect_jobs_pct"] = (np.median(dem, axis=0) - 1) * 100
    t["ai_effect_p10"] = (np.quantile(dem, 0.1, axis=0) - 1) * 100
    t["ai_effect_p90"] = (np.quantile(dem, 0.9, axis=0) - 1) * 100
    t["wage_effect_pct"] = np.median(wc, axis=0) * 100
    return t.reset_index()


def early_evidence(paths: Paths, shares: pd.DataFrame) -> dict:
    """Descriptive (not causal): did more AI-exposed occupations change employment differently after ChatGPT?
    Outcome: log employment change 2022->2025 minus 2019->2022 (each occupation's own pre-trend removed)."""
    proc = paths.raw / "processed"
    e = {y: pd.read_csv(proc / f"oews_national_{y}.csv").set_index("soc")["employment"] for y in (2019, 2022, 2025)}
    d = pd.concat(e, axis=1).dropna()
    d = d[(d > 1000).all(axis=1)]
    d["post"] = np.log(d[2025] / d[2022])
    d["pre"] = np.log(d[2022] / d[2019])
    d["diff"] = d["post"] - d["pre"]
    d = d.join(shares[["e1", "e2"]], how="inner")
    d["exposure"] = d["e1"] + 0.5 * d["e2"]
    w = d[2022].to_numpy()
    X = np.column_stack([np.ones(len(d)), d["exposure"]])
    beta = np.linalg.lstsq(X * np.sqrt(w)[:, None], d["diff"].to_numpy() * np.sqrt(w), rcond=None)[0]
    rng = np.random.default_rng(0)
    bs = []
    for _ in range(1000):
        i = rng.integers(0, len(d), len(d))
        bs.append(np.linalg.lstsq(X[i] * np.sqrt(w[i])[:, None], d["diff"].to_numpy()[i] * np.sqrt(w[i]), rcond=None)[0][1])
    q = d["exposure"].quantile([0.2, 0.8])
    top, bot = d[d["exposure"] >= q[0.8]], d[d["exposure"] <= q[0.2]]
    return {"n_occupations": int(len(d)), "slope": float(beta[1]), "slope_ci95": [float(np.quantile(bs, 0.025)), float(np.quantile(bs, 0.975))],
            "top_quintile_diff_pct": float(np.average(top["diff"], weights=top[2022]) * 100),
            "bottom_quintile_diff_pct": float(np.average(bot["diff"], weights=bot[2022]) * 100),
            "table": d.reset_index().rename(columns={"index": "soc"})}


def run(paths: Paths, out_dir: Path | None = None, n: int = 400, quick: bool = False) -> dict:
    out = out_dir or paths.root / "reports" / "phase3"
    out.mkdir(parents=True, exist_ok=True)
    inp = load_inputs(paths)
    n = 120 if quick else n
    mc = run_mc(inp, n=n)
    agg = {s: {y: aggregate(mc[s], inp["base"], y) for y in (2030, 2035)} for s in M.SCENARIOS}
    occ = {s: occupation_table(mc[s], inp["base"], 2030) for s in M.SCENARIOS}
    occ["base"].to_csv(out / "occupations_2030_base.csv", index=False)
    pd.DataFrame([{"scenario": s, "year": y, **v} for s in agg for y, v in agg[s].items()]).to_csv(out / "aggregate.csv", index=False)
    dx = pd.DataFrame({s: np.median([d["years"][2030]["dx"] for d in mc[s]], axis=0) * 100 for s in M.SCENARIOS},
                      index=SECTORS)
    dp = pd.DataFrame({s: np.median([d["years"][2030]["dp"] for d in mc[s]], axis=0) * 100 for s in M.SCENARIOS},
                      index=SECTORS)
    sectors = pd.concat({"price_change_pct": dp, "output_change_pct": dx}, axis=1)
    sectors.to_csv(out / "sectors_2030.csv")
    # sensitivity on the base scenario
    sens = []
    for label, kw in [("GPT-4 labels, gamma 0.5 (main)", {}), ("human labels", {"exposure_col": "human_exposure_agg"}),
                      ("gamma 0 (no frequency weight)", {"gamma": 0.0}), ("gamma 1", {"gamma": 1.0}),
                      ("BEA labor shares x0.8-1.2", {"P": M.Params(labor_share_scale=(0.8, 1.2))}),
                      ("elasticity 1.0-2.0", {"P": M.Params(elasticity=(1.0, 2.0))})]:
        P = kw.pop("P", None)
        i2 = inp if not kw else load_inputs(paths, **kw)
        r = aggregate(run_mc(i2, n=60 if quick else 150, scenarios=("base",), seed=5, P=P)["base"], i2["base"], 2030)
        sens.append({"variant": label, "net_m": r["net"] / 1e6, "displaced_m": r["displaced"] / 1e6,
                     "hours_saved_ai_pct": r["hours_saved_ai"] * 100})
    sens = pd.DataFrame(sens)
    sens.to_csv(out / "sensitivity.csv", index=False)
    ev = early_evidence(paths, inp["shares"])
    ev["table"].to_csv(out / "early_evidence.csv", index=False)
    v1 = paths.root / "reports" / "v1_baseline" / "step4" / "aggregate_2030.csv"
    v1agg = pd.read_csv(v1, index_col=0) if v1.exists() else None
    chan = inp["tasks"].groupby("channel")["weight"].sum() / inp["tasks"]["weight"].sum()
    res = {"aggregate": agg, "sensitivity": sens.to_dict("records"), "early_evidence": {k: v for k, v in ev.items() if k != "table"},
           "channel_shares_of_task_time": chan.to_dict(), "n_occupations": int(len(inp["base"])),
           "employment_2025_m": float(inp["base"]["employment"].sum() / 1e6)}
    (out / "results.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    charts(out, occ["base"], sectors, ev)
    report(out, res, agg, occ, sectors, sens, ev, v1agg)
    return res


def charts(out, occ, sectors, ev):
    big = occ[occ["employment"] > 150_000].copy()
    sel = pd.concat([big.nsmallest(12, "ai_effect_jobs_pct"), big.nlargest(6, "ai_effect_jobs_pct")]).drop_duplicates("soc")
    sel = sel.sort_values("ai_effect_jobs_pct")
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(sel["occupation"].str.slice(0, 55), sel["ai_effect_jobs_pct"],
            color=["#d62728" if v < 0 else "#2ca02c" for v in sel["ai_effect_jobs_pct"]])
    ax.errorbar(sel["ai_effect_jobs_pct"], range(len(sel)), xerr=[sel["ai_effect_jobs_pct"] - sel["ai_effect_p10"],
                                                                 sel["ai_effect_p90"] - sel["ai_effect_jobs_pct"]],
                fmt="none", ecolor="k", lw=0.7, capsize=2)
    ax.axvline(0, color="k", lw=0.6)
    ax.tick_params(axis="y", labelsize=7)
    ax.set_xlabel("AI and robot effect on jobs by end-2030, % vs the BLS no-AI baseline (base scenario; median, 80% range)")
    ax.set_title("Occupations with 150k+ workers (2025)")
    fig.tight_layout()
    fig.savefig(out / "occupation_effects.png", dpi=150)
    plt.close(fig)

    t = ev["table"]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.scatter(t["exposure"], t["diff"] * 100, s=np.sqrt(t[2022]) / 20, alpha=0.4)
    xs = np.linspace(0, 1, 10)
    ax.plot(xs, ev["slope"] * xs * 100 + np.average(t["diff"] * 100 - ev["slope"] * t["exposure"] * 100, weights=t[2022]),
            color="#d62728")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("AI exposure (share of task time: E1 + half of E2)")
    ax.set_ylabel("Employment growth 2022-25 minus 2019-22, log points x100")
    ax.set_title("Early evidence (descriptive): exposure vs. change in employment trend")
    fig.tight_layout()
    fig.savefig(out / "early_evidence.png", dpi=150)
    plt.close(fig)


def report(out, res, agg, occ, sectors, sens, ev, v1agg):
    def row(s, y):
        a = agg[s][y]
        return (f"| {s} | {y} | {a['baseline'] / 1e6:.1f}M | {a['hours_saved_ai'] * 100:.1f}% / {a['hours_saved_robot'] * 100:.1f}% | "
                f"{a['displaced'] / 1e6:.1f}M | {a['gained'] / 1e6:.1f}M | {a['new_work'] / 1e6:.1f}M | {a['self_employment'] / 1e6:.2f}M | "
                f"**{a['net'] / 1e6:+.1f}M** ({a['net_p10'] / 1e6:+.1f} to {a['net_p90'] / 1e6:+.1f}) | {a['wage_change'] * 100:+.1f}% |")
    b = occ["base"]
    big = b[b["employment"] > 150_000]
    cols = ["occupation", "employment", "baseline_change_pct", "ai_hours_saved_pct", "robot_hours_saved_pct",
            "ai_effect_jobs_pct", "ai_effect_p10", "ai_effect_p90", "wage_effect_pct"]

    def fmt(df):
        d = df[cols].copy()
        d["employment"] = (d["employment"] / 1000).round(0).astype(int).astype(str) + "k"
        return d.round(1).to_markdown(index=False)
    ch = res["channel_shares_of_task_time"]
    e = res["early_evidence"]
    lines = [
        "# Phase 3: Labor market rebuild",
        "",
        f"{res['n_occupations']} occupations, {res['employment_2025_m']:.1f}M workers (BLS OEWS May 2025), O*NET 2025 task ratings, "
        "BLS Employment Projections 2025–35 as the no-AI baseline, BEA 2025 total requirements for supply chains.",
        "",
        "## Pipeline (each stage separate, see `labor_v2/model.py`)",
        "",
        "exposure → feasibility → adoption → productivity → displacement → mobility, new work, new businesses, wages.",
        "",
        f"Share of all task time (O*NET-weighted) by automation channel: AI-exposed {ch.get('ai', 0):.0%}, physical (robot) "
        f"{ch.get('robot', 0):.0%}, neither {ch.get('none', 0):.0%}. Each task is in at most one channel, so cognitive and "
        "physical automation are never counted twice.",
        "",
        "## Results vs the BLS no-AI baseline",
        "",
        "| Scenario | Year | No-AI jobs | Hours saved AI / robot | Displaced | Gained (demand) | New work | New businesses | Net (80% range) | Wage effect |",
        "|---|---|---|---|---|---|---|---|---|---|",
        *[row(s, y) for s in ("slow", "base", "fast") for y in (2030, 2035)],
        "",
        "Means of joint simulations (components add up); no cross-scenario average.",
        "",
        "## Occupations (base scenario, end-2030, 150k+ workers)",
        "",
        "Most affected:",
        "",
        fmt(big.nsmallest(12, "ai_effect_jobs_pct")),
        "",
        "Least affected or growing from cheaper output:",
        "",
        fmt(big.nlargest(8, "ai_effect_jobs_pct")),
        "",
        "![Occupation effects](occupation_effects.png)",
        "",
        "## Sectors (2030, median)",
        "",
        sectors.round(2).to_markdown(),
        "",
        "## Sensitivity (base scenario, 2030)",
        "",
        sens.round(2).to_markdown(index=False),
        "",
        "## Early evidence (descriptive, not causal — Phase 5 does the causal analysis)",
        "",
        f"Across {e['n_occupations']} occupations, the change in employment trend (2022–25 growth minus 2019–22 growth) vs AI "
        f"exposure: slope {e['slope'] * 100:+.1f} log points per unit exposure (95% CI {e['slope_ci95'][0] * 100:+.1f} to "
        f"{e['slope_ci95'][1] * 100:+.1f}). Most-exposed fifth: {e['top_quintile_diff_pct']:+.1f}; least-exposed fifth: "
        f"{e['bottom_quintile_diff_pct']:+.1f} (employment-weighted, log points x100). Pandemic recovery and interest rates "
        "overlap this window, so this is a correlation only.",
        "",
        "![Early evidence](early_evidence.png)",
        "",
    ]
    if v1agg is not None:
        a = agg["base"][2030]
        lines += ["## v1 vs v2 (base scenario, 2030)", "", "| | v1 | v2 |", "|---|---|---|",
                  f"| Reference | static 2021 employment | BLS 2025–35 projection ({a['baseline'] / 1e6:.0f}M in 2030) |",
                  f"| Hours saved | {v1agg.loc['base', 'saving_2030'] * 100:.1f}% (AI only) | {a['hours_saved_ai'] * 100:.1f}% AI + {a['hours_saved_robot'] * 100:.1f}% robots |",
                  f"| Displaced | {v1agg.loc['base', 'displaced_2030'] / 1e6:.1f}M | {a['displaced'] / 1e6:.1f}M |",
                  f"| Net | {v1agg.loc['base', 'net_2030'] / 1e6:+.1f}M | {a['net'] / 1e6:+.1f}M |",
                  "| Demand | occupation-group elasticity guesses | sector prices through BEA supply chains |", ""]
    lines += ["## Limits", "",
              "- O*NET has no task durations; frequency × importance × relevance stands in for time share.",
              "- Physical tasks are found with a keyword rule (transparent but crude); robot reach and timing are assumptions.",
              "- Sector labor shares and final demand are observed (BEA 2025 Use and Make tables); pass-through and demand "
              "elasticities remain assumptions (see sensitivity).",
              "- Exposure labels are from 2023; human and GPT-4 label versions are compared in the sensitivity table.",
              "- Mobility is aggregate (new work and new businesses absorb displaced workers); destinations by occupation come in Phase 4."]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
