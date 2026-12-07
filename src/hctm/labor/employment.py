"""From hours saved to jobs: demand elasticity, cost pass-through and new work.

For an occupation whose work hours fall by a share S because of AI:
  labor needed per unit of output      falls to (1 - S)
  cost per unit                        falls by labor_share * S
  price                                falls by pass_through * labor_share * S
  output demanded                      rises with constant elasticity: (price ratio) ** (-elasticity)
  employment ratio  m = (1 - S) * (1 - pass_through * labor_share * S) ** (-elasticity)

So with elasticity above ~1/(labor_share*pass_through) cheaper work can create more jobs (the
"software gets 10x cheaper, people want 10x more software" case); with low elasticity, jobs fall.
New occupations created by AI ("new work", Autor et al. 2024) are added as a share of displaced jobs.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Demand elasticity priors by SOC major group: (low, high). Assumptions, see report.
ELASTICITY = {
    "11": (0.2, 0.6),  # management
    "13": (0.3, 0.9),  # business & financial
    "15": (0.8, 2.0),  # computer & mathematical (software demand has historically grown as it got cheaper)
    "17": (0.4, 1.0),  # architecture & engineering
    "19": (0.4, 1.0),  # life, physical, social science
    "21": (0.2, 0.6),  # community & social service
    "23": (0.3, 0.9),  # legal
    "25": (0.2, 0.7),  # education
    "27": (0.5, 1.3),  # arts, design, media
    "29": (0.2, 0.6),  # healthcare practitioners
    "31": (0.2, 0.5),  # healthcare support
    "41": (0.3, 0.8),  # sales
    "43": (0.1, 0.4),  # office & administrative support
}
DEFAULT_ELASTICITY = (0.2, 0.6)


@dataclass
class EconParams:
    labor_share: tuple = (0.4, 0.7)
    pass_through: tuple = (0.5, 1.0)
    # new work created as a share of displaced jobs, by scenario
    reinstatement: dict = None

    def __post_init__(self):
        if self.reinstatement is None:
            self.reinstatement = {"slow": (0.5, 1.0), "base": (0.3, 0.8), "fast": (0.15, 0.6)}


def employment_ratio(saving, elasticity, labor_share, pass_through):
    s = np.clip(np.asarray(saving, float), 0, 0.95)
    price_ratio = 1 - pass_through * labor_share * s
    return (1 - s) * price_ratio ** (-np.asarray(elasticity, float))


def breakeven_elasticity(saving: float, labor_share: float, pass_through: float) -> float:
    """Elasticity at which a saving leaves employment unchanged."""
    return float(np.log(1 - saving) / np.log(1 - pass_through * labor_share * saving))


def workforce_simulator(employees: float, labor_savings: float, demand_increase: float, redeploy_share: float) -> dict:
    """The simple company example: savings shrink needed labor, extra demand adds some back,
    and a share of displaced workers move into new internal roles."""
    existing = employees * (1 - labor_savings) * (1 + demand_increase)
    displaced = max(employees - existing, 0.0)
    new_roles = displaced * redeploy_share
    final = existing + new_roles
    return {"existing_work": existing, "new_internal_roles": new_roles, "final_workforce": final,
            "net_change_pct": (final / employees - 1) * 100}
