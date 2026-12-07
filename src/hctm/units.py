"""Labor accounting units used from Phase 8 on (audit 8.7).

  jobs     positions (OEWS and BLS Employment Projections count jobs; a person with two jobs counts twice)
  workers  employed persons (CPS); workers = jobs / JOBS_PER_WORKER
  hours    paid hours per year; hours = jobs x weekly hours per job x 52
  FTE      full-time equivalents = hours / FTE_HOURS
  labor force = employed workers + unemployed persons; participation = labor force / population 16+
  unemployment rate = unemployed persons / labor force
Values (class O):
  weekly hours per job 34.2: BLS CES average weekly hours, all employees, total private, Dec 2025 (FRED AWHAETP)
  jobs per worker 1.054: BLS CPS multiple jobholders 5.4% of employed, 2025 annual average (cpsaat36); counting
  each multiple jobholder as holding exactly two jobs, so this is a lower bound
  FTE hours 2,080 = 40 h x 52 weeks (BLS convention for annual pay)
"""
from __future__ import annotations

import numpy as np

WEEKLY_HOURS_PER_JOB = 34.2
JOBS_PER_WORKER = 1.054
FTE_HOURS = 2080.0
WEEKS = 52.0


def hours_from_jobs(jobs, weekly_hours=WEEKLY_HOURS_PER_JOB):
    return np.asarray(jobs, float) * weekly_hours * WEEKS


def fte_from_hours(hours):
    return np.asarray(hours, float) / FTE_HOURS


def workers_from_jobs(jobs, jobs_per_worker=JOBS_PER_WORKER):
    return np.asarray(jobs, float) / jobs_per_worker


def unemployment_rate(labor_force, employed_workers):
    lf = np.asarray(labor_force, float)
    return np.clip(lf - np.asarray(employed_workers, float), 0, None) / lf
