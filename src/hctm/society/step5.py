"""Step 5 runner: households and businesses under 3 scenarios x 5 policies (Monte Carlo)."""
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
from hctm.forecast.clocks import SCENARIOS  # noqa: E402
from hctm.labor import step4  # noqa: E402
from hctm.labor.employment import DEFAULT_ELASTICITY, ELASTICITY  # noqa: E402
from hctm.timeaxis import end_of_year  # noqa: E402
from hctm.society.model import CATS, FUND_RETURN, POLICIES, Economy, gini, make_population, run_one  # noqa: E402

YEARS = np.arange(2026, 2036)
POLICY_LABEL = {"status_quo": "Status quo", "ubi": "AI dividend (UBI)", "shorter_week": "Shorter work week",
                "citizen_fund": "Citizen ownership fund", "retraining": "Retraining"}


def ai_saving_paths(paths: Paths, n: int = 600) -> tuple[pd.DataFrame, dict]:
    tasks, occ, snap, st, ww = step4._inputs(paths)
    sim = step4.simulate(tasks, occ, snap, st, ww, n=n, seed=11)
    idx = [int(np.argmin(np.abs(step4.YEARS - end_of_year(int(y))))) for y in YEARS]
    out = {}
    for s in SCENARIOS:
        k = sim["scen"] == s
        out[s] = np.median(sim["sav"][k][:, idx, :], axis=0).astype(float)
    occ = occ.dropna(subset=["median_wage"]).copy()
    keep = occ.index.to_numpy()
    out = {s: v[:, keep] for s, v in out.items()}
    return occ.reset_index(drop=True), out


def run(paths: Paths, out_dir: Path | None = None, runs: int = 40, households: int = 10000) -> dict:
    out_dir = out_dir or paths.root / "reports" / "step5"
    out_dir.mkdir(parents=True, exist_ok=True)
    params = yaml.safe_load((paths.catalog / "society_parameters.yaml").read_text(encoding="utf-8"))
    occ, sav = ai_saving_paths(paths)
    econ = Economy(occ=occ, years=YEARS, ai_saving=sav, params=params)

    rows, yearly, prices_store = [], [], {}
    for r in range(runs):
        rng = np.random.default_rng(1000 + r)
        pop = make_population(econ, households, rng)
        draw = {"pass_through": rng.uniform(0.5, 1.0), "labor_share_cost": rng.uniform(0.4, 0.7),
                "elasticity": np.array([rng.uniform(*ELASTICITY.get(g, DEFAULT_ELASTICITY)) for g in occ["major_group"]])}
        g0 = gini(pop.wage0 + FUND_RETURN * pop.wealth0)
        for s in SCENARIOS:
            for pol in POLICIES:
                res = run_one(econ, pop, s, pol, np.random.default_rng(5000 + r), draw)
                y = res["yearly"]
                for yr in (2030, 2035):
                    ri = res["snapshots"][yr]
                    ch = ri / res["income0"] - 1
                    row = {"run": r, "scenario": s, "policy": pol, "year": yr,
                           "gini_before": g0, "gini_after": gini(ri),
                           "share_worse_off": float(np.mean(ch < -0.05)),
                           "mean_real_income_change": float(ri.sum() / res["income0"].sum() - 1),
                           "unemployment_rate": y["unemployment_rate"][yr - 2026],
                           "labor_share": y["labor_share"][yr - 2026],
                           "mean_hours": y["mean_hours"][yr - 2026]}
                    for q in range(1, 6):
                        row[f"q{q}_median_change"] = float(np.median(ch[pop.income_q == q]))
                    rows.append(row)
                for t, yr in enumerate(YEARS):
                    yearly.append({"run": r, "scenario": s, "policy": pol, "year": int(yr),
                                   "unemployment_rate": y["unemployment_rate"][t], "labor_share": y["labor_share"][t],
                                   "gini": y["gini_income"][t]})
                if pol == "status_quo":
                    prices_store.setdefault(s, []).append(np.array(y["price_index"]))
    df = pd.DataFrame(rows)
    yd = pd.DataFrame(yearly)
    df.to_csv(out_dir / "runs.csv", index=False)
    summ = df.groupby(["scenario", "policy", "year"]).median(numeric_only=True).drop(columns="run").reset_index()
    summ.to_csv(out_dir / "summary.csv", index=False)
    prices = {s: np.median(np.array(v), axis=0) for s, v in prices_store.items()}
    pd.DataFrame([{"scenario": s, "year": int(YEARS[t]), **{c: prices[s][t][i] for i, c in enumerate(CATS)}}
                  for s in prices for t in range(len(YEARS))]).to_csv(out_dir / "prices.csv", index=False)

    res = {"runs": runs, "households": households,
           "status_quo_base_2030": summ.query("scenario=='base' and policy=='status_quo' and year==2030").iloc[0].to_dict()}
    (out_dir / "results.json").write_text(json.dumps(res, indent=2, default=float), encoding="utf-8")
    charts(out_dir, summ, yd, prices)
    report(out_dir, summ, prices, runs, households)
    if paths.db_file.exists():
        con = duckdb.connect(str(paths.db_file))
        con.register("x", summ)
        con.execute("CREATE OR REPLACE TABLE society_summary AS SELECT * FROM x")
        con.close()
    return res


def charts(out_dir, summ, yd, prices):
    # 1. real income by quintile, base scenario 2035, each policy
    d = summ[(summ["scenario"] == "base") & (summ["year"] == 2035)].set_index("policy").loc[list(POLICIES)]
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(5)
    w = 0.16
    for i, pol in enumerate(POLICIES):
        vals = [d.loc[pol, f"q{q}_median_change"] * 100 for q in range(1, 6)]
        ax.bar(x + (i - 2) * w, vals, w, label=POLICY_LABEL[pol])
    ax.axhline(0, color="k", lw=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(["Lowest 20%", "Second", "Middle", "Fourth", "Top 20%"])
    ax.set_ylabel("Median real income change by 2035, %")
    ax.set_title("Who gains from AI by 2035? Base scenario, by policy (vs. 2026, AI effect only)")
    ax.legend(fontsize=8, ncol=3)
    fig.tight_layout()
    fig.savefig(out_dir / "income_by_quintile.png", dpi=150)
    plt.close(fig)

    # 2. value migration: prices by category, base
    p = prices["base"]
    fig, ax = plt.subplots(figsize=(9, 5))
    for i, c in enumerate(CATS):
        ax.plot(YEARS, (p[:, i] - 1) * 100, marker="o", ms=3, label=c)
    ax.axhline(0, color="k", lw=0.6)
    ax.set_ylabel("Price change vs 2026 from AI and robots, %")
    ax.set_title("Value migration: what gets cheaper and what stays scarce (base scenario)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out_dir / "value_migration.png", dpi=150)
    plt.close(fig)

    # 3. unemployment over time
    g = yd[yd["policy"].isin(["status_quo", "shorter_week", "retraining"])].groupby(["scenario", "policy", "year"])["unemployment_rate"].median().reset_index()
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for ax, s in zip(axes, SCENARIOS):
        for pol in ["status_quo", "shorter_week", "retraining"]:
            k = g[(g["scenario"] == s) & (g["policy"] == pol)]
            ax.plot(k["year"], k["unemployment_rate"] * 100, label=POLICY_LABEL[pol])
        ax.set_title(f"{s} scenario")
    axes[0].set_ylabel("AI-displaced and still unemployed, % of workers")
    axes[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out_dir / "unemployment.png", dpi=150)
    plt.close(fig)


def report(out_dir, summ, prices, runs, households):
    def tbl(year, scenario):
        d = summ[(summ["scenario"] == scenario) & (summ["year"] == year)].set_index("policy").loc[list(POLICIES)]
        t = pd.DataFrame({
            "Policy": [POLICY_LABEL[p] for p in d.index],
            "Lowest 20%": (d["q1_median_change"] * 100).round(1),
            "Middle 20%": (d["q3_median_change"] * 100).round(1),
            "Top 20%": (d["q5_median_change"] * 100).round(1),
            "Lose >5%": (d["share_worse_off"] * 100).round(0).astype(int).astype(str) + "%",
            "Unemployed (AI)": (d["unemployment_rate"] * 100).round(1).astype(str) + "%",
            "Gini": d["gini_after"].round(3),
            "Labor share": (d["labor_share"] * 100).round(1).astype(str) + "%",
        })
        return t.to_markdown(index=False)

    g0 = summ["gini_before"].median()
    p = prices["base"][-1]
    lines = [
        "# Step 5: Household and business simulation",
        "",
        f"{households:,} simulated US households × {runs} Monte Carlo runs × 3 scenarios × 5 policies, 2026–2035.",
        "Each household has an occupation, wage and wealth matched to US data; each year AI (Step 4) and robots cut",
        "the hours occupations need, firms lay off accordingly, savings flow to consumers (lower prices) and owners",
        "(profits), displaced workers find new work at a pay cut, and scarce goods (housing, energy) get pricier.",
        "Income changes are the AI effect only, against 2026 levels (no other economic growth).",
        "",
        "## Real income change by 2030 (base scenario, median household in each group)",
        "",
        tbl(2030, "base"),
        "",
        "## By 2035 (base scenario)",
        "",
        tbl(2035, "base"),
        "",
        "![Income by quintile](income_by_quintile.png)",
        "",
        "## By 2035, fast scenario",
        "",
        tbl(2035, "fast"),
        "",
        "## Value migration (base scenario, 2035 vs 2026)",
        "",
        ", ".join(f"{c} {(v - 1) * 100:+.1f}%" for c, v in zip(CATS, p)) + ".",
        "",
        "![Value migration](value_migration.png)",
        "",
        "![Unemployment](unemployment.png)",
        "",
        f"Starting income Gini (wages + capital income): {g0:.3f}.",
        "",
        "## Caveats",
        "",
        "- Policies are stylized; financing beyond the taxes named, behavioral responses and politics are not modeled.",
        "- Basket shifts by income group, scarcity factors and robot reach are assumptions (see `data/catalog/society_parameters.yaml`).",
        "- No general economic growth, interest-rate or asset-price feedback; capital gains from AI profits flow as income.",
    ]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
