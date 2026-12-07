# v2 versus v3 (Phase 8)

| Area | v2 (v2-dev, fea19d1) | v3 (phase8-scientific-corrections) |
|---|---|---|
| Labor units | jobs and persons mixed | jobs, workers, hours, FTE, labor force separated (`units.py`) |
| Reference ("no AI") | BLS projection | five references + BLS track-record band; BLS embeds AI judgments |
| New work | ρ × displaced (scenario) | AI investment + new products + price-driven expansion; ρ only as a tested alternative |
| AI feasibility | one work-week milestone for all tasks | task-specific: complexity, reliability, regulation, supervision; versioned, evidence-gated |
| Economy | one good, 5 households | 20 sectors, 771 occupations, 5 pay fifths, sector prices, CES demand |
| Transfers | fixed dollars | CPI-indexed (Social Security COLA); fixed dollars kept as alternative |
| Shorter week | aggregate formula with ρ | each pay fifth's own saving |
| Diffusion evidence | survivors only | censoring and stalled technologies; slower-diffusion alternative |
| Intervals | raw (49–72% coverage) | nested split conformal (78–93%) |
| Early AI evidence | "−4% per sd" | no robust effect through 2025 (placebo, controls, bounds) |
| Uncertainty | independent parameters | copula sampling; Sobol with structural switches |
| Stress tests | none | 17 adversarial cases, 9 sign checks |

| End-2030, base, vs no-AI | v2 | v3 demand-only | v3 + reinstatement (H) |
|---|---|---|---|
| Jobs | ≈ −4.4M (−3.1%) | −9.0M (80%: −14.6 to −4.5) | −0.9M (80%: −4.1 to +1.4) |
| Unemployment | 7.2% | 10.1% | 4.8% |
| Lowest-paid fifth real income | +1.0% | +0.7% | +1.4% |

v2 results are preserved in `reports/phase3`, `reports/phase4` and on branch `v2-dev`.
