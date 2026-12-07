# Backtests: would these methods have predicted the past?

## 1. Forecasting a technology once it reaches 25% of households

For 24 forecasts (each technology, predicting when it hits 50% and 75%), using only data and earlier technologies available at the time: median error **3.0 years**; the actual year fell inside the 80% range **62%** of the time (well calibrated would be 80%). A naive straight-line extrapolation missed by 2.1 years.

By target: 50% of households — model 2.3 yrs off (naive 1.7), 80% range hit 58%; 75% of households — model 4.2 yrs off (naive 2.6), 80% range hit 67%.

![Backtest curves](backtest_curves.png)

| technology             |   info_year |   level |   actual |   pred_median |   pred_p10 |   pred_p90 | covered_80   |   naive |
|:-----------------------|------------:|--------:|---------:|--------------:|-----------:|-----------:|:-------------|--------:|
| Cellular phone         |        1998 |      50 |   2001.1 |        2000.3 |     1999.5 |     2001.5 | True         |  2001   |
| Cellular phone         |        1998 |      75 |   2008   |        2004.7 |     2002.3 |     2098   | True         |  2005.1 |
| Central heating        |        1932 |      50 |   1950   |        1953.2 |     1937.8 |     1968.2 | True         |  2903.3 |
| Central heating        |        1932 |      75 |   1967.5 |        1958.6 |     1942.6 |     1973.7 | True         |  3403.3 |
| Colour TV              |        1969 |      50 |   1973.2 |        1978.4 |     1974.7 |     1984.6 | False        |  1973.8 |
| Colour TV              |        1969 |      75 |   1978   |        1992.2 |     1981.3 |     2069   | False        |  1978.7 |
| Home air conditioning  |        1968 |      50 |   1974   |        1982.3 |     1978.3 |     1988   | False        |  1980.7 |
| Home air conditioning  |        1968 |      75 |   1999   |        2004.2 |     1990.4 |     2068   | True         |  1992.9 |
| Household refrigerator |        1936 |      50 |   1942   |        1940.9 |     1939.4 |     1943.1 | True         |  1942.8 |
| Household refrigerator |        1936 |      75 |   1948.8 |        1946.3 |     1943.8 |     1950.3 | True         |  1950.2 |
| Internet               |        1998 |      50 |   2001.3 |        2004.1 |     2002.2 |     2007.2 | False        |  2007.3 |
| Internet               |        1998 |      75 |   2010.5 |        2013   |     2007.4 |     2098   | True         |  2015.9 |
| Microcomputer          |        1994 |      50 |   1999.8 |        2003.1 |     2000.7 |     2006.6 | False        |  2006.4 |
| Microcomputer          |        1994 |      75 |   2009.3 |        2018.6 |     2009.7 |     2094   | False        |  2019   |
| Microwave              |        1983 |      50 |   1984.8 |        1985.4 |     1984.4 |     1986.7 | True         |  1985.1 |
| Microwave              |        1983 |      75 |   1990.1 |        1990.4 |     1987   |     2083   | True         |  1988   |
| Radio                  |        1928 |      50 |   1930.7 |        1932.5 |     1930.5 |     1937.6 | True         |  1932.1 |
| Radio                  |        1928 |      75 |   1937.2 |        1937.2 |     1933.6 |     1946.5 | True         |  1936.6 |
| Refrigerator           |        1934 |      50 |   1937.3 |        1937   |     1936.2 |     1938.1 | True         |  1939.2 |
| Refrigerator           |        1934 |      75 |   1947.7 |        1941.2 |     1939.7 |     1943   | False        |  1945.5 |
| Social media usage     |        2009 |      50 |   2011   |        2010.6 |     2010   |     2011.3 | True         |  2011.4 |
| Social media usage     |        2009 |      75 |   2016.5 |        2013.8 |     2012.2 |     2021.1 | True         |  2014.7 |
| Washing machine        |        1939 |      50 |   1965   |        1945.9 |     1944.3 |     1947.9 | False        |  1954.2 |
| Washing machine        |        1939 |      75 |   1988.5 |        1953.7 |     1950.9 |     1957.4 | False        |  1969.6 |

## 2. Does the 'faster every decade' trend hold out of sample?

Trained on 17 technologies that took off before 1980, it predicted the 10%→90% diffusion time of 7 later ones with a median error of **26%**; 100% fell inside the 90% range.

| technology         |    t10 |   actual_years |   predicted_years |   pi90_lo |   pi90_hi | covered_90   |   log_error |
|:-------------------|-------:|---------------:|------------------:|----------:|----------:|:-------------|------------:|
| Cellular phone     | 1992.5 |           17.2 |              16.3 |       7.8 |      36   | True         |        -0.1 |
| Computer           | 1985.4 |           27.4 |              17.9 |       8.8 |      38.1 | True         |        -0.4 |
| Internet           | 1992   |           18.3 |              16.4 |       7.9 |      36.2 | True         |        -0.1 |
| Microcomputer      | 1985.4 |           23.9 |              17.9 |       8.8 |      38.1 | True         |        -0.3 |
| Smartphone usage   | 2006.3 |           10.8 |              13.6 |       6.1 |      32.1 | True         |         0.2 |
| Social media usage | 2005   |            9.2 |              13.8 |       6.2 |      32.5 | True         |         0.4 |
| Tablet             | 2009.7 |            7.2 |              13   |       5.8 |      31.2 | True         |         0.6 |

## 3. AI capability trend (METR)

Fitted on 12 models released 2023 to mid-2025 (doubling every 4.5 months), the trend predicted the 8 later models within one doubling 88% of the time; average error +0.54 doublings (positive = models beat the trend).

| model             | release    |   actual_min |   predicted_min |   error_doublings |
|:------------------|:-----------|-------------:|----------------:|------------------:|
| Claude 4.1 Opus   | 2025-08-05 |        100.5 |           109.4 |             -0.12 |
| Claude Opus 4.5   | 2025-11-24 |        293.5 |           192.4 |              0.61 |
| Claude Opus 4.6   | 2026-02-05 |        721.8 |           279   |              1.37 |
| GPT-5             | 2025-08-07 |        203.2 |           110.5 |              0.88 |
| GPT-5.1-Codex-Max | 2025-11-19 |        224   |           187.6 |              0.26 |
| GPT-5.2           | 2025-12-11 |        353.1 |           209.8 |              0.75 |
| GPT-5.3-Codex     | 2026-02-05 |        350.3 |           279   |              0.33 |
| Gemini 3 Pro      | 2025-11-18 |        224.6 |           186.6 |              0.27 |

## Limits

- US household adoption only; one country, mostly consumer products.
- Business and work adoption, which matters most for jobs, has no comparable long history.