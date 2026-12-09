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
from hctm.needs import atus as AT
from hctm.needs import cex as CX
from hctm.transitions import network as NET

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


DISC = ["household", "purchasing", "care_household", "care_nonhousehold", "education", "eating", "civic", "leisure",
        "phone_mail", "other"]


def history_and_networks(paths: Paths, out: Path) -> dict:
    """ATUS 2003-24 history, Engel curves and hindcast; CEX Engel elasticities; del Rio-Chanona replication and
    HCTM-driven network run. Each part is skipped (and reported as missing) if its download is absent."""
    man = paths.root / "data" / "raw" / "manual"
    res: dict = {"missing": []}
    z = man / "atussum-0324.zip"
    if z.exists():
        df = AT.load(z)
        broad, sub = AT.categorize(df)
        ann, anns = AT.annual(df, broad), AT.annual(df, sub)
        e_b = AT.engel(AT.cells(df, broad, range(2003, 2008)), DISC)
        e_s = AT.engel(AT.cells(df, sub, range(2003, 2008)), list(sub.columns))
        e_full = AT.engel(AT.cells(df, sub, range(2003, 2025)), list(sub.columns))
        h_b, h_s = AT.hindcast(ann, DISC, e_b["beta"]), AT.hindcast(anns, list(sub.columns), e_s["beta"])
        (ann / 60).to_csv(out / "atus_hours_by_category_2003_2024.csv")
        anns.to_csv(out / "atus_leisure_minutes_2003_2024.csv")
        e_s.to_csv(out / "leisure_engel_2003_2007.csv")
        e_full.to_csv(out / "leisure_engel_2003_2024.csv")
        h_b.to_csv(out / "hindcast_broad.csv")
        h_s.to_csv(out / "hindcast_leisure.csv")
        res.update(atus_ann=ann / 60, atus_leis=anns, engel_b=e_b, engel_s=e_s, engel_full=e_full, h_b=h_b, h_s=h_s,
                   score_b=AT.score(h_b), score_s=AT.score(h_s))
    else:
        res["missing"].append("ATUS 2003-24 summary file")
    cx = sorted(man.glob("cu-income-quintiles-before-taxes-20*.xlsx"))
    if cx:
        el, elp = CX.elasticities(cx), CX.elasticities(cx, per_person=True)
        el = el.join(elp["elasticity"].rename("elasticity_per_person"))
        el.to_csv(out / "cex_engel_elasticities.csv")
        res.update(cex=el, cex_years=len(cx))
    else:
        res["missing"].append("CEX income-quintile tables")
    if (man / "online_repository.zip").exists():
        rep = NET.replicate(paths.root)
        sav = pd.read_csv(paths.root / "reports" / "phase8" / "tasks_occupations_2030.csv")
        net = NET.hctm_shock(paths.root, sav)
        o = net["occ"]
        o["du_network_pp"] = 100 * (o["u_2030_network"] - o["u_0_network"])
        o["du_complete_pp"] = 100 * (o["u_2030_complete"] - o["u_0_complete"])
        o.to_csv(out / "network_unemployment_2030.csv", index=False)
        net["mapping"].to_csv(out / "network_soc_to_census_mapping.csv", index=False)
        res.update(net_rep={k: v for k, v in rep.items() if k.startswith(("max", "corr"))}, net=o, net_agg=net["agg"],
                   net_map=net["mapping"])
    else:
        res["missing"].append("del Rio-Chanona archive")
    return res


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
    extra = history_and_networks(paths, out)
    dom.to_csv(out / "domain_demand_2030.csv")
    sec.to_csv(out / "sector_demand_2030.csv")
    jobs.to_csv(out / "sector_jobs_2030.csv")
    hrs.to_csv(out / "time_use_change_2030_minutes.csv")
    occ.to_csv(out / "occupation_jobs_2030.csv")
    cls.to_csv(out / "phase9_candidate_classes.csv", index=False)
    return {**extra, "domain": dom, "sector": sec, "sector_direct": sec_direct, "jobs": jobs, "hours": hrs, "occ": occ, "bt": bt, "classes": cls,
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


def _map_txt(m, cov) -> str:
    if "match" in m and (m["match"] == "crosswalk").any():
        k = m.loc[m["used"]].groupby("match")["census_id"].nunique().to_dict()
        return (f"Census 2010 code list + BLS SOC 2010->2018 crosswalk for {k.get('crosswalk', 0)} occupations, title "
                f"similarity for {k.get('title', 0)}; {100*cov:.0f}% of SOC employment matched; unmatched nodes get the mean shock")
    return f"title similarity, cosine >= 0.5, {100*cov:.0f}% of SOC employment; the rest get the mean shock"


def _history_sections(r: dict) -> str:
    parts = []
    if "atus_ann" in r:
        a = r["atus_ann"]
        yrs = [y for y in (2003, 2007, 2019, 2024) if y in a.index]
        parts.append(f"""## 3. Time use 2003-2024 and leisure Engel curves (ATUS microdata) [data]/[model]

Hours per day, all persons 15+, weighted (2020 uses the pandemic weight; travel assigned to its activity):

{_t(a.loc[yrs].T, '{:.2f}')}

Leisure minutes per day:

{_t(r['atus_leis'].loc[yrs].T, '{:.1f}')}

Leisure Engel curves, 2003-2007 cells (sex x age x education x weekend x year; year fixed effects): marginal share
beta, mean minutes, elasticity. Approximation of Aguiar et al. (2021), without their instrument (E).

{_t(r['engel_s'], '{:.3f}')}

**Hindcast (2003-07 -> 2015-19, no leakage).** Given the observed change in total discretionary time, how well does
each rule predict the change in each component? RMSE, minutes per day:
broad categories {", ".join(f"{k} {v:.2f}" for k, v in r['score_b'].items())};
leisure sub-activities {", ".join(f"{k} {v:.2f}" for k, v in r['score_s'].items())}.

{_t(r['h_s'], '{:+.1f}')}

**Finding.** At the broad level no reallocation rule beats 'no change': composition moved for reasons other than
total time (purchasing time fell {60*(a.loc[2003,'purchasing']-a.loc[2024,'purchasing']):.0f} minutes per day from 2003 to 2024 as
e-commerce grew; personal care and sleep rose). Inside leisure, Engel and proportional rules beat 'no change' only
slightly, the 2003-07 linear trend is best by a hair, and all miss the dominant shifts (games, computer leisure and,
to 2019, TV up; socializing and reading down) - technology changing what people do with the same free time, not
income-like Engel effects. Decision: the needs engine keeps
the proportional default; Engel weights are stored (E) but not promoted; a technology-driven composition channel
(new goods) is needed and is added to the Phase 10 plan. Plausibility check: the engine's 2030 median purchasing
time cut ({r['hours'].loc['purchasing','median']:.1f} min/day over 5 years) is
{r['hours'].loc['purchasing','median'] / (60*(a.loc[2024,'purchasing']-a.loc[2003,'purchasing'])/21*5):.1f}x the 2003-2024 pace
({60*(a.loc[2024,'purchasing']-a.loc[2003,'purchasing'])/21*5:.1f} min per 5 years, the e-commerce era): same order, faster.""")
    if "cex" in r:
        c = r["cex"]
        keep = ["Food at home", "Food away from home", "Shelter", "Healthcare", "Entertainment", "Fees and admissions",
                "Education", "Reading", "Personal care products and services", "Transportation",
                "Personal insurance and pensions", "Cash contributions"]
        parts.append(f"""## 4. Engel elasticities from the Consumer Expenditure Survey [data]/[model]

Log spending on log total expenditure across income quintiles, {r['cex_years']} survey years, year fixed effects (E;
cross-sectional, not causal; per-person version divides by household size).

{_t(c.reindex([k for k in keep if k in c.index])[['elasticity', 'se', 'budget_share', 'elasticity_per_person']], '{:.2f}')}

Use: income channel for the needs engine (Phase 10, with HCTM's SFC household income by quintile). Spending on
fees and admissions, education and eating out rises faster than income; food at home, utilities and health
less so. All {len(c)} items are in `cex_engel_elasticities.csv`.""")
    if "net" in r:
        o, rep, agg, m = r["net"], r["net_rep"], r["net_agg"], r["net_map"]
        used = m[m["used"]]
        cov = used["employment"].sum() / m["employment"].sum()
        top = o.sort_values("du_network_pp", ascending=False).head(8)[["label", "demand_change_pct", "du_network_pp", "du_complete_pp"]].set_index("label")
        grp = o.groupby("classification")[["du_network_pp", "du_complete_pp"]].mean().sort_values("du_network_pp", ascending=False)
        parts.append(f"""## 5. Occupational mobility network (del Rio-Chanona et al. 2021): replication and HCTM shock [model]

Replication of their automation-shock run with their code and data: max absolute difference in per-occupation
unemployment change {rep['max_abs_diff_u']:.1e} (long-term {rep['max_abs_diff_ltu']:.1e}); correlation {rep['corr_u']:.6f}.
**Exact replication.**

HCTM shock: v3 2030 task savings mapped to their 464 Census occupations ({_map_txt(m, cov)}),
5-year sigmoid, total labor demand held constant (their assumption: a reallocation, not a level shock).

- Aggregate unemployment: network {100*agg['network_agg']['u_0']:.2f}% -> {100*agg['network_agg']['u_2030']:.2f}%;
  complete network (no mobility frictions) {100*agg['complete_agg']['u_0']:.2f}% -> {100*agg['complete_agg']['u_2030']:.2f}%.
- Occupation demand changes range {o['demand_change_pct'].min():.1f}% to +{o['demand_change_pct'].max():.1f}%; unemployment-rate changes
  {o['du_network_pp'].min():+.2f} to {o['du_network_pp'].max():+.2f} pp with the network, ~0 without it.

Largest increases (pp):

{_t(top, '{:+.2f}')}

By group (mean pp):

{_t(grp, '{:+.2f}')}

Reading: HCTM's 2030 AI shock is small as a reallocation (a few % of demand per occupation), so aggregate
unemployment barely moves; mobility frictions concentrate it in office, management, finance and software
occupations, whose network neighbours are hit by the same shock. This is the occupation-level complement to
HCTM's SFC aggregate (which carries the demand-level effect); the two are not added.""")
    if r.get("missing"):
        parts.append("## 6. Missing inputs\n\n" + ", ".join(r["missing"]) + " (see docs/DATA_DOWNLOADS.md).")
    else:
        parts.append("## 6. Missing inputs\n\nOECD AI Papers No. 59 PDF; BEA NIPA Table 2.4.5 history; Census-SOC occupation crosswalk.")
    return "\n\n".join(parts)


def write_report(paths: Paths, r: dict) -> None:
    bt = r["bt"]
    out = paths.root / "reports" / "phase9b" / "report.md"
    auc = bt["auc"].set_index("signal")
    dom = r["domain"][["spend_2025", "p5", "median", "p95", "median_pct"]]
    txt = f"""# Phase 9b: historical backtests, Future Human Needs engine, reused published models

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

{_history_sections(r)}

## 7. Novel, renamed or hype? Phase 9 candidates

{_t(r['classes'].set_index('label'), '{:.3f}') if len(r['classes']) else 'no Phase 9 candidates found'}

Counts: {r['classes']['class'].value_counts().to_dict() if len(r['classes']) else {}}. None qualifies as 'novel': O*NET is a single
source type and no candidate yet has independent employment or demand evidence (BFS applications, OEWS codes,
job-ad series). That is the honest state, not a model failure.
"""
    out.write_text(txt)
