"""Step 2 runner: adoption curves, diffusion-speed trend and productivity J-curve.

Writes CSVs, charts and a markdown report to reports/step2/, and tables to the warehouse.
"""
from __future__ import annotations

import json
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.ticker  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from hctm.analysis.adoption import aligned_panel, fit_all, reliable, speed_trend  # noqa: E402
from hctm.analysis.jcurve import jcurve_table  # noqa: E402
from hctm.config import Paths  # noqa: E402

GROUP_COLORS = {
    "electrification": "#8c564b", "appliances": "#bcbd22", "media": "#9467bd", "transport": "#7f7f7f",
    "computing": "#1f77b4", "internet": "#2ca02c", "mobile": "#d62728", "platform": "#ff7f0e",
}


def _load(paths: Paths):
    adoption = pd.read_csv(paths.raw / "tech_adoption_us.csv")
    value_col = [c for c in adoption.columns if c not in ("Entity", "Code", "Year")][0]
    adoption = adoption.dropna(subset=[value_col])
    tm = yaml.safe_load((paths.catalog / "technology_map.yaml").read_text(encoding="utf-8"))
    prod = pd.read_csv(paths.raw / "productivity_bcl_2016.csv")
    return adoption, value_col, tm["technologies"], tm["general_purpose_technologies"], prod


def chart_aligned(panel: pd.DataFrame, fits: pd.DataFrame, out: Path) -> None:
    groups = fits.set_index("technology")["group"]
    fig, ax = plt.subplots(figsize=(10, 6))
    for tech, g in panel.groupby("technology"):
        grp = groups.get(tech)
        ax.plot(g["years_from_50"], g["share"], color=GROUP_COLORS.get(grp, "#999"), alpha=0.75, lw=1.4)
    for grp, col in GROUP_COLORS.items():
        ax.plot([], [], color=col, label=grp)
    ax.axvline(0, color="k", lw=0.8, ls="--")
    ax.axhline(50, color="k", lw=0.5, ls=":")
    ax.set_xlim(-40, 40)
    ax.set_xlabel("Years from the year it reached 50% of US households")
    ax.set_ylabel("% of US households")
    ax.set_title("US technology adoption, aligned at the 50% mark")
    ax.legend(fontsize=8, ncol=2, loc="lower right")
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def chart_speed(rel: pd.DataFrame, trend: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(10, 6))
    for _, r in rel.iterrows():
        ax.scatter(r["t10"], r["diffusion_years"], color=GROUP_COLORS.get(r["group"], "#999"), s=30)
        ax.annotate(r["technology"], (r["t10"], r["diffusion_years"]), fontsize=7, xytext=(3, 3), textcoords="offset points")
    xs = np.linspace(rel["t10"].min() - 5, trend["predict_t10"], 100)
    b1 = trend["slope_log_per_year"]
    b0 = np.log(trend["predicted_diffusion_years"]) - b1 * trend["predict_t10"]
    ax.plot(xs, np.exp(b0 + b1 * xs), color="k", lw=1, ls="--", label="trend")
    lo, hi = trend["predicted_diffusion_years_pi90"]
    ax.errorbar([trend["predict_t10"]], [trend["predicted_diffusion_years"]],
                yerr=[[trend["predicted_diffusion_years"] - lo], [hi - trend["predicted_diffusion_years"]]],
                fmt="*", ms=14, color="#d62728", capsize=4, label="Generative AI (trend projection, 90% range)")
    ax.set_yscale("log")
    ax.set_yticks([5, 10, 20, 40, 80])
    ax.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.set_xlabel("Takeoff year (10% of eventual adoption)")
    ax.set_ylabel("Years from 10% to 90% of eventual adoption (log scale)")
    ax.set_title("Do newer technologies spread faster?")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def chart_jcurve(j: pd.DataFrame, out: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, metric in zip(axes, ["Labor productivity", "TFP"]):
        d = j[j["metric"] == metric].pivot(index="gpt", columns="window", values="avg_growth_pct")
        d = d[[w for w in ["10 yrs before", "first 10 yrs after", "10–20 yrs after"] if w in d.columns]]
        d.plot(kind="bar", ax=ax, rot=0, color=["#bbb", "#1f77b4", "#2ca02c"])
        ax.set_title(f"US {metric} growth around mass adoption")
        ax.set_xlabel("")
        ax.axhline(0, color="k", lw=0.6)
    axes[0].set_ylabel("Average growth, % per year")
    for ax in axes:
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    plt.close(fig)


def run(paths: Paths, out_dir: Path | None = None) -> dict:
    out_dir = out_dir or paths.root / "reports" / "step2"
    out_dir.mkdir(parents=True, exist_ok=True)
    adoption, value_col, tech_map, gpts, prod = _load(paths)

    fits = fit_all(adoption, tech_map, value_col)
    rel = reliable(fits)
    trend = speed_trend(rel)
    panel = aligned_panel(adoption, fits, value_col)

    y50 = fits.set_index("technology")["year_50"]
    events = {g["name"]: float(y50[g["series"]]) for g in gpts if pd.notna(y50.get(g["series"]))}
    j = jcurve_table(prod, events)

    fits.to_csv(out_dir / "adoption_fits.csv", index=False)
    panel.to_csv(out_dir / "adoption_aligned.csv", index=False)
    j.to_csv(out_dir / "jcurve_us.csv", index=False)
    chart_aligned(panel, fits, out_dir / "aligned_curves.png")
    chart_speed(rel, trend, out_dir / "diffusion_speed.png")
    chart_jcurve(j, out_dir / "jcurve_us.png")

    results = {"speed_trend": trend, "gpt_50pct_years": events, "n_technologies": int(len(fits)),
               "n_fitted": int(fits["fitted"].sum()), "n_reliable": int(len(rel))}
    (out_dir / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_report(out_dir, fits, rel, trend, j, events)

    if paths.db_file.exists():
        con = duckdb.connect(str(paths.db_file))
        for name, frame in {"adoption_fits": fits, "adoption_aligned": panel, "jcurve_us": j}.items():
            con.register("t", frame)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM t")
            con.unregister("t")
        con.close()
    return results


def write_report(out_dir: Path, fits, rel, trend, j, events) -> None:
    lo, hi = trend["pct_change_per_decade_ci90"]
    plo, phi = trend["predicted_diffusion_years_pi90"]
    top = rel.sort_values("t10")[["technology", "group", "t10", "diffusion_years", "year_50", "r2"]].copy()
    top["t10"] = top["t10"].round(0).astype(int)
    top["diffusion_years"] = top["diffusion_years"].round(1)
    top["year_50"] = top["year_50"].round(0)
    top["r2"] = top["r2"].round(3)
    order = ["10 yrs before", "first 10 yrs after", "10–20 yrs after"]
    jt = j[j["metric"] == "TFP"].pivot(index="gpt", columns="window", values="avg_growth_pct").round(2)[order]
    cov = j[j["metric"] == "TFP"].pivot(index="gpt", columns="window", values="years_covered")[order]
    jt.columns = [f"{c} ({int(cov[c].min())}–{int(cov[c].max())} yrs of data)" if cov[c].min() < 10 else c for c in order]
    lines = [
        "# Step 2: Adoption curves and economic impact",
        "",
        f"Technologies in the data: {len(fits)}; with a usable S-curve fit: {int(fits['fitted'].sum())}; "
        f"reliable household fits used for comparison: {len(rel)}.",
        "",
        "## Do newer technologies spread faster?",
        "",
        f"Each decade later a technology takes off, its 10%→90% diffusion time changes by "
        f"**{trend['pct_change_per_decade']:+.1f}%** (90% CI {lo:+.1f}% to {hi:+.1f}%), across {trend['n']} technologies "
        f"(R² {trend['r2']:.2f}).",
        "",
        f"Projected onto a technology taking off in {int(trend['predict_t10'])} (generative AI), the trend implies "
        f"**{trend['predicted_diffusion_years']:.1f} years** from 10% to 90% adoption "
        f"(90% range {plo:.1f}–{phi:.1f} years). This is a historical prior for Step 3, not a forecast.",
        "",
        "![Diffusion speed](diffusion_speed.png)",
        "",
        top.to_markdown(index=False),
        "",
        "## Adoption curves aligned at 50%",
        "",
        "![Aligned curves](aligned_curves.png)",
        "",
        "## Productivity J-curve (US)",
        "",
        "Average annual TFP growth (%) around the year each general-purpose technology reached 50% of households: "
        + ", ".join(f"{k} {v:.0f}" for k, v in events.items()) + ".",
        "",
        jt.to_markdown(),
        "",
        "![J-curve](jcurve_us.png)",
        "",
        "Caveat: descriptive only. The Great Depression, WWII and the 2008 crisis overlap these windows,"
        " and the productivity series ends in 2015.",
    ]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
