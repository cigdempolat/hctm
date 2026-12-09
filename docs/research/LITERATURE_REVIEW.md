# Literature review and methodological benchmarking (V3, before Phases 9–12)

Status: 2026-12-07. Scope: the ten studies named in the V3 brief, plus the framework papers the Future Human
Needs engine reuses. For each: mathematical framework, data, replication materials, validation, assumptions,
limitations, applicability to HCTM.

**How this was checked.** Every fact below was confirmed on the publisher's page or in the paper/repository on
the date above, unless it is marked *not verified*. "Replication: verified" means code or data were located
(and, where noted, downloaded and read). Where a source could not be opened (robots-blocked PDF, a host blocked
from this environment), the gap is stated rather than filled from memory. Paraphrases, not quotations.

Legend for applicability: **reuse** (adopt the method as is), **adapt** (adopt with documented changes),
**benchmark** (compare HCTM outputs to it), **context** (informs assumptions only).

---

## 1. World Economic Forum — *Future of Jobs Report 2027* (published 3 Dec 2026)

- **Framework.** Not a structural model. An employer survey asks which macrotrends (technology, green transition,
  demographics, geoeconomics, economic conditions) will create or displace roles in each respondent's firm over
  2027–2032; WEF then produces "modelled" net job effects per trend and job-transition pathways defined by
  similarity between declining and growing roles. The similarity method is not documented on the landing page
  (*not verified*; documented in the report's User Guide per the page).
- **Data.** Survey of 1,500+ large employers representing 24M+ workers, 28 industries, 55 economies (WEF page).
  Headline: about 217M jobs created and 128M displaced by 2032, net +89M (≈6% of current employment).
- **Replication.** No microdata. A PDF and an online Data Explorer are offered; whether the underlying responses
  are downloadable is not stated (*not verified*).
- **Validation.** None against outcomes. WEF itself frames the numbers as employer expectations, not forecasts.
  The page also notes that demographic change carries the largest modelled effect although few employers
  flagged it — evidence that respondent salience and modelled magnitude diverge.
- **Assumptions / limitations.** Large-firm sample; stated intentions; no general-equilibrium accounting; no
  error bars; earlier editions are not back-tested.
- **HCTM.** **benchmark** (direction and rough scale of churn by role family); **context** for skills lists.
  Not usable as calibration data (no outcomes, no uncertainty).

## 2. Autor, Chin, Salomons & Seegmiller — *New Frontiers: The Origins and Content of New Work, 1940–2018*
QJE 139(3):1399–1465, 2024 (doi 10.1093/qje/qjae008); NBER w30389.

- **Framework.** A task model in which automation innovations displace labor from existing tasks and
  augmentation innovations create new work (new job specialties). Empirically: new work = job titles added to
  the Census Alphabetical Index of Occupations and Industries (CAI) between editions, 1940–2018, linked to Census
  occupations; innovation exposure from text-matching patents to occupation descriptions, split into
  augmentation vs automation; shocks to occupational demand (e.g., trade, demographics) as demand-side drivers.
- **Findings.** Most of current employment is in specialties added since 1940; new work shifted from middle-paid
  production/clerical (1940–80) to high-paid professional and, secondarily, low-paid service work (1980–2018);
  augmentation innovations and demand shocks generate new work, while automation innovations and demand declines
  slow it.
- **Data.** CAI editions, Census/ACS microdata, USPTO patents, Census occupation codes.
- **Replication.** QJE policy requires a Dataverse package; an NBER data appendix exists for w30389. The specific
  Dataverse DOI was *not verified* in this review.
- **Validation.** Causal designs with lagged innovation exposure; robustness across specifications.
- **Assumptions / limitations.** A new CAI title is the unit of "new work" (titles can lag, rename or split);
  patent-to-occupation text matching; US only; ends 2018 (before generative AI).
- **HCTM.** **reuse** the concept and **benchmark** Phase 9: HCTM's O*NET-emerging-task route is a weaker
  substitute for the CAI title route (our 2015→2018 backtest finds O*NET emerging-task text uninformative,
  Phase 9b report). Action: obtain the CAI title lists (Census) for a title-based new-work series (Phase 13).
  The finding that demand shocks create new work is the empirical warrant for the Future Human Needs engine.

## 3. Acemoglu & Restrepo — *Automation and New Tasks: How Technology Displaces and Reinstates Labor*
JEP 33(2):3–30, 2019 (doi 10.1257/jep.33.2.3); NBER w25684.

- **Framework.** Tasks on a unit range; capital performs tasks below an automation threshold, labor above it;
  new tasks enter at the top. Labor demand changes decompose into a **productivity effect**, a **composition
  effect** (sector mix), a **displacement effect** (automation shifts task content against labor) and a
  **reinstatement effect** (new tasks shift it toward labor). The change in task content is identified from the
  change in industry labor shares net of the part explained by factor-price substitution (assumed elasticity).
- **Findings.** Slower US employment growth over the last three decades reflects faster displacement
  (especially in manufacturing), weaker reinstatement and slower productivity growth than before.
- **Data.** BEA industry accounts (value added, labor shares, wage bill), post-war to 2017.
- **Replication.** Verified: replication files are listed on Acemoglu's MIT data archive and attached to the AEA
  article page.
- **Validation.** Accounting decomposition (an identity given the elasticity), not a forecast.
- **Assumptions / limitations.** Elasticity of substitution between capital and labor is assumed; task content
  is a residual, so measurement error in labor shares loads onto it; aggregate, not occupation-level.
- **HCTM.** **reuse**. HCTM's reinstatement parameter ρ in the multi-sector SFC model is currently class H and
  explains 0.41 of Sobol variance (Phase 8). Action: replicate the A–R decomposition on BEA industry data through
  2025 to give ρ an empirical (E) range — the single highest-value replication for HCTM.

## 4. OECD — "AI Capability Gap" (*The OECD AI exposure measure: Mapping the OECD AI Capability Indicators to
occupations*, OECD AI Papers No. 59, 25–26 May 2026, doi 10.1787/f3da0f0a-en)

- **Naming.** No standalone "OECD AI Capability Gap Index 2026" was found; the item that matches the brief is
  this paper, which builds an "AI Capability Gap" index. It builds on the *OECD AI Capability Indicators* (2025:
  capability scales with five levels).
- **Framework (verified in the PDF, downloaded 2026-12-08).** Nine capability domains (language, social interaction,
  problem solving, creativity, metacognition/critical thinking, knowledge-learning-memory, vision, manipulation,
  robotic intelligence), each on a 1-5 scale. For occupation j and domain i: gap CG_ji = max(0, H_ji - AI_i), where
  H_ji is the level the occupation demands and AI_i the current AI level (same for all occupations). Total index
  CG_j = sum_i CG_ji x Importance_ji, with importance from a factor analysis of mapped O*NET abilities/skills
  (Table 6.2; e.g. language = oral/written comprehension and expression), normalised 0-1. Demand levels were rated
  by OECD analysts for a sample of occupations with a consensus process, then extended to all ~900 O*NET
  occupations with an LLM model average (Annexes 1-4). Higher gap = lower exposure; a reversed, normalised
  exposure index is also provided.
- **Findings.** Largest average gaps in physical domains (manipulation, robotic intelligence) and some social and
  problem-solving demands; correlation with Felten et al.'s exposure measure is 0.40 overall, positive for
  cognitive domains and negative for vision and manipulation.
- **Replication.** The paper states the full dataset (total and domain gaps, reversed index, occupational demand
  ratings) is published on OECD.AI ("Introducing the OECD AI Capability Indicators"); not yet downloaded.
- **Limitations (stated).** The composite compresses different gaps, assumes equal steps between levels, may
  double count overlapping domains; a zero gap is not adoption or substitution (cost, diffusion, regulation).
- **HCTM.** **benchmark** next: correlate HCTM 2030 task savings with the reversed OECD index once the dataset is
  downloaded; HCTM's task-capability layer lacks the physical/social domains that OECD covers.

## 5. ILO — *Generative AI and Jobs* (2025 refined index; 2026 updates)

- **2025 (Working Paper 140, with Poland's NASK, 20 May 2025).** Task-level automation potential for a sample of
  the 29,753 tasks in the Polish occupational classification: 1,640 survey respondents across ISCO-08 major
  groups gave 52,558 ratings on 2,861 tasks; compared with international expert Delphi rounds and AI-model
  predictions; scores aggregated to 6-digit occupations; four exposure gradients defined by the mean score and
  the task-level variability of each occupation. Result: one in four workers globally in an occupation with some
  exposure; 3.3% in the highest gradient (women 4.7%, men 2.4%); mean automation score 0.29 (0.30 in 2023) with
  much lower dispersion (sd 0.14 vs 0.30).
- **2026.** A research brief (17 Apr 2026) on what exposure indicators can and cannot say (they capture what AI
  could do, not what will happen); an ILO–World Bank background paper for the World Development Report 2026
  covering 135 countries (27 Mar 2026); an ASEAN brief (Jul 2026) estimating 22.9% of employment with more than
  minimal exposure and no visible disruption yet. No new global index edition was found for 2026.
- **Replication.** Interactive charts are published; downloadable occupation scores *not verified*.
- **Validation.** Triangulation (workers vs experts vs models), not outcome validation.
- **Limitations.** Exposure is potential; ISCO→SOC mapping needed for US use; partial automation can lower job
  quality without job loss (ILO's own caveat).
- **HCTM.** **benchmark** for occupation rankings (after an ISCO–SOC crosswalk); **reuse** the gradient idea
  (mean × within-occupation variability) as a robustness view of HCTM task savings.

## 6. McKinsey Global Institute — *Workforce in Motion: Skills and Pathways to Future Jobs in the United States*
(29 Sep 2026)

- **Framework.** MGI future-of-work model: technical automation potential by work activity, adoption scenarios
  to 2035, labor-demand drivers (AI value chain, broader growth, demographics), occupation-level net demand, and
  skill-based pathways from shrinking to growing occupations.
- **Findings (base).** Automation adoption could cut labor demand by about 21% of current work hours (≈36M
  jobs) by 2035 while growth creates more (≈41M per press coverage); about 11M workers (range 6–16M) in declining
  occupations may need to change occupation; office and administrative support has the highest expected
  adoption (≈80% of hours); adoption is uneven within every job family; growing jobs pay more but need more
  skills; about 76% of growing jobs cannot be done remotely and only one in seven displaced workers has a direct
  path to a growing job (both per Fortune's coverage, *secondary source*).
- **Replication.** None: proprietary model and data.
- **Validation.** None published against outcomes; earlier MGI vintages (2017: *Jobs lost, jobs gained*) are not
  back-tested in the report.
- **HCTM.** **benchmark** only (scale of hours affected, transitions per year). HCTM's Phase 8 employment-weighted
  task saving by 2030 is 3.9% of hours (task-capability layer), an order of magnitude below MGI's 2035 adoption
  figure — a gap driven by horizon (2030 vs 2035) and by MGI's adoption scenario; to be reconciled in Phase 14.

## 7. del Rio-Chanona, Mealy, Beguerisse-Díaz, Lafond & Farmer — *Occupational mobility and automation: a
data-driven network model* (J. R. Soc. Interface 18(174):20200898, 2021; arXiv 1906.04086)

- **Framework.** An occupational mobility network (nodes = occupations, edges = empirical transition
  probabilities from CPS job switches; Mealy et al. 2018) and an agent-based labor market: each occupation has
  employment, vacancies and unemployed workers; separations and vacancy openings move toward a target demand that
  shifts with an automation shock; unemployed workers apply along network edges. A deterministic mean-field
  (dynamical-system) version approximates the stochastic model and is used for most results.
- **Findings.** Reproduces the Beveridge curve (and its counter-clockwise cycle); network position strongly
  shapes occupation-specific short- and long-term unemployment — similar automation risk can mean very different
  outcomes; when low-wage occupations are more automatable, network effects raise their long-term unemployment.
- **Replication.** Verified: code and data on Zenodo (record 4453162; Python 3.8 + Julia; adjacency matrix,
  occupation variables, scripts `RunNumericalShock.py`, `RunNumericalBeveridgeCurve.py`). Zenodo is not reachable
  from this environment's shell — manual download needed.
- **Validation.** Beveridge-curve reproduction; calibration of separation/vacancy rates to US data.
- **Assumptions / limitations.** Network fixed over time; ~460 Census occupations; automation shock from external
  probabilities (Frey–Osborne) in the original; no wages or prices in the matching.
- **HCTM.** **reuse** for Phase 12 and the unemployment-duration side of Phase 10: replace HCTM's aggregate
  unemployment with network-mediated, occupation-specific unemployment, feeding HCTM's task-capability shocks into
  their target-demand equation. Do not build a new transition network.
- **Status (2026-12-07):** archive downloaded; HCTM imports their `labornet.py` unchanged and reproduces their
  automation-shock results exactly (max difference 1.4e-13); first HCTM-driven run in `reports/phase9b/`.

## 8. Nesta — *Mapping Career Causeways: Supporting workers at risk* (Kanders, Djumalieva, Sleeman, Orlik, 2020)

- **Framework (read in the code).** Occupation similarity on 1,627 ESCO occupations as a weighted sum of four
  matrices — essential-skill overlap and optional-skill overlap (both NLP-adjusted with sentence embeddings),
  work activities, and work context (O*NET, via Nesta's O*NET–ESCO crosswalk) — default weights 0.25 each
  (`codebase/configs/default_combined_similarity_params.yaml`). A transition is **viable** if combined similarity
  ≥ 0.30 (**highly viable** ≥ 0.40) and the job-zone difference ≤ 1; **desirable** if it also keeps ≥ 75% of
  earnings; **safe** if the destination is not high automation risk (`default_transition_params.yaml`).
  Upskilling analysis adds one of 100 network-central "core skills" and recounts transitions.
- **Validation.** Crowdsourced feasibility ratings of recommended transitions, used to fit a support-vector
  regression of feasibility on similarity features (`model_config.yaml`: RBF kernel; minimum predicted
  feasibility 2.5).
- **Replication.** Verified and downloaded: GitHub `nestauk/mapping-career-causeways` (MIT licence, archived
  Oct 2022; also Zenodo v2.0.0/2.0.1): code, similarity matrices, curated transitions, crowd ratings, the
  O*NET–ESCO crosswalk.
- **Assumptions / limitations.** UK/EU framing (ESCO); similarity is symmetric-ish skill overlap, not observed
  mobility; earnings from UK data; 2020 automation risk inputs.
- **HCTM.** **reuse** (MIT licence): port the combined-similarity definition, thresholds and the crowd-validated
  feasibility model to O*NET-native features for Phases 11–12; use their crosswalk for ESCO links. Compare its
  recommended transitions against del Rio-Chanona's observed-mobility network as a cross-validation.

## 9. OECD — retraining pathways and transitions from declining to thriving occupations

- **Sources.** (a) *Skills for the Digital Transition*, chapter 7 "Retraining pathways and transitions from
  declining to thriving occupations" (OECD; year *not verified*, believed 2022): builds pathways by comparing skill
  demands in online job postings between declining and high-demand occupations, with three worked examples.
  (b) *Occupational mobility, skills and training needs* (OECD, 2019; also Skills Outlook 2019 ch.): skill
  distances from cognitive skills (PIAAC) and task/knowledge content; transitions feasible with small (≤6 months),
  moderate (≤1 year) or important (≤3 years) training; **possible** transitions (reasonable upskilling, similar
  knowledge area) vs **acceptable** ones (also limited wage loss and limited skill excess). Most occupations have
  possible and acceptable transitions with ≤1 year of training; low-skilled occupations have fewer.
  (c) *Occupational transitions: the cost of moving to a "safe haven"* (OECD STI Policy Paper 61, 2019): per-person
  retraining costs.
- **Replication.** Job-postings data are proprietary (vendor); OECD code *not verified*.
- **Validation.** None against realized transitions in (a)/(b).
- **HCTM.** **adapt**: the possible/acceptable distinction and training-time bands complement Nesta's viable/
  desirable filters and give Phase 12 a cost dimension (training months, retraining cost).

## 10. BLS — Employment Projections 2025–35 and occupational AI exposure categories

- **Projections framework.** Macro model → final demand by commodity → input-output → industry output and
  employment → occupations via staffing patterns adjusted by analyst judgments (BLS EP methodology). Factors for
  occupational utilization, including AI, are documented in EP Table 1.12.
- **AI exposure categories (released with the 2025–35 projections).** Five sources — three potential-capability
  measures (Felten–Raj–Seamans; Eloundou et al. GPT-4/human ratings; Eisfeldt et al.) and two observed-usage
  measures (Anthropic's Claude usage mapped to O*NET tasks; Microsoft Copilot mapped to work activities) — each
  converted to percentile ranks (211 of 4,155 occupation-source pairs imputed); the median across the theoretical
  and across the observed sources are clustered into Low / Moderate / High / Very high. BLS states the categories
  are relative, do not separate automation from augmentation, are not employment forecasts and do not feed the
  projection numbers.
- **Replication.** Verified: data file downloaded and ingested (Phase 8). Clustering algorithm and cutoffs not
  published.
- **Validation.** BLS publishes projection track records; HCTM uses them (Phase 8 counterfactual R1 band).
- **HCTM.** **reuse** (R1 reference path, exposure categories) and **benchmark**: HCTM v3 task savings by 2030
  rank-correlate with the BLS categories at Spearman 0.875 (771 occupations; medians 0.7% Low, 2.2% Moderate,
  5.2% High, 6.9% Very high). Not independent: HCTM's exposure labels come from Eloundou et al., one of BLS's five
  sources.

---

## Framework papers reused by the Future Human Needs engine

| Paper | What HCTM reuses | Status |
|---|---|---|
| Becker (1965), *A Theory of the Allocation of Time*, Econ J 75(299) | household production: market goods and time are combined; spending in an activity moves with time spent in it (goods–time complementarity ψ) | functional form reused; ψ is an assumption range (X) |
| Aguiar, Bils, Charles & Hurst (2021), *Leisure Luxuries and the Labor Supply of Young Men*, JPE 129(2) | "leisure Engel curves": how extra free time is split across leisure activities; showed recreational computing/gaming absorbed young men's freed time | method approximated on ATUS 2003-24 (no instrument); hindcast shows little gain over proportional → stored, not promoted |
| Comin, Lashkari & Mestieri (2021), *Structural Change with Long-run Income and Price Effects*, Econometrica 89(1) | nonhomothetic CES: income effects dominate long-run sectoral reallocation | planned for income channel (Phase 10); not implemented |
| Lin (2011), *Technological Adaptation, Cities, and New Work*, REStat 93(2) | new-work measurement from new occupation titles (DOT/Census) | context for Phase 9 |
| Dedehayir & Steinert (2016), *The hype cycle model: A review and future directions*, TFSC 108 | evidence that Gartner hype-cycle shapes are not reliably observed → HCTM does not use hype-cycle curve fitting; hype is judged by missing employment/demand evidence | adopted as a design constraint |

## Sources

- WEF, The Future of Jobs Report 2027 — https://www.weforum.org/publications/the-future-of-jobs-report-2027
- Autor et al. 2024 — https://doi.org/10.1093/qje/qjae008 ; https://www.nber.org/papers/w30389
- Acemoglu & Restrepo 2019 — https://www.aeaweb.org/doi/10.1257/jep.33.2.3 ; replication list:
  https://economics.mit.edu/people/faculty/daron-acemoglu/data-archive
- OECD AI exposure measure 2026 — https://www.oecd.org/en/publications/the-oecd-ai-exposure-measure_f3da0f0a-en
- ILO WP140 — https://www.ilo.org/publications/generative-ai-and-jobs-refined-global-index-occupational-exposure ;
  2025 brief https://www.ilo.org/publications/generative-ai-and-jobs-2025-update ; Apr 2026 brief
  https://www.ilo.org/resource/news/ilo-releases-new-brief-ai-exposure-measurement ; ILO–World Bank Mar 2026
  https://ilo.org/resource/news/new-ilo%E2%80%93world-bank-paper-highlights-uneven-global-impact-generative-ai-jobs
- MGI, Workforce in motion — https://www.mckinsey.com/mgi/our-research/workforce-in-motion-skills-and-pathways-to-future-jobs-in-the-united-states ;
  Fortune coverage https://fortune.com/2026/10/03/ai-job-displacement-creation-new-careers-11-million-americans-workforce-mobility/
- del Rio-Chanona et al. 2021 — https://doi.org/10.1098/rsif.2020.0898 ; code https://zenodo.org/record/4453162
- Nesta, Mapping Career Causeways — https://github.com/nestauk/mapping-career-causeways ; report
  https://media.nesta.org.uk/documents/Mapping_Career_Causeways.pdf
- OECD retraining pathways — https://www.oecd.org/en/publications/skills-for-the-digital-transition_38c36777-en/full-report/component-9.html ;
  https://www.oecd.org/en/publications/occupational-mobility-skills-and-training-needs_30a12738-en.html
- BLS AI exposure categories — https://www.bls.gov/emp/publications/ai-exposure-categories.htm
- Comin, Lashkari & Mestieri — https://www.nber.org/papers/w21595 ; Aguiar et al. —
  https://conference.nber.org/conf_papers/f96330/f96330.pdf ; Dedehayir & Steinert —
  https://ideas.repec.org/a/eee/tefoso/v108y2016icp28-41.html
