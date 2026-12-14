"""reports/phase18/report.md from saved Phase 18 outputs."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _t(df: pd.DataFrame, nd: int = 3) -> str:
    cols = list(df.columns)
    f = lambda v: f"{v:.{nd}f}" if isinstance(v, float) else str(v)
    return "\n".join(["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(f(v) for v in r) + " |" for _, r in df.iterrows()])


def write(root: Path) -> str:
    R = root / "reports" / "phase18"
    s = json.loads((R / "summary.json").read_text())
    cnt = pd.read_csv(R / "dot_label_counts.csv")
    bt = pd.read_csv(R / "dot_backtest.csv")
    mean = pd.read_csv(R / "dot_backtest_mean.csv")
    sens = pd.read_csv(R / "dot_label_sensitivity.csv")
    hd = pd.read_csv(R / "hdbscan_check.csv")
    on = pd.read_csv(R / "onet_backtest.csv")
    oc = pd.read_csv(R / "onet_title_counts.csv")
    fw = pd.read_csv(R / "emerging_hosts_2026.csv")
    ex = pd.read_csv(R / "dot_new_examples.csv")
    hc = s["dot_host_rule_ci"]
    sv = s["survival"]
    host_ok = all(hc[k][0] > 0 for k in ("permutation_null", "frequency", "v3_text_novelty"))
    sb = s["embedder"].startswith("sbert")
    hd_noise = f"{100 * hd.noise_share.min():.0f}-{100 * hd.noise_share.max():.0f}%"
    emb_note = ("Sentence-transformer embeddings (all-MiniLM-L6-v2, supplied locally because huggingface.co is blocked in the workspace). "
                "The earlier text-statistics (LSA) run is preserved in reports/phase18_lsa_fallback." if sb else
                "Sentence-transformer models were unavailable; LSA fallback used.")
    rule_txt = ("**validated** on DOT 1949-1991 (primary metric)" if host_ok else "**not validated** on the primary metric (precision@20): CIs against null, frequency and V3 novelty include 0; "
                "an earlier LSA-embedding run had validated it (precision@20 0.28), so the result is **not robust to the embedder**")
    top = fw.head(15)[["occupation", "new_titles_2026", "tech_titles", "tech_examples", "change_median_pct", "category"]].fillna("")
    txt = f"""# Phase 18 report - emerging occupation discovery V2

Embedder: **{s['embedder']}**. {emb_note}

## 1. Labels: what counts as new work (DOT editions 1939-1991)
Entries were parsed from the transcribed Dictionary of Occupational Titles (Autor et al., Harvard Dataverse DQW8IP).
An entry is **new** only if its title (incl. alternate and cross-reference titles) never appeared before, it is not a
gender-neutral rename (1977: FOREMAN -> SUPERVISOR, -MAN -> WORKER; {s['n_gender_renames']} cases) and its definition is
less similar to every earlier definition than 90% of those administrative renames (tau = {s['tau']:.3f}, calibrated on
renames, not chosen by hand). 1991 transcription covers major groups 6-9 only.

{_t(cnt, 0)}

Examples of new entries (1977): {'; '.join(ex[ex.edition == 1977]['title'].head(12).astype(str))}.

## 2. Predicting where new work appears (rolling origin; clusters of occupations at edition t -> new entries at t+1)
Primary metric fixed in VALIDATION_PROTOCOL before results: precision@20.

{_t(bt[['origin', 'target_edition', 'method', 'n_clusters', 'precision_at_20', 'spearman', 'auc_top_quintile']])}

Mean over test transitions:

{_t(mean)}

**Findings**
- Simple **past-emergence rule** (clusters that produced new work recently produce more): precision@20 gain vs permutation null
  [{hc['permutation_null'][0]:.2f}, {hc['permutation_null'][1]:.2f}], vs frequency [{hc['frequency'][0]:.2f}, {hc['frequency'][1]:.2f}], vs V3 text novelty
  [{hc['v3_text_novelty'][0]:.2f}, {hc['v3_text_novelty'][1]:.2f}] (95% CIs) -> {rule_txt}. Its rank correlation with realised new entries is still positive (mean Spearman in the table).
- Supervised Poisson models (GLM, gradient boosting) with size, growth, acceleration, industry diversity, technology
  terms and drift **do not beat** the best baseline (GLM {s['dot_ci_models_vs_best_baseline']['poisson_glm']['diff_point']:+.2f}, CI
  [{s['dot_ci_models_vs_best_baseline']['poisson_glm']['ci_low']:.2f}, {s['dot_ci_models_vs_best_baseline']['poisson_glm']['ci_high']:.2f}]) -> **not promoted, labelled experimental**.
- V3-style text novelty (centroid drift) performs like chance again, replicating the Phase 14 failure.

Label sensitivity (tau quantile) - conclusions unchanged:

{_t(sens)}

HDBSCAN check (brief's preferred clustering): with this embedding it labels {hd_noise} of entries as noise, too coarse to rank;
spherical k-means (entries/40 clusters) is used.

{_t(hd)}

## 3. Persistence (durable new work vs transient titles)
New 1949 entries survive to 1965 at {sv['base_rate_train']:.0%}; new 1965 entries survive to 1977 at {sv['base_rate_test']:.0%}.
Logistic model AUC {sv['auc_model']:.2f} vs definition length alone {sv['auc_def_length']:.2f}; difference CI
[{sv['diff_ci'][0]:.3f}, {sv['diff_ci'][1]:.3f}] -> {"**promoted** (small but positive gain over definition length; the 1965->1977 survival base rate differs from training, so calibration is not claimed)" if sv.get("promoted") else "**not promoted**"}.

## 4. Contemporary check: O*NET title vintages 2015 -> 2020 -> 2026
{_t(oc, 0)}

{_t(on)}

O*NET 'new' titles are largely curation (added synonyms and specialisations, e.g. 'Professional Surfer'), so the
past-emergence rule is **inconclusive** here (vs null CI [{s['onet_host_ci']['permutation_null'][0]:.2f}, {s['onet_host_ci']['permutation_null'][1]:.2f}]).
A valid contemporary label needs job-posting data (not available; listed as an optional download).

## 5. Where new job titles appear now (observed, 2020 -> 2026), annotated with the Phase 16 outlook
Ranking = past-emergence rule (see status; not validated on the primary metric with sentence embeddings, inconclusive on O*NET); technology-linked titles = keyword match;
demand = Phase 16 median change 2025-2030 (with new tasks, pooled scenarios). Descriptive, not a forecast.

{_t(top, 1)}

## Status
| Component | Status |
|---|---|
| Past-emergence rule (cluster level) | {"validated on DOT 1949-1991" if host_ok else "NOT validated on the primary metric (not robust to embedder); rank correlation positive"}; inconclusive on O*NET 2015-2026 |
| Supervised emergence models | experimental (do not beat the best baseline) |
| Survival model | {"promoted: small gain over definition length (AUC %.2f vs %.2f)" % (sv["auc_model"], sv["auc_def_length"]) if sv.get("promoted") else "experimental (does not beat definition length)"} |
| V3 text-novelty index | failed again (kept as baseline) |
| Emerging specialties in career recommendations | **not admitted** (no model passed promotion) |
"""
    (R / "report.md").write_text(txt, encoding="utf-8")
    return txt
