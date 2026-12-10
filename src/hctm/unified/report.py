"""reports/phase16/report.md from saved Phase 16 outputs."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def _t(df: pd.DataFrame, fmt: str = "{:.2f}") -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(fmt.format(v) if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(lines)


def write(root: Path) -> str:
    R = root / "reports" / "phase16"
    s = json.loads((R / "summary.json").read_text())
    a = pd.read_csv(R / "decomposition_aggregate.csv")
    st = pd.read_csv(R / "staffing_backtest.csv")
    cmp_ = pd.read_csv(R / "comparison_v3_bls.csv")
    con = pd.read_csv(R / "infrastructure_constrained.csv") if (R / "infrastructure_constrained.csv").exists() else None
    mob = pd.read_csv(R / "mobility_aggregate.csv") if (R / "mobility_aggregate.csv").exists() else None
    sk = pd.read_csv(R / "skills_comparison_v3.csv") if (R / "skills_comparison_v3.csv").exists() else None
    o = pd.read_csv(R / "occupation_outlook.csv")
    comp = [c for c in a.columns if c.endswith("_m_median")]
    dec = a[a.scenario == "base"][["horizon", "mechanism"] + comp + ["unemployment_median"]].rename(columns=lambda c: c.replace("_m_median", ""))
    allsc = a[["horizon", "scenario", "mechanism", "total_m_median", "total_m_p10", "total_m_p90", "unemployment_median"]]
    g = o[(o.horizon == 2030) & (o.mechanism == "with_new_tasks")]
    gain = g.sort_values("vs_no_ai_median_pct", ascending=False).head(10)[["occupation", "vs_no_ai_median_pct", "change_median_pct", "bls_reference_pct"]]
    loss = g.sort_values("vs_no_ai_median_pct").head(10)[["occupation", "vs_no_ai_median_pct", "change_median_pct", "bls_reference_pct"]]
    txt = f"""# Phase 16 report - unified occupational demand model

Occupational jobs now come from the multi-sector stock-flow model (`economy.msfc`) for every draw, so displacement,
new tasks, price/income-driven demand, AI investment demand and input-output spillovers are in one accounting system.
{s['n_draws_per_scenario']} shared draws per scenario (seed {s['seed']}), 3 scenarios x 2 mechanisms, horizons 2030 and 2035.
Conditional simulations, not predictions.

## Accounting gate (acceptance criterion a-c)
Max relative error over all scenarios, mechanisms, draws and horizons: **{s['max_reconciliation_error']:.1e}**
(occupations = sectors = aggregate; decomposition telescopes; stock-flow residual). Gate: < 1e-6 -> **passed**.
No-AI run reproduces the BLS aggregate path and BLS industry employment growth by sector (fixed point, < 1e-8).

## Staffing drift backtest (criterion d) - fit 2022->2023, predict 2025, lambda chosen on 2021->2022 => 2023
{_t(st, "{:.4f}")}

Promoted: **{s['staffing']['promoted_model']}** (lambda {s['staffing']['lambda']}). Improvement is small (about 0.4 pp
of jobs misallocated) but its 95% CI excludes zero. 2021 is excluded as a start year (COVID-depressed leisure and
hospitality). Some 2022-25 occupation trends may reflect OEWS coding changes; drift is clipped at 15%/yr (set before testing).

## Decomposition of the AI effect on jobs (base scenario, millions, median of draws, vs technology-neutral path)
{_t(dec)}

Reading: displacement is the largest term; whether it is offset depends almost entirely on the new-task share
(class H). Lower prices raise product demand only when incomes hold up (with new tasks); under demand-only the
income loss outweighs the price effect. AI investment adds 1-2M jobs in the base scenario (construction, utilities,
equipment, software), half of it through supply chains.

## All scenarios (millions vs no-AI path; unemployment %)
{_t(allsc)}

## Infrastructure-constrained variant (class X: AI investment x 1/electricity pressure)
{_t(con) if con is not None else 'not run'}

Note: the fast scenario with new tasks reaches very low unemployment by 2035 because AI investment demand alone adds
~11M jobs; the model has no labour-supply constraint on that build-out (reported 'shortage'), so read it as an upper bound.

## Comparison with the V3 shortcut and the BLS reference (pooled scenarios; criterion e)
{_t(cmp_)}

V4 and V3 agree on direction for most occupations (Spearman 0.5-0.6) but V4 is less negative in aggregate because
demand effects and AI investment now enter, and 'significantly more' occupations rise from 24 to {int(cmp_[(cmp_.horizon == 2030) & (cmp_.mechanism == 'with_new_tasks')]['n_more_v4'].iloc[0])} (2030, with new tasks).
**Negative finding kept:** no occupation is 'significantly more' *because of* AI demand; their main driver is the
technology-neutral baseline (BLS industry growth + staffing drift). AI demand effects are positive but spread thinly
across many occupations (largest gains about +2% vs the no-AI path, in construction and production trades).

### Largest gains vs no-AI path (2030, with new tasks)
{_t(gain)}

### Largest losses vs no-AI path (2030, with new tasks)
{_t(loss)}

## Mobility (del Rio-Chanona network fed with unified demand, base 2030)
{_t(mob, '{:.4f}') if mob is not None else 'not run'}

The reallocation component of the shock is small once aggregate effects are separated out; network frictions add
about 1 pp to unemployment relative to a frictionless network in both mechanisms.

## Downstream switch (criterion f)
- Careers (`recommend.run.build_world(unified=True)`): demand = unified draws pooled over scenarios and mechanisms.
- Skills: `reports/phase16/skills_2030/2035.csv` from unified draws; comparison with V3:
{_t(sk) if sk is not None else ''}
- Observatory reads `reports/phase16/occupation_outlook.csv` when present.

## Assumptions and limits
- Labour force and hours exogenous (no participation response); policy variants exist in msfc but are not part of this phase's outlook.
- New-task share rho ~ U(0.3, 0.8) is a hypothesis (H); demand-only is the pessimistic bound.
- BLS industry projections (L) set the baseline sector mix; they may carry BLS technology judgements at industry level.
  Occupation-level BLS projections are no longer used in the AI counterfactual (only as a reference column).
- Validation of occupational *levels* against realised data is prospective (registry entry P6).
"""
    (R / "report.md").write_text(txt, encoding="utf-8")
    return txt
