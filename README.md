# HCTM: Human Civilization Transition Model

> **V4 in progress (branch `v4-future-intelligence`).** Current results: `reports/phase16/report.md` (unified
> occupational model) and `reports/phase15/report.md`; audit and plan in `docs/v4/`. Results quoted further down
> this README from v1/v2 are superseded.


[![tests](https://github.com/cigdempolat/hctm/actions/workflows/tests.yml/badge.svg)](https://github.com/cigdempolat/hctm/actions/workflows/tests.yml)

A data-driven research model that learns from past technological revolutions, tracks today's AI and
robotics developments, and simulates possible futures for 2026–2035: jobs, incomes, prices and policy.

> **Central question:** when intelligence and labor become abundant, what stays scarce,
> who captures the value, and how does society reorganize around it?

**Start here:** the working paper [*The Future of Work and Human Civilization*](docs/WORKING_PAPER.md)
(Dec 2026) explains the project's objectives, the research it builds on and its preliminary findings.
Detailed literature review: [docs/research/LITERATURE_REVIEW.md](docs/research/LITERATURE_REVIEW.md).

Everything here is a set of **scenario estimates with uncertainty ranges**, not predictions. Each
step's assumptions are listed in its report and in `data/catalog/*.yaml`.

## v2 status (branch `v2-dev`)

v1 is preserved as tag `v1.0`. v2 is a methodology upgrade following an audit
([docs/audit/AUDIT_v1.md](docs/audit/AUDIT_v1.md)): integrity fixes, a validated growth-model ensemble for AI capability,
a hierarchical Bayesian adoption model, leakage-free backtests and scenario-conditional reporting
([reports/phase2/report.md](reports/phase2/report.md)). Parameter provenance: [docs/parameter_registry.csv](docs/parameter_registry.csv).
The key findings table below is v1 and is being revised as v2 phases complete.

## Key findings (v1)

| Question | Finding | Report |
|---|---|---|
| Do new technologies spread faster? | Yes: 10%→90% household adoption time shrinks **13.5% per decade** (24 US technologies, 1900–2010). Trend projection for generative AI: **~10 years** (5–18). | [Step 2](reports/step2/report.md) |
| Does productivity dip before it booms (J-curve)? | Seen for electricity (1924: 0.2%/yr TFP growth for a decade, then 5.4%); **not** for PCs or the internet, whose boom came before mass adoption. | [Step 2](reports/step2/report.md) |
| How fast is AI improving? | Reproducing METR's run-level data: the task length AI agents complete 50% of the time **doubles every 3.4 months** (3.1–3.8) since 2024, matching METR's own estimate. | [Step 3](reports/step3/report.md) |
| The four clocks | By end-2030: AI handles month-long tasks (95% chance); today's AI ~**500× cheaper**; 6.8M industrial robots; but only **~12% of US work hours AI-assisted**. Capability runs ~8 years ahead of real use. | [Step 3](reports/step3/report.md) |
| Jobs by 2030 | 772 occupations / 19k tasks: ~8% of work hours saved; **8.5M jobs displaced**, 4.7M new kinds of work, **net −3.8M** vs a no-AI world (slow −1.8M, fast −7.3M). Clerical and customer service hit hardest; higher-paid work is more exposed than ever before. | [Step 4](reports/step4/report.md) |
| Who gains by 2035? | Status quo: lowest-paid 20% **−1.2%**, top 20% **+2.5%** real income. An AI dividend (50% tax on AI profit gains, paid equally) flips the bottom to **+3.1%**; a shorter work week halves AI unemployment. Housing (+12%) and energy (+10%) get pricier while services, goods and food get 7–9% cheaper. | [Step 5](reports/step5/report.md) |
| Would these methods have predicted the past? | Diffusion speed trend: 26% error out of sample, all within its 90% range. AI trend: later models within one doubling 88% of the time (they beat it). Adoption timing from a 25% start: 3 years error, but a straight line did better (2.1) and our 80% ranges were too narrow (62% hit). | [Backtests](reports/backtest/report.md) |

![Four clocks](reports/step3/four_clocks.png)

## Quick start

```bash
pip install -e ".[dev,app]"
python -m hctm run-all             # download data, build the warehouse, run every step and the backtests (~2 min)
streamlit run app/streamlit_app.py # interactive dashboard
pytest                             # 34 tests
```

Individual steps: `python -m hctm fetch | build | summary | analyze adoption | analyze clocks | analyze jobs | analyze society | backtest`.

## How it works

| Step | What it does | Code |
|---|---|---|
| 1. Historical database | 11 revolutions (agricultural → robotics), 5 transition stages, 15 datasets in a DuckDB warehouse | `catalog.py`, `ingest/`, `warehouse.py` |
| 2. Adoption & impact | Logistic fits for 44 US technologies, diffusion-speed trend with bootstrap CIs, productivity J-curve event study | `analysis/` |
| 3. Four clocks | METR time horizons reproduced from raw runs; Monte Carlo for intelligence, cost, robots and adoption (Bayesian fit to survey data) across slow/base/fast scenarios | `forecast/` |
| 4. Task automation | O*NET tasks × AI exposure labels × BLS employment; adoption fitted to measured work hours saved; demand elasticity and new work | `labor/` |
| 5. Households & policy | Agent-based simulation of 10,000 households × 30 runs × 3 scenarios × 5 policies: layoffs, rehiring, prices, profits, wealth | `society/` |
| 6. Backtests & dashboard | Out-of-sample tests of each method; Streamlit dashboard | `backtest.py`, `app/` |

## Data sources

| Data | Source | License |
|---|---|---|
| GDP, productivity, hours, literacy, wages, technology adoption | [Our World in Data](https://ourworldindata.org) (Maddison Project, Bergeaud–Cette–Lecat, Comin–Hobijn and others) | CC-BY 4.0 |
| AI agent time horizons | [METR eval-analysis-public](https://github.com/METR/eval-analysis-public) | see repo |
| Task exposure labels | [Eloundou, Manning, Mishkin & Rock (2023)](https://github.com/openai/GPTs-are-GPTs) | MIT; O*NET CC-BY 4.0 |
| Occupational employment and wages | BLS OEWS May 2021 | public domain |
| Gen AI adoption and hours saved | Bick, Blandin & Deming, via [FRED](https://fred.stlouisfed.org/series/RPSGENAIUSAGESHAREALL) | citation required |
| AI cost decline, robots, labor share, wealth, CPI weights | Epoch AI, IFR, BLS, Federal Reserve (cited in `data/catalog/*.yaml`) | — |

## Limits

- History never combined AI, robotics and global connectivity at once; past patterns inform, not dictate.
- Task exposure labels date from 2023 (GPT-4) and likely understate today's agents.
- Demand elasticities, policy designs, scarcity effects and robot reach are assumption ranges.
- Results are AI effects relative to a no-AI world, not forecasts of total jobs or incomes.

## Citation

Polat Dautov, C. (2026). *HCTM: Human Civilization Transition Model*. https://github.com/cigdempolat/hctm

## License

Code: MIT. Data: see each source's license above.

## v2 results (branch v2-dev)

Run everything: `python -m hctm run-all` (needs the manual downloads in `data/raw/manual/`, see
`docs/DATA_DOWNLOADS.md`). Phases: `phase2` capability and diffusion, `phase3` labor, `phase4` stock-flow economy,
`phase5` event study and Sobol, `phase6` civilization modules and a day in 2030, `phase7` validation.
Reports are in `reports/phase2` … `reports/phase7`; start with `docs/V1_VS_V2.md`, `docs/MODEL.md` and
`docs/LIMITATIONS.md`. Dashboard: `streamlit run app/streamlit_app.py`.
