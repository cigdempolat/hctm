"""Phase 10 runner: scenario deltas, bottlenecks, explorer, backtest, opportunity cards, report."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from hctm.config import Paths
from hctm.opportunities import backtest as BT
from hctm.opportunities import bottleneck as BN
from hctm.opportunities import data as D
from hctm.opportunities import explorer as X
from hctm.opportunities import scenarios as SC
from hctm.needs.run import SECTOR_NAMES


def run(paths: Paths, n: int = 20) -> dict:
    out = paths.root / "reports" / "phase10"
    out.mkdir(parents=True, exist_ok=True)
    proc, man = paths.raw / "processed", paths.root / "data" / "raw" / "manual"
    ind = D.industries(proc)
    draws = SC.sector_deltas(paths, n=n)
    deltas = SC.summarize(draws)
    bds, costs = D.bds_sector(proc), D.bea_costs(proc)
    exp = X.table(ind, deltas, bds, costs)
    press = BN.industry_pressure(ind, deltas)
    occ_g = D.occupation_groups(proc, man)
    labor = BN.labor_pressure(occ_g, pd.read_csv(proc / "ep_occupation.csv", dtype={"soc": str}))
    real = D.series(proc, "ep_industry_ind2025.csv", 2)
    att = None
    p9b = paths.root / "reports" / "phase9b" / "atus_hours_by_category_2003_2024.csv"
    if p9b.exists():
        att = BN.attention(ind, real, pd.read_csv(p9b, index_col=0)["leisure"])
    dist = BN.distribution(pd.read_csv(proc / "bfs_national_annual.csv"), pd.read_csv(proc / "bds_sector.csv", dtype={"sector": str}))
    intel = BN.intelligence("METR 50% task horizon doubling every 3.4 months since 2024 (reports/step3); cost per "
                            "successful task is not yet a validated trend (reports/phase2)")
    bt, bt_rows = BT.run(real, ind[ind["sector"] != "99"]["ep"])
    needs = paths.root / "reports" / "phase9b" / "domain_demand_2030.csv"
    cat = yaml.safe_load(open(paths.root / "data" / "catalog" / "human_needs.yaml"))
    dom = pd.read_csv(needs, index_col=0) if needs.exists() else None
    draws.to_csv(out / "scenario_sector_draws_2030.csv", index=False)
    deltas.to_csv(out / "scenario_sector_summary_2030.csv")
    exp.to_csv(out / "opportunity_explorer.csv", index=False)
    pd.concat([press, labor]).to_csv(out / "bottlenecks_measured.csv", index=False)
    other = [x for x in (att, dist, intel) if x] + [{"resource": k, "status": "unvalidated - no data", "would_measure_with": v}
                                                    for k, v in BN.UNVALIDATED.items()]
    (out / "bottlenecks_other.json").write_text(json.dumps(other, indent=2, default=float))
    bt.to_csv(out / "backtest_growth_signals.csv", index=False)
    cards = write_cards(out, exp, press, dom, cat)
    return {"ind": ind, "deltas": deltas, "exp": exp, "press": press, "labor": labor, "other": other, "bt": bt,
            "cards": cards, "n": n}


def write_cards(out: Path, exp: pd.DataFrame, press: pd.DataFrame, dom, cat: dict, k: int = 12) -> list[str]:
    d = out / "cards"
    d.mkdir(exist_ok=True)
    for old in d.glob("*.md"):
        old.unlink()
    names = []
    res_sec = {s: r for r, (_, s) in BN.RESOURCES.items()}
    for _, r in exp.head(k).iterrows():
        links = [n for n, v in cat["domains"].items() if r["sector"] in v["sectors"]]
        need_txt = ", ".join(f"{n} ({dom.loc[n, 'median']:+,.0f} $M)" if dom is not None and n in dom.index else n for n in links) or "none mapped"
        bn = press[press["resource"] == res_sec.get(r["sector"], "")]
        bn_txt = "; ".join(f"{x['case']}: pressure {x['pressure']:.2f}" for _, x in bn.iterrows()) or "no measured bottleneck in this sector"
        slug = f"ep{int(r['ep']):03d}"
        txt = f"""# {r['title']} (EP industry {int(r['ep'])}, NAICS {r['naics']})

Generated from `opportunity_explorer.csv`. Tags: [data] observed, [L] official projection, [model] HCTM conditional
simulation. This card makes **no revenue, margin or profit forecast** for any business.

| Item | Value | Tag |
|---|---|---|
| Sector | {SECTOR_NAMES.get(r['sector'], r['sector'])} | |
| 2025 output | ${r['output_2025_musd']/1e3:,.1f} bn | [data] |
| Real growth 2015-25 / BLS 2025-35 | {100*r['real_cagr_2015_2025']:.1f}% / {100*r['bls_real_cagr_2025_35']:.1f}% per year | [data] / [L] |
| HCTM AI delta 2030, sector (median, p10-p90) | {r['ai_delta_median_pct']:+.1f}% ({r['ai_delta_p10_pct']:+.1f} to {r['ai_delta_p90_pct']:+.1f}) | [model] |
| Share of HCTM draws with growth | {100*r['share_draws_positive']:.0f}% | [model] |
| Jobs per $M output | {r['jobs_per_musd']:.1f} | [data] |
| Sector margin proxy (GOS/output) / capital share of VA | {100*r['margin_proxy']:.0f}% / {100*r['capital_share_va']:.0f}% | [data] proxy |
| Sector churn (entry + exit, 2019-23) / net estab. growth | {r['churn']:.1f}% / {100*r['estab_cagr']:+.1f}% per year | [data] |
| Price trend 2015-25 | {100*r['price_cagr_2015_2025']:+.1f}% per year | [data] |
| Profile | {r['profile']} | [model] |
| Linked household need domains (Phase 9b 2030 median demand change) | {need_txt} | [model] |
| Bottlenecks | {bn_txt} | [model] |

Attractiveness rank score {r['attractiveness']:.2f} (equal-weight percentile ranks; descriptive, not a probability).
Not estimated: firm-level revenue, margins, customer acquisition cost, regulatory approval time, capital needs.
"""
        (d / f"{slug}.md").write_text(txt)
        names.append(slug)
    return names


def _t(df, fmt="{:.2f}"):
    cols = [str(c) for c in df.columns]
    L = ["| | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for i, r in df.iterrows():
        L.append(f"| {i} | " + " | ".join(fmt.format(v) if isinstance(v, (int, float, np.floating)) and not pd.isna(v) else str(v) for v in r) + " |")
    return "\n".join(L)


def write_report(paths: Paths, r: dict) -> None:
    out = paths.root / "reports" / "phase10" / "report.md"
    d = r["deltas"].rename(index=SECTOR_NAMES)
    e = r["exp"]
    top = e.head(15).set_index("title")[["sector", "output_2025_musd", "bls_real_cagr_2025_35", "ai_delta_median_pct",
                                          "share_draws_positive", "margin_proxy", "churn", "attractiveness", "profile"]]
    top["output_2025_musd"] = (top["output_2025_musd"] / 1e3).round(1)
    top["bls_real_cagr_2025_35"] = (100 * top["bls_real_cagr_2025_35"]).round(2)
    top["margin_proxy"] = (100 * top["margin_proxy"]).round(0)
    top = top.rename(columns={"output_2025_musd": "output_2025_bn", "bls_real_cagr_2025_35": "bls_growth_pct"})
    prof = e["profile"].value_counts()
    p = pd.concat([r["press"], r["labor"]]).set_index(["resource", "case"])[["required_cagr", "capacity_cagr_p90", "pressure"]].copy()
    p[["required_cagr", "capacity_cagr_p90"]] *= 100
    oth = r["other"]
    att = next((x for x in oth if x["resource"] == "attention"), None)
    dist = next((x for x in oth if x["resource"].startswith("distribution")), None)
    bt = r["bt"].set_index("signal")
    txt = f"""# Phase 10: emerging industry and business opportunity engine

Generated from saved outputs in `reports/phase10/`. Tags: [data] observed, [L] official projection, [model] HCTM
conditional simulation, [assumption]. New industry formation is modeled independently of job destruction: demand
comes from AI investment, price and income effects in the multi-sector SFC model (Phase 8.3), household needs
(Phase 9b) and BLS projections - never as a share of displaced jobs.

## 1. HCTM AI delta by sector, 2030 (real output vs no-AI run) [model]

3 scenarios x 2 mechanisms (demand-only; reinstatement rho ~ U(0.3, 0.8), H) x {r['n']} draws.

{_t(d[['ai_delta_median_pct', 'ai_delta_p10_pct', 'ai_delta_p90_pct', 'share_draws_positive', 'slow_demand_only', 'fast_reinstatement']])}

Every sector except real estate grows in most draws: AI lowers prices, raising real demand, and AI investment
pulls construction, manufacturing and information. Utilities, retail and food services turn negative in the slow,
demand-only cases. These are output effects; the jobs effect is negative in most sectors (Phase 8).

## 2. Scarcity and bottlenecks [data]/[L]/[model]

Pressure = required real growth (BLS 2025-35 + HCTM AI delta) / supply capacity (90th-percentile rolling 10-year
real output CAGR of the supplying industries, 1997-2025). Labor: BLS 2025-35 projected employment growth / OEWS
2019-25 realized growth.

{_t(p)}

- Attention: real output of content and recreation industries grew {100*att['content_real_output_cagr']:.1f}% a year
  (2003-24) while leisure hours changed {100*att['leisure_hours_cagr']:+.2f}% a year: {att['content_per_leisure_hour_x']:.2f}x more real
  content per leisure hour. Attention is the fixed factor. [data]
- Distribution / customer access: business applications per existing establishment went from
  {dist['applications_per_estab_first']:.3f} to {dist['applications_per_estab_last']:.3f} ({dist['years']}, {dist['change_x']:.2f}x): more entrants competing for
  the same customers. [data]
- Intelligence: abundant ({next(x for x in oth if x['resource'].startswith('intelligence'))['note']}).
- Trust, land, regulation: **unvalidated** (no data in the repository); sources listed in `bottlenecks_other.json`.

Reading: electric power is the clear bottleneck - BLS already projects it to grow faster than its best decades since
1997, and the AI delta adds more (pressure {_pr(p, 'energy')}). Construction stays within its record unless the AI
delta is at its high end; compute grows fast but well within its own record. Healthcare support and trades labor are projected to
grow, but slower than in 2019-25, so labor pressure there is below 1 on this measure - the projection, not the
measure, may be the weak link.

## 3. Opportunity explorer: attractiveness vs profitability profile [data]/[L]/[model]

{len(e)} market industries. Attractiveness = equal-weight percentile ranks of size, BLS growth, long-run growth
1997-2025, HCTM AI delta and robustness (descriptive, not a probability). Profitability is shown separately through sector proxies and is
**not** forecast. Profiles: {prof.to_dict()}.

Top 15 by attractiveness:

{_t(top)}

Opportunity cards (no revenue or margin estimates): `reports/phase10/cards/` ({len(r['cards'])} industries).

### Complementary demand and household needs

Sectors pulled by AI even without the reinstatement hypothesis (base scenario, demand-only median > 0):
{", ".join(f"{SECTOR_NAMES.get(k, k)} ({v:+.1f}%)" for k, v in r['deltas']['base_demand_only'].sort_values(ascending=False).items() if v > 0.5)}.
These are complements: AI investment (data centers, equipment, software) and lower prices raise their real demand.
Household-need domains with growing 2030 demand (Phase 9b, median): {_needs(paths)}.
Technology-enabled activity signals from Phase 9 (e.g. drone operations) are candidates, not markets: none yet has
independent employment or demand evidence (Phase 9b classifier).

Within a sector, industries share the sector's HCTM delta and profitability proxies, so rankings within a sector
are driven by size and growth.

## 4. Backtest of the growth signal (as of 2015 -> realized 2015-25) [data]

{_t(bt[['spearman', 'mae_pp', 'top_quintile_precision']])}

{_bt_reading(bt)}

## 5. Limitations

- Sector-level HCTM deltas are applied to all industries in a sector; BLS projections are industry-level.
- Profitability proxies are sector averages (GOS includes proprietors' income and capital consumption); no capital
  stock, customer acquisition, regulatory or firm-level data.
- Trust, land and regulation are unmeasured; bottleneck capacity is a historical analogy, not a supply model.
- BLS projections embed BLS's own AI assumptions; adding the HCTM delta may double count part of them.
- The backtest uses the 2025 data vintage (revised history), not real-time 2015 data.
"""
    out.write_text(txt)


def _needs(paths) -> str:
    f = paths.root / "reports" / "phase9b" / "domain_demand_2030.csv"
    if not f.exists():
        return "not available"
    d = pd.read_csv(f, index_col=0)["median"]
    return ", ".join(f"{k} ({v/1e3:+.1f} $bn)" for k, v in d.sort_values(ascending=False).items() if v > 0)


def _pr(p, res):
    v = p.loc[res, "pressure"]
    return f"{v.min():.2f}-{v.max():.2f}"


def _bt_reading(bt: pd.DataFrame) -> str:
    best = bt["spearman"].idxmax()
    mae_best = bt["mae_pp"].idxmin()
    return (f"Best rank signal: {best} (Spearman {bt.loc[best, 'spearman']:.2f}); lowest error: {mae_best} "
            f"({bt.loc[mae_best, 'mae_pp']:.2f} pp). Past growth carries some information about which industries grow next, "
            f"but errors are large relative to typical growth rates - the explorer's growth inputs are rankings, not forecasts.")
