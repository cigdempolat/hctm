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
