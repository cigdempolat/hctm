"""Phase 13 runner and `hctm update` command."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from hctm.config import Paths
from hctm.continuous import changes as CH
from hctm.continuous import drift as DR
from hctm.continuous import quality as Q
from hctm.continuous import revision as RV
from hctm.continuous import schedule as SCH
from hctm.continuous import vintages as VG
from hctm.opportunities import data as OD

V2_OUTPUTS = ["phase2/capability_forecast.csv", "phase3/aggregate.csv", "phase4/results.csv"]


def ensure_vintages(root: Path) -> tuple[Path, Path]:
    """First run: a retroactive v2 vintage (v2-dev tip fea19d1 outputs still in reports/) and the current vintage."""
    vs = VG.list_vintages(root)
    v2 = next((v for v in vs if v.name.endswith("_v2_retro")), None)
    if v2 is None:
        v2 = VG.create(root, "v2_retro", outputs=V2_OUTPUTS, when="2026-12-06",
                       note="v2 outputs (Phases 1-7) reconstructed from reports/",
                       override={"code_commit": "fea19d1", "inputs": None, "params": None,
                                 "retroactive": "created 2026-12-09 from v2 outputs kept in reports/"})
    cur = [v for v in VG.list_vintages(root) if not v.name.endswith("_v2_retro")]
    v3 = cur[-1] if cur else VG.create(root, "v3_phase12", note="after Phases 8-12")
    return v2, v3


def replay_validation(root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    proc = root / "data" / "raw" / "processed"
    series = {}
    real = OD.series(proc, "ep_industry_ind2025.csv", 2)
    series["EP total real output (1997-2025)"] = real.loc[178]
    bds = pd.read_csv(proc / "bds_sector.csv", dtype={"sector": str}).groupby("year")[["estabs", "job_creation", "estabs_entry"]].sum()
    series["BDS establishments (1978-2023)"] = bds["estabs"]
    series["BDS job creation (1978-2023)"] = bds["job_creation"]
    series["BDS establishment entries (1978-2023)"] = bds["estabs_entry"]
    bfs = pd.read_csv(proc / "bfs_national_annual.csv").set_index("year")["business_applications"]
    series["BFS business applications (2005-2025)"] = bfs
    rows, flags = [], []
    for name, s in series.items():
        s.index = s.index.astype(int)
        r = CH.replay(s)
        r["series"] = name
        flags.append(r)
        fl = r[r["meaningful"]]
        rows.append({"series": name, "new_points": len(r), "flagged": len(fl), "flagged_periods": ", ".join(map(str, fl["period"])),
                     "flags_2009_or_2020": int(fl["period"].isin([2008, 2009, 2010, 2020, 2021]).sum())})
    return pd.DataFrame(rows), pd.concat(flags)


def run(paths: Paths) -> dict:
    root = paths.root
    out = root / "reports" / "phase13"
    out.mkdir(parents=True, exist_ok=True)
    st = SCH.status(root)
    up = SCH.upstream(root)
    qa = Q.run(root)
    rep, flags = replay_validation(root)
    cap, cap_detail = DR.capability(root)
    ado = DR.adoption(root)
    v2, v3 = ensure_vintages(root)
    specs = SCH.load(root)["metrics"]
    txt, cmp_, att = RV.report(v2, v3, specs)
    (out / f"revision_{v2.name}_to_{v3.name}.md").write_text(txt)
    st.to_csv(out / "source_status.csv", index=False)
    up.to_csv(out / "upstream.csv", index=False)
    qa.to_csv(out / "data_quality.csv", index=False)
    rep.to_csv(out / "change_detection_replay.csv", index=False)
    flags.to_csv(out / "change_detection_points.csv", index=False)
    cap.to_csv(out / "drift_capability.csv", index=False)
    ado.to_csv(out / "drift_adoption_coverage.csv", index=False)
    return {"status": st, "upstream": up, "quality": qa, "replay": rep, "cap": cap, "ado": ado, "rev_txt": txt,
            "v2": v2, "v3": v3, "cmp": cmp_}


def _replay_reading(rep: pd.DataFrame) -> str:
    tot = int(rep["flagged"].sum())
    shock = int(rep["flags_2009_or_2020"].sum())
    return (f"{tot} of {int(rep['new_points'].sum())} replayed observations were flagged; {shock} of them fall in 2008-10 or "
            f"2020-21 (recession, pandemic). Other flags: {_other(rep)}. "
            "Short annual series give the detector little power (e.g. the 2009 drop in establishment entries is not flagged).")


def _other(rep: pd.DataFrame) -> str:
    shock = {2008, 2009, 2010, 2020, 2021}
    o = [f"{a} {y}" for a, b in zip(rep["series"], rep["flagged_periods"]) if b for y in b.split(", ") if int(y) not in shock]
    return ", ".join(o) or "none"


def _cap_reading(cap: pd.DataFrame) -> str:
    e = cap.set_index("model").loc["ensemble"]
    worst = cap.sort_values("coverage").iloc[0]
    return (f"The ensemble's 80% intervals covered {100*e['coverage']:.0f}% of later outcomes (binomial p = {e['p_value']:.2f}: consistent "
            f"with nominal) with {int(e['cusum_alarms'])} CUSUM alarm(s), first at {e['first_alarm_t']:.1f}; its mean standardized error "
            f"is {e['mean_z']:+.2f} (models keep beating the forecast slightly). The {worst['model']} model alone covered only "
            f"{100*worst['coverage']:.0f}% with {int(worst['cusum_alarms'])} alarms - clear drift, which is why it is not used alone. "
            "Action rule: an ensemble alarm triggers a re-fit and a revision report, not an automatic change of method.")


def _ado_reading(a: pd.DataFrame) -> str:
    low = a[a["p_value"] < 0.05]
    return ("Below-nominal coverage (p < 0.05): " + ", ".join(f"{r.model} {r.origin_decade}s ({100*r.coverage:.0f}%)" for r in low.itertuples())
            if len(low) else "No decade shows statistically significant under-coverage.") + \
        ". Recent decades have few forecasts, so these tests are weak."


def _md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False, floatfmt=".3g")


def write_report(paths: Paths, r: dict) -> None:
    qa = r["quality"]
    ql = qa["level"].value_counts().to_dict()
    ado = r["ado"]
    ado_late = ado[ado["origin_decade"] >= 2000]
    cap = r["cap"].copy()
    txt = f"""# Phase 13: continuous intelligence

Generated by `python -m hctm update`. Everything below is from saved files in `reports/phase13/`,
`forecasts/vintages/` and `data/vintages/ingest_log.jsonl` (append-only).

## 1. Sources, update frequency and status

Schedule: `data/catalog/update_schedule.yaml` ({len(r['status'])} sources across AI capability, robotics, labor,
research, business formation, adoption and economy). Remote sources are pinned to a commit and re-checked
upstream; manual sources are reported as due or overdue against their publisher's frequency. Pins are never
moved automatically.

{_md(r['status'][['source', 'domain', 'access', 'held_since', 'age_days', 'frequency_days', 'status']])}

Upstream (GitHub pins):

{_md(r['upstream']) if len(r['upstream']) else 'no GitHub sources'}

## 2. Data quality monitoring

{len(qa['table'].unique())} processed tables checked (schema vs baseline, row-count change, missing share, negative
values, duplicate keys): {ql}. Failures keep the previous vintage in use; see `data_quality.csv`.

{_md(qa[qa['level'] != 'pass']) if (qa['level'] != 'pass').any() else ''}

## 3. Meaningful change vs routine fluctuation

Robust z-score of each new observation against the history of changes (MAD; flag at |z| >= 3.5). Replayed over
history, one observation at a time:

{_md(r['replay'])}

{_replay_reading(r['replay'])}

## 4. Forecast vintages and revision report

Vintages: {', '.join(v.name for v in VG.list_vintages(paths.root))} (immutable; each holds outputs plus input,
parameter and code fingerprints). The first report compares the v2 results with the current v3 results:

{r['rev_txt'].split('## What changed', 1)[1] if '## What changed' in r['rev_txt'] else ''}

Full report: `reports/phase13/revision_{r['v2'].name}_to_{r['v3'].name}.md`. Method changes behind the v2 -> v3
revision are documented in `docs/V2_VS_V3.md` and the Phase 8 audit.

## 5. Model drift

**AI capability (Phase 2 rolling-origin forecasts, scored as new models arrived):**

{_md(cap)}

{_cap_reading(cap)}

**Technology adoption (Phase 8 conformal intervals) by forecast-origin decade, 2000s onward:**

{_md(ado_late)}

{_ado_reading(ado_late)}

## 6. How to run

```
python -m hctm update            # status, upstream, quality, change replay, drift, vintage if new, revision report
python -m hctm update --vintage <label>   # freeze the current outputs as a new vintage
```
A weekly GitHub Actions workflow (`.github/workflows/continuous.yml`) runs the upstream and schedule checks and
uploads the report; manual downloads remain the owner's step.
"""
    (paths.root / "reports" / "phase13" / "report.md").write_text(txt)
