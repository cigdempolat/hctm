"""Phase 8.3: multi-sector stock-flow consistent economy (20 sectors, 771 occupations, 5 pay fifths).

Production block (BEA 2025, OEWS 2025):
  technical coefficients A = I - L^-1 (L: sector total requirements, final-demand weighted)
  prices        p = (I - A')^-1 [ l o w o (1 - pi S) + t + m ]      (cost push; firms keep (1 - pi) of the saving)
                l: compensation / gross output, t: production taxes / output, m: residual surplus so p = 1 in 2025
  final demand  f = c + i + g + nx (real, 2025 dollars)
                c_j = s_j C / p_j, s_j ∝ c0_j p_j^(1 - eps) (CES across sectors, eps = demand elasticity)
                i: baseline investment (share of last year's GDP, BEA composition) + AI investment (8.1)
                g: real government purchases (BEA composition) x scale G; nx: BEA composition, fixed real path
  output        x = L f
  labor         jobs_oj = staff_oj / x0_j x x_j x (1 + g_prod)^-(t - 2025) x (1 - S_o)   (S_o: Phase 8.5 saving)
  wages         w_o(t) = w_o,2025 x (1 + g_prod)^(t-2025) x (1 + dw_o); w calibrated so 2025 wage bill = BEA compensation
Income block: as `sfc3` (households by pay fifth, firms, government, citizen fund, rest of world), with
  GDP = sum p_j f_j, value added = wages + production taxes + surplus by construction.
Identities checked every year: sector value added sums to GDP; sector net lending sums to zero; claims = liabilities;
sum of sector jobs = sum of occupation jobs; solver convergence; non-negative output, prices and jobs.
Baseline (no AI): G is solved each year so total jobs follow the BLS projection; AI runs keep that real G path.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from hctm import units as U

POLICIES = ("status_quo", "ubi", "citizen_fund", "retraining", "shorter_week")
NQ = 5


@dataclass
class MCalib:
    L: np.ndarray                 # (ns, ns) [O]
    x0: np.ndarray                # (ns,) gross output $M implied by L f0 [O]
    l: np.ndarray                 # (ns,) compensation / output [O]
    t: np.ndarray                 # (ns,) production taxes / output [O]
    c0: np.ndarray                # (ns,) household consumption by sector $M [O]
    i0: np.ndarray                # (ns,) investment by sector $M [O]
    g0: np.ndarray                # (ns,) government by sector $M [O]
    nx0: np.ndarray               # (ns,) net exports by sector $M [O]
    staff: np.ndarray             # (no, ns) jobs 2025 [O]
    wage0: np.ndarray             # (no,) $M per job, scaled to BEA compensation [O/E]
    qmap: np.ndarray              # (no,) pay fifth 0..4 [O]
    equity_q: np.ndarray          # (5,) [X]
    emp_path: np.ndarray          # (T,) target jobs for the no-AI run [O, BLS]
    years: np.ndarray
    mpc: np.ndarray = field(default_factory=lambda: np.array([0.97, 0.92, 0.87, 0.80, 0.62]))
    wealth_effect: float = 0.03
    tau_w: float = 0.25
    tau_k: float = 0.20
    tau_c: float = 0.20
    retain: float = 0.5
    r: float = 0.04
    u0: float = 0.042
    ui_repl: float = 0.4
    ui_cover: float = 0.5
    g_prod: float = 0.015
    debt0: float = 1.0
    firm_debt0: float = 0.8
    row0: float = 0.85
    levy: float = 0.5
    levy_retrain: float = 0.1
    shorter_week_share: float = 0.5
    social_transfers: float = 0.15
    transfer_q: np.ndarray = field(default_factory=lambda: np.array([0.3, 0.25, 0.2, 0.15, 0.1]))
    # Social transfers follow consumer prices (Social Security COLA is set by the CPI-W by law [O]). The model has
    # no background inflation, so a lower AI price level means smaller COLAs than on the no-AI path. False gives
    # the v2 behavior (fixed dollars), which creates a real windfall for transfer recipients when prices fall.
    index_transfers: bool = True
    jobs_per_worker: float = U.JOBS_PER_WORKER
    weekly_hours: float = U.WEEKLY_HOURS_PER_JOB
    max_iter: int = 300
    tol: float = 1e-10

    @property
    def A(self):
        return np.eye(len(self.x0)) - np.linalg.inv(self.L)

    @property
    def m(self):
        return 1 - self.A.sum(axis=0) - self.l - self.t      # surplus share so that p = 1 in 2025


def prices(c: MCalib, S_sec: np.ndarray, dw_sec: np.ndarray, pass_through: np.ndarray) -> np.ndarray:
    """(n, ns) price index by sector. S_sec, dw_sec: (n, ns)."""
    A = c.A
    cost = c.l[None, :] * (1 + dw_sec) * (1 - pass_through[:, None] * S_sec) + c.t[None, :] + c.m[None, :]
    return np.linalg.solve((np.eye(len(c.x0)) - A.T)[None, :, :], cost[:, :, None])[:, :, 0]


def shifted_staff(staff_x0: np.ndarray, shift: np.ndarray) -> np.ndarray:
    """Jobs per $M after a composition shift; each sector column keeps its 2025 total."""
    sx = staff_x0 * shift
    tot0, tot = staff_x0.sum(axis=0), sx.sum(axis=0)
    return sx * np.where(tot > 0, tot0 / np.where(tot > 0, tot, 1), 1.0)[None, :]


def run(c: MCalib, S_occ: np.ndarray, pass_through: np.ndarray, eps: np.ndarray, dw_occ: np.ndarray | None = None,
        ai_inv: np.ndarray | None = None, policy: str = "status_quo", G_real: np.ndarray | None = None,
        k_mpc: float | None = None, check: bool = True, reinstatement: np.ndarray | None = None,
        staff_shift: np.ndarray | None = None, sector_scale: np.ndarray | None = None) -> dict:
    """S_occ: (n, T, no) share of hours saved; ai_inv: (n, T, ns) real $M; eps: (n,) CES elasticity.
    reinstatement (n,): alternative mechanism (8.10, hypothesis H): a share rho of saved hours turns into new tasks
    inside the same occupations, so labor needs fall by S (1 - rho) while prices still fall by S. Default 0.
    staff_shift (T, no, ns): V4 dynamic staffing; multiplies 2025 jobs-per-output by occupation within each sector
    (columns are rescaled so each sector's total labor per output is unchanged: composition only). Default None
    (static 2025 staffing, identical to V3).
    sector_scale (T, ns): V4 multiplier on each sector's jobs per output (calibrates the no-AI path to BLS industry
    employment projections). Default None.
    Returns also 'jobs_occ' (n, T, no) and 'f' (n, T, ns) real final demand (V4)."""
    n, T, no = S_occ.shape
    ns = len(c.x0)
    dw_occ = np.zeros_like(S_occ) if dw_occ is None else dw_occ
    ai_inv = np.zeros((n, T, ns)) if ai_inv is None else ai_inv
    L = c.L
    staff_x0 = c.staff / c.x0[None, :]                                 # jobs per $M by occupation x sector
    staff_x = staff_x0
    gdp0 = float((c.c0 + c.i0 + c.g0 + c.nx0).sum())
    comp0 = float((c.l * c.x0).sum())
    gos_share0 = float((c.m * c.x0).sum()) / gdp0
    onehot = np.eye(NQ)[c.qmap]                                        # (no, 5)
    B, Lf, Frow = np.full(n, c.debt0 * gdp0), np.full(n, c.firm_debt0 * gdp0), np.full(n, c.row0 * gdp0)
    FA = np.tile((c.debt0 + c.firm_debt0 - c.row0) * gdp0 * c.equity_q, (n, 1))
    Ffd, phi = np.zeros(n), np.zeros(n)
    jobs_q0 = c.staff.sum(axis=1) @ onehot
    keys = ("Y", "Yreal", "C", "I", "G", "jobs", "workers", "unemployed", "WB", "GOS", "B", "Lf", "Frow", "Ffd", "phi",
            "levy", "resid_flow", "resid_stock", "resid_va", "iters", "solver_resid", "shortage", "hours_total")
    out = {k: np.zeros((n, T)) for k in keys}
    out.update({"x": np.zeros((n, T, ns)), "p": np.zeros((n, T, ns)), "jobs_sec": np.zeros((n, T, ns)),
                "YDreal_q": np.zeros((n, T, NQ)), "FA_q": np.zeros((n, T, NQ)), "U_q": np.zeros((n, T, NQ)),
                "jobs_q": np.zeros((n, T, NQ)), "hours_q": np.zeros((n, T, NQ)), "jobs_occ": np.zeros((n, T, no)),
                "f": np.zeros((n, T, ns))})
    G_solved = np.zeros(T)
    Yreal_prev = np.full(n, gdp0)
    for ti in range(T):
        yrs = c.years[ti] - c.years[0]
        decay = (1 + c.g_prod) ** -yrs
        staff_x = shifted_staff(staff_x0, staff_shift[ti]) if staff_shift is not None else staff_x0
        if sector_scale is not None:
            staff_x = staff_x * sector_scale[ti][None, :]
        S = S_occ[:, ti, :]
        S_q = (S * c.staff.sum(axis=1)[None, :]) @ onehot / jobs_q0[None, :]
        h_q = 1 - (c.shorter_week_share * S_q if policy == "shorter_week" else 0) * np.ones((n, NQ))
        w = c.wage0[None, :] * (1 + c.g_prod) ** yrs * (1 + dw_occ[:, ti, :])          # $M per job
        wb_os = c.staff * c.wage0[:, None]
        S_sec = (S @ wb_os) / wb_os.sum(axis=0)[None, :]
        dw_sec = (dw_occ[:, ti, :] @ wb_os) / wb_os.sum(axis=0)[None, :]
        p = prices(c, S_sec, dw_sec, pass_through)
        trans_q = (c.social_transfers * gdp0 * (1 + c.g_prod) ** yrs * c.emp_path[ti] / c.emp_path[0] * c.transfer_q)
        if c.index_transfers:
            cpi = (p @ c.c0) / c.c0.sum()                                                # (n,)
            trans_q = trans_q[None, :] * cpi[:, None]
        LF = c.emp_path[ti] / c.jobs_per_worker / (1 - c.u0)
        LF_q = LF * jobs_q0 / jobs_q0.sum()
        i_real = c.i0[None, :] / c.i0.sum() * (c.i0.sum() / gdp0) * Yreal_prev[:, None] + ai_inv[:, ti, :]
        nx_real = c.nx0[None, :] * (1 + c.g_prod) ** yrs * c.emp_path[ti] / c.emp_path[0] * np.ones((n, 1))
        g_unit = c.g0 / c.g0.sum()
        intr_B, intr_L = c.r * B, c.r * Lf
        claims = FA.sum(axis=1) + Ffd + Frow
        share_h = FA / claims[:, None]
        sw = p ** (1 - eps[:, None]) * c.c0[None, :]
        s_c = sw / sw.sum(axis=1, keepdims=True)
        rho = np.zeros(n) if reinstatement is None else reinstatement
        lab = staff_x[None, :, :] * decay * (1 - S * (1 - rho[:, None]))[:, :, None]  # (n, no, ns) jobs per $M

        pg = p @ g_unit                                                                  # government price index

        def block(Cn, Gr, train=0.0):
            c_real = s_c * Cn[:, None] / p
            f = c_real + i_real + (Gr + train / pg)[:, None] * g_unit[None, :] + nx_real
            x = f @ L.T
            jobs_os = lab * x[:, None, :]
            jobs_o = jobs_os.sum(axis=2) / h_q[:, c.qmap]
            return f, x, jobs_os, jobs_o

        Cn = np.full(n, c.c0.sum()) * (1 + c.g_prod) ** yrs if ti == 0 else out["C"][:, ti - 1].copy()
        Gr = np.full(n, c.g0.sum()) if G_real is None else np.full(n, G_real[ti])
        it, res = 0, np.inf
        train = np.zeros(n)
        for it in range(1, c.max_iter + 1):
            if G_real is None:     # choose G so that jobs hit the BLS path (jobs are linear in G given C)
                _, _, _, j0 = block(Cn, np.zeros(n))
                _, _, _, j1 = block(Cn, np.ones(n) * 1e6)
                Gr = (c.emp_path[ti] - j0.sum(axis=1)) / ((j1.sum(axis=1) - j0.sum(axis=1)) / 1e6)
            f, x, jobs_os, jobs_o = block(Cn, Gr, train)
            Y = (p * f).sum(axis=1)
            jobs_q = jobs_o @ onehot
            WB_q = (jobs_o * w) @ onehot
            WB = WB_q.sum(axis=1)
            T_ind = (c.t[None, :] * p * x).sum(axis=1)
            GOS = Y - WB - T_ind
            prof = GOS - intr_L
            T_c = c.tau_c * np.maximum(prof, 0)
            rate = {"ubi": c.levy, "citizen_fund": c.levy, "retraining": c.levy_retrain}.get(policy, 0.0)
            levy = rate * np.maximum(GOS - gos_share0 * Y, 0)
            Div = (1 - c.retain) * (prof - T_c - levy)
            Div_fd = Div * phi
            div_q = (Div * (1 - phi))[:, None] * c.equity_q[None, :]
            int_total = intr_B + intr_L
            int_q = int_total[:, None] * share_h
            int_fd, int_row = int_total * Ffd / claims, int_total * Frow / claims
            W_q = jobs_q / c.jobs_per_worker
            U_q = np.maximum(LF_q[None, :] - W_q, 0)
            UI_q = c.ui_repl * c.ui_cover * (WB_q / np.maximum(jobs_q, 1)) * U_q + np.broadcast_to(trans_q, (n, NQ))
            ubi_q = (levy / NQ)[:, None] * np.ones(NQ) if policy == "ubi" else np.zeros((n, NQ))
            fund_pay = Div_fd + int_fd
            fund_q = (fund_pay / NQ)[:, None] * np.ones(NQ)
            tax_q = c.tau_w * WB_q + c.tau_k * (div_q + int_q)
            YD_q = WB_q + UI_q + div_q + int_q + ubi_q + fund_q - tax_q
            if k_mpc is None:
                k_mpc = (c.c0.sum() - c.wealth_effect * FA.sum(axis=1).mean()) / (c.mpc * YD_q.mean(axis=0)).sum()
            C_q = k_mpc * c.mpc * YD_q + c.wealth_effect * np.maximum(FA, 0)
            Cnew = C_q.sum(axis=1)
            tnew = levy if policy == "retraining" else np.zeros(n)
            res = float(max(np.max(np.abs(Cnew - Cn) / Cn), np.max(np.abs(tnew - train)) / np.max(Cn)))
            if res < c.tol:
                break
            Cn = 0.5 * Cn + 0.5 * Cnew
            train = 0.5 * train + 0.5 * tnew
        # final pass with the converged values so every flow below is computed at the same point
        f, x, jobs_os, jobs_o = block(Cn, Gr, train)
        if G_real is None:
            G_solved[ti] = float(np.mean(Gr))
        Y = (p * f).sum(axis=1)
        I_nom = (p * i_real).sum(axis=1)
        G_nom = (p * ((Gr + train / pg)[:, None] * g_unit[None, :])).sum(axis=1)
        NX = (p * nx_real).sum(axis=1)
        # value added by sector must sum to GDP (Leontief identity, with prices)
        va = (p * x).sum(axis=1) - np.einsum("ni,ij,nj->n", p, c.A, x)
        resid_va = va - Y
        rev = T_ind + T_c + tax_q.sum(axis=1) + (levy if policy in ("ubi", "retraining") else 0)
        spend = G_nom + UI_q.sum(axis=1) + ubi_q.sum(axis=1) + intr_B
        NL_g = rev - spend
        NL_f = GOS - intr_L - T_c - levy - Div - I_nom
        S_h = YD_q - C_q
        lev_fd = levy if policy == "citizen_fund" else 0
        NL_fd = Div_fd + int_fd + lev_fd - fund_pay
        NL_row = -NX + int_row
        resid = S_h.sum(axis=1) + NL_f + NL_g + NL_fd + NL_row
        E_value = np.maximum(Div, 1) * 25.0
        buy = lev_fd * np.ones(n) if policy == "citizen_fund" else np.zeros(n)
        FA = FA + S_h + buy[:, None] * c.equity_q[None, :]
        Ffd = Ffd + NL_fd - buy
        phi = np.minimum(phi + buy / E_value, 0.99)
        B, Lf, Frow = B - NL_g, Lf - NL_f, Frow + NL_row
        resid_stock = FA.sum(axis=1) + Ffd + Frow - B - Lf
        jobs_q = jobs_o @ onehot
        W_q = jobs_q / c.jobs_per_worker
        vals = {"Y": Y, "Yreal": (f.sum(axis=1)), "C": Cn, "I": I_nom, "G": G_nom, "jobs": jobs_o.sum(axis=1),
                "workers": W_q.sum(axis=1), "unemployed": U_q.sum(axis=1), "WB": WB, "GOS": GOS, "B": B, "Lf": Lf,
                "Frow": Frow, "Ffd": Ffd, "phi": phi, "levy": levy, "resid_flow": resid, "resid_stock": resid_stock,
                "resid_va": resid_va, "iters": np.full(n, it), "solver_resid": np.full(n, res),
                "shortage": np.maximum(W_q - LF_q[None, :], 0).sum(axis=1),
                "hours_total": U.hours_from_jobs((jobs_q * h_q).sum(axis=1), c.weekly_hours)}
        for k, v in vals.items():
            out[k][:, ti] = v
        out["x"][:, ti], out["p"][:, ti] = x, p
        out["jobs_occ"][:, ti], out["f"][:, ti] = jobs_o, f
        out["jobs_sec"][:, ti] = (jobs_os / h_q[:, c.qmap][:, :, None]).sum(axis=1)
        out["YDreal_q"][:, ti] = YD_q / ((p * f).sum(axis=1) / f.sum(axis=1))[:, None]
        out["FA_q"][:, ti], out["U_q"][:, ti], out["jobs_q"][:, ti], out["hours_q"][:, ti] = FA, U_q, jobs_q, h_q
        Yreal_prev = f.sum(axis=1)
    out.update({"G_real_solved": G_solved, "k_mpc": k_mpc, "LF": c.emp_path / c.jobs_per_worker / (1 - c.u0)})
    if check:
        check_identities(out, c)
    return out


def check_identities(out: dict, c: MCalib, tol: float = 1e-7) -> None:
    scale = np.abs(out["Y"]).max()
    assert np.abs(out["resid_va"]).max() / scale < tol, "sector value added does not sum to GDP"
    assert np.abs(out["resid_flow"]).max() / scale < tol, "net lending does not sum to zero"
    assert np.abs(out["resid_stock"]).max() / scale < tol, "stocks do not balance"
    assert np.allclose(out["jobs_sec"].sum(axis=2), out["jobs"], rtol=1e-9), "sector jobs do not sum to total"
    assert np.max(out["solver_resid"]) < 1e-8, "solver did not converge"
    assert np.min(out["x"]) > 0 and np.min(out["p"]) > 0, "non-positive output or prices"
    for k in ("jobs", "workers", "WB", "C", "unemployed"):
        assert np.min(out[k]) >= 0, f"negative {k}"
