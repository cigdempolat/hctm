from pathlib import Path

import pandas as pd


def _t(d, cols, nd=3):
    d = d[cols].copy()
    for c in d.select_dtypes("number"):
        d[c] = d[c].round(nd)
    d = d.fillna("-")
    return "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n" + "\n".join("| " + " | ".join(str(v) for v in r) + " |" for r in d.itertuples(index=False))


def write(root: Path, s, reg, ident, cal, res, stable, elig, fl, pro) -> None:
    L = ["# Phase 24 independent validation (V4 stack)", "",
         "Rule fixed in `docs/v4/VALIDATION_PROTOCOL.md`: a predictive model is **production** only if its improvement over the best named baseline has a 95% CI above zero; otherwise **experimental** and excluded from production recommendations. Every number is read from a saved backtest file.", "",
         f"- Tests registered: {s['n_tests']}; production: {s['n_production']}; experimental: {s['n_experimental']} (of which significantly worse than baseline: {s['n_worse']}).",
         f"- Accounting and traceability identities all pass: {s['identities_passed']}.",
         f"- Failures preserved from validation logs: {s['n_failures_preserved']}. Prospective registry: {s['prospective_entries']} entries, hashes intact: {s['prospective_intact']}.", "",
         "## Model registry", "", _t(reg, ["component", "model", "baseline", "metric", "gain", "ci_low", "ci_high", "result", "eligibility"], 4), "",
         "## Identities", "", _t(ident, ["identity", "max_error", "passed"], 12), "",
         "## Calibration of interval forecasts (Phase 14 holdouts)", "", _t(cal, ["forecast", "n", "nominal", "observed_coverage", "p_value"]), "",
         "## Recommendation evaluation across scenarios (modelled outcomes)", "",
         f"{s['n_origins']} origin occupations sampled at random (employment of at least 50 thousand). Differences are *minimax-regret pick minus comparison policy*, bootstrap 95% CI over origins. These are model outputs under the Phase 16 scenarios; **realised outcomes after a move cannot be evaluated** (no panel data).", "",
         _t(res, ["metric", "vs", "n_origins", "mean_difference", "ci_low", "ci_high"]), "",
         "**Reading this table:** the minimax pick is chosen using demand, downside, wage, feasibility and training weights, so it is *expected* to look good on those axes; this checks internal consistency and trade-offs (it gives up wage versus the highest-wage pick and asks for more education than staying), not whether people who follow it do better. Random feasible picks are the fair baseline for the feasible set; staying is the status quo.", "",
         "Share of picks carrying the 'stable' label:", "", _t(stable, ["policy", "share_stable_label"]), "",
         "## Component eligibility", "", _t(elig, ["component", "n_tests", "n_beat_baseline", "production_models"]), "",
         "## Prospective registry", "", _t(pro, ["id", "resolve_after", "intact", "status"]), "",
         "## Failures and limits preserved", ""]
    L += [f"- ({r.log.split('/')[1]}) {r.item}: {r.detail[:200]}" for r in fl.itertuples()]
    (root / "reports/phase24/report.md").write_text("\n".join(L), encoding="utf-8")
