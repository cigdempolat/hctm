# HCTM v2 — Mathematical model documentation

Time is in decimal years (`hctm.timeaxis`; end of year y = y + 11/12). Employment in workers, money in current
US dollars (millions in the economy model), shares in [0, 1] unless marked %. Parameter classes: O observed,
E estimated, L literature or official projection, X assumption, S scenario (`docs/parameter_registry.csv`).

## 1. AI capability (Phase 2) — `forecast/growth.py`, `forecast/capability.py`
- Task horizon h50(t): length of task (human minutes) an AI completes with 50% success, from METR runs (TH1.1).
  Per model: weighted logistic regression P(success) = σ(a + b·log2 minutes); h_p = 2^((logit p − a)/b).
- Frontier series log h(t) is forecast by five models: exponential (linear in log h), piecewise exponential,
  logistic, Gompertz and random walk. Residual bootstrap gives predictive samples.
- Ensemble weights w_m ∝ exp(−CRPS_m), CRPS from rolling-origin forecasts already scored at each origin.
  CRPS(F, y) = E|X − y| − ½E|X − X′|.
- Supervision time for a task of length L: review_share·L + (1 − p_success)·L (review_share = 0.2, X).

## 2. Technology diffusion (Phase 2) — `analysis/hier_adoption.py`
- share_it = K_i / (1 + exp(−r_i (t − t0_i))) + ε, ε ~ StudentT.
- logit(K_i/100) = κ_i ~ N(μ_κ, σ_κ); log r_i = α_family(i) + β·(takeoff year − 1950) + u_i.
- New technology diffusion time D = ln 81 / r (10% → 90%) from the posterior predictive of a new family;
  for gen AI, takeoff t0 = 2027 (X). Result: D median 12.2 years (90% 4.5–36.7).

## 3. Labor market (Phase 3) — `labor_v2/model.py`
Task weight: w = importance × relevance × frequency^γ (O*NET 2025; γ = 0.5, X).
Per occupation o: e1_o, e2_o = weighted share of task time labeled E1, E2 (Eloundou et al.); robot_o = share of
non-exposed task time matching a physical-task rule. Each task is in exactly one channel.

Hours saved at time t:
  S_o(t) = A_AI(t)·s_AI·(e1_o + e2_o·F_E2(t)) + A_R(t)·reach·robot_o
- F_E2(t) = σ((t − T_ww)/0.5), T_ww drawn from the Phase 2 P(work-week) curve (never, if the draw exceeds it).
- A_AI(t): logistic adoption fitted by importance sampling so that A_AI·potential matches the survey series of
  work hours saved (FRED/Bick-Blandin-Deming), prior D from §2; slope × accel after 2027 (S).
- A_R(t): logistic, center by scenario ± N(0,1), D ~ U(8, 15) (S, X).

Industry demand (BEA 2025): direct unit-cost change_j = −ls_j·Σ_o S_o WB_oj / WB_j (ls_j = compensation/gross
output, O); dp = pass_through·Lᵀ·direct; df = −ε·dp; dx_i = Σ_j L_ij f_j df_j / Σ_j L_ij f_j (L = total
requirements aggregated with final-demand weights, f = final demand by industry via the Make table).

Jobs: demand_o = Σ_j share_oj (1 + dx_j) × (1 − S_o); target_o = baseline_o(t) × demand_o, baseline from BLS
Employment Projections 2025–35 (linear). displaced = Σ max(b − target, 0); gained = Σ max(target − b, 0);
new work = ρ·displaced; new businesses = se·displaced; net = gained + new work + new businesses − displaced.
Wages: Δw_o = η (demand_o − 1).

## 4. Stock-flow consistent economy (Phase 4) — `economy/sfc.py`
Sectors: households q = 1..5 (worker pay fifths), firms, government, citizen fund, rest of world.
- Y = C + I + G + NX (solved each year by damped fixed point); N = (Y/p)/prod_t × λ_t, λ = 1 − S(1 − ρ);
  p = 1 − pass_through × 0.30 × S.
- WB_q = w_q N_q; T_ind = τ_ind Y; GOS = Y − WB − T_ind; profits = GOS − r·Lf; T_c = τ_c·profits;
  levy = θ·max(GOS − gos_share₀·Y, 0); Div = (1 − s_f)(profits − T_c − levy), split households (1 − φ) by
  ownership and fund φ.
- YD_q = WB_q + UI_q + transfers_q + Div_q + interest_q + UBI_q + fund_q − τ_w WB_q − τ_k(Div_q + interest_q).
- C_q = k·mpc_q·YD_q + a₂·FA_q (k scaled so 2025 consumption equals the BEA PCE share).
- Net lending: households Σ(YD − C); firms GOS − r·Lf − T_c − levy − Div − I; government revenue − spending;
  fund Div_fd + interest_fd + levy_fd − payout; ROW −NX + interest_row. Identities checked every year:
  Σ net lending = 0 and Σ FA_q + F_fund + F_row = B + Lf.
- No-AI run solves G so N follows the BLS projection; AI runs keep that real G path.

## 5. Causal evidence and sensitivity (Phase 5)
- Event study: log y_ot = a_o + g_{group,t} + Σ_k b_k x_o 1[t = k] + e (2022 reference, weights = 2022
  employment), optional x_o·(t − 2022) trend; cluster bootstrap by occupation; permutation within groups.
- Sobol: S_i = E[f_B (f_ABi − f_A)]/V, ST_i = E[(f_A − f_ABi)²]/(2V) (Saltelli 2010, Jansen).

## 6. Civilization modules (Phase 6) — `civilization/modules.py`
- AI use by age: logistic with ceiling c through the two Pew points (Feb 2024, Feb 2026); access multiplier =
  broadband(income)/broadband(all).
- Day: ATUS 2025 by age; workday rescales non-work activities to 24 h with work = 8.07 h; AI users save
  shares of purchasing, email, chores and learning time (X) → leisure; displaced: work → 1.5 h search/training +
  proportional reallocation. Expected day = Σ_state P(state) × day(state).
- Health: demand index (1 − s65) + s65·ratio; spending share path linear 18.0% (2024) → 20.3% (2033, CMS).
- Electricity: data-center share s → D = s/(1 − s)·N; added demand (D30 − D23)/(N + D23); price = elasticity ×
  added demand (X).

## 7. Validation (Phase 7) — `validation/phase7.py`, `validation/metrics.py`
MAE, MASE (vs last value), CRPS, PIT, 80% coverage, Brier on P(share ≥ 50%) for targets below 50% at origin,
leave-one-family-out for diffusion time, invariants on saved and randomized runs, seed stability.
