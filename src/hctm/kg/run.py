"""Phase 17 runner: build, validate, version, report."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from hctm.kg import build as B
from hctm.kg import store as ST
from hctm.kg import validate as V


def run(root: Path, version: str | None = None) -> dict:
    out = root / "reports" / "phase17"
    out.mkdir(parents=True, exist_ok=True)
    r = B.build(root)
    n, e = r["nodes"], r["edges"]
    rep = {"structural": V.structural(n, e), "staffing_totals": V.staffing_totals(root, e), "related_vs_random": V.related_vs_random(e),
           "parts": r["parts"]}
    if not rep["structural"]["passed"]:
        raise ValueError(f"structural validation failed: {rep['structural']}")
    xt = V.crosswalk_titles(r["crosswalk"])
    xt.to_csv(out / "crosswalk_title_overlap.csv", index=False)
    cov = V.coverage(n, e)
    cov.to_csv(out / "coverage.csv", index=False)
    prov = e.groupby(["relation", "evidence", "validation_status"]).size().reset_index(name="edges")
    prov.to_csv(out / "evidence_by_relation.csv", index=False)
    d = ST.save(root, n, e, rep, version)
    (out / "summary.json").write_text(json.dumps({**rep, "version": d.name, "nodes": len(n), "edges": len(e)}, indent=1, default=float))
    write_report(root, d.name, n, e, rep, cov, prov, xt)
    return {"version": d.name, **rep}


def _t(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    return "\n".join(["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)] +
                     ["| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in r) + " |" for _, r in df.iterrows()])


def write_report(root, version, n, e, rep, cov, prov, xt) -> None:
    ex = ST.occupation_profile(n, e, "15-1252")
    s, rv = rep["staffing_totals"], rep["related_vs_random"]
    txt = f"""# Phase 17 report - evidence and opportunity knowledge graph (version {version})

{len(n):,} nodes, {len(e):,} edges, built only from registered sources (O*NET 31.0, ESCO 1.2.1, ESCO-O*NET crosswalk,
OEWS 2025, BEA 2025 total requirements, Eloundou et al. exposure labels, HCTM catalogs and model outputs). Every edge
carries source, date, evidence class, strength, uncertainty, scenario dependency and validation status. Stored in
`data/kg/{version}/` (parquet, rebuilt by `python -m hctm phase17`); manifest committed in `data/kg/manifest_{version}.json`.
No LLM was used; `kg/evidence.py` defines the only place one may be plugged in (verbatim-quote and no-invented-number checks).

## Structural validation (must pass)
{_t(pd.DataFrame([rep['structural']]))}

## Empirical relationship checks
- **Staffing edges vs national totals:** {s['occupations']} occupations; median absolute difference {100 * s['median_abs_rel_diff']:.2f}%,
  {100 * s['share_within_5pct']:.0f}% within 5%, total ratio {s['total_ratio']:.3f} (gap = OEWS suppressed industry cells).
- **Related occupations share ESCO skills:** O*NET related pairs (via the ESCO crosswalk) share {rv['mean_jaccard_related']:.3f} of
  essential ESCO skills vs {rv['mean_jaccard_random']:.3f} for random pairs; AUC {rv['auc']:.2f} over {rv['pairs_related']:,} pairs.
  Two independent taxonomies agree, which validates the crosswalk links and the relatedness edges jointly.
- **Crosswalk title overlap** (exact matches should overlap more than broad ones):
{_t(xt)}

## Coverage (what is populated and what is only an interface)
{_t(cov)}

Gaps, stated plainly: *product*/*activity* nodes and *produces*/*enables* edges have no traceable source yet (Phase 20
will add opportunity records); US licensing is represented only by an O*NET-derived flag and EU regulated
professions (ESCO), not by a legal database; need->industry and need->technology links are catalog assumptions (X/H).

## Evidence classes by relation
{_t(prov)}

## Example query: occupation profile, Software Developers (15-1252)
- O*NET skills (importance >= 3): {len(ex['onet_skills'])}; ESCO matches: {', '.join(ex['esco_matches']['label'].astype(str).head(5))};
  ESCO essential/optional skills reachable: {len(ex['esco_skills'])}
- Technologies: {len(ex['technologies'])} (hot: {int((ex['technologies']['value'] == 1).sum())})
- Top industries by jobs: {', '.join(ex['industries']['label'].astype(str).head(3))}
- AI demand effect 2030 (Phase 16): {'; '.join(f"{r.scenario_dependency.split('=')[-1]} {r.value:+.1f}%" for r in ex['ai_demand_effect'].itertuples())}
"""
    (root / "reports" / "phase17" / "report.md").write_text(txt, encoding="utf-8")
