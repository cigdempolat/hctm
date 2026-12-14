from pathlib import Path


def write(root: Path, s: dict, ins: list[dict], cp) -> None:
    c = s["changepoint_check"]; L = ["# Phase 23 insight engine", "",
        "Every number in the insights below is a Fact read from a saved output (see `insight_audit.json`). Statements are tagged [model] or [assumption].", "",
        f"- Insights: {s['n_insights']}; statements: {s['n_statements']}; traced numbers: {s['n_facts']}; traceability problems on re-read: {len(s['traceability_problems'])}.",
        f"- Change points ({s['n_changepoint_series']} series, one mean shift each, AR(1) null, Benjamini-Hochberg at 10 percent): {s['n_significant_fdr10']} significant.",
        f"- Detector check on synthetic AR(1) series of length {c['n']}: false-positive rate {c['false_positive_rate_at_5pct']:.2f} at a nominal 5 percent (approximately nominal; replicate noise is large), power {c['power_at_5pct']:.2f} for a {c['shift_sd']} sd shift. "
        "Power is modest for short series, so absence of a break is not evidence of none; results remain exploratory; breaks at 2020 coincide with the pandemic and are not attributed to AI.", "",
        "Retrieval is a TF-IDF index over provenance cards and validation-log rows; a smoke test only, not validation of insight quality.", ""]
    for i in ins:
        L += [f"## {i['title']}", ""]
        for q, v in i["answers"].items():
            L.append(f"**{q.replace('_', ' ')}**")
            for x in v:
                L.append(f"- [{x['tag']}] {x['text']}" if isinstance(x, dict) and "text" in x else f"- {x['file']} (exists: {x['exists']})")
            L.append("")
    (root / "reports/phase23/report.md").write_text("\n".join(L), encoding="utf-8")
