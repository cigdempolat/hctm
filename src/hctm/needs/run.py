"""Phase 9b runner: Future Human Needs engine + historical backtest + link to Phase 9 candidates."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from hctm.config import Paths
from hctm.economy.mcalib import final_demand_by_sector
from hctm.emerging import backtest as BT
from hctm.labor_v2.phase3 import SECTORS, load_inputs
from hctm.labor_v3.activity import sector_intensity, sector_intensity_private
from hctm.needs import engine as N
from hctm.needs import novelty as NV

ACTS = ["personal_care", "eating", "household", "purchasing", "care_household", "care_nonhousehold", "work",
        "education", "civic", "leisure", "phone_mail", "other"]
SECTOR_NAMES = {"11": "Agriculture", "21": "Mining", "22": "Utilities", "23": "Construction", "31-33": "Manufacturing",
                "42": "Wholesale", "44-45": "Retail", "48-49": "Transportation", "51": "Information", "52": "Finance",
                "53": "Real estate", "54": "Professional services", "55": "Management", "56": "Admin and support",
                "61": "Education", "62": "Health and social assistance", "71": "Arts and recreation",
                "72": "Accommodation and food", "81": "Other services", "99": "Government"}


def baseline_day(cat: dict) -> pd.Series:
    """Unweighted mean of ATUS 2025 age groups 15+ (X: population weights not in the catalog)."""
    g = cat["time_use_2025"]["by_age"]
    return pd.DataFrame(g, index=ACTS).mean(axis=1)


def candidate_classes(cands: pd.DataFrame, rules: dict, thr: float) -> pd.DataFrame:
    rows = []
    for _, c in cands[cands["part_of"].isna()].iterrows():
        dates = str(c.get("evidence_dates", ""))
        try:
            lo, hi = (float(x) for x in dates.split("-")[:2])
            span = hi - lo
        except ValueError:
            span = 0.0
        ev = NV.Evidence(novelty=float(c["novelty"]), max_similarity_existing=1 - float(c["novelty"]),
                         persistence_years=span, n_sources=1, employment_evidence=False, demand_evidence=False)
        k, why = NV.classify(ev, thr, rules)
        rows.append({"label": c["label"], "index": c["index"], "class": k, "reason": why})
    return pd.DataFrame(rows)


def run(paths: Paths, n: int = 500) -> dict:
    out = paths.root / "reports" / "phase9b"
    out.mkdir(parents=True, exist_ok=True)
    cat = yaml.safe_load(open(paths.root / "data" / "catalog" / "human_needs.yaml"))
    civ = yaml.safe_load(open(paths.root / "data" / "catalog" / "civilization_parameters.yaml"))
    proc = paths.raw / "processed"
    inp = load_inputs(paths)
    pce = pd.Series(final_demand_by_sector(pd.read_csv(proc / "bea_use_final_2025.csv"),
                                           pd.read_csv(proc / "bea_make_2025.csv", index_col=0), "pce"), index=SECTORS)
    inten = sector_intensity_private(pd.read_csv(proc / "bea_use_industry_2025.csv"),
                             pd.read_csv(proc / "oews_sector_2025.csv", dtype={"sector": str}), SECTORS).to_numpy()
    base = baseline_day(civ)
    sim = N.simulate(base, pce, cat["domains"], cat["adoption_2030"]["range"], inp["Ls"].to_numpy(), inten, n=n,
                     saved_range=cat["budget"]["saved_share"])
    dom = N.summarize(sim["domain"]).join(sim["spend0"].sum(axis=1).rename("spend_2025"))
    dom["median_pct"] = 100 * dom["median"] / dom["spend_2025"]
    sec = N.summarize(sim["sector"]).rename(index=SECTOR_NAMES)
    sec_direct = N.summarize(sim["direct"]).rename(index=SECTOR_NAMES)
    sec_direct.to_csv(out / "sector_demand_direct_2030.csv")
    jobs = N.summarize(sim["jobs"]).rename(index=SECTOR_NAMES)
    hrs = N.summarize(sim["hours"] * 60)          # minutes per day, population average
    staff = inp["staff"].reindex(columns=SECTORS).fillna(0.0)
    share = staff / staff.sum(axis=0).replace(0, np.nan)
    occ_jobs = (share.fillna(0.0) @ sim["jobs"].median().to_numpy())
    occ = pd.DataFrame({"occupation": inp["base"]["occupation"].reindex(occ_jobs.index), "jobs_median": occ_jobs})
    occ = occ.sort_values("jobs_median")
    # historical backtest of the emergence signals
    bt = BT.run(paths.root)
    # novelty classes for Phase 9 candidates
    p9 = paths.root / "reports" / "phase9" / "candidates.csv"
    thr = json.load(open(paths.root / "reports" / "phase9" / "summary.json")).get("new_work_threshold", 0.295) \
        if (paths.root / "reports" / "phase9" / "summary.json").exists() else 0.295
    cls = candidate_classes(pd.read_csv(p9), cat["novelty_rules"], thr) if p9.exists() else pd.DataFrame()
    dom.to_csv(out / "domain_demand_2030.csv")
    sec.to_csv(out / "sector_demand_2030.csv")
    jobs.to_csv(out / "sector_jobs_2030.csv")
    hrs.to_csv(out / "time_use_change_2030_minutes.csv")
    occ.to_csv(out / "occupation_jobs_2030.csv")
    cls.to_csv(out / "phase9_candidate_classes.csv", index=False)
    return {"domain": dom, "sector": sec, "sector_direct": sec_direct, "jobs": jobs, "hours": hrs, "occ": occ, "bt": bt, "classes": cls,
            "pce_total": float(pce.sum()), "n": n}


def _t(df: pd.DataFrame, fmt: str = "{:,.0f}") -> str:
    d = df.copy()
    cols = [str(c) for c in d.columns]
    lines = ["| | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for i, r in d.iterrows():
        lines.append(f"| {i} | " + " | ".join(fmt.format(v) if isinstance(v, (int, float, np.floating)) else str(v) for v in r) + " |")
    return "\n".join(lines)


def _reading(r: dict) -> str:
    d = r["domain"]["median"]
    neg, pos = d[d < 0].sum() / 1e3, d[d > 0].sum() / 1e3
    big = d.idxmin()
    j = r["jobs"]["median"].sum()
    return (f"median direct shifts are {neg:,.1f} $bn in domains where AI substitutes for purchased services or saves "
            f"time, and +{pos:,.1f} $bn in domains that gain time (leisure, eating out, civic); the largest cut is "
            f"'{big}'. After the budget closes (savings re-spent across all PCE), the median net jobs change is "
            f"{j:+,.0f} - a reallocation from professional, financial and education services toward food service, "
            f"recreation and retail, small against {r['pce_total']/1e6:,.1f} $tn of PCE.")


def write_report(paths: Paths, r: dict) -> None:
    bt = r["bt"]
    out = paths.root / "reports" / "phase9b" / "report.md"
    auc = bt["auc"].set_index("signal")
    dom = r["domain"][["spend_2025", "p5", "median", "p95", "median_pct"]]
    txt = f"""# Phase 9b: historical backtest of emergence signals and Future Human Needs engine

Generated from saved outputs (`reports/phase9/backtest/`, `reports/phase9b/`). Tags: [data] observed, [model] model
output, [assumption] assumption-driven.

## 1. Historical backtest: could 2015 signals anticipate the 2018 SOC restructuring? [data]/[model]

Design: predictors only from O*NET 20.1 (Oct 2015) and OEWS 2012-2015; outcome = SOC 2010 code split, or a new
named code carved out of an 'All Other' residual, in SOC 2018 (crosswalk published Nov 2017).

- Crosswalk 2010 -> 2018 (2018 codes): {bt['crosswalk_kinds']}.
- {bt['n_restructured']} of {bt['n_old_codes']} SOC 2010 codes were restructured.
- Single-signal AUC (95% bootstrap interval):

{_t(auc, '{:.3f}')}

- Cross-validated logistic AUC (5-fold x 20): baselines only (residual flag, 2012-15 growth, size)
  {bt['cv_baseline']['auc_mean']:.3f} (sd {bt['cv_baseline']['auc_sd']:.3f}); O*NET signals only
  {bt['cv_signals']['auc_mean']:.3f} (sd {bt['cv_signals']['auc_sd']:.3f}); combined {bt['cv_combined']['auc_mean']:.3f}
  (sd {bt['cv_combined']['auc_sd']:.3f}).
- Text match of 2015 new-work clusters to new 2018 titles: recall {bt['text_match']['recall']:.3f}, precision@20
  {bt['text_match']['precision_at_k']:.2f}; null (titles permuted from unchanged codes) recall mean
  {bt['text_match_null_recall'][0]:.3f}, 95th pct {bt['text_match_null_recall'][1]:.3f}.
- Fate of {bt['n_new_2015']} O*NET 20.1 'New' emerging tasks by O*NET 25.1: {bt['persistence_shares']}.
  AUC of novelty / write-ins for incorporation: {', '.join(f'{k} {v:.3f}' for k, v in bt['persistence_auc'].items())}.

**Negative finding (kept).** Emerging-task text signals (count, share, novelty, write-ins) carry no measurable
information about the 2018 restructuring (AUC 0.49-0.53, intervals include 0.5) and text matching does no better
than a permutation null. Simple baselines (an 'All Other' residual code, size, recent growth) reach CV AUC
{bt['cv_baseline']['auc_mean']:.2f}; O*NET's own detail codes (.01, .02 ...) are the only informative O*NET signal
(AUC {auc.loc['n_onet_detail','auc']:.2f}) and add nothing once baselines are included. Decision: the Phase 9 Emerging
Occupation Index keeps equal weights as a descriptive ranking, is **not** promoted as a predictor of official
occupational recognition, and its weights are not learned from this backtest (37 events; the text features
show no signal to weight). The outcome is administrative (SOC revisions), not economic emergence; the 2020-2025
employment of the new codes is too sparse in OEWS to test (see `post2018_growth.csv`).

## 2. Future Human Needs engine, 2030 conditional simulation [model]/[assumption]

Channels: time saving (H ranges), proportional re-spending of freed hours (X), goods-time complementarity
s1 = s0 (t1/t0)^psi (X, Becker 1965), substitution of purchased services by AI (H), Leontief production and
2025 jobs per $M. Adoption 2030 {yaml.safe_load(open(paths.root / 'data' / 'catalog' / 'human_needs.yaml'))['adoption_2030']['range']} (S).
{r['n']} draws. Baselines: ATUS 2025 (O), BEA 2025 PCE by sector (O, total ${r['pce_total']/1e6:,.2f} trillion in the 20 sectors).
Leisure Engel elasticities (Aguiar et al. 2021) are an interface only (unvalidated).

### Time use change, population average, minutes per day

{_t(r['hours'], '{:+.1f}')}

### Spending change by need domain, $M per year (2025 prices)

{_t(dom, '{:,.0f}')}

### Jobs change by sector (median and 90% range)

{_t(r['jobs'], '{:+,.0f}')}

### Occupations most affected (median jobs)

Largest declines:

{_t(r['occ'].head(8)[['occupation', 'jobs_median']], '{:+,.0f}')}

Largest gains:

{_t(r['occ'].tail(8)[['occupation', 'jobs_median']].iloc[::-1], '{:+,.0f}')}

Reading: {_reading(r)}

Limits: jobs use 2025 jobs per $M (no 2025-2030 productivity growth); the 61/62 intensity is corrected for public
school and hospital staff (see VALIDATION_LOG), but occupations within a sector follow the 2025 OEWS staffing mix,
which in Education is dominated by K-12 teachers while household education spending is mostly tuition, so the
teacher rows overstate K-12 exposure. Every magnitude inherits the H/X ranges; none is validated against history
(ATUS 2003-2025 and PCE-by-function history needed - see docs/DATA_DOWNLOADS.md).

## 3. Novel, renamed or hype? Phase 9 candidates

{_t(r['classes'].set_index('label'), '{:.3f}') if len(r['classes']) else 'no Phase 9 candidates found'}

Counts: {r['classes']['class'].value_counts().to_dict() if len(r['classes']) else {}}. None qualifies as 'novel': O*NET is a single
source type and no candidate yet has independent employment or demand evidence (BFS applications, OEWS codes,
job-ad series). That is the honest state, not a model failure.
"""
    out.write_text(txt)
