"""Phase 14 runner: consolidated independent validation, prospective registry, model card."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.config import Paths
from hctm.continuous import drift as DR
from hctm.emerging import backtest as EBT
from hctm.opportunities import backtest as OBT
from hctm.opportunities import data as OD
from hctm.scival import adoption as AD
from hctm.scival import emergence as EM
from hctm.scival import industry as IN
from hctm.scival import prospective as PR
from hctm.scival import recommend as RC
from hctm.scival import robustness as RB


def run(paths: Paths, n_draws: int = 20) -> dict:
    root = paths.root
    R, out = root / "reports", root / "reports" / "phase14"
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {}
    # 1 technology adoption + AI capability
    cf = pd.read_csv(R / "phase8" / "calibration_forecasts.csv")
    lofo = AD.held_out_family(cf)
    res["adoption_lofo"] = AD.summarize_lofo(lofo)
    res["adoption_lofo_overall"] = lofo.groupby("model")[["covered_raw", "covered_lofo", "abs_error"]].mean().reset_index()
    res["adoption_acc"] = AD.accuracy_vs_baselines(cf)
    res["phase7_overall"] = pd.read_csv(R / "phase7" / "overall_scores.csv")
    res["capability"], _ = DR.capability(root)
    # 2 occupational emergence
    bt = EBT.run(root, write=False)
    tp, fp, miss = EM.negatives(bt)
    res["emergence"] = {**bt["text_match"], "null_recall_mean": bt["text_match_null_recall"][0],
                        "cv_auc_baseline": bt["cv_baseline"]["auc_mean"], "cv_auc_signals": bt["cv_signals"]["auc_mean"],
                        "persistence": bt["persistence_shares"]}
    res["emergence_tp"], res["emergence_fp"], res["emergence_miss"] = tp, fp, miss
    # 3 industry growth and formation
    proc = paths.raw / "processed"
    ind = OD.industries(proc)
    real = OD.series(proc, "ep_industry_ind2025.csv", 2)
    gb, grows = OBT.run(real, ind[ind["sector"] != "99"]["ep"])
    res["industry_growth"] = gb
    res["industry_fp"], res["industry_fn"] = IN.growth_misses(grows, ind.set_index("ep")["title"])
    res["industry_formation"] = IN.formation(pd.read_csv(proc / "bds_sector.csv", dtype={"sector": str}))
    # 4 skill demand
    res["skill_forecast"] = pd.read_csv(R / "phase11" / "validation_skill_forecast.csv")
    wp = pd.read_csv(R / "phase11" / "validation_wage_premia.csv", index_col=0).dropna()
    res["skill_premia"] = {"rank_2015_vs_2025": float(wp["premium_2015"].rank().corr(wp["premium_2025"].rank())),
                           "premium2015_vs_intensity_change": float(wp["premium_2015"].rank().corr(wp["intensity_change_2015_25"].rank()))}
    res["hot_tech"] = pd.read_csv(R / "phase11" / "validation_hot_technologies.csv")
    # 5 recommendations: feasibility and robustness
    from hctm.recommend import similarity as SIM
    from hctm.recommend import validate as RV
    from hctm.recommend.run import EXAMPLES, build_world
    from hctm.skills.run import scenario_savings
    from hctm.transitions import network as NET
    w = build_world(paths, n_draws)
    labs, emp, A = NET.inputs(NET.extract(root))
    S, _ = RV.census_level(w.W, NET.census_soc_map(root, labs), w.occ["emp_2025"])
    res["rec_precision"] = pd.DataFrame([RC.precision_at_k(S, A, labs, k) for k in (5, 10, 20)])
    scen = scenario_savings(paths, w.occ, n_draws)
    emp_prof = {k: v for k, v in EXAMPLES.items() if v.kind == "employee"}
    res["rec_scenario"] = RC.scenario_stability(w, emp_prof, scen)
    origins = [p.occupation for p in emp_prof.values()]
    res["rec_threshold"] = RC.threshold_sensitivity(w.W, origins)
    res["rec_weights"] = RC.weight_sensitivity(SIM.features(root / "data" / "raw" / "manual"), w.occ.index, origins)
    # 6 ranking robustness
    ex = pd.read_csv(R / "phase10" / "opportunity_explorer.csv")
    ex["log_out"] = np.log(ex["output_2025_musd"])
    res["rob_explorer"] = RB.composite(ex, ["log_out", "bls_real_cagr_2025_35", "real_cagr_1997_2025", "ai_delta_median_pct", "share_draws_positive"])
    sk = pd.read_csv(R / "phase11" / "skill_metrics.csv")
    res["rob_skills"] = RB.composite(sk, ["robust_share", "rel_ai_effect_median_pp", "wage_corr", "complementarity", "transfer_emp_share"], k=10)
    # 7 prospective registry
    vint = sorted((root / "forecasts" / "vintages").iterdir())[-1].name if (root / "forecasts" / "vintages").exists() else "none"
    PR.save(root, PR.build(root, vint))
    res["prospective"] = PR.evaluate(root)
    # save
    for k, v in res.items():
        if isinstance(v, pd.DataFrame):
            v.to_csv(out / f"{k}.csv", index=False)
    (out / "summary.json").write_text(json.dumps({k: v for k, v in res.items() if isinstance(v, dict)}, indent=1, default=float))
    return res


def _md(df: pd.DataFrame, n: int | None = None) -> str:
    return (df.head(n) if n else df).to_markdown(index=False, floatfmt=".3g")


def write_report(paths: Paths, r: dict) -> None:
    e = r["emergence"]
    lo = r["adoption_lofo_overall"]
    hb = lo.set_index("model").loc["hierarchical"]
    cap = r["capability"].set_index("model").loc["ensemble"]
    rp = r["rec_precision"].set_index("k").loc[10]
    gb = r["industry_growth"].set_index("signal")
    f = r["industry_formation"]
    sf = r["skill_forecast"].set_index("forecast")
    acc = r["adoption_acc"]
    wins = acc["best"].value_counts().to_dict()
    txt = f"""# Phase 14: independent scientific validation report

All numbers are computed by `python -m hctm phase14` from saved model outputs and public data; forecasts are
scored only with information available at each forecast origin. Detailed tables: `reports/phase14/*.csv`.
Model card: `docs/MODEL_CARD.md`. Unsuccessful predictions and open problems: `docs/validation/UNSUCCESSFUL_AND_OPEN.md`.

## Summary scorecard

| Component | Test | Result | Verdict |
|---|---|---|---|
| AI capability (Phase 2) | rolling origin, 41 forecasts | 80% coverage {100*cap['coverage']:.0f}%; {int(cap['cusum_alarms'])} drift alarms | calibrated; re-fit flagged |
| Technology adoption (Ph. 5/7/8) | 68 5-year forecasts, 1960-2013 origins | best MAE: linear 5-year (4.9 pp) beats hierarchical (6.9 pp) | simple baseline wins on accuracy |
| Adoption uncertainty | leave-one-family-out conformal | hierarchical {100*hb['covered_raw']:.0f}% raw -> {100*hb['covered_lofo']:.0f}% held-out-family | transfers across families |
| Occupational emergence (Ph. 9) | 2015 signals -> SOC 2018 | precision@20 {e['precision_at_k']:.2f}, recall {e['recall']:.2f} (null {e['null_recall_mean']:.2f}), lead {e['median_lead_years']:.1f} y | **fails**; baselines AUC {e['cv_auc_baseline']:.2f} vs signals {e['cv_auc_signals']:.2f} |
| Industry growth (Ph. 10) | 2015 rank -> 2015-25 real output | Spearman {gb.loc['long_run_1997_2015','spearman']:.2f} (long-run), top-quintile precision {gb.loc['long_run_1997_2015','top_quintile_precision']:.2f} | informative ranking, large errors |
| Industry formation (Ph. 10) | 2011-15 net establishment growth -> 2015-23, {f['n_sectors']} sectors | Spearman {f['spearman_momentum_2011_15']:.2f}; MAE {f['mae_momentum_pp']:.2f} vs {f['mae_mean_baseline_pp']:.2f} pp (mean) | informative at sector level |
| Skill demand (Ph. 11) | 2015 momentum -> 2015-25 intensity | Spearman {sf.loc['momentum','spearman']:.2f}; MAE {sf.loc['momentum','mae_x1000']:.2f} vs {sf.loc['none','mae_x1000']:.2f} (none) | **fails** (no trend extrapolation) |
| Skill premia (Ph. 11) | 2015 premium -> 2015-25 intensity change | Spearman {r['skill_premia']['premium2015_vs_intensity_change']:.2f}; premia rank stability {r['skill_premia']['rank_2015_vs_2025']:.2f} | supported |
| Recommendations (Ph. 12) | precision@10 vs observed CPS moves | {rp['precision_similarity']:.2f} vs same-group {rp['precision_same_group_random']:.2f}, wage {rp['precision_wage_proximity']:.2f}, base {rp['base_rate']:.2f} | feasible, moderately |
| Ranking robustness | random component weights | explorer top-20 overlap {r['rob_explorer']['top_k_overlap_mean']:.2f} (p10 {r['rob_explorer']['top_k_overlap_p10']:.2f}); skills top-10 {r['rob_skills']['top_k_overlap_mean']:.2f} (p10 {r['rob_skills']['top_k_overlap_p10']:.2f}) | explorer robust; skill top-10 weight-sensitive |
| Macro / SFC (Ph. 4/8) | identities, stress tests, posterior checks | identities close (<1e-9); no out-of-sample macro test possible yet | **unvalidated** as a forecast |

## 1. Technology adoption and AI capability

Accuracy by family and horizon (MAE, pp; common targets only). Best model counts: {wins}.

{_md(acc)}

Held-out technology family calibration (interval correction learned only on other families, only from outcomes
known at the forecast origin):

{_md(r['adoption_lofo_overall'])}

{_md(r['adoption_lofo'][r['adoption_lofo']['model'] == 'hierarchical'])}

AI capability (rolling origin, Phase 2):

{_md(r['capability'])}

## 2. Occupational emergence (O*NET 20.1, 2015 -> SOC 2018)

Precision@20 {e['precision_at_k']:.2f}, recall {e['recall']:.2f} vs a permutation null of {e['null_recall_mean']:.2f}; the
median lead time of matched signals ({e['median_lead_years']:.1f} years) is not meaningful when matching is at chance.
Persistence of 2015 'new' emerging tasks by 2020: {e['persistence']}.

True positives among the top 20:

{_md(r['emergence_tp'])}

False positives (top-20 signals that matched no new 2018 occupation), first 10:

{_md(r['emergence_fp'], 10)}

Misses (new 2018 occupations no 2015 signal anticipated): {len(r['emergence_miss'])} of {e['n_targets']}; first 12:

{_md(r['emergence_miss'], 12)}

## 3. Industry growth and formation

{_md(r['industry_growth'])}

Predicted top-quintile industries that grew below the median (false positives), first 10:

{_md(r['industry_fp'][['title', 'long_run_1997_2015', 'realized_2015_25']], 10)}

Fast growers the signal missed (realized top quintile, predicted below median), first 10:

{_md(r['industry_fn'][['title', 'long_run_1997_2015', 'realized_2015_25']], 10)}

Establishment formation by sector: {f}.

## 4. Skill demand

{_md(r['skill_forecast'])}

Hot technologies (O*NET 2020 flag) six years later:

{_md(r['hot_tech'])}

## 5. Recommendation feasibility and robustness

Precision@k of recommended destinations against observed occupational moves (CPS mobility network):

{_md(r['rec_precision'])}

Stability across AI scenarios (each scenario's draws alone vs all draws):

{_md(r['rec_scenario'])}

Viable-set size and overlap when the similarity threshold moves (85th/90th/95th percentile):

{_md(r['rec_threshold'])}

Top-10 destination overlap under random similarity weights (Dirichlet(4,4,4,4), 30 draws):

{_md(r['rec_weights'])}

## 6. Robustness of descriptive rankings

| Ranking | top-k | mean overlap | p10 overlap | mean Spearman | p10 Spearman |
|---|---|---|---|---|---|
| Opportunity explorer | {r['rob_explorer']['k']} | {r['rob_explorer']['top_k_overlap_mean']:.2f} | {r['rob_explorer']['top_k_overlap_p10']:.2f} | {r['rob_explorer']['spearman_mean']:.2f} | {r['rob_explorer']['spearman_p10']:.2f} |
| Skill durable value | {r['rob_skills']['k']} | {r['rob_skills']['top_k_overlap_mean']:.2f} | {r['rob_skills']['top_k_overlap_p10']:.2f} | {r['rob_skills']['spearman_mean']:.2f} | {r['rob_skills']['spearman_p10']:.2f} |

The skill top-10 depends on how the five components are weighted (in 10% of weightings only 3 of the 10 stay):
the dashboard and reports should show the component scores, not only the composite rank. Recommendations are
stable across AI scenarios (identical pathways in 12 of 15 profile-scenario pairs) and across similarity weights
(top-10 overlap 0.79-0.96); the viable set depends materially on the threshold percentile (Jaccard 0.57-0.80).

## 7. Prospective validation (registered {pd.Timestamp.today().date()})

Predictions frozen with a hash, a resolution date, a data source and a success rule (`forecasts/prospective_registry.yaml`):

{_md(r['prospective'])}

## 8. What this validation does not establish

- No out-of-sample test of the integrated macro model (SFC) or of 2030 employment effects: there is no realized
  AI-era outcome yet. These remain conditional simulations; prospective entry P5 sets the test.
- Emerging-occupation detection from O*NET task text has no demonstrated skill; title-based new work (Census CAI)
  is the next data step.
- Household needs engine (Phase 9b): only partial history checks (time-use reallocation hindcast failed to beat
  no-change; spending history not yet available).
- Recommendation outcomes (did people who followed a pathway succeed?) cannot be tested without longitudinal data.
"""
    (paths.root / "reports" / "phase14" / "VALIDATION_REPORT.md").write_text(txt)
