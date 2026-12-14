# Phase 23 insight engine

Every number in the insights below is a Fact read from a saved output (see `insight_audit.json`). Statements are tagged [model] or [assumption].

- Insights: 10; statements: 88; traced numbers: 154; traceability problems on re-read: 0.
- Change points (31 series, one mean shift each, AR(1) null, Benjamini-Hochberg at 10 percent): 8 significant.
- Detector check on synthetic AR(1) series of length 22: false-positive rate 0.12 at a nominal 5 percent (approximately nominal; replicate noise is large), power 0.54 for a 2.0 sd shift. Power is modest for short series, so absence of a break is not evidence of none; results remain exploratory; breaks at 2020 coincide with the pandemic and are not attributed to AI.

Retrieval is a TF-IDF index over provenance cards and validation-log rows; a smoke test only, not validation of insight quality.

## Employment under AI by 2030 and 2035 (conditional simulation, not a prediction)

**what is changing**
- [model] In 2030 the base scenario with new tasks gives a net jobs change of -1.4 million relative to no AI; without new tasks it is -7.2 million.

**why**
- [model] Displacement alone is -8.4 million in the base scenario for 2030; the new-tasks channel adds +4.7 million.

**when**
- [model] By 2035 the base total is -3.8 million with new tasks, so the effect continues beyond 2030.

**who benefits**
- [model] Product-demand and new-activity channels add +0.6 and +1.0 million jobs in the base 2030 case.

**who is vulnerable**
- [model] Occupations most exposed are listed in the occupation insight; at the aggregate level the slow-to-fast spread in 2030 with new tasks is 2.7 million jobs.

**opportunities**
- [assumption] See the opportunity table: records are unscored hypotheses; market size is unknown.

**what people should do**
- [model] Treat the range between scenarios, not a single number, as the planning input: the 2030 unemployment rate is 5.57 percent in the slow scenario and 3.77 percent in the fast scenario (with new tasks).

**what could invalidate it**
- [model] The reinstatement assumption alone moves the 2030 base total by +5.8 million jobs (with versus without new tasks).
- [assumption] Macro projections are unvalidated against realised outcomes; aggregates are conditional simulations.

**evidence**
- reports/phase16/decomposition_aggregate.csv (exists: True)
- reports/phase8/structural_sobol_unemployment_rate.csv (exists: True)

## Occupations most and least affected by AI (2030, pooled scenarios, with new tasks; larger occupations only)

**what is changing**
- [assumption] Task-level exposure to AI changes demand for specific occupations relative to a no-AI baseline.

**why**
- [model] Court, Municipal, and License Clerks: main driver is displacement.
- [model] Tax Examiners and Collectors, and Revenue Agents: main driver is displacement.
- [model] Eligibility Interviewers, Government Programs: main driver is displacement.

**when**
- [assumption] Horizon: 2030 (2035 available in the same file).

**who benefits**
- [model] Roofers: +1.9 percent versus no AI in 2030; its own 2030 job change ranges from +0.7 to +8.0 percent (lower to upper percentile).
- [model] Extruding, Forming, Pressing, and Compacting Machine Setters, Operators, and Tenders: +1.8 percent versus no AI in 2030; its own 2030 job change ranges from -0.7 to +5.8 percent (lower to upper percentile).
- [model] Painters, Construction and Maintenance: +1.8 percent versus no AI in 2030; its own 2030 job change ranges from +1.4 to +7.9 percent (lower to upper percentile).

**who is vulnerable**
- [model] Court, Municipal, and License Clerks: -2.9 percent versus no AI in 2030; its own 2030 job change ranges from -6.5 to +0.5 percent (lower to upper percentile).
- [model] Tax Examiners and Collectors, and Revenue Agents: -2.9 percent versus no AI in 2030; its own 2030 job change ranges from -6.6 to +0.2 percent (lower to upper percentile).
- [model] Eligibility Interviewers, Government Programs: -2.9 percent versus no AI in 2030; its own 2030 job change ranges from -8.9 to -2.0 percent (lower to upper percentile).

**opportunities**
- [assumption] Roles that gain relative to no AI are candidates for pathways; see career insights.

**what people should do**
- [assumption] People in the vulnerable occupations should compare adjacent pathways under all three scenarios (career pathway analysis).

**what could invalidate it**
- [assumption] Occupation-level outlook has no outcome validation; the intervals reflect parameter uncertainty only.

**evidence**
- reports/phase16/occupation_outlook.csv (exists: True)

## Resource bottlenecks that could limit AI-driven growth

**what is changing**
- [model] Required growth in energy is 2.99 percent a year versus 2.01 percent of measured capacity at the upper-percentile historical rate.
- [model] Required growth in energy is 3.35 percent a year versus 2.01 percent of measured capacity at the upper-percentile historical rate.

**why**
- [assumption] Pressure is required growth divided by the upper-percentile historical capacity growth; values above one mean binding.

**when**
- [assumption] Applies to the 2025 to 2030 projection window.

**who benefits**
- [assumption] Providers of the constrained resource gain pricing power; this is not modelled.

**who is vulnerable**
- [assumption] Sectors depending on constrained resources face slower growth.

**opportunities**
- [assumption] Efficiency and alternative supply in the binding resource are candidate opportunities (unscored).

**what people should do**
- [assumption] Check whether the binding resource affects your sector before relying on high-growth scenarios.

**what could invalidate it**
- [assumption] Capacity is extrapolated from 2015 to 2025 history; supply shocks or new technology could break it.

**evidence**
- reports/phase10/bottlenecks_measured.csv (exists: True)
- reports/phase16/infrastructure_constrained.csv (exists: True)

## Daily life in 2030 (time use, conditional on scenarios)

**what is changing**
- [model] Employment-group shares shift with scenario unemployment; unemployed share is 0.034 in the base 2030 case.

**why**
- [assumption] Group-level ATUS time use is reweighted by scenario shares (composition effect only).

**when**
- [assumption] 2030 only; 2035 technology time savings are not modelled.

**who benefits**
- [model] Observed association: unemployed people report more leisure minutes (356) than full-time workers (239) per day, not a causal benefit.

**who is vulnerable**
- [model] Unemployed people have fewer work minutes (31) than full-time workers (365) per day.

**opportunities**
- [assumption] Not modelled.

**what people should do**
- [assumption] Use for scenario thinking only; the composition model did not beat a last-value baseline in hindcast.

**what could invalidate it**
- [assumption] ATUS hindcast gain over last value was negative; self-employed people are unavailable in the data.

**evidence**
- reports/phase22/life_days_scenarios.csv (exists: True)
- reports/phase22/hindcast_atus_2019_2023.csv (exists: True)

## Career insight for example profile: accountant

**what is changing**
- [assumption] Demand for the current occupation differs by scenario (occupational demand model).

**why**
- [model] It ranks at the 98% level (share of feasible options at or below it) on wage and 88% on demand.

**when**
- [assumption] Demand shown for 2030.

**who benefits**
- [model] Lowest-regret move: Computer and Information Systems Managers (adjacent); wage ratio 2.08, worst-scenario demand +3.7 percent, feasibility 0.97, education gap 0.0 years.

**who is vulnerable**
- [model] Staying in Accountants and Auditors: worst-scenario 2030 demand change is -3.3 percent; label: not stable: declining in at least one scenario.

**opportunities**
- [model] Lowest-regret move: Computer and Information Systems Managers (adjacent); wage ratio 2.08, worst-scenario demand +3.7 percent, feasibility 0.97, education gap 0.0 years.

**what people should do**
- [assumption] Compare the lowest-regret move with staying; check the learning plan (ESCO prerequisites, no durations).

**what could invalidate it**
- [assumption] Feasibility is Census-level; outcomes after a move are not validated; profile is a worked example.

**evidence**
- reports/phase21/pathways_examples.csv (exists: True)
- reports/phase21/feasibility_backtest.csv (exists: True)

## Career insight for example profile: data_scientist

**what is changing**
- [assumption] Demand for the current occupation differs by scenario (occupational demand model).

**why**
- [model] It ranks at the 97% level (share of feasible options at or below it) on wage and 86% on demand.

**when**
- [assumption] Demand shown for 2030.

**who benefits**
- [model] Lowest-regret move: Computer and Information Systems Managers (multi_step); wage ratio 1.44, worst-scenario demand +3.7 percent, feasibility 0.95, education gap 0.0 years.

**who is vulnerable**
- [model] Staying in Data Scientists: worst-scenario 2030 demand change is +12.4 percent; label: stable or growing.

**opportunities**
- [model] Lowest-regret move: Computer and Information Systems Managers (multi_step); wage ratio 1.44, worst-scenario demand +3.7 percent, feasibility 0.95, education gap 0.0 years.

**what people should do**
- [assumption] Compare the lowest-regret move with staying; check the learning plan (ESCO prerequisites, no durations).

**what could invalidate it**
- [assumption] Feasibility is Census-level; outcomes after a move are not validated; profile is a worked example.

**evidence**
- reports/phase21/pathways_examples.csv (exists: True)
- reports/phase21/feasibility_backtest.csv (exists: True)

## Career insight for example profile: data_scientist_income_first

**what is changing**
- [assumption] Demand for the current occupation differs by scenario (occupational demand model).

**why**
- [model] It ranks at the 97% level (share of feasible options at or below it) on wage and 86% on demand.

**when**
- [assumption] Demand shown for 2030.

**who benefits**
- [model] Lowest-regret move: Computer and Information Systems Managers (multi_step); wage ratio 1.44, worst-scenario demand +3.7 percent, feasibility 0.95, education gap 0.0 years.

**who is vulnerable**
- [model] Staying in Data Scientists: worst-scenario 2030 demand change is +12.4 percent; label: stable or growing.

**opportunities**
- [model] Lowest-regret move: Computer and Information Systems Managers (multi_step); wage ratio 1.44, worst-scenario demand +3.7 percent, feasibility 0.95, education gap 0.0 years.

**what people should do**
- [assumption] Compare the lowest-regret move with staying; check the learning plan (ESCO prerequisites, no durations).

**what could invalidate it**
- [assumption] Feasibility is Census-level; outcomes after a move are not validated; profile is a worked example.

**evidence**
- reports/phase21/pathways_examples.csv (exists: True)
- reports/phase21/feasibility_backtest.csv (exists: True)

## Career insight for example profile: secretary

**what is changing**
- [assumption] Demand for the current occupation differs by scenario (occupational demand model).

**why**
- [model] It ranks at the 17% level (share of feasible options at or below it) on wage and 95% on demand.

**when**
- [assumption] Demand shown for 2030.

**who benefits**
- [model] Lowest-regret move: Medical Secretaries and Administrative Assistants (adjacent); wage ratio 0.97, worst-scenario demand +7.3 percent, feasibility 1.00, education gap 0.0 years.

**who is vulnerable**
- [model] Staying in Secretaries and Administrative Assistants, Except Legal, Medical, and Executive: worst-scenario 2030 demand change is -7.5 percent; label: not stable: declining in at least one scenario.

**opportunities**
- [model] Lowest-regret move: Medical Secretaries and Administrative Assistants (adjacent); wage ratio 0.97, worst-scenario demand +7.3 percent, feasibility 1.00, education gap 0.0 years.

**what people should do**
- [assumption] Compare the lowest-regret move with staying; check the learning plan (ESCO prerequisites, no durations).

**what could invalidate it**
- [assumption] Feasibility is Census-level; outcomes after a move are not validated; profile is a worked example.

**evidence**
- reports/phase21/pathways_examples.csv (exists: True)
- reports/phase21/feasibility_backtest.csv (exists: True)

## Career insight for example profile: software_developer

**what is changing**
- [assumption] Demand for the current occupation differs by scenario (occupational demand model).

**why**
- [model] It ranks at the 95% level (share of feasible options at or below it) on wage and 91% on demand.

**when**
- [assumption] Demand shown for 2030.

**who benefits**
- [model] Lowest-regret move: Computer and Information Systems Managers (adjacent); wage ratio 1.28, worst-scenario demand +3.7 percent, feasibility 0.96, education gap 0.0 years.

**who is vulnerable**
- [model] Staying in Software Developers: worst-scenario 2030 demand change is -1.1 percent; label: stable or growing.

**opportunities**
- [model] Lowest-regret move: Computer and Information Systems Managers (adjacent); wage ratio 1.28, worst-scenario demand +3.7 percent, feasibility 0.96, education gap 0.0 years.

**what people should do**
- [assumption] Compare the lowest-regret move with staying; check the learning plan (ESCO prerequisites, no durations).

**what could invalidate it**
- [assumption] Feasibility is Census-level; outcomes after a move are not validated; profile is a worked example.

**evidence**
- reports/phase21/pathways_examples.csv (exists: True)
- reports/phase21/feasibility_backtest.csv (exists: True)

## Career insight for example profile: warehouse_laborer

**what is changing**
- [assumption] Demand for the current occupation differs by scenario (occupational demand model).

**why**
- [model] It ranks at the 89% level (share of feasible options at or below it) on wage and 87% on demand.

**when**
- [assumption] Demand shown for 2030.

**who benefits**
- [model] Lowest-regret move: Operating Engineers and Other Construction Equipment Operators (multi_step); wage ratio 1.47, worst-scenario demand +2.2 percent, feasibility 0.98, education gap 0.0 years.

**who is vulnerable**
- [model] Staying in Laborers and Freight, Stock, and Material Movers, Hand: worst-scenario 2030 demand change is -5.2 percent; label: not stable: declining in at least one scenario.

**opportunities**
- [model] Lowest-regret move: Operating Engineers and Other Construction Equipment Operators (multi_step); wage ratio 1.47, worst-scenario demand +2.2 percent, feasibility 0.98, education gap 0.0 years.

**what people should do**
- [assumption] Compare the lowest-regret move with staying; check the learning plan (ESCO prerequisites, no durations).

**what could invalidate it**
- [assumption] Feasibility is Census-level; outcomes after a move are not validated; profile is a worked example.

**evidence**
- reports/phase21/pathways_examples.csv (exists: True)
- reports/phase21/feasibility_backtest.csv (exists: True)
