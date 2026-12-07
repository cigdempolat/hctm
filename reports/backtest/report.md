# Backtests: would these methods have predicted the past?

## 1. Forecasting a technology once it reaches 25% of households

Leakage-free (v2): earlier technologies are refitted on data available in the forecast year, and targets are
every household technology that crossed 25%, whether or not it later reached 50% or 75%.

19 scored forecasts (11 censored: not reached by the end of the data). Mean absolute error **6.1 years** vs a straight-line baseline's 5.2 (MASE 1.18; below 1 beats the baseline). CRPS 6.1 years. The actual year fell inside the 80% range **37%** of the time (80% = well calibrated).

By target: 50% of households — MAE 4.4 yrs (naive 4.6), 80% coverage 18%, n=11; 75% of households — MAE 8.4 yrs (naive 5.9), 80% coverage 62%, n=8.

![Backtest curves](backtest_curves.png)

| technology            |   info_year |   level | censored   |   actual |   pred_median |   pred_p10 |   pred_p90 |   covered_80 |   naive |
|:----------------------|------------:|--------:|:-----------|---------:|--------------:|-----------:|-----------:|-------------:|--------:|
| Amazon Prime users    |        2017 |      50 | True       |    nan   |        2019   |     2018.3 |     2020   |          nan |  2019.5 |
| Amazon Prime users    |        2017 |      75 | True       |    nan   |        2023   |     2020.9 |     2027.4 |          nan |  2023   |
| Cable TV              |        1979 |      50 | False      |   1984.9 |        1987.2 |     1985.1 |     1990.5 |            0 |  1989.5 |
| Cable TV              |        1979 |      75 | True       |    nan   |        1996.4 |     1992.7 |     2002.2 |          nan |  2000.4 |
| Cellular phone        |        1998 |      50 | False      |   2001.1 |        1999.8 |     1999.2 |     2000.8 |            0 |  2001   |
| Cellular phone        |        1998 |      75 | False      |   2008   |        2003.7 |     2001.9 |     2198   |            1 |  2005.1 |
| Colour TV             |        1969 |      50 | False      |   1973.2 |        1971.7 |     1970.8 |     1972.9 |            0 |  1973.8 |
| Colour TV             |        1969 |      75 | False      |   1978   |        1974.8 |     1973.2 |     1977.2 |            0 |  1978.7 |
| Dishwasher            |        1970 |      50 | False      |   1992.6 |        1976.7 |     1975.1 |     1979.3 |            0 |  1979.1 |
| Dishwasher            |        1970 |      75 | True       |    nan   |        1983.9 |     1981.5 |     1988.2 |          nan |  1988.6 |
| Ebook reader          |        2014 |      50 | True       |    nan   |        2016.7 |     2015.9 |     2017.9 |          nan |  2018.4 |
| Ebook reader          |        2014 |      75 | True       |    nan   |        2021.2 |     2019   |     2214   |          nan |  2023.2 |
| Home air conditioning |        1968 |      50 | False      |   1974   |        1975.1 |     1974   |     1975.1 |            0 |  1980.7 |
| Home air conditioning |        1968 |      75 | False      |   1999   |        1983.7 |     1981.6 |     1983.7 |            0 |  1992.9 |
| Internet              |        1998 |      50 | False      |   2001.3 |        2003.5 |     2001.6 |     2006.5 |            0 |  2007.3 |
| Internet              |        1998 |      75 | False      |   2010.5 |        2011.3 |     2006.3 |     2198   |            1 |  2015.9 |
| Microcomputer         |        1994 |      50 | False      |   1999.8 |        2002.6 |     2000.2 |     2006.2 |            0 |  2006.4 |
| Microcomputer         |        1994 |      75 | False      |   2009.3 |        2014.8 |     2008.5 |     2043.7 |            1 |  2019   |
| Microwave             |        1983 |      50 | False      |   1984.8 |        1984.5 |     1983.9 |     1985.3 |            1 |  1985.1 |
| Microwave             |        1983 |      75 | False      |   1990.1 |        1986.8 |     1985.6 |     1988.6 |            0 |  1988   |
| Podcasting            |        2011 |      50 | True       |    nan   |        2016   |     2014.4 |     2018.4 |          nan |  2019   |
| Podcasting            |        2011 |      75 | True       |    nan   |        2023.3 |     2019.8 |     2030.5 |          nan |  2027.5 |
| Social media usage    |        2009 |      50 | False      |   2011   |        2010.3 |     2009.9 |     2011   |            1 |  2011.4 |
| Social media usage    |        2009 |      75 | False      |   2016.5 |        2013.3 |     2011.9 |     2017.5 |            1 |  2014.7 |
| Tablet                |        2012 |      50 | False      |   2015.8 |        2013.9 |     2013.2 |     2015.3 |            0 |  2014.4 |
| Tablet                |        2012 |      75 | True       |    nan   |        2016.3 |     2014.8 |     2021   |          nan |  2016.7 |
| Washing machine       |        1939 |      50 | False      |   1965   |        1946.6 |     1944.2 |     1946.6 |            0 |  1954.2 |
| Washing machine       |        1939 |      75 | False      |   1988.5 |        1956.6 |     1955.6 |     2139   |            1 |  1969.6 |
| Water Heater          |        1974 |      50 | True       |    nan   |        1985.8 |     1981.6 |     1994   |          nan |  2012.1 |
| Water Heater          |        1974 |      75 | True       |    nan   |        2003.2 |     1996.2 |     2017.2 |          nan |  2052.4 |

## 2. Does the 'faster every decade' trend hold out of sample?

Trained on 11 technologies as they looked in 1980 (data truncated at that year), it predicted the 10%→90% diffusion time of 6 later ones with a median error of **33%**; 100% fell inside the 90% range.

| technology         |    t10 |   actual_years |   predicted_years |   pi90_lo |   pi90_hi | covered_90   |   log_error |
|:-------------------|-------:|---------------:|------------------:|----------:|----------:|:-------------|------------:|
| Cellular phone     | 1992.5 |           17.2 |              10.4 |       4.8 |      28.8 | True         |        -0.5 |
| Internet           | 1992   |           18.3 |              10.5 |       4.8 |      29   | True         |        -0.6 |
| Microcomputer      | 1985.4 |           23.9 |              11.9 |       5.6 |      31.1 | True         |        -0.7 |
| Smartphone usage   | 2006.3 |           10.8 |               8   |       3.6 |      24.7 | True         |        -0.3 |
| Social media usage | 2005   |            9.2 |               8.2 |       3.7 |      25.1 | True         |        -0.1 |
| Tablet             | 2009.7 |            7.2 |               7.5 |       3.3 |      23.8 | True         |         0   |

## 3. AI capability trend (METR)

Fitted on 12 models released 2023 to mid-2025 (doubling every 4.5 months), the trend predicted the 9 later models within one doubling 78% of the time; average error +0.64 doublings (positive = models beat the trend).

| model                         | release    |   actual_min |   predicted_min |   error_doublings |
|:------------------------------|:-----------|-------------:|----------------:|------------------:|
| Claude 4.1 Opus               | 2025-08-05 |        100.5 |           109.4 |             -0.12 |
| Claude Opus 4.5               | 2025-11-24 |        293.5 |           192.4 |              0.61 |
| Claude Opus 4.6               | 2026-02-05 |        721.8 |           279   |              1.37 |
| GPT-5                         | 2025-08-07 |        203.2 |           110.5 |              0.88 |
| GPT-5.1-Codex-Max             | 2025-11-19 |        224   |           187.6 |              0.26 |
| GPT-5.2                       | 2025-12-11 |        353.1 |           209.8 |              0.75 |
| GPT-5.3-Codex                 | 2026-02-05 |        350.3 |           279   |              0.33 |
| Gemini 3 Pro                  | 2025-11-18 |        224.6 |           186.6 |              0.27 |
| Claude Mythos Preview (early) | 2026-04-07 |       1044.8 |           380.6 |              1.46 |

## Limits

- US household adoption only; one country, mostly consumer products.
- Business and work adoption, which matters most for jobs, has no comparable long history.