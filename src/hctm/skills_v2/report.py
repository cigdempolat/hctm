"""reports/phase19/report.md from saved Phase 19 outputs."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _t(df: pd.DataFrame, nd: int = 3) -> str:
    cols = list(df.columns)
    f = lambda v: f"{v:.{nd}f}" if isinstance(v, float) else str(v)
    return "\n".join(["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(f(v) for v in r) + " |" for _, r in df.iterrows()])


def write(root: Path) -> str:
    R = root / "reports" / "phase19"
    s = json.loads((R / "summary.json").read_text())
    eb = pd.read_csv(R / "element_backtest.csv")
    tb = pd.read_csv(R / "technology_backtest.csv")
    fc = pd.read_csv(R / "element_outlook_2030.csv", index_col=0)
    tech = pd.read_csv(R / "technology_outlook.csv", index_col=0)
    lk = pd.read_csv(R / "element_specific_competencies.csv")
    tax = pd.DataFrame(s["taxonomy_counts"])
    c, tc = s["element_ci"], s["technology_ci"]
    cols = ["element_name", "domain", "change_2015_20", "change_2020_25", "forecast_change_2025_30", "ai_relative_pp_median", "ai_relative_pp_p10", "ai_relative_pp_p90"]
    cols = [x for x in cols if x in fc.columns]
    up = fc.sort_values("forecast_change_2025_30", ascending=False).head(15)[cols]
    down = fc.sort_values("forecast_change_2025_30").head(10)[cols]
    obs = fc[fc["obsolescence_signal"]][cols] if "obsolescence_signal" in fc else pd.DataFrame()
    ts = tech[tech["specific"] & tech["in_demand31"].fillna(False).astype(bool) & (tech["status"] == "listed both")].sort_values("momentum_25_31", ascending=False).head(20)
    ts = ts[["label", "r25", "r31", "momentum_25_31", "hot31"]]
    dropped = tech[tech["status"] == "dropped by 2026"].sort_values("r25", ascending=False).head(12)[["label", "r25"]]
    ex = lk[lk["element_name"].isin(["Programming", "Analyzing Data or Information", "Medicine and Dentistry", "Installation", "Customer and Personal Service"])]
    ex = ex.groupby("element_name").head(5)[["element_name", "technology", "lift", "occupations"]]
    txt = f"""# Phase 19 report - dynamic skill intelligence V2

## 1. Hierarchical taxonomy (O*NET 31.0 + ESCO 1.2.1)
{_t(tax, 0)}

Level 1 foundational capabilities, level 2 professional competencies, level 3 specific technical skills (definitions in
`skills_v2/taxonomy.py`). {s['esco_prerequisite_links']:,} ESCO skill->skill essential/optional links are kept as prerequisite
relations (official classification). Level 2 -> level 3 links (which specific technologies are used where a competency
matters) are derived from occupation profiles and exclude ubiquitous tools (listed by > 25% of occupations).

## 2. Skill demand history 2015 -> 2020 -> 2025 (161 O*NET elements, {s['occupations_frame']} occupations on SOC 2018)
Demand index = employment-weighted importance; each period's change splits exactly into employment composition and
within-occupation intensity (O*NET profile revisions). See `element_demand_history.csv` and `within_occupation_changes_top.csv`.

## 3. Validation (origin 2020 -> realised 2020-2025; learned model trained 2015 -> 2020)
{_t(eb, 4)}

- **Momentum works for broad competencies:** Spearman 0.51 vs permutation 95th percentile {c['momentum_vs_permutation_p95']:.2f}; beats
  composition-only momentum (the Phase 11 method, which failed) by CI [{c['momentum_vs_composition_momentum'][0]:.2f}, {c['momentum_vs_composition_momentum'][1]:.2f}].
  Half momentum also beats 'no change' on error (MAE reduction CI [{c['mae_static_minus_half_momentum'][0]:.4f}, {c['mae_static_minus_half_momentum'][1]:.4f}]).
- The ridge model on origin features (level, wage association, transferability, dispersion) is **worse** than momentum
  (CI [{c['ridge_origin_features_vs_momentum'][0]:.2f}, {c['ridge_origin_features_vs_momentum'][1]:.2f}]); the fixed rank average does not beat momentum. Not promoted.
- Why Phase 11 failed and this works: Phase 11 used 3-year composition-only momentum; the signal is mostly in
  within-occupation intensity (O*NET profile revisions), which persists across vintages.

Technologies (level 3; change in number of occupations listing a technology, 25.1 -> 31.0; names harmonised
across vintages, 95% of 2020 names resolved to 2026 names):
{_t(tb)}

- Momentum is the best simple predictor (Spearman {tb.set_index('method').loc['momentum', 'spearman']:.2f} vs permutation p95 {tc['permutation_p95']:.2f}; beats
  frequency CI [{tc['momentum_vs_frequency'][0]:.3f}, {tc['momentum_vs_frequency'][1]:.3f}]). The O*NET 'hot' flag (job-posting frequency) does **not**
  beat frequency. Signal is weak: use for direction, not magnitude.
- AI substitution / complementarity could not be backtested (exposure labels date from 2023): shown separately as
  scenario-conditioned columns from the Phase 16 unified model.

## 4. Outlook to 2030
Validated part = half of the 2020-2025 change (elements); scenario part = AI effect on element demand relative to the
average element (percentage points, Phase 16 draws, pooled scenarios and mechanisms; unvalidated).

Rising competencies:
{_t(up, 4)}

Declining competencies:
{_t(down, 4)}

Obsolescence signal (declined in both periods and AI effect below average):
{_t(obs, 4) if len(obs) else 'none'}

Specific technologies gaining users (in demand in job postings per O*NET 31.0, not ubiquitous, listed in both vintages):
{_t(ts)}

Dropped from O*NET by 2026 (largest 2020 reach): {', '.join(dropped['label'].astype(str))}.

## 5. Specific competencies behind broad skills (examples)
{_t(ex)}

## Status
| Component | Status |
|---|---|
| Element demand direction (half momentum) | validated (2020-25) |
| Technology adoption direction (momentum) | validated, weak |
| Learned feature models, hot flag alone | not promoted |
| AI substitution / complementarity by skill | scenario-conditioned, unvalidated |
| ESCO prerequisites | official links; training durations **not** inferred from them |
"""
    (R / "report.md").write_text(txt, encoding="utf-8")
    return txt
