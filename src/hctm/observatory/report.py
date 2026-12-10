"""Writes reports/phase15/report.md from the saved Phase 15 outputs."""
from __future__ import annotations

from pathlib import Path

import pandas as pd


def write(root: Path, n: int) -> str:
    R = root / "reports" / "phase15"
    m, o, r = pd.read_csv(R / "macro_outlook.csv"), pd.read_csv(R / "occupation_outlook.csv"), pd.read_csv(R / "resources.csv")

    def g(h, me, k):
        x = m[(m.horizon == h) & (m.scenario == "base") & (m.mechanism == me) & (m.metric == k)].iloc[0]
        return f"{x['median']:.1f} ({x.p10:.1f} to {x.p90:.1f})"
    rows = [f"| {h} | {me} | {g(h, me, 'jobs_change_m')} | {g(h, me, 'unemployment_rate')} | {g(h, me, 'real_gdp_pct')} | {g(h, me, 'real_income_q1_pct')} |"
            for h in (2030, 2035) for me in ("demand_only", "with_new_tasks")]
    o["ai"] = o.ai_hours_saved_pct > o.bls_change_pct.abs()
    cat = o.groupby(["horizon", "mechanism", "category"]).agg(n=("soc", "size"), w=("emp_2025", "sum"), ai=("ai", "mean")).reset_index()
    crow = [f"| {x.horizon} | {x.mechanism} | {x.category} | {x.n} | {x.w/1e6:.1f}M | {x.ai*100:.0f}% |" for x in cat.itertuples()]
    res = [f"| {x.resource} | {x.status} | {x.value if isinstance(x.value, str) else ''} | {x.source} |" for x in r.drop_duplicates("resource").itertuples()]
    txt = f"""# Phase 15 report - Future Observatory

Outputs: `reports/phase15/`. App: `streamlit run app/observatory.py` (11 pages). Rebuild: `python -m hctm phase15`.
All numbers are conditional simulations from saved models (Phases 2-12), {n} draws per scenario; nothing is a
probability-weighted prediction. Medians are reported (the Phase 8 table reports means; the jobs distribution is
skewed, so the Phase 8 mean of -8.9M corresponds to a median of about -7M).

## Macro (base scenario; median and 80% range vs the no-AI path)
| horizon | mechanism | jobs (M) | unemployment % | real GDP % | Q1 real income % |
|---|---|---|---|---|---|
{chr(10).join(rows)}

By 2035 the mechanism (whether saved hours turn into new tasks, class H) matters more than the capability scenario.

## Occupations (all scenarios pooled)
| horizon | mechanism | category | occupations | workers 2025 | AI main driver |
|---|---|---|---|---|---|
{chr(10).join(crow)}

Negative finding: every 'significantly more' occupation is driven by the BLS trend (aging, energy transition), not by
AI. The occupation layer has no channel through which AI raises demand for a specific occupation; that channel exists
only at sector level in the macro model.

## Resources
| resource | status | value | source |
|---|---|---|---|
{chr(10).join(res)}

## Limits
- 2035 daily hours are not modelled (Phase 6 stops at 2030); 2035 narratives say so.
- Career navigator stays at 2030 (its validated horizon). Emerging occupations failed their backtest; shown with a warning.
- Monte Carlo: with {n} draws the demand-only medians move by <0.1M across seeds; with-new-tasks medians move by about
  0.6M because the reinstatement share is itself drawn.
"""
    (R / "report.md").write_text(txt, encoding="utf-8")
    return txt
