# Check of report Section 2.3.3 against the v2 PB code

Read-only check, 30 Nov 2026. No code, data or results were changed and nothing was re-solved. The saved runs were only read.

## Sources

| Short name | File (branch `pb-analysis-v2` of the nested collaboration repo, checked out at `06_Archive/Collaboration_v2`) |
|---|---|
| `drv` | `4_Joint_MILP/with_PB/PB Analysis/v2/pb_analysis_v2.py` |
| `rsv` | `4_Joint_MILP/with_PB/PB Analysis/v2/resolve_point.py` |
| `mdl` | `4_Joint_MILP/without_LCA/testjoint_PB.py` |
| `bau` | `4_Joint_MILP/without_LCA/joint_PB_BAU.py` |
| `runs` | `4_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json` (175 saved runs) |

- The code is identical at the commit that produced the runs (`3642508`) and at the branch tip (`ced7c66`); `git diff --stat 3642508 ced7c66` is empty.
- The tracked copies at `05_Joint_MILP/planetary_boundaries/pb_analysis_v2/pb_analysis_v2.py` and `05_Joint_MILP/cost_only/testjoint_PB.py` differ only in path constants changed in place, so the line numbers below hold for both.
- **Limitation:** the report's Eqs. 1, 3–5 and 7 and Table 1 are not in the workspace. The local Overleaf copy (`Report/FYR_Overleaf_Corrected/sections/03_methodology.tex`) is a template, and `08_Reports/formulations/joint_milp_mathematical_formulation.pdf` uses its own numbering. Where a claim depends on what those equations contain, the check uses the term lists given in the task and says so.

## 1. Claim-by-claim verdicts

### Opening paragraph

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| 1.1 | PB budgets enter through T = I_c / B_c^m | CORRECT | `drv:234` `ratio = {c: impact[c] / budgets[c] for c in CATS}  # dimensionless, O(1) rows` |
| 1.2 | The constraints are written as ratios (not I_c ≤ α·B_c) | CORRECT, with row scaling left out | `drv:241` `K * ratio[c] <= K * cap`; `drv:237` `K * mm.t_peak >= K * ratio[c]`. K = 1e3, retried at 1e6 on failure (`drv:211-214`, `drv:219-226`). Mathematically the same constraint; the scaling is numerical (see §3). |
| 1.3 | I_c is the annual impact of Eq. 7 | CORRECT for the terms listed in the task; Eq. 7 itself not available | Same expression object used in the constraints and in reporting: `drv:116-117` (`as_expressions=True`), rescored independently after each solve and matched to 1e-7 (`drv:200-207`). Term list in §2. |
| 1.4 | B_c^m from m ∈ {GVA, SQ} | CORRECT | `drv:53` `METHODS = ['GVA', 'SQ']`; `drv:266` `budgets = {'GVA': gva, 'SQ': sq}`. GVA: `drv:88-89` `SOS[c] * AF_GVA * S_GVA`. SQ: `drv:265` `bau[0.0]['impact'][c] / U_SQ[c]`, i.e. SQ budgets come from the BAU run at p = 0. The workbook budgets are read only for comparison (`drv:92-95`). |
| 1.5 | T ≤ 1 means the network is within its share of the safe operating space | CORRECT (interpretation) | Follows from 1.1. |
| 1.6 | Ratios put all nine categories on the same scale | CORRECT | `drv:234` comment "dimensionless, O(1) rows"; `drv:211-213`. |
| 1.7 | Budgets range from 1e-8 to 1e-2 in their own units | CORRECT but loose | From `runs` (`budgets`): GVA 1.842e-7 (AAL) to 6.698e-3 (FW); SQ 7.918e-8 (N) to 3.439e-4 (FW). All 18 lie in [1e-8, 1e-2], but the smallest is 7.9e-8, so "about 1e-7 to 1e-2" is closer. |

### Epsilon-constraint paragraph

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| 2.1 | Minimise cost Z (Eq. 1) | CORRECT if Eq. 1 = SC + IS + unmet-demand penalty + grid tie-break | The ε runs keep the model objective unchanged; only `pb_cap` is added (`drv:241`). `mdl:1273-1274` `joint_objective = total_cost_gbp + shortage_penalty_gbp + tiebreak_penalty_gbp`. `mdl:1267` total = SC + IS; `mdl:1268-1269` penalty `usd_to_gbp * 1e12 * Σ Slack` (zero, slack fixed); `mdl:1271-1272` tie-break `1e-4 GBP/kWh × Σ E_grid` (`mdl:189`). |
| 2.2 | Tie-break optimised but excluded from reported cost | CORRECT | `mdl:1270` "Solver-only tie-break … kept out of total_cost_gbp". `drv:152-154` records `total_cost` and `objective` separately; Z − Z0 in tables and figures uses `total_cost` (`drv:312`, `drv:492`). Saved example: cost-only p = 0.05 has objective − cost = GBP 6,309.92 (`runs`). |
| 2.3 | Every category capped at one common α | CORRECT | `drv:241` one scalar `cap` applied over `CATS`. |
| 2.4 | x = decision variables of Table 1; X = SC and coupling constraints (Eqs. 3–5) | IMPRECISE / cannot fully confirm | X also contains the IS block constraints (`mdl:1215-1241`), all variable bounds (e.g. per-line batch bounds `mdl:1187`), the fixed slack (`drv:114`) and the added row `B ≤ ub·W` (`drv:108-113`). That row does not change X (see 12 below). Whether Eqs. 3–5 cover the IS block cannot be checked without the report. |
| 2.5 | One α tightens every budget in proportion | CORRECT | `ratio ≤ α` ⇔ `I_c ≤ α·B_c` for every c. |
| 2.6 | "The solution at each α shows which category binds first" | IMPRECISE | The code records the binding category as the arg-max of T (`drv:161` `r['binding'] = max(r['T'], key=r['T'].get)`). It does not test which constraint is active. In all 153 accepted ε points, exactly one category is within 1e-4 (relative) of α and it is the arg-max, so the two agree for these runs. At p ≥ 0.05, max T equals α to ≤ 3e-14; at p = 0, integer batches leave max T up to 9.0e-6 below α. The binding category changes along some sweeps (SQ, p ≥ 0.05: CC → N → LSC), so the sweep shows the order of binding, not only the first. |
| 2.7 | Sweep starts at the largest T of the cost-only solution | CORRECT | `drv:275` `T0 = {c: base['impact'][c] / B[c] …}`; `drv:289` `a_max = max(T0.values())`. In `runs`, the first point equals α_max to 1e-12 for all 10 sweeps. |
| 2.8 | …"where the constraints are inactive" | IMPRECISE | At α_max the largest category's constraint holds with equality (it is tight), but it does not cut off the cost-only design. Z − Z0 = 0.00 and objective − objective0 = 0.00 at the α_max point of all 10 sweeps (`runs`). Better: "where the cost-only design is still feasible". |
| 2.9 | Sweep ends at the lowest attainable peak P* | IMPRECISE | `drv:289` `a_min = P * (1 + REL_TOL)` with `REL_TOL = 1e-4` (`drv:57`). The last point is P*(1 + 1e-4): GVA 0.420431 vs P* 0.420389; SQ 1.062826 vs P* 1.062719. |
| 2.10 | (implied) evenly spaced points | CORRECT, count not stated | `drv:290` `np.linspace(a_max, a_min, N_EPS)`, `N_EPS = 15` (`drv:56`). |
| 2.11 | α = 1 is used where it lies in the range | CORRECT | `drv:291-292` `if a_min <= 1.0 <= a_max: alphas.append(1.0)`. In `runs` it is added only for GVA at p = 0.05–0.25 (16 points). GVA p = 0 has α_max = 0.428, and SQ has α_min = 1.0628 at every p, so neither includes 1. |
| 2.12 | α = 1 gives the cost of meeting every budget | CORRECT | Saved GVA α = 1 points have T_CC = 1.000000 and are otherwise optimal ε solutions. |

### Peak-transgression paragraph

| # | Claim | Verdict | Evidence |
|---|---|---|---|
| 3.1 | P* = min t s.t. t ≥ T_c ∀c, x ∈ X | CORRECT | `drv:236-239`: `t_peak` (NonNegativeReals), rows `K * t_peak >= K * ratio[c]`, objective replaced by `t_peak`. No selector binaries ("plain epigraph", `drv:238`). Same `build()` as the ε runs (`drv:231`), so the constraints, the extra B ≤ ub·W row and the fixed slack are all identical. |
| 3.2 | Stage 1 ignores cost | CORRECT | `drv:239` `m.joint_objective.set_value(m.t_peak)`; no cost or tie-break term. Stage-1 designs cost about GBP 742–745M/yr in `runs` and are not real options. P* = 0.420389 (GVA) and 1.062719 (SQ) at every p, as expected because the impacts do not depend on price. |
| 3.3 | Stage 2 minimises cost with cap max(1, P*)(1 + δ) | CORRECT ("cost" = full Z incl. tie-break) | `drv:284` `cap=max(1.0, P) * (1 + REL_TOL)`. Stage 2 keeps `joint_objective` (`drv:241`, no `set_value`). **Stage 2 runs only for p ∈ {0, 0.05}** (`drv:283` `if p in MAIN_P`, `drv:54`). |
| 3.4 | δ = 1e-4 | CORRECT | `drv:57` `REL_TOL = 1e-4`. |
| 3.5 | δ "prevents infeasibility from numerical error" | NOT IN CODE | No comment or document in the code gives a reason for `REL_TOL`. It is plausible (P* comes from a solver to finite tolerance), but cannot be confirmed from the code. |
| 3.6 | If P* ≤ 1, every budget can be met | CORRECT | P*_GVA = 0.4204 (stage 1 MODELSTAT 1, gap 0). |
| 3.7 | …and stage 2 "reduces to hard budget constraints" | IMPRECISE | The cap is 1.0001, not 1. Saved stage 2, GVA, p = 0.05 has T_CC = 1.000100, i.e. the CC budget is exceeded by 0.01%. The ε point at α = 1 for the same case has T_CC = 1.000000 and costs GBP 24.60 more. |
| 3.8 | If P* > 1, no design meets all budgets | CORRECT | P*_SQ = 1.0627 from a stage-1 solve proved optimal (MODELSTAT 1, gap 0). |
| 3.9 | …"the result is the cheapest design at the smallest achievable overshoot" | IMPRECISE | It is the cheapest design (to MIP gap 1e-9) whose peak is at most P*(1 + 1e-4). Saved SQ stage 2 peaks: 1.062816 (p = 0) and 1.062826 (p = 0.05), vs P* = 1.062719. |
| 3.10 | Minimising the peak treats each boundary separately | CORRECT | One row per category (`drv:237`); there is no aggregate or weighted sum anywhere in the PB rows. The same holds for the ε rows. |
| 3.11 | Unmet-demand slack fixed to zero in all runs; demand met in full | CORRECT | `drv:114` `m.Slack.fix(0)` in `build()`, which every run uses (BAU, cost-only, ε, stage 1, stage 2; `drv:100-119`). Demand row `mdl:847` `D_l <= Sales + Slack` (`sales_activation=False`, `mdl:1170`). In `runs`: max slack 0.0, max unmet demand 4.27e-11 kg. The one unsolved point has no saved values. |

## 2. I_c terms in the code (item 2)

`mdl:1372-1519`, function `calculate_planetary_boundary_impacts`, per site j:

| Term in code | Quantity | Lines |
|---|---|---|
| SuperPro supplemental per-batch inventory (process materials, elementary exchanges); only rows with status `included` | batches × qty/batch | `mdl:1426`, `1453-1456` |
| Utilities: WFI (kg), chilled water, cooling water, steam (MJ) | batches × qty/batch | `mdl:1457-1464` |
| Electricity by source (grid, onshore wind) | E_j,e (kWh) | `mdl:1465-1468` |
| Plastic routing per polymer–route; route factor includes virgin production, autoclaving, residual treatment and credits | 1000 × Σ_l x_jprl (kg) | `mdl:1469-1476` |
| Utility water, gross (fresh + reused); the reuse credit sits inside the reuse factor | f_j + u_j (m³) | `mdl:1477-1485` |
| Wastewater: treatment and discharge, treatment for reuse | qDIR_j, qREU_j (m³) | `mdl:1486-1489` |
| Biomass to AD; the external-steam route uses the AD gas-supply factor as a proxy | bio_q_j,b (kg) | `mdl:1490-1499` |
| Plastic-waste transport, round trips: diesel HGV per vehicle-km; battery-electric HGV as 1.8 kWh/vehicle-km at the onshore-wind factor (proxy) | 2·d_jr·n_jrl | `mdl:1500-1519`; 1.8 kWh/vkm from `MILP_central_params.json` (`battery_electric_articulated_hgv.energy_consumption_kwh_per_vehicle_km`) |

Compared with the task's list (batch/utilities, electricity, plastic routing, waste transport, water, biomass):

- **In the code but not named in the list:** wastewater treatment (qDIR and qREU) as its own terms. It may fall under "water" in Eq. 7; check.
- **Not in the code:** product freight (it is in Z but has no PB impact), site construction and capital equipment, storage, the SUT fabrication proxy (`mdl:1536`, "excludes the SUT fabrication proxy"), the unresolved SuperPro inputs (`mdl:1426`; per the handoff: media, resins, buffers, membranes, effluent releases) and novel entities. If Eq. 7 has any of these, it does not match the code.
- **Proxies Eq. 7 should state:** battery-electric HGV (wind-kWh proxy) and external-steam biomass (AD factor).

## 3. Remaining checklist items

- **(1) Row scaling.** PB rows are K·T_c ≤ K·α (ε, stage 2) and K·t ≥ K·T_c (stage 1), with K = 1e3 first and 1e6 on failure (`drv:211-226`). Cost-only and BAU runs are unscaled (`drv:219`). In `runs`: 155 runs solved at 1e3, 7 unscaled, 12 needed the 1e6 retry, and 1 failed at both.
- **(5) Objective.** Confirmed in 2.1–2.2 and 3.3. Stage 1 is the only run type that does not minimise Z.
- **(6) Sweep.** All parts confirmed: one α (2.3), α_max (2.7), α_min = P*(1 + 1e-4) (2.9), 15 points (2.10), α = 1 added (2.11). So "ends at P*" is slightly imprecise.
- **(7) Binding.** The code records the arg-max of T, not an active-constraint test. For the saved runs it coincides with the only near-active category (2.6).
- **(8) Stage 1.** A plain epigraph with no cost term and no selector binaries, and the same X and fixed slack as the ε runs (3.1).
- **(9)–(10) Tolerance.** Confirmed: the stage-2 cap is 1.0001 when P* ≤ 1, and P*(1.0001) when P* > 1. Both statements hold only up to δ (3.7, 3.9).
- **(11) Slack.** Fixed to zero in every v2 run type (3.11).
- **(12) What else is in X:**
  - `B ≤ ub·W` for every USP, DSP and FF line (`drv:108-113`; BAU via `bau:35-39`). It is implied by the existing rows `T_g ≤ T_MAX·W_g` (`mdl:728`) and `B_g = W_g + (T_g − α_g·W_g)/r_g` (`mdl:738-741`; USP and DSP analogous at `mdl:746-756`): W = 0 gives T = 0, so B = 0. It is a valid inequality, so X is unchanged and only the LP relaxation tightens.
  - No PB-specific water bounds: the water variables have no explicit upper bounds (`mdl:1210-1214`) and are bounded by their balances.
  - Fixed BAU choices apply **only** to the two BAU runs (`bau:17-31`: no flows to non-landfill routes, no BEV trips, no wind, AD gas only, no reuse). They are not part of X for the PB-constrained runs. BAU is used to form the SQ budgets (`drv:265`).
- **(13) Wind price.** `price_wind = (1 + p)·price_grid` (`mdl:184-186`). It is not mentioned in 2.3.3, and it belongs in 2.4 as a scenario parameter. Values: p ∈ {0, 0.05, 0.10, 0.15, 0.25} for cost-only, stage 1 and ε (`drv:55`); stage 2 only for p ∈ {0, 0.05} (`drv:54`, `drv:283`).

## 4. What the text leaves out that a reader needs to reproduce the method

| Item | Where | Evidence |
|---|---|---|
| The sweep's last point is P*(1 + δ), not P* | 2.3.3 (fixed in LaTeX below) | `drv:289` |
| The binding category is defined as the one with the largest T at each α | 2.3.3 (fixed below) | `drv:161` |
| The stage-2 cap of 1 + δ means budgets are met to within 0.01%, not exactly | 2.3.3 (fixed below) | `drv:284`; `runs` T_CC = 1.0001 |
| SQ budgets are I_c of the BAU design / U_c, so they depend on the BAU definition and on the p = 0 BAU solve | 2.3.3, unless already in the budget section | `drv:265`, `bau:11-40` |
| The objective's grid tie-break is minimised but excluded from reported costs (only needed if Eq. 1 does not already say so) | 2.3.3, unless already with Eq. 1 | `mdl:1270-1274`, `drv:152-154` |
| BEV HGV wind-kWh proxy (1.8 kWh/vkm), external-steam AD proxy, unresolved SuperPro inputs excluded | With Eq. 7 (impact definition), not 2.4 | `mdl:1426`, `1490-1519` |
| B ≤ ub·W valid inequality added to all runs | 2.4 | `drv:108-113` |
| Row scaling 1e3, retry at 1e6, and why (unscaled rows gave false "integer unbounded" stops and non-monotone costs) | 2.4 | `drv:211-226` |
| MIP tolerance: optcr = 1e-9, optca = 0; accepted only if MODELSTAT 1, or 8 with relative gap ≤ 1e-9; post-solve bound and constraint check at 1e-5 | 2.4 | `mdl:36`, `mdl:1287`, `mdl:1348-1351`, `mdl:1297`, `mdl:1365` |
| Time limit 300 s per solve; failed ε points re-solved at 1,800 s | 2.4 | `drv:122`, `drv:130`; `rsv:5`, `rsv:9-11` |
| One omitted point: SQ, p = 0.15, α = 2.7014. After 1,800 s the gap was 1.6e-7 (about GBP 77), so it is left out of the figures | 2.4 | `runs` (status and note fields); `drv:489-491` |
| Wind-price scenarios p, and which method runs at which p | 2.4 | `drv:54-55`, `drv:267-298` |
| Point counts: 15 ε points per sweep (16 when α = 1 is added); 154 ε solves, 153 accepted; 175 saved runs in total | 2.4 | `drv:56`, `runs` |
| Impacts in the constraints are rescored independently after each solve and agree to 1e-7 | 2.4 | `drv:200-207` |
| Per-batch quantities reconciled against the PB factor workbook instead of the source-SHA check | 2.4 | `drv:65-85`, `drv:103` |
| Solver chain: Pyomo → GAMS writer → CPLEX | 2.4 | `mdl:35`, `mdl:1278-1290` |
| **GAMS, CPLEX and Pyomo versions** | 2.4 | **Not recorded** in the code, `runs` or `run_v2.log` (solves ran in temporary directories, `drv:133`). Cannot be confirmed. |

## 5. Corrected LaTeX (minimum changes)

```latex
\subsubsection{Integration of Planetary Boundary Constraints}

The planetary boundary budgets are added to the joint MILP through the transgression level of each category, the ratio of the network's annual impact to its allocated budget:
\begin{equation}
T^m_c = \frac{I_c}{B^m_c}
\end{equation}
Here $I_c$ is the annual impact from Eq.~(7) and $B^m_c$ is the budget from downscaling method $m \in \{\mathrm{GVA}, \mathrm{SQ}\}$. A value of $T^m_c \le 1$ means the network stays within its share of the safe operating space for category $c$. Writing the constraints as ratios also puts all nine categories on the same scale, since the budgets range from about $10^{-7}$ to $10^{-2}$ in their own units.

\paragraph{Epsilon-constraint method.} The trade-off between cost and planetary boundary performance is traced by minimising cost (Eq.~1) with every category capped at a common level $\alpha$:
\begin{equation}
\min_{x}\; Z(x) \quad \text{s.t.} \quad T^m_c(x) \le \alpha \;\; \forall c, \quad x \in X
\end{equation}
where $x$ is the vector of decision variables (Table~1) and $X$ the feasible region defined by the supply chain and coupling constraints (Eqs.~3--5). Applying one $\alpha$ to all categories tightens every budget in proportion, so the category with the largest transgression level at each $\alpha$ shows which budget is binding. The sweep runs over evenly spaced values of $\alpha$. It starts at the largest transgression level of the cost-only solution, where that solution is still feasible, and ends at $P^*_m(1+\delta)$, just above the lowest attainable peak $P^*_m$ defined below. The point $\alpha = 1$ is added where it lies in this range and gives the cost of meeting every budget.

\paragraph{Peak transgression.} The end point of the sweep is found by minimising the largest transgression level:
\begin{equation}
P^*_m = \min_{x,\,t}\; t \quad \text{s.t.} \quad t \ge T^m_c(x) \;\; \forall c, \quad x \in X
\end{equation}
Because this stage ignores cost, a second stage then minimises cost with every category capped at $\max(1, P^*_m)(1+\delta)$, where $\delta = 10^{-4}$ is a small relative tolerance. If $P^*_m \le 1$, every budget can be met and this stage reduces to the budget constraints, met to within $\delta$. If $P^*_m > 1$, no feasible design meets all budgets, and the result is the cheapest design whose peak is within $\delta$ of the smallest achievable overshoot. Minimising the peak treats each boundary separately, so a transgression in one category cannot be offset by spare budget in another. In all runs the unmet-demand slack is fixed to zero, so demand is met in full.
```

### Changes

1. "from $10^{-8}$ to $10^{-2}$" → "from about $10^{-7}$ to $10^{-2}$". The smallest of the 18 budgets is 7.9e-8.
2. "the solution at each $\alpha$ shows which category binds first" → "the category with the largest transgression level at each $\alpha$ shows which budget is binding". This matches how the code records it (`drv:161`), and the binding category changes along some sweeps.
3. Added "The sweep runs over evenly spaced values of $\alpha$." The number of points (15) goes in 2.4.
4. "where the constraints are inactive" → "where that solution is still feasible". At α_max the largest category's constraint is tight but does not change the solution.
5. "ends at the lowest attainable peak, $P^*_m$" → "ends at $P^*_m(1+\delta)$, just above the lowest attainable peak $P^*_m$ defined below".
6. "The point $\alpha = 1$, where it lies in this range, gives…" → "The point $\alpha = 1$ is added where it lies in this range and gives…". It is an extra point, not one of the evenly spaced values.
7. "where $\delta = 10^{-4}$ prevents infeasibility from numerical error" → "where $\delta = 10^{-4}$ is a small relative tolerance". The stated reason is not in the code. Keep the original wording only if you can source it.
8. "reduces to hard budget constraints" → "reduces to the budget constraints, met to within $\delta$". The saved GVA stage-2 solution at p = 0.05 has T_CC = 1.0001.
9. "the cheapest design at the smallest achievable overshoot" → "the cheapest design whose peak is within $\delta$ of the smallest achievable overshoot".

Unchanged but needing a check against the full report: that Eq. 1 includes the grid tie-break and the unmet-demand penalty; that Eqs. 3–5 together with "the supply chain constraints" cover the industrial-symbiosis block constraints; and that Eq. 7 lists the same terms as §2.
