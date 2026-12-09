# Manual downloads needed for Phases 3–5

The build machine cannot reach these sites. Download each file in a browser and save it under `data/raw/manual/`
with the file name shown. Record the download date in `data/catalog/sources.yaml` when it is registered.

| # | What | Where | Save as | Used in |
|---|---|---|---|---|
| 1 | OEWS national employment and wages, latest May release (and May 2019–2023 for the time series) | https://www.bls.gov/oes/tables.htm → "National" → XLSX/ZIP for each year | `oews_national_<year>.zip` | Phase 3 (H4), Phase 5 difference-in-differences |
| 2 | O*NET database (text format): `Task Statements.txt`, `Task Ratings.txt` | https://www.onetcenter.org/database.html → latest database → "Text" ZIP | `onet_db_text.zip` | Phase 3 (H5: task frequency and importance) |
| 3 | BLS Employment Projections, occupational (Table 1.2) and industry | https://www.bls.gov/emp/data/occupational-data.htm and https://www.bls.gov/emp/data/industry-out-and-emp.htm | `ep_occupation.xlsx`, `ep_industry.xlsx` | Phase 3 no-AI baseline (H8) |
| 4 | BEA input-output: Use and Make tables, summary level, after redefinitions | https://www.bea.gov/industry/input-output-accounts-data | `bea_io_use_summary.xlsx`, `bea_io_make_summary.xlsx` | Phase 3 (H7), Phase 4 |
| 5 | OEWS industry-by-occupation (national, by NAICS), latest year | https://www.bls.gov/oes/tables.htm → "National industry-specific" | `oews_nat_industry_<year>.zip` | Phase 3 (industry demand) |
| 6 | (Optional) Our World in Data cross-country technology adoption (Comin & Hobijn CHAT-based) | https://ourworldindata.org/technology-adoption → download CSV of each chart | `owid_<chart>.csv` | Phase 2 country factors (currently not possible) |

## Phase 9b / research benchmarking (optional, improves validation)
| File | Where | Used for |
|---|---|---|
| OECD AI Papers No. 59 PDF (AI exposure measure) | https://www.oecd.org/en/publications/the-oecd-ai-exposure-measure_f3da0f0a-en | capability-gap benchmark |
| ILO WP140 occupation scores; ISCO-08↔SOC crosswalk | ILO Observatory; https://www.bls.gov/soc/ | exposure benchmark |
| Census Alphabetical Index of Occupations, 2010 and 2018 | https://www.census.gov/topics/employment/industry-occupation/guidance/indexes.html | title-based new work |
| Census 2010 occupation code list with SOC equivalents | https://www.census.gov/topics/employment/industry-occupation/guidance/code-lists.html | network model mapping |
| BEA NIPA Table 2.4.5 (PCE by type of product), full history | https://apps.bea.gov/iTable/ | needs engine validation |

Received 2026-12-07: ATUS 2003-24 summary file, CEX quintile tables 2023-25, del Rio-Chanona archive (all in
`manual_sources.yaml` with checksums).

## Phase 10 (optional, fills unvalidated parts)
| File | Where | Used for |
|---|---|---|
| BEA GDP by industry, value added and compensation, 1947-2025 (all tables, CSV) | https://apps.bea.gov/iTable/?reqid=150&step=2 | Acemoglu-Restrepo decomposition (reinstatement rho) |
| BEA fixed assets by industry (Table 3.1ESI, current-cost net stock) | https://apps.bea.gov/iTable/?reqid=10&step=2 | capital requirements |
| Mercatus RegData US (industry regulatory restrictions) | https://www.quantgov.org/ | regulation constraint |
| BLS Employment Projections, 2015-25 industry output vintage (archived) | https://www.bls.gov/emp/data/projections-archive.htm | backtest BLS projections |

## Phase 11 (optional)
| File | Where | Used for |
|---|---|---|
| ESCO v1.2 classification, CSV (skills, occupations, relations) | https://esco.ec.europa.eu/en/use-esco/download | ESCO skill nodes |
| IPEDS tuition and program length (Institutional Characteristics) | https://nces.ed.gov/ipeds/datacenter/ | training cost and time |
