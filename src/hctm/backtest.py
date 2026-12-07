"""Historical backtests: would the model's methods have predicted what actually happened?

1. Partial-curve test ("pretend it's 1995"): for each technology, keep only data up to the year
   it first reached 25% of households. Using the history-based prior from technologies that took
   off earlier, predict when it would reach 50% and 75%. Compare with what happened, and with a
   naive straight-line extrapolation.
2. Speed-trend test: fit the "newer technologies spread faster" trend on technologies that took
   off before 1980 and predict diffusion times for the ones after.
3. AI capability test: fit METR's doubling trend on models released before mid-2025 and predict
   the horizons of later models.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

from hctm.analysis.adoption import crossing_year, fit_all, reliable, speed_trend  # noqa: E402
from hctm.config import Paths  # noqa: E402
from hctm.forecast.clocks import _logistic, fit_adoption_posterior  # noqa: E402

CUTOFF = 25.0


def _weighted_quantile(x, w, q):
    o = np.argsort(x)
    x, w = x[o], w[o]
    c = np.cumsum(w) / w.sum()
    return np.interp(q, c, x)


def predict_crossings(years, share, info_year, prior_D, prior_pi, levels=(50, 75), rng=None, k_floor=51.0):
    """Bayesian logistic fit on data up to info_year; return median and 80% interval of each crossing year.
    k_floor: lowest ceiling allowed, learned from earlier technologies' ceilings."""
    rng = rng or np.random.default_rng(0)
    m = years <= info_year
    t, y = years[m], share[m]
    post = fit_adoption_posterior(t, y, rng, 100_000, (max(y.max(), k_floor), 100), (info_year - 5, info_year + 40),
                                  prior_D, prior_pi, noise_sd=3.0)
    K, t50, D, w = (post[c].to_numpy() for c in ("K", "t50", "D", "w"))
    out = {}
    for lv in levels:
        ok = K > lv
        r = np.log(81) / D
        ratio = np.where(ok, K / lv - 1, 1.0)
        yr = np.where(ok, t50 - np.log(ratio) / r, np.inf)
        yr = np.minimum(yr, info_year + 100)
        out[lv] = [float(_weighted_quantile(yr, w, q)) for q in (0.1, 0.5, 0.9)]
    return out


def naive_crossing(years, share, info_year, level):
    """Straight line through the last 5 years of data."""
    m = (years <= info_year) & (years >= info_year - 5)
    if m.sum() < 2:
        m = years <= info_year
    b, a = np.polyfit(years[m], share[m], 1)
    return float((level - a) / b) if b > 0 else np.inf


def partial_curve_backtest(adoption: pd.DataFrame, value_col: str, fits: pd.DataFrame) -> pd.DataFrame:
    rel = reliable(fits)
    rows = []
    for tech in rel["technology"]:
        g = adoption[adoption["Entity"] == tech].sort_values("Year")
        yrs, sh = g["Year"].to_numpy(float), g[value_col].to_numpy(float)
        info = crossing_year(yrs, sh, CUTOFF)
        if info is None or sh.max() < 75:
            continue
        info_year = float(np.ceil(info))
        if (yrs <= info_year).sum() < 3:
            continue
        # prior only from technologies that had already taken off (t10 at least 5 years earlier)
        earlier = rel[(rel["technology"] != tech) & (rel["t10"] < info_year - 5)]
        if len(earlier) < 4:
            continue
        tr = speed_trend(earlier, n_boot=300, predict_t10=info_year - 5)
        k_floor = float(np.quantile(earlier["K"], 0.2))  # 80% of earlier technologies reached at least this
        pred = predict_crossings(yrs, sh, info_year, tr["predicted_diffusion_years"], tr["predicted_diffusion_years_pi90"],
                                 k_floor=k_floor)
        for lv in (50, 75):
            actual = crossing_year(yrs, sh, lv)
            if actual is None:
                continue
            lo, med, hi = pred[lv]
            rows.append({"technology": tech, "info_year": info_year, "level": lv, "actual": actual,
                         "pred_median": med, "pred_p10": lo, "pred_p90": hi,
                         "error_years": med - actual, "covered_80": lo <= actual <= hi,
                         "naive": naive_crossing(yrs, sh, info_year, lv),
                         "naive_error_years": naive_crossing(yrs, sh, info_year, lv) - actual,
                         "n_prior_technologies": len(earlier), "k_floor": k_floor})
    return pd.DataFrame(rows)


def speed_trend_backtest(fits: pd.DataFrame, split: int = 1980) -> dict:
    rel = reliable(fits)
    train, test = rel[rel["t10"] < split], rel[rel["t10"] >= split]
    preds = []
    for _, r in test.iterrows():
        tr = speed_trend(train, n_boot=500, predict_t10=float(r["t10"]))
        lo, hi = tr["predicted_diffusion_years_pi90"]
        preds.append({"technology": r["technology"], "t10": r["t10"], "actual_years": r["diffusion_years"],
                      "predicted_years": tr["predicted_diffusion_years"], "pi90_lo": lo, "pi90_hi": hi,
                      "covered_90": lo <= r["diffusion_years"] <= hi})
    p = pd.DataFrame(preds)
    p["log_error"] = np.log(p["predicted_years"] / p["actual_years"])
    return {"split": split, "n_train": int(len(train)), "n_test": int(len(test)), "table": p,
            "median_abs_pct_error": float(np.median(np.abs(np.exp(p["log_error"]) - 1)) * 100),
            "coverage_90": float(p["covered_90"].mean())}


def metr_backtest(h: pd.DataFrame, split: str = "2025-07-01") -> dict:
    d = h.dropna(subset=["release"]).copy()
    train = d[d["release"] < pd.Timestamp(split)]
    train = train[train["release"] >= pd.Timestamp("2023-01-01")]
    test = d[d["release"] >= pd.Timestamp(split)]
    tt = (train["release"] - pd.Timestamp("2020-01-01")).dt.days / 365.25
    b1, b0 = np.polyfit(tt, np.log2(train["horizon_min"]), 1)
    resid = np.log2(train["horizon_min"]) - (b0 + b1 * tt)
    sd = float(np.std(resid, ddof=2))
    te = (test["release"] - pd.Timestamp("2020-01-01")).dt.days / 365.25
    pred = b0 + b1 * te
    err = np.log2(test["horizon_min"].to_numpy()) - pred.to_numpy()
    tab = pd.DataFrame({"model": test["model"].to_numpy(), "release": test["release"].dt.date.to_numpy(),
                        "actual_min": test["horizon_min"].round(1).to_numpy(),
                        "predicted_min": np.round(2 ** pred.to_numpy(), 1),
                        "error_doublings": np.round(err, 2)})
    return {"split": split, "n_train": int(len(train)), "n_test": int(len(test)),
            "train_doubling_months": float(12 / b1), "mean_error_doublings": float(err.mean()),
            "within_1_doubling": float(np.mean(np.abs(err) <= 1)), "residual_sd": sd, "table": tab}


def run(paths: Paths, out_dir: Path | None = None) -> dict:
    out_dir = out_dir or paths.root / "reports" / "backtest"
    out_dir.mkdir(parents=True, exist_ok=True)
    adoption = pd.read_csv(paths.raw / "tech_adoption_us.csv")
    value_col = [c for c in adoption.columns if c not in ("Entity", "Code", "Year")][0]
    adoption = adoption.dropna(subset=[value_col])
    tm = yaml.safe_load((paths.catalog / "technology_map.yaml").read_text(encoding="utf-8"))["technologies"]
    fits = fit_all(adoption, tm, value_col)

    pc = partial_curve_backtest(adoption, value_col, fits)
    pc.to_csv(out_dir / "partial_curve.csv", index=False)
    st = speed_trend_backtest(fits)
    st["table"].to_csv(out_dir / "speed_trend.csv", index=False)
    res = {
        "partial_curve": {
            "n": int(len(pc)),
            "median_abs_error_years": float(pc["error_years"].abs().median()),
            "naive_median_abs_error_years": float(pc["naive_error_years"].replace(np.inf, np.nan).abs().median()),
            "coverage_80": float(pc["covered_80"].mean()),
            "by_level": {int(lv): {"median_abs_error_years": float(g["error_years"].abs().median()),
                                   "naive_median_abs_error_years": float(g["naive_error_years"].replace(np.inf, np.nan).abs().median()),
                                   "coverage_80": float(g["covered_80"].mean())} for lv, g in pc.groupby("level")},
        },
        "speed_trend": {k: v for k, v in st.items() if k != "table"},
    }
    metr_file = paths.root / "reports" / "step3" / "metr_horizons.csv"
    if metr_file.exists():
        h = pd.read_csv(metr_file, parse_dates=["release"])
        mb = metr_backtest(h)
        mb["table"].to_csv(out_dir / "metr.csv", index=False)
        res["metr"] = {k: v for k, v in mb.items() if k != "table"}
    (out_dir / "results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    chart(out_dir, adoption, value_col, fits)
    report(out_dir, pc, st, res)
    return res


def chart(out_dir, adoption, value_col, fits):
    rel = reliable(fits)
    def has_cross(t):
        g = adoption[adoption["Entity"] == t]
        return crossing_year(g["Year"].to_numpy(float), g[value_col].to_numpy(float), CUTOFF) is not None
    picks = [t for t in ["Internet", "Cellular phone", "Colour TV", "Microcomputer", "Household refrigerator"]
             if t in set(rel["technology"]) and has_cross(t)][:4]
    fig, axes = plt.subplots(1, len(picks), figsize=(4 * len(picks), 3.8), sharey=True)
    for ax, tech in zip(np.atleast_1d(axes), picks):
        g = adoption[adoption["Entity"] == tech].sort_values("Year")
        yrs, sh = g["Year"].to_numpy(float), g[value_col].to_numpy(float)
        info = float(np.ceil(crossing_year(yrs, sh, CUTOFF)))
        earlier = rel[(rel["technology"] != tech) & (rel["t10"] < info - 5)]
        tr = speed_trend(earlier, n_boot=300, predict_t10=info - 5)
        m = yrs <= info
        kf = float(np.quantile(earlier["K"], 0.2))
        post = fit_adoption_posterior(yrs[m], sh[m], np.random.default_rng(0), 100_000, (max(sh[m].max(), kf), 100),
                                      (info - 5, info + 40), tr["predicted_diffusion_years"],
                                      tr["predicted_diffusion_years_pi90"], 3.0)
        idx = np.random.default_rng(1).choice(len(post), 400, p=post["w"].to_numpy())
        tt = np.linspace(yrs.min(), yrs.max() + 5, 200)
        paths = _logistic(tt[None, :], post["K"].to_numpy()[idx, None], post["t50"].to_numpy()[idx, None],
                          post["D"].to_numpy()[idx, None])
        q = np.quantile(paths, [0.1, 0.5, 0.9], axis=0)
        ax.fill_between(tt, q[0], q[2], color="#1f77b4", alpha=0.2, label="forecast 80% range")
        ax.plot(tt, q[1], color="#1f77b4", label="forecast median")
        ax.scatter(yrs[m], sh[m], color="k", s=12, label="known at the time")
        ax.scatter(yrs[~m], sh[~m], color="#d62728", s=12, label="what happened")
        ax.axvline(info, color="k", ls=":", lw=0.8)
        ax.set_title(f"{tech}: forecast made in {int(info)}", fontsize=9)
    np.atleast_1d(axes)[0].set_ylabel("% of US households")
    np.atleast_1d(axes)[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(out_dir / "backtest_curves.png", dpi=150)
    plt.close(fig)


def report(out_dir, pc, st, res):
    p = res["partial_curve"]
    s = res["speed_trend"]
    show = pc.copy()
    for c in ("actual", "pred_median", "pred_p10", "pred_p90", "naive", "error_years", "naive_error_years"):
        show[c] = show[c].replace(np.inf, np.nan).round(1)
    lines = [
        "# Backtests: would these methods have predicted the past?",
        "",
        "## 1. Forecasting a technology once it reaches 25% of households",
        "",
        f"For {p['n']} forecasts (each technology, predicting when it hits 50% and 75%), using only data and earlier "
        f"technologies available at the time: median error **{p['median_abs_error_years']:.1f} years**; the actual year "
        f"fell inside the 80% range **{p['coverage_80']:.0%}** of the time (well calibrated would be 80%). "
        f"A naive straight-line extrapolation missed by {p['naive_median_abs_error_years']:.1f} years.",
        "",
        "By target: " + "; ".join(f"{lv}% of households — model {v['median_abs_error_years']:.1f} yrs off "
                                  f"(naive {v['naive_median_abs_error_years']:.1f}), 80% range hit {v['coverage_80']:.0%}"
                                  for lv, v in p["by_level"].items()) + ".",
        "",
        "![Backtest curves](backtest_curves.png)",
        "",
        show[["technology", "info_year", "level", "actual", "pred_median", "pred_p10", "pred_p90", "covered_80", "naive"]].to_markdown(index=False),
        "",
        "## 2. Does the 'faster every decade' trend hold out of sample?",
        "",
        f"Trained on {s['n_train']} technologies that took off before {s['split']}, it predicted the 10%→90% diffusion time "
        f"of {s['n_test']} later ones with a median error of **{s['median_abs_pct_error']:.0f}%**; "
        f"{s['coverage_90']:.0%} fell inside the 90% range.",
        "",
        st["table"].round(1).to_markdown(index=False),
    ]
    if "metr" in res:
        m = res["metr"]
        lines += [
            "",
            "## 3. AI capability trend (METR)",
            "",
            f"Fitted on {m['n_train']} models released 2023 to mid-2025 (doubling every {m['train_doubling_months']:.1f} months), "
            f"the trend predicted the {m['n_test']} later models within one doubling {m['within_1_doubling']:.0%} of the time; "
            f"average error {m['mean_error_doublings']:+.2f} doublings (positive = models beat the trend).",
            "",
            pd.read_csv(out_dir / "metr.csv").to_markdown(index=False),
        ]
    lines += ["", "## Limits", "",
              "- US household adoption only; one country, mostly consumer products.",
              "- Business and work adoption, which matters most for jobs, has no comparable long history."]
    (out_dir / "report.md").write_text("\n".join(lines), encoding="utf-8")
