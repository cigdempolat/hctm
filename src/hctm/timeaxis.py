"""One shared time convention for every step (fixes audit M5).

Time is decimal years. A calendar date maps to its exact fraction of the year. A quarterly
survey value is placed at the middle of its quarter. "End of year Y" means December of Y.
"""
from __future__ import annotations

import pandas as pd

T0 = 2026.92  # forecast origin: December 2026


def end_of_year(year: int) -> float:
    return year + 11 / 12


def decimal_year(dates) -> pd.Series:
    d = pd.to_datetime(pd.Series(dates))
    return d.dt.year + (d.dt.dayofyear - 1) / 365.25


def quarter_mid(dates) -> pd.Series:
    """Quarter-start dates (as FRED labels them) -> decimal year at mid-quarter."""
    d = pd.to_datetime(pd.Series(dates))
    return d.dt.year + (d.dt.month - 1) / 12 + 1.5 / 12
