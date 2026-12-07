"""Stock-flow consistent (SFC) model, Phase 8 accounting version (sfc3). Derived from v2 `sfc.py`, which is kept
unchanged so v2 results stay reproducible. Changes (audit 8.7):
  - labor input is computed in hours; reported as jobs, FTE, hours and workers separately (hctm.units)
  - labor force and unemployment are in persons: workers = jobs / jobs-per-worker
  - shorter week: hours per job in pay fifth q fall by share x S_q (each group's own saved hours), not by the
    aggregate S x (1 - rho); pay per person held, so hourly pay rises
  - optional extra labor demand from new activities (`new_jobs`, 8.1) enters as jobs, not via rho
  - excess labor demand over the labor force is reported (`shortage`), not silently clipped
  - solver convergence (iterations, residual) is reported and asserted

v2 description follows.
Stock-flow consistent (SFC) model of the US economy, 2025-2035 (Phase 4, fixes audit C5).

Every flow has a payer and a receiver, and every stock changes only through flows, so the accounts close by
construction; `check_identities` verifies it every period.

Sectors: five household groups (worker wage quintiles), firms, government, a citizen fund, rest of world (ROW).
Units: millions of current dollars per year; real values divide by the price index p.

Transactions (each row sums to zero across sectors):
  output       Y = C + I + G + NX                               (demand-led; solved each year by fixed point)
  wages        WB_q = w_q N_q                                    firms -> households
  indirect tax T_ind = tau_ind Y                                 firms -> government
  interest     r x (stock held at t-1)                           government and firms -> holders (households, fund, ROW)
  profit tax   T_c = tau_c (GOS - interest_f)                    firms -> government
  AI levy      theta x max(GOS - gos_share0 Y, 0)                firms -> government (ubi, retraining) or fund
  dividends    (1 - s_f) x profits after tax and levy            firms -> equity owners (households by holdings, fund)
  personal tax tau_w WB + tau_k (dividends + interest)           households -> government
  UI           repl x coverage x w_q U_q                         government -> households
  UBI / fund payout: equal per household group                   government / fund -> households
  NX           exports - imports (fixed share of Y)              ROW <-> firms
Stocks: household net financial assets FA_q, government debt B, firm net debt Lf, ROW claims F_row, fund cash F_fd,
equity ownership shares (households by group, fund share phi).  Identity: sum FA_q + F_fd + F_row = B + Lf.

Labor: N = (Y / p) / prod_t x lambda_t, with lambda_t = 1 - S_t (1 - rho): S = hours saved by AI and robots
(Phase 3), rho = share of saved hours that turn into new work (Phase 3 draw). Price index p = 1 - pass_through x
labor_share x S. In the no-AI run S = 0 and G is solved so that employment follows the BLS projection; the AI runs
reuse that same real G path (fiscal policy held fixed), so differences are caused by AI only.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from hctm import units as U

POLICIES = ("status_quo", "ubi", "citizen_fund", "retraining", "shorter_week")
NQ = 5


@dataclass
class Calib:
    """Class in brackets: O observed (BEA 2025, OEWS 2025), X assumption."""
    gdp0: float                      # [O] BEA 2025 GDP, $M
    shares: dict                     # [O] pce, investment, government, nx as share of GDP; taxes (indirect)
    wage_q: np.ndarray               # [O] wage-bill share by worker wage quintile (OEWS 2025)
    equity_q: np.ndarray             # [X] equity ownership by quintile (Fed DFA wealth shares x wage-wealth link)
    emp_path: np.ndarray             # [O] BLS projected employment by year (OEWS-based), workers
    years: np.ndarray
    mpc: np.ndarray = field(default_factory=lambda: np.array([0.97, 0.92, 0.87, 0.80, 0.62]))  # [X], scaled to PCE
    wealth_effect: float = 0.03      # [X] consumption out of financial wealth
    tau_w: float = 0.25              # [X] average tax rate on wages (all levels, incl. payroll)
    tau_k: float = 0.20              # [X] tax on dividends and interest
    tau_c: float = 0.20              # [X] effective profit tax (rates chosen so the 2025 deficit is ~5-6% of GDP)
    retain: float = 0.5              # [X] share of after-tax profits retained by firms
    r: float = 0.04                  # [X] interest rate on all financial claims
    u0: float = 0.042                # [X] baseline unemployment rate
    ui_repl: float = 0.4             # [X] unemployment benefit / wage (society_parameters)
    ui_cover: float = 0.5            # [X] share of unemployed receiving benefits
    g_prod: float = 0.015            # [X] baseline labor productivity growth
    debt0: float = 1.0               # [X] government debt / GDP 2025 (order of magnitude)
    firm_debt0: float = 0.8          # [X] firm net debt / GDP
    row0: float = 0.85               # [X] ROW net claims / GDP (US net international investment position, rounded)
    levy: float = 0.5                # [X] AI levy on profits above the 2025 profit share (ubi, citizen_fund)
    levy_retrain: float = 0.1        # [X] levy for retraining
    shorter_week_share: float = 0.5  # [X] share of saved hours turned into shorter hours at the same pay
    social_transfers: float = 0.15   # [X] Social Security, Medicare, Medicaid etc. / GDP (rounded US magnitude)
    transfer_q: np.ndarray = field(default_factory=lambda: np.array([0.3, 0.25, 0.2, 0.15, 0.1]))  # [X]
    jobs_per_worker: float = U.JOBS_PER_WORKER          # [O] CPS 2025
    weekly_hours: float = U.WEEKLY_HOURS_PER_JOB        # [O] CES Dec 2025
    max_iter: int = 200
    tol: float = 1e-10


def _stocks0(c: Calib) -> dict:
    B, Lf, Frow = c.debt0 * c.gdp0, c.firm_debt0 * c.gdp0, c.row0 * c.gdp0
    fa = (B + Lf - Frow) * c.equity_q          # households hold the rest of the claims, like equity (assumption)
    return {"B": B, "Lf": Lf, "Frow": Frow, "FA": fa, "Ffd": 0.0, "phi": 0.0}


def run(c: Calib, S: np.ndarray, S_q: np.ndarray, rho: np.ndarray, pass_through: np.ndarray, wage_q_change: np.ndarray,
        policy: str = "status_quo", G_real: np.ndarray | None = None, ls_avg: float = 0.30, check: bool = True,
        k_mpc: float | None = None, new_jobs: np.ndarray | None = None) -> dict:
    """Vectorized over draws.
    S: (n, T) aggregate hours-saved share; S_q: (n, T, 5) by wage quintile; rho, pass_through: (n,);
    wage_q_change: (n, T, 5) proportional wage effect.  G_real None -> solve G for baseline employment (no-AI run)."""
    n, T = S.shape
    lam = 1 - S * (1 - rho[:, None])
    lam_q = 1 - S_q * (1 - rho[:, None, None])
    p = 1 - pass_through[:, None] * ls_avg * S
    st = _stocks0(c)
    B, Lf, Frow = np.full(n, st["B"]), np.full(n, st["Lf"]), np.full(n, st["Frow"])
    FA = np.tile(st["FA"], (n, 1))
    Ffd, phi = np.zeros(n), np.zeros(n)
    sh = c.shares
    prod0 = c.gdp0 / c.emp_path[0]
    w0_q = c.wage_q * sh["comp"] * c.gdp0 / (c.emp_path[0] / NQ)        # average wage by quintile, $M per worker
    gos_share0 = sh["gos"]
    out = {k: np.zeros((n, T)) for k in ("Y", "Yreal", "C", "I", "G", "N", "U", "WB", "GOS", "B", "Lf", "Frow", "Ffd",
                                          "phi", "levy", "resid_flow", "resid_stock", "p", "hours", "jobs", "workers",
                                          "hours_total", "fte", "unemployed", "shortage", "iters", "solver_resid")}
    out["hours_q"] = np.zeros((n, T, NQ))
    out["jobs_q"] = np.zeros((n, T, NQ))
    new_jobs = np.zeros((n, T)) if new_jobs is None else new_jobs
    out["YDreal_q"] = np.zeros((n, T, NQ))
    out["FA_q"] = np.zeros((n, T, NQ))
    out["Div"] = np.zeros((n, T))
    out["U_q"] = np.zeros((n, T, NQ))
    G_solved = np.zeros(T)
    Y_prev = np.full(n, c.gdp0)
    for t in range(T):
        yrs = c.years[t] - c.years[0]
        prod = prod0 * (1 + c.g_prod) ** yrs
        LF = c.emp_path[t] / c.jobs_per_worker / (1 - c.u0)              # persons
        wage_q = w0_q * (1 + c.g_prod) ** yrs * (1 + wage_q_change[:, t, :])
        # hours per job relative to 2025, by pay fifth (shorter week converts a share of each fifth's own saving)
        h_q = 1 - (c.shorter_week_share * S_q[:, t, :] if policy == "shorter_week" else 0) * np.ones((n, NQ))
        I = sh["investment"] * Y_prev
        trans_q = (c.social_transfers * c.gdp0 * (1 + c.g_prod) ** yrs * c.emp_path[t] / c.emp_path[0]
                   * c.transfer_q)[None, :] * np.ones((n, 1))   # fixed nominal path (indexed to no-AI GDP growth)
        if G_real is None:   # baseline: pick G so that N = BLS employment
            Ytarget = c.emp_path[t] * prod / lam[:, t] * p[:, t]
        intr_B, intr_L = c.r * B, c.r * Lf
        claims = FA.sum(axis=1) + Ffd + Frow
        share_h = FA / claims[:, None]
        Y = Y_prev.copy()
        it, res = 0, np.inf
        for it in range(1, c.max_iter + 1):
            Yr = Y / p[:, t]
            N = Yr / prod * lam[:, t]                     # labor input in 2025-hours job equivalents
            # hours by fifth: each fifth starts with 1/5; AI shifts labor away from fifths with more hours saved
            Hq = N[:, None] / NQ * lam_q[:, t, :] / lam_q[:, t, :].mean(axis=1, keepdims=True)
            Hq = Hq + (new_jobs[:, t] / NQ)[:, None]       # new-activity jobs (8.1), spread evenly [X]
            Nq = Hq / h_q                                   # jobs (heads x jobs) needed at current hours per job
            WB_q = wage_q * Nq                              # pay per job held when hours fall
            WB = WB_q.sum(axis=1)
            T_ind = sh["taxes"] * Y
            GOS = Y - WB - T_ind
            prof = GOS - intr_L
            T_c = c.tau_c * np.maximum(prof, 0)
            rate = {"ubi": c.levy, "citizen_fund": c.levy, "retraining": c.levy_retrain}.get(policy, 0.0)
            levy = rate * np.maximum(GOS - gos_share0 * Y, 0)
            after = prof - T_c - levy
            Div = (1 - c.retain) * after
            Div_h = Div * (1 - phi)
            Div_fd = Div * phi
            div_q = Div_h[:, None] * c.equity_q[None, :]
            int_total = intr_B + intr_L
            int_q = int_total[:, None] * share_h
            int_fd, int_row = int_total * Ffd / claims, int_total * Frow / claims
            Wq = Nq / c.jobs_per_worker                     # employed persons
            U_q = np.maximum(LF / NQ - Wq, 0)
            UI_q = c.ui_repl * c.ui_cover * wage_q * U_q + trans_q   # unemployment benefits + other social transfers
            ubi_q = (levy / NQ)[:, None] * np.ones(NQ) if policy == "ubi" else np.zeros((n, NQ))
            fund_pay = Div_fd + int_fd
            fund_q = (fund_pay / NQ)[:, None] * np.ones(NQ)
            tax_q = c.tau_w * WB_q + c.tau_k * (div_q + int_q)
            YD_q = WB_q + UI_q + div_q + int_q + ubi_q + fund_q - tax_q
            if k_mpc is None:   # calibrate MPC scale so 2025 consumption = BEA PCE share
                k_mpc = (sh["pce"] * c.gdp0 - c.wealth_effect * FA.sum(axis=1).mean()) / (c.mpc * YD_q.mean(axis=0)).sum()
            C_q = k_mpc * c.mpc * YD_q + c.wealth_effect * np.maximum(FA, 0)
            C = C_q.sum(axis=1)
            NX = sh["nx"] * Y
            train = levy if policy == "retraining" else 0
            if G_real is None:
                G = Ytarget - C - I - NX
                Ynew = Ytarget
            else:
                G = G_real[t] * p[:, t] + train
                Ynew = C + I + G + NX
            res = float(np.max(np.abs(Ynew - Y) / Y))
            if res < c.tol:
                Y = Ynew
                break
            Y = 0.5 * Y + 0.5 * Ynew
        if G_real is None:
            G_solved[t] = float(np.mean(G / p[:, t]))
        rev = T_ind + T_c + tax_q.sum(axis=1) + (levy if policy in ("ubi", "retraining") else 0)
        spend = G + UI_q.sum(axis=1) + ubi_q.sum(axis=1) + intr_B
        NL_g = rev - spend
        NL_f = GOS - intr_L - T_c - levy - Div - I            # firms' sales (incl. net exports) are inside GOS
        S_q_h = YD_q - C_q
        NL_h = S_q_h.sum(axis=1)
        lev_fd = levy if policy == "citizen_fund" else 0
        NL_fd = Div_fd + int_fd + lev_fd - fund_pay
        NL_row = -NX + int_row
        resid = NL_h + NL_f + NL_g + NL_fd + NL_row
        # stocks
        E_value = np.maximum(Div, 1) * 25.0                            # equity value: price/dividend 25 [X]
        buy = lev_fd * np.ones(n) if policy == "citizen_fund" else np.zeros(n)
        sell_q = buy[:, None] * c.equity_q[None, :]
        FA = FA + S_q_h + sell_q
        Ffd = Ffd + NL_fd - buy
        phi = np.minimum(phi + buy / E_value, 0.99)
        B = B - NL_g
        Lf = Lf - NL_f
        Frow = Frow + NL_row
        resid_stock = FA.sum(axis=1) + Ffd + Frow - B - Lf
        for k, v in (("Y", Y), ("Yreal", Y / p[:, t]), ("C", C), ("I", I), ("G", G), ("N", N), ("U", U_q.sum(axis=1)),
                     ("WB", WB), ("GOS", GOS), ("B", B), ("Lf", Lf), ("Frow", Frow), ("Ffd", Ffd), ("phi", phi),
                     ("levy", levy), ("resid_flow", resid), ("resid_stock", resid_stock), ("p", p[:, t]),
                     ("hours", h_q.mean(axis=1)), ("jobs", Nq.sum(axis=1)), ("workers", Wq.sum(axis=1)),
                     ("hours_total", U.hours_from_jobs((Nq * h_q).sum(axis=1), c.weekly_hours)),
                     ("fte", U.fte_from_hours(U.hours_from_jobs((Nq * h_q).sum(axis=1), c.weekly_hours))),
                     ("unemployed", U_q.sum(axis=1)), ("shortage", np.maximum(Wq - LF / NQ, 0).sum(axis=1)),
                     ("iters", np.full(n, it)), ("solver_resid", np.full(n, res))):
            out[k][:, t] = v
        out["hours_q"][:, t, :] = h_q
        out["jobs_q"][:, t, :] = Nq
        out["YDreal_q"][:, t, :] = YD_q / p[:, t][:, None]
        out["FA_q"][:, t, :] = FA
        out["Div"][:, t] = Div
        out["U_q"][:, t, :] = U_q
        Y_prev = Y
    out["G_real_solved"] = G_solved
    out["k_mpc"] = k_mpc
    out["LF"] = c.emp_path / c.jobs_per_worker / (1 - c.u0)
    if check:
        check_identities(out)
    return out


def check_identities(out: dict, tol: float = 1e-6) -> None:
    """Flows: sector net lending sums to zero. Stocks: financial claims equal liabilities."""
    scale = np.abs(out["Y"]).max()
    assert np.abs(out["resid_flow"]).max() / scale < tol, "net lending does not sum to zero"
    assert np.abs(out["resid_stock"]).max() / scale < tol, "stocks do not balance"
    if "solver_resid" in out:
        assert np.max(out["solver_resid"]) < 1e-8, "demand solver did not converge"
        for k in ("Y", "C", "jobs", "workers", "WB", "unemployed", "hours_total"):
            assert np.min(out[k]) >= 0, f"negative {k}"
        assert np.all((out["hours_q"] > 0) & (out["hours_q"] <= 1)), "hours per job outside (0, 1]"
