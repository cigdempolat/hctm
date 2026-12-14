from __future__ import annotations

from pathlib import Path

import pandas as pd


def write(root: Path, res: dict) -> None:
    s, a, m, flat = res["backtest"], res["audit"], res["meta"], res["flat"]
    t = flat[flat.kind == "task_substitution"].copy()
    t["labor"] = t.exposed_labor_comp_busd.astype(float)
    top = t.sort_values("labor", ascending=False).head(12)
    lines = ["# Phase 20: business opportunity records", "",
             "Records are falsifiable hypotheses built from the Phase 17 graph, OEWS, BDS, Phase 10 and Phase 16 outputs. They are listed with their evidence; "
             "no score, probability or ranking by attractiveness is produced (nothing here is validated well enough for that).", "",
             f"- Records: {a['records']} ({', '.join(f'{k}: {v}' for k, v in a['by_kind'].items())}).",
             f"- Field status counts: {a['field_status_counts']}.",
             "- Market size, revenue, profitability and customer-acquisition cost are `unknown` in every record (no source). "
             "`exposed_labor_comp_busd` is a labour-cost upper bound (jobs x wage x exposed task share), not a market size.",
             f"- Audit: {'passed' if a['passed'] else 'FAILED'} (no invented market fields; every non-unknown field has a source).", "",
             "## Largest labour-substitution records (by exposed labour cost)", "",
             "| Industry | Occupation | Exposed labour cost, $B | Regulated flag |", "|---|---|---|---|"]
    for r in top.itertuples():
        lines.append(f"| {r.target_customer.split(' (')[0].replace('employers in ', '')} | {r.id.split(':')[2]} | {r.labor:.1f} | {'flagged (derived)' if r.regulatory_constraints_status == 'derived' else 'no flag; legal review'} |")
    lines += ["", "## Historical check of the growth layer (Census BDS, sector level)", "",
              f"Expanding-window origins {m['origins'][0]}-{m['origins'][1]} ({m['n_origins']}), 5-year-ahead employment CAGR by NAICS sector. "
              "Features use only data up to the origin; models are fit only on origins whose target window had closed.", "",
              "| Model | MAE, pp | Mean Spearman | MAE gain vs mean, pp [95% CI] | MAE gain vs momentum, pp [95% CI] |", "|---|---|---|---|---|"]
    for r in s.itertuples():
        g1 = "" if pd.isna(r.mae_gain_vs_mean_pp) else f"{r.mae_gain_vs_mean_pp:.2f} [{r.mae_gain_vs_mean_lo:.2f}, {r.mae_gain_vs_mean_hi:.2f}]"
        g2 = "" if pd.isna(r.mae_gain_vs_momentum_pp) else f"{r.mae_gain_vs_momentum_pp:.2f} [{r.mae_gain_vs_momentum_lo:.2f}, {r.mae_gain_vs_momentum_hi:.2f}]"
        lines.append(f"| {r.model} | {r.mae_pp:.2f} | {'' if pd.isna(r.spearman) else f'{r.spearman:.2f}'} | {g1} | {g2} |")
    lines += ["", "Result: firm-entry and business-birth rates do **not** improve on the expanding mean (confidence intervals include zero); "
              "they only fix the damage that raw momentum does. The growth layer therefore stays the BLS/Phase 16 projection and no business-formation score is used.", "",
              "## What cannot be validated", "",
              "- Emergence of new markets: BDS has no product or market dimension and BFS applications are county totals without sector, so no historical test of "
              "'new market discovery' is possible. Emerging-activity records are signals only and unvalidated.",
              "- Task-substitution records are hypotheses about services; whether anyone would pay, at what price, is unknown.",
              "- Regulatory flags come from O*NET work context and ESCO, not legal sources; legal review is required before acting.", ""]
    (root / "reports/phase20/report.md").write_text("\n".join(lines), encoding="utf-8")
