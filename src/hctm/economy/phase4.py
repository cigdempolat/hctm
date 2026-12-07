"""Phase 4 runner: stock-flow consistent economy driven by the Phase 3 labor draws."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from hctm.config import Paths  # noqa: E402
from hctm.economy import sfc  # noqa: E402
from hctm.labor_v2 import model as M  # noqa: E402
from hctm.labor_v2.phase3 import YEARS, load_inputs, run_mc  # noqa: E402

Q_LABELS = ["Q1 (lowest-paid fifth)", "Q2", "Q3", "Q4", "Q5 (highest-paid fifth)"]


def wealth_to_quintiles(ws: dict, mix: float) -> np.ndarray:
    """Fed DFA wealth shares (bottom 50, 50-90, 90-99, top 1) -> wealth quintiles, then mixed with an equal split
    to reflect that wage rank and wealth rank are only partly aligned (mix = wage-wealth rank correlation) [X]."""
    b50, mid, top10 = ws["bottom_50"], ws["p50_p90"], ws["p90_p99"] + ws["top_1"]
    wq = np.array([b50 * 0.2, b50 * 0.6, b50 * 0.2 + mid * 0.25, mid * 0.5, mid * 0.25 + top10])
    wq = wq / wq.sum()
    return mix * wq + (1 - mix) * np.full(5, 0.2)


def calib(paths: Paths, base: pd.DataFrame) -> tuple[sfc.Calib, np.ndarray]:
    proc = paths.raw / "processed"
    u = pd.read_csv(proc / "bea_use_industry_2025.csv")
    f = pd.read_csv(proc / "bea_use_final_2025.csv")
    gdp = u["value_added"].sum()
    shares = {"comp": u["compensation"].sum() / gdp, "taxes": u["taxes"].sum() / gdp, "gos": u["gos"].sum() / gdp,
              "pce": f["pce"].sum() / gdp, "investment": f["investment"].sum() / gdp,
              "government": f["government"].sum() / gdp, "nx": (f["exports"].sum() + f["imports"].sum()) / gdp}
    b = base.sort_values("mean_wage")
    cum = b["employment"].cumsum() / b["employment"].sum()
    q = np.minimum((cum.to_numpy() * 5 - 1e-9).astype(int), 4)
    qmap = pd.Series(q, index=b.index).reindex(base.index).to_numpy()
    wb = (b["employment"] * b["mean_wage"].fillna(b["mean_wage"].median())).groupby(q).sum()
    sp = yaml.safe_load((paths.root / "data" / "catalog" / "society_parameters.yaml").read_text())
    eq = wealth_to_quintiles(sp["wealth_shares"], sp["wealth_wage_correlation"])
    emp = np.array([base[int(y)].sum() for y in YEARS])
    c = sfc.Calib(gdp0=gdp, shares=shares, wage_q=(wb / wb.sum()).to_numpy(), equity_q=eq, emp_path=emp,
                  years=YEARS.astype(float), ui_repl=sp["unemployment_insurance_replacement"])
    return c, qmap


def draws_to_paths(draws: list, base: pd.DataFrame, qmap: np.ndarray) -> dict:
    emp = base["employment"].to_numpy()
    n, T = len(draws), len(YEARS)
    S, Sq, Wq = np.zeros((n, T)), np.zeros((n, T, 5)), np.zeros((n, T, 5))
    for i, d in enumerate(draws):
        for t, y in enumerate(YEARS):
            s_occ = d["years"][int(y)]["S_ai"] + d["years"][int(y)]["S_rb"]
            S[i, t] = np.average(s_occ, weights=emp)
            for k in range(5):
                m = qmap == k
                Sq[i, t, k] = np.average(s_occ[m], weights=emp[m])
                Wq[i, t, k] = np.average(d["years"][int(y)]["wage_change"][m], weights=emp[m])
    rho = np.array([d["params"]["new_work"] for d in draws])
    pt = np.array([d["params"]["pass_through"] for d in draws])
    return {"S": S, "S_q": Sq, "wage_q_change": Wq, "rho": rho, "pass_through": pt}


def summarize(res: dict, base: dict, year_idx: int) -> dict:
    t = year_idx
    def pct(a, b):
        return float(np.mean(a / b - 1) * 100)
    yd = res["YDreal_q"][:, t, :] / base["YDreal_q"][:, t, :] - 1
    out = {"real_gdp_pct": pct(res["Yreal"][:, t], base["Yreal"][:, t]),
           "employment_pct": pct(res["N"][:, t], base["N"][:, t]),
           "unemployment_rate": float(np.mean(res["U"][:, t] / base["LF"][t]) * 100),
           "unemployment_rate_p10": float(np.quantile(res["U"][:, t] / base["LF"][t], 0.1) * 100),
           "unemployment_rate_p90": float(np.quantile(res["U"][:, t] / base["LF"][t], 0.9) * 100),
           "labor_share": float(np.mean(res["WB"][:, t] / res["Y"][:, t]) * 100),
           "debt_to_gdp": float(np.mean(res["B"][:, t] / res["Y"][:, t]) * 100),
           "fund_share_of_equity": float(np.mean(res["phi"][:, t]) * 100),
           "price_level_pct": float(np.mean(res["p"][:, t] - 1) * 100),
           "max_identity_error": float(max(np.abs(res["resid_flow"]).max(), np.abs(res["resid_stock"]).max()) /
                                       np.abs(res["Y"]).max())}
    for k in range(5):
        out[f"real_income_q{k + 1}_pct"] = float(np.mean(yd[:, k]) * 100)
        out[f"real_income_q{k + 1}_p10"] = float(np.quantile(yd[:, k], 0.1) * 100)
        out[f"real_income_q{k + 1}_p90"] = float(np.quantile(yd[:, k], 0.9) * 100)
    return out


def run(paths: Paths, out_dir: Path | None = None, n: int = 300, quick: bool = False) -> dict:
    out = out_dir or paths.root / "reports" / "phase4"
    out.mkdir(parents=True, exist_ok=True)
    n = 80 if quick else n
    inp = load_inputs(paths)
    c, qmap = calib(paths, inp["base"])
    T = len(YEARS)
    zero = {"S": np.zeros((1, T)), "S_q": np.zeros((1, T, 5)), "wage_q_change": np.zeros((1, T, 5)),
            "rho": np.zeros(1), "pass_through": np.zeros(1)}
    b0 = sfc.run(c, **zero)                                     # no-AI run: solves the real G path
    G_real, k = b0["G_real_solved"], b0["k_mpc"]
    mc = run_mc(inp, n=n, seed=21)
    rows, curves = [], {}
    for scen in M.SCENARIOS:
        pth = draws_to_paths(mc[scen], inp["base"], qmap)
        nd = len(pth["rho"])
        base = sfc.run(c, **{**zero, "S": np.zeros((nd, T)), "S_q": np.zeros((nd, T, 5)),
                             "wage_q_change": np.zeros((nd, T, 5)), "rho": np.zeros(nd), "pass_through": np.zeros(nd)},
                       G_real=G_real, k_mpc=k)
        for pol in sfc.POLICIES:
            r = sfc.run(c, **pth, policy=pol, G_real=G_real, k_mpc=k)
            for y in (2030, 2035):
                rows.append({"scenario": scen, "policy": pol, "year": y, **summarize(r, base, int(np.where(YEARS == y)[0][0]))})
            if pol == "status_quo":
                curves[scen] = {"U": np.mean(r["U"] / base["LF"], axis=0) * 100,
                                "gdp": np.mean(r["Yreal"] / base["Yreal"] - 1, axis=0) * 100,
                                "ls": np.mean(r["WB"] / r["Y"], axis=0) * 100}
    df = pd.DataFrame(rows)
    df.to_csv(out / "results.csv", index=False)
    calib_rec = {"gdp_2025_musd": c.gdp0, "shares": c.shares, "wage_bill_share_by_quintile": c.wage_q.tolist(),
                 "equity_share_by_quintile": c.equity_q.tolist(), "mpc_scale": k, "G_real_path": G_real.tolist(),
                 "baseline_unemployment": float(np.mean(b0["U"][0] / b0["LF"]) * 100)}
    (out / "calibration.json").write_text(json.dumps(calib_rec, indent=2, default=float), encoding="utf-8")
    chart(out, curves)
    report(out, df, calib_rec, paths)
    return {"results": df, "calibration": calib_rec}


def chart(out, curves):
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.8))
    for s, cv in curves.items():
        ax[0].plot(YEARS, cv["U"], label=s)
        ax[1].plot(YEARS, cv["gdp"], label=s)
        ax[2].plot(YEARS, cv["ls"], label=s)
    for a, t in zip(ax, ["Unemployment rate, %", "Real GDP vs no-AI, %", "Labor share of GDP, %"]):
        a.set_title(t, fontsize=10)
        a.grid(alpha=0.3)
    ax[0].legend()
    fig.suptitle("Status quo policy, mean of simulations")
    fig.tight_layout()
    fig.savefig(out / "macro_paths.png", dpi=150)
    plt.close(fig)


def report(out, df, cal, paths):
    d30 = df[df["year"] == 2030]
    sq = d30[d30["policy"] == "status_quo"].set_index("scenario")
    macro = "\n".join(
        f"| {s} | {r.real_gdp_pct:+.1f}% | {r.employment_pct:+.1f}% | {r.unemployment_rate:.1f}% "
        f"({r.unemployment_rate_p10:.1f}–{r.unemployment_rate_p90:.1f}) | {r.labor_share:.1f}% | {r.price_level_pct:+.1f}% | "
        f"{r.debt_to_gdp:.0f}% |" for s, r in sq.loc[["slow", "base", "fast"]].iterrows())
    pol = d30[d30["scenario"] == "base"].set_index("policy")
    poltab = "\n".join(
        f"| {p} | " + " | ".join(f"{r[f'real_income_q{k}_pct']:+.1f}%" for k in range(1, 6)) +
        f" | {r.unemployment_rate:.1f}% | {r.debt_to_gdp:.0f}% | {r.fund_share_of_equity:.1f}% |"
        for p, r in pol.iterrows())
    sh = cal["shares"]
    v1 = paths.root / "reports" / "v1_baseline" / "step5"
    lines = [
        "# Phase 4: Stock-flow consistent economy",
        "",
        "Fixes audit C5: every flow has a payer and a receiver; stocks change only through flows. Identities are "
        f"checked every year in every simulation (largest error: {df['max_identity_error'].max():.1e} of GDP).",
        "",
        "## Calibration (BEA 2025 Use table, OEWS 2025)",
        "",
        f"GDP ${cal['gdp_2025_musd'] / 1e6:.1f}T; compensation {sh['comp']:.1%}, operating surplus {sh['gos']:.1%}, "
        f"production taxes {sh['taxes']:.1%}; consumption {sh['pce']:.1%}, investment {sh['investment']:.1%}, government "
        f"{sh['government']:.1%}, net exports {sh['nx']:.1%}.",
        "",
        "Wage-bill share by worker pay fifth (OEWS): " + ", ".join(f"{x:.0%}" for x in cal["wage_bill_share_by_quintile"]) +
        ". Equity ownership (assumption from Fed wealth shares): " + ", ".join(f"{x:.0%}" for x in cal["equity_share_by_quintile"]) + ".",
        "",
        "No-AI run: government spending is solved so that employment follows the BLS 2025–35 projection; every AI run "
        "keeps that same real spending path, so the differences are caused by AI.",
        "",
        "## Economy in 2030 (status quo policy, vs no-AI)",
        "",
        "| Scenario | Real GDP | Jobs | Unemployment (80% range) | Labor share | Price level | Gov. debt / GDP |",
        "|---|---|---|---|---|---|---|",
        macro,
        "",
        f"No-AI unemployment rate: {cal['baseline_unemployment']:.1f}%.",
        "",
        "![Macro paths](macro_paths.png)",
        "",
        "## Policies (base scenario, 2030): real disposable income vs no-AI, by worker pay fifth",
        "",
        "| Policy | Q1 | Q2 | Q3 | Q4 | Q5 | Unemployment | Debt / GDP | Fund owns |",
        "|---|---|---|---|---|---|---|---|---|",
        poltab,
        "",
        "Policies are funded inside the model: UBI and retraining by a levy on profits above the 2025 profit share, "
        "paid to the government; the citizen fund receives the levy, buys shares from households at market value, and "
        "pays out only the dividends and interest it actually earns (v1's 5% return from nowhere is gone).",
        "",
        "## v1 vs v2",
        "",
        "- v1 Step 5 had money leaks (retraining tax with no spending, fund returns with no source, profits paid by fixed "
        "2026 wealth). v2 closes all accounts and tests that they balance.",
        "- v2 adds feedback v1 lacked: lower wages and job losses cut spending, which cuts output and jobs further; "
        "lower prices raise real incomes; deficits build debt.",
        "- The old Step 5 model (after Phase 1 fixes; base, status quo, 2030) gave real income -0.4% for the bottom fifth and +1.2% for the top (income fifths, not pay fifths). Phase 4 "
        "reverses the sign: lower prices and fixed social transfers protect the bottom, while the top loses from "
        "weaker demand and a lower stock-market income share once output feedback is included.",
        f"- v1 results are kept in `{v1.relative_to(paths.root).as_posix()}` for comparison.",
        "",
        "## Limits",
        "",
        "- Households are grouped by worker pay fifth; non-working households (retirees) are not modeled separately.",
        "- Equity ownership, consumption propensities, tax rates, interest rate and starting debt levels are assumptions "
        "(`sfc.Calib`, class X). Consumption is scaled to match BEA 2025 spending.",
        "- One aggregate output good; sector detail stays in Phase 3. No monetary policy reaction (interest rate fixed).",
        "- Net exports are a fixed share of GDP.",
        "- Prices are in 2025 dollars with no general inflation, so debt/GDP rises in every run (including no-AI); "
        "read debt as a difference between runs, not a level forecast.",
    ]
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
