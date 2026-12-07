# Methodology comparison: HCTM versus the benchmark literature

Companion to `LITERATURE_REVIEW.md` (2026-12-07). Purpose: decide what HCTM reuses, where it benchmarks, and which
of its contributions are original, incremental or replications. Rule applied: no novelty is claimed without
literature evidence; where this review's search was limited, the claim is downgraded, not upgraded.

## 1. Side-by-side

| Study | Question | Unit | Core method | Uncertainty | Outcome validation | Replication |
|---|---|---|---|---|---|---|
| WEF FoJ 2027 | expected churn 2027–32 | role, global | employer survey + modelled trend effects | none | none | no microdata |
| Autor et al. 2024 | where new work comes from | CAI title / Census occ. | task model; new titles; patent exposure; lagged shocks | SEs | causal designs, 1940–2018 | QJE package (DOI not verified) |
| Acemoglu–Restrepo 2019 | displacement vs reinstatement | industry, US | task-content decomposition of labor demand | none (identity) | accounting identity | verified (MIT, AEA) |
| OECD AI exposure 2026 | potential exposure, 5–10 yrs | occupation | capability-gap mapping, 9 domains | not verified | not verified | not verified |
| ILO WP140 2025 | GenAI exposure | ISCO 6-digit | worker survey + Delphi + LLM ratings, 4 gradients | gradient by task variance | triangulation only | charts; scores not verified |
| MGI 2026 | hours automated, transitions to 2035 | US occupation | technical potential × adoption scenarios + demand drivers | scenario range | none | proprietary |
| del Rio-Chanona 2021 | unemployment under automation | ~460 occupations | mobility network + ABM / mean field | stochastic runs | Beveridge curve | verified (Zenodo) |
| Nesta MCC 2020 | viable/safe transitions | 1,627 ESCO occ. | 4-part skill/activity/context similarity + filters | – | crowd feasibility ratings + SVR | verified, MIT |
| OECD retraining | transitions, training time | occupation | skill distance; possible vs acceptable | – | none | job-ad data proprietary |
| BLS EP 2025–35 | employment 2035 | SOC | macro → IO → staffing, judgment | track record | published track record | public data |
| **HCTM v3** | AI/robotics effects on adoption, work, economy, life to 2030; new work and needs | SOC, BEA sector, household | task capability (METR horizons × O*NET/Eloundou), multi-sector SFC + IO, diffusion with censoring, event study, conformal intervals, text engine, needs engine | copula + Sobol, conformal, scenario ranges | backtests (diffusion, BLS track record, 2015→2018 SOC), placebo | open repo |

## 2. Reuse decisions (do not reinvent)

| Need in HCTM | Decision | Source reused | Phase |
|---|---|---|---|
| Occupation similarity for transitions | **reuse** combined similarity (0.25 × essential skills, optional skills, work activities, work context), thresholds viable ≥ 0.30 / highly viable ≥ 0.40, job-zone gap ≤ 1, earnings ≥ 75%, crowd-validated feasibility model | Nesta MCC (MIT) | 11–12 |
| Career transition network and unemployment dynamics | **reuse** the occupational mobility network and mean-field labor-market model; feed HCTM task-capability shocks as target-demand changes — done: exact replication + first HCTM run | del Rio-Chanona et al. (Zenodo) | 9b (done), 10, 12 |
| Training time and cost of a transition | **adapt** possible/acceptable distinction, 6/12/36-month training bands, per-person cost | OECD 2019; STI paper 61 | 12 |
| Reinstatement / new tasks parameter ρ | **replicate** the displacement/reinstatement decomposition on BEA industry data to 2025; turn ρ from H to E | Acemoglu–Restrepo 2019 | 10 (first task) |
| New-work measurement | **adopt** the title-based definition (new CAI titles) as the primary series; keep O*NET emerging tasks as a secondary, unvalidated signal | Autor et al. 2024; Lin 2011 | 13 |
| Exposure benchmark | **benchmark** HCTM task savings against BLS categories (done), ILO gradients and OECD capability gap (after downloads) | BLS, ILO, OECD | 14 |
| Household time → spending | **reuse** Becker household production and leisure Engel curves (Aguiar et al.) | Becker 1965; Aguiar et al. 2021 | 9b (done, partly unvalidated) |
| Hype detection | **do not** fit hype-cycle curves (weak empirical support); gate on employment/demand evidence | Dedehayir & Steinert 2016 | 9b (done) |

## 3. Benchmarks run now

1. **HCTM task savings vs BLS AI exposure categories** (771 occupations). Spearman 0.875; median 2030 hours saved
   0.7% (Low), 2.2% (Moderate), 5.2% (High), 6.9% (Very high). Convergent, but partly mechanical: HCTM uses the
   Eloundou et al. labels, which are one of BLS's five inputs.
2. **Scale vs MGI.** HCTM employment-weighted saving by 2030: 3.9% of hours (task-capability layer, Phase 8)
   vs MGI's 21% of hours by 2035 (base adoption). Not reconciled: horizon, adoption definition and MGI's
   proprietary scenario differ. Phase 14 will align horizons before any conclusion.
3. **del Rio-Chanona replication.** Their published automation-shock results reproduced exactly with their code
   (max difference 1.4e-13). Driven by HCTM's 2030 shock, network frictions move occupation unemployment by
   -0.4 to +0.5 pp while the aggregate barely moves (reallocation-only shock).
4. **Leisure Engel curves (Aguiar et al. method) on ATUS.** Out-of-sample 2003-07 -> 2015-19: little or no gain
   over proportional or no-change rules; technology-driven composition shifts dominate.
5. **Emergence signals vs history** (Phase 9b). O*NET 20.1 emerging-task text does not anticipate the 2018 SOC
   restructuring (AUC ≈ 0.5); simple baselines do better (CV AUC 0.79). Consistent with Autor et al.'s choice of
   title lists over task text.

## 4. Originality classification of HCTM contributions

Definitions: **replication** = an established method re-implemented and applied; **incremental** = a recognised
method extended, combined or applied to a new setting; **original** = no prior instance found *and* supported by
a literature search adequate to the claim. This review's search was targeted (the ten studies plus framework
papers), not exhaustive, so nothing is classified original.

| HCTM component | Class | Closest prior work | Note |
|---|---|---|---|
| Counterfactual reference paths (BLS published, named-AI neutralised, fixed structure, share trends) | replication / incremental | BLS EP; standard counterfactual practice | track-record band is BLS's own |
| Censoring-aware diffusion (KM, Aalen–Johansen, Weibull AFT) | replication | survival analysis (standard) | applied to technology adoption series |
| Conformal prediction intervals (nested rolling origin, Mondrian, scaled) | replication | split conformal (Vovk; Lei et al.) | |
| Event study with Rambachan–Roth bounds | replication | Rambachan & Roth (2023) | |
| Task-capability feasibility from METR time horizons × task length × required reliability | incremental | Eloundou et al. exposure; OECD capability gap; METR horizons | combination not seen in the ten studies; not claimed original without a wider search |
| Multi-sector SFC + input-output with AI channels | incremental | Godley–Lavoie SFC; Leontief IO; Acemoglu–Restrepo tasks | reinstatement ρ to be estimated (see §2) |
| Structural Sobol with Gaussian copula and model switches | replication | Saltelli/Jansen Sobol; copula sampling | |
| Emerging Occupation Engine (O*NET emerging tasks, LSA novelty, bursts, clusters) | incremental — **not validated** | Autor et al. 2024; Lin 2011 | backtest negative; descriptive ranking only |
| 2015→2018 backtest of O*NET emerging tasks against SOC restructuring | incremental | – | no prior instance found in this targeted review; small sample (37 events) |
| Future Human Needs engine (ATUS time → PCE → IO → jobs) | incremental — **unvalidated** | Becker 1965; Aguiar et al. 2021; Leontief | integration of standard pieces |
| Novel / renamed / hype rules | incremental | Dedehayir & Steinert 2016; SOC "type of change" coding | rule-based, thresholds documented |
| Corrected jobs-per-output for public/private sector mismatch (61/62) | replication (data hygiene) | BEA vs OEWS scope notes | defect fix |

## 5. What HCTM does that the benchmarks do not (descriptive, not a novelty claim)

- Open code and data with every parameter classed O/E/L/X/S/H and a provenance registry (MGI, WEF: closed).
- Accounting-consistent macro closure (SFC identities) around occupation-level task effects (exposure indices
  stop at the occupation; BLS EP uses judgment rather than a closed SFC model).
- Calibrated, back-tested uncertainty (WEF and ILO publish point estimates or gradients).
- Negative findings kept (e.g., no robust AI employment effect through 2025; O*NET text does not predict SOC
  restructuring).

## 6. Gaps and downloads needed

- OECD AI Papers No. 59 PDF (formula, occupation scores).
- Census 2010 occupation code list with SOC equivalents (replaces title matching for the network model).
- ILO WP140 occupation-level scores (if published) and an ISCO-08 ↔ SOC 2018 crosswalk.
- Census Alphabetical Index title lists (2010, 2018 editions) for title-based new work.
- BEA PCE by type of product (NIPA Table 2.4.5) history: to test the goods-time complementarity channel against
  ATUS 2003-24 (now on hand).
