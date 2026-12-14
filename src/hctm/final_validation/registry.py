"""Model registry: one row per tested model, every number read from a saved backtest file. Rule (docs/v4/VALIDATION_PROTOCOL.md):
a predictive model is `production` only if its improvement over the best named baseline has a 95% CI above zero (in the 'better' direction); otherwise `experimental`."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


def _csv(root, f, **w):
    d = pd.read_csv(root / f)
    for k, v in w.items():
        d = d[d[k] == v]
    assert len(d) == 1, (f, w, len(d))
    return d.iloc[0]


def _j(root, f):
    return json.loads((root / f).read_text())


def entries(root: Path) -> pd.DataFrame:
    R = []
    def add(component, model, metric, baseline, gain, lo, hi, source, note="", value=np.nan, base_value=np.nan, direction="higher"):
        R.append(dict(component=component, model=model, metric=metric, baseline=baseline, model_value=value, baseline_value=base_value, gain=gain, ci_low=lo, ci_high=hi, source=source, note=note))
    s = _csv(root, "reports/phase16/staffing_backtest.csv", model="occupation")
    add("occupation staffing drift (P16)", "occupation-level drift, lambda 0.2", "error reduction in share of jobs (2025 holdout)", "static 2023 shares", s.improvement_vs_static, s.ci_low, s.ci_high,
        "reports/phase16/staffing_backtest.csv", value=s.abs_error_share_of_jobs, base_value=0.07473407976930511)
    for m, nm in (("births + momentum (OLS)", "births + momentum"), ("entry + momentum (OLS)", "entry + momentum"), ("lagged growth (momentum)", "momentum only")):
        b = _csv(root, "reports/phase20/bds_growth_backtest.csv", model=m)
        add("sector growth (P20, BDS 1992-2018 origins)", nm, "MAE gain, pp", "expanding mean", b.mae_gain_vs_mean_pp, b.mae_gain_vs_mean_lo, b.mae_gain_vs_mean_hi, "reports/phase20/bds_growth_backtest.csv", value=b.mae_pp)
    f = lambda m: _csv(root, "reports/phase21/feasibility_backtest.csv", model=m)
    lg = f("logistic (all features)")
    add("career move feasibility (P21)", "logistic, all features", "AUC gain, leave-family-out", "similarity only", lg.auc_gain_vs_sim, lg.auc_gain_vs_sim_lo, lg.auc_gain_vs_sim_hi, "reports/phase21/feasibility_backtest.csv", value=lg.mean_auc_per_origin)
    add("career move feasibility (P21)", "logistic, all features", "AUC gain, leave-family-out", "destination size (strongest baseline)", lg.auc_gain_vs_size, lg.auc_gain_vs_size_lo, lg.auc_gain_vs_size_hi, "reports/phase21/feasibility_backtest.csv", value=lg.mean_auc_per_origin)
    s18 = _j(root, "reports/phase18/summary.json")
    for k, nm in (("poisson_glm", "Poisson GLM"), ("poisson_gbm", "Poisson GBM")):
        c = s18["dot_ci_models_vs_best_baseline"][k]
        add("emerging occupations, DOT editions (P18)", nm, "precision@20 difference", "title frequency", c["diff_point"], c["ci_low"], c["ci_high"], "reports/phase18/summary.json")
    for k, nm in (("permutation_null", "host past-emergence rule vs permutation null"), ("frequency", "host past-emergence rule vs frequency"), ("v3_text_novelty", "host past-emergence rule vs V3 text novelty")):
        lo, hi = s18["dot_host_rule_ci"][k]
        add("emerging occupations, DOT editions (P18)", nm.split(" vs ")[0], "precision@20 difference", nm.split(" vs ")[1], (lo + hi) / 2, lo, hi, "reports/phase18/summary.json", note="point estimate shown is the CI midpoint (point not stored)")
    sv = s18["survival"]; lo, hi = sv["diff_ci"]
    add("emerging occupation survival (P18)", "survival logistic", "AUC difference", "definition length", sv["auc_model"] - sv["auc_def_length"], lo, hi, "reports/phase18/summary.json", value=sv["auc_model"], base_value=sv["auc_def_length"])
    s19 = _j(root, "reports/phase19/summary.json")["element_ci"]
    a, b = s19["momentum_vs_composition_momentum"]; add("skill element outlook (P19)", "momentum", "Spearman difference", "composition-only momentum", (a + b) / 2, a, b, "reports/phase19/summary.json", note="point = CI midpoint")
    a, b = s19["mae_static_minus_half_momentum"]; add("skill element outlook (P19)", "half momentum", "MAE reduction", "no change (static)", (a + b) / 2, a, b, "reports/phase19/summary.json", note="point = CI midpoint")
    a, b = s19["ridge_origin_features_vs_momentum"]; add("skill element outlook (P19)", "ridge on occupation features", "Spearman difference", "momentum", (a + b) / 2, a, b, "reports/phase19/summary.json", note="point = CI midpoint; significantly worse")
    t19 = _j(root, "reports/phase19/summary.json")["technology_ci"]
    a, b = t19["momentum_vs_frequency"]; add("technology outlook (P19)", "momentum", "Spearman difference", "frequency", (a + b) / 2, a, b, "reports/phase19/summary.json", note="point = CI midpoint; absolute Spearman about 0.19")
    a, b = t19["hot_flag_vs_frequency"]; add("technology outlook (P19)", "hot-technology flag", "Spearman difference", "frequency", (a + b) / 2, a, b, "reports/phase19/summary.json", note="point = CI midpoint")
    s22 = _j(root, "reports/phase22/summary.json")["atus_hindcast"]
    add("time-use composition (P22, ATUS 2019 to 2023)", "scenario composition model", "MAE reduction, minutes", "last value", s22["gain_min"], s22["gain_ci"][0], s22["gain_ci"][1], "reports/phase22/summary.json", value=s22["mae_composition_min"], base_value=s22["mae_last_value_min"])
    c = _j(root, "reports/phase22/summary.json")["cex_hindcast"]["summary"]
    e, l = c["Engel (2023-24)"]["mae_share_pp"], c["last value (levels)"]["mae_share_pp"]
    add("household budget shares (P22, CEX 2024 to 2025)", "Engel elasticities", "MAE reduction, pp", "last value", l - e, np.nan, np.nan, "reports/phase22/summary.json", note="no CI saved; point estimate negative", value=e, base_value=l)
    d = pd.DataFrame(R)
    # sign convention: gain > 0 means the model is better than the baseline on the stated metric
    d["outperforms"] = d.ci_low > 0
    d["worse"] = d.ci_high < 0
    d["eligibility"] = np.where(d.outperforms, "production", np.where(d.ci_low.isna(), "experimental (no CI)", "experimental"))
    d["result"] = np.where(d.outperforms, "beats baseline", np.where(d.worse, "worse than baseline", "no detectable difference"))
    return d


def identities(root: Path) -> pd.DataFrame:
    s16, s22 = _j(root, "reports/phase16/summary.json"), _j(root, "reports/phase22/summary.json")
    s23 = _j(root, "reports/phase23/summary.json")
    rows = [("occupation, sector and total employment reconcile (P16, every draw)", s16["max_reconciliation_error"], "reports/phase16/summary.json", 1e-8),
            ("24-hour day sums to 1440 (P22)", s22["identity_24h_scenario_days_max_abs_min"], "reports/phase22/summary.json", 1e-8),
            ("time-use shares sum to one (P22)", s22["identity_shares_max_abs"], "reports/phase22/summary.json", 1e-8),
            ("household budgets close (P22)", s22["identity_budget_max_abs_usd"], "reports/phase22/summary.json", 1e-6),
            ("untraceable numbers in insights (P23, count)", float(len(s23["traceability_problems"])), "reports/phase23/summary.json", 0.5)]
    d = pd.DataFrame(rows, columns=["identity", "max_error", "source", "tolerance"]); d["passed"] = d.max_error <= d.tolerance
    return d


def calibration(root: Path) -> pd.DataFrame:
    c = pd.read_csv(root / "reports/phase14/capability.csv")
    a = pd.read_csv(root / "reports/phase14/adoption_lofo_overall.csv")
    rows = [dict(forecast=f"capability: {r.model}", n=int(r.n), nominal=0.85, observed_coverage=r.coverage, p_value=r.p_value, source="reports/phase14/capability.csv") for r in c.itertuples()]
    rows += [dict(forecast=f"adoption: {r.model} (leave-one-out, conformal)", n=np.nan, nominal=np.nan, observed_coverage=r.covered_lofo, p_value=np.nan, source="reports/phase14/adoption_lofo_overall.csv") for r in a.itertuples()]
    return pd.DataFrame(rows)
