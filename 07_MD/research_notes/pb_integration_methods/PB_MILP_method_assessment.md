# Integrating planetary boundaries into the joint mAb MILP: method assessment

*Feasibility study, 17 November 2026. No code, data or results were modified and no optimisation was run. The bounds in §2 come from read-only arithmetic on the saved coefficient and budget files.*

This note builds on `joint_model.md`, `literature.md` and `pb_accounting.md` in this folder. I re-checked their main claims against the code and data, and they hold. The four findings in §2 are new. They change what each method can show in this model.

---

## 0. Bottom line

| Rank | Method | One-line role | Stays an MILP? | Extra model size | Can it become infeasible because of PBs? |
|---|---|---|---|---|---|
| **1** | **ε-constraint: cost vs normalised PB use** (lexicographic, AUGMECON-style refinement) | Main research framework. Shows how much each level of PB performance costs. | Yes | ≤9 linear rows, no new integers | **Yes, by design.** The result is itself a finding and is diagnosed with method 2. |
| **2** | **Minimax normalised PB utilisation** (Chebyshev / L∞ goal programming), followed by a cost tie-break | Feasibility test, headroom measure and the left anchor of method 1's front. | Yes | 1 continuous variable, ≤9 rows | **No.** It always returns the smallest achievable worst-case utilisation z\*. |
| **3** | **Weighted PB transgression minimisation** (Ehrenstein et al. 2020; ≡ one-sided Archimedean goal programming, L1) | Replicates the literature. Stress-tests budgets when caps cannot be met. | Yes | ≤9 continuous slacks, ≤9 rows | **No.** Slacks absorb excess. Under current budgets it returns 0 everywhere (see §2). |

**Implement first:** a shared, audited **PB expression layer**, then **method 1 with method 2 built in as its anchor solve**. Both need the same infrastructure. Method 2 is one extra variable on the same rows, and its optimum z\* is exactly the tightest ε for which method 1 is feasible. Method 3 comes third. Under the current conditional budgets it reduces to plain cost minimisation, so it only becomes informative in budget stress tests.

---

## 1. What the joint MILP actually is (verified in code)

**Structure.** Deterministic, one year, fixed capacity. Three sites (Oxford j1, Cambridge j2, Slough j3), one storage node, five demand zones, one aggregate mAb product and four candidate lines per stage. [`run_joint_milp.py`](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py) builds it as follows:

1. It solves Cian's supply-chain model ([`mAb_SupplyChain_v1.py:69`](../../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py)). It then **fixes** sites, scales, storage and line assignments (`Y_j, Y_ja, Y_k, Z_*, M_*`) and sets demand shortfall `Slack = 0` ([`run_joint_milp.py:70`](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py)). Integer batches `B_u, B_d, B_g`, line times, operating binaries `W` and product flows stay free.
2. It rebuilds the IS sparse matrix ([`run_master_MILP.py:1014`](../../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py)) and lifts it into a Pyomo block ([`run_joint_milp.py:110`](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py)). The `low_batch` flags and the four high/high/low equalities are removed. A new link sets `B_j(IS) = Σ_l B_g[...]` for each site (line 148).
3. IS decisions include integer site batches `B`, integer truck journeys `n[j,r,l]`, biomass destination binaries `bio_y` and mass `bio_q`, and polymer tonnes `x[j,p,r,l]`. They also cover electricity `E[j,grid|wind]` and the water terms `qDIR, qREU, u, f, d`.
4. Constraints ([`run_master_MILP.py:1093–1167`](../../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py)):
   * Σ B = 861 batches.
   * Polymer mass balances route only to eligible routes.
   * Truck payload: `x ≤ payload·n`.
   * Shared recycler caps, set to benchmark throughput: 464.8 t polyolefin and 268.8 t TPE.
   * One biomass destination per site.
   * Electricity: `Σ_e E[j,e] = 73,285.9 kWh × B_j`.
   * Water and wastewater balances, plus a cap on wastewater treatment.

**Objective** (line 168):

$$\min\; \underbrace{fx\cdot\text{expected\_cost} - \text{power\_removed} + \text{IS cash}}_{\texttt{private\_cost}} \;+\; 328.71\,\text{£/t}\cdot \text{GWP}/1000$$

**Environmental content.** Only GWP enters the optimisation, as an affine `LinearExpression(coeff, const)` ([`run_master_MILP.py:1206, 1250`](../../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py)). Freshwater, residual and circularity are reporting expressions only. DALY and species-yr are evaluated after the solve. There are **no PB terms in the MILP**. Saved optimum: 320/320/221 batches, £479,755,597/yr private cost and 4,628.7 tCO₂e, with 504 active rows. HiGHS reports a 0 gap.

**PB data that exist but are not attached** (both git-ignored, see §9):

* `07_PB/review/exploratory_readiness_20261116/decision_coefficients.json`. It holds 186 records (3 material cases × 2 accounting cases × 31). Each record gives Hartmann-characterised coefficients for 9 PB indicators per unit of `B, E[wind|grid], x[polymer, pathway], f, qDIR, qREU, bio_q[ad_external_steam]`.
* `07_PB/review/preconstraint_audit_20261114/conditional_network_budgets.json`. It holds four conditional network budgets per indicator, computed as β_k = SOS_k × Hartmann sector factor × network share.

---

## 2. Four findings that should shape the choice of method

These come from bounding each indicator over the feasible region. The fixed term is c_B × 861 batches. The electricity term covers 63.1 GWh at either all-grid or all-wind. Each polymer's routing term spans the min to max per-tonne coefficient over the listed pathways. Water and biomass terms are below 10⁻³ of every budget. All attributed coefficients are non-negative, so these are valid outer bounds on r_k = I_k/β_k. They are not solves.

| Indicator | r_k range, turnover/total-FCE budget | r_k range, turnover/total-GVA budget (smallest budget) | Swing from grid vs wind alone |
|---|---|---|---|
| Climate change | 0.063 – 0.34 | 0.13 – 0.70 | 0.25 |
| Ocean acidification | 0.020 – 0.11 | 0.041 – 0.22 | 0.078 |
| Aerosol loading | 0.016 – 0.068 | 0.033 – 0.14 | 0.050 |
| Biosphere integrity | 0.008 – 0.041 | 0.016 – 0.084 | 0.031 |
| Phosphorus | 0.010 – 0.019 | 0.020 – 0.040 | 0.008 |
| Freshwater, N, land, ozone | < 0.004 | < 0.008 | ≈0 |

*(Material case: solution-SBR, attributed. The legacy-foam case differs by < 2 %.)*

**F1: Under the current conditional budgets, no feasible plan transgresses any represented PB.** Even the worst plan stays below 1 (max ≈ 0.70, climate, all-grid, smallest budget). So:

* a strict ε = 1 cap never binds;
* Ehrenstein-style transgression is identically zero, so method 3 collapses to cost minimisation;
* minimax *utilisation* (method 2) and ε < 1 sweeps (method 1) are the only formulations that still discriminate between plans.

This holds only for the **partial** inventory. Freight, cold chain, media and buffer grades, full filter/assembly inventories, SEBS and novel entities are missing. The conclusion can change once those are added, or under a stricter allocation principle. That is why handling infeasibility (§5) still matters.

**F2: Electricity dominates the controllable burden, and the cost optimum already takes the low-PB option.** Wind is available at every site (`electricity_available = 1`, [`run_master_MILP.py:810`](../../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py)). It is already 100 % of supply at the cost optimum. A large part of the PB-minimising move is therefore already "free".

**F3: The accounting convention reverses the polymer-route trade-off.** Under **attributed (cut-off)** accounting, landfill has lower climate and phosphorus coefficients per tonne than mechanical recycling. For PP, climate is 5.3e-10 for landfill vs 6.6e-10 for recycling. Recycling's processing burden counts, but its avoided-virgin benefit does not. Under **external-credit** accounting, recycling is lowest (PP 3.6e-10). The current GWP objective is net of credits, which is why the cost/carbon optimum recycles. Consequences:

* An attributed PB optimiser will trade *towards landfill* against cost and circularity.
* A credit-based PB optimiser will probably agree with the cost optimum, so the frontier collapses to a point.

Every method inherits this. The convention must be fixed deliberately and reported as a sensitivity.

**F4: In the current data, moving batches between sites does not change PB burdens.** Every PB coefficient is the same at every site. B is fixed at 861 in total, and each site's E, x and water scale linearly with its own B. The only site-specific terms are waste-truck journeys `n`, which have **no** PB coefficient, and site capacity rows. So the joint model's distinctive lever, reallocating batches, cannot change any PB result. It only matters indirectly, through shared recycler and wastewater caps. A joint PB study with site-level meaning needs at least one of these:

* site-specific factors, such as regional grid mix, wind/PPA capacity per site or water-scarcity location;
* freight PB coefficients on `n` and on product shipments;
* letting capacity or line decisions vary.

Without one of these, PB-constrained "joint vs two-stage" comparisons will show identical PB outcomes.

---

## 3. Common notation: the PB expression layer every method needs

Let x ∈ X be the joint feasible set exactly as built today. Use **C(x) = `private_cost`**, without the £328.7/t carbon term. Keeping both a carbon price and a climate PB cap would value climate twice. Keep the carbon-valued optimum as a comparator instead.

For each indicator k ∈ K (|K| = 9) and one chosen material case, accounting case and electricity-balance case:

$$I_k(x) = c^{B}_k\sum_j B_j + \sum_{j,e} c^{E}_{k,e}E_{j,e} + \sum_{j,p,r,l} c^{x}_{k,p,\pi(r)}\,x_{j,p,r,l} + c^{f}_k\sum_j f_j + c^{q}_k\sum_j (q^{DIR}_j+q^{REU}_j) + c^{bio}_k\sum_j bio\_q_{j,\text{ext}} + I^0_k$$

$$r_k(x) = I_k(x)/\beta_k,\qquad \beta_k = \text{SOS}_k\cdot AF^{p,q}_{\text{sector}}\cdot s_{\text{network}} > 0 \;(\text{exogenous, fixed per run})$$

π(r) maps model routes to LCA pathways (`implementation_manifest.json → route_mapping`). Everything is affine in existing variables, so **every method below remains an MILP**. Write the rows directly in r_k. Raw coefficients go down to about 10⁻¹⁷, below HiGHS's 10⁻⁷ feasibility tolerance. Normalised r_k values sit around 10⁻²–10⁰.

---

## 4. Method 1 (recommended): ε-constraint on normalised PB use

### Mathematics

Payoff table: C\* = min C over X, plus r_k^min = min r_k over X for each k. Then, for each ε vector:

$$\textbf{Stage 1: } C_1^*(\varepsilon)=\min_{x\in X} C(x)\quad\text{s.t.}\quad r_k(x)\le \varepsilon_k\;\;\forall k$$

$$\textbf{Stage 2: } \min_{x\in X}\sum_k w_k r_k(x)\quad\text{s.t.}\quad r_k(x)\le\varepsilon_k,\;\; C(x)\le C_1^*(\varepsilon)+\delta_C$$

Stage 2 is the lexicographic refinement. It removes weakly efficient points where cost ties. This is the same "primary then secondary" device Ehrenstein et al. use and that `run_epsilon_constraint_pareto.py` already uses for GWP. It is also the idea behind AUGMECON (Mavrotas 2009).

Two ε designs:

* **Radial (common) ε**, with ε_k = ε for all k. This traces minimum cost against *maximum* utilisation, a readable 2-D curve from ε = max_k r_k(x_C\*) down to ε = z\* (the method-2 optimum).
* **Targeted ε**, for the 2–3 indicators that actually move: climate, ocean acidification and aerosol, which are strongly co-driven by electricity and polymer production. A full 9-D grid with m points per axis needs m⁹ solves and is not sensible. A correlation check of the controllable components (§2) justifies reducing the dimension.

### Why it fits this MILP

* It reuses the project's own design. `add_expression_upper_bound` ([`run_epsilon_constraint_pareto.py:347`](../../../03_Sequential_Modelling/industrial_symbiosis/code/run_epsilon_constraint_pareto.py)) already subtracts the affine constant from the cap. The script also has anchors, lexicographic stage 2 and `pareto_filter`.
* Each PB stays a separate hard limit. That matches the PB view that boundaries are not substitutable, and it matches how Hartmann budgets are used (burden ≤ allocated SOS).
* It handles unsupported Pareto points of a discrete model, which come from integer trucks and binary biomass destinations. Weighted sums cannot recover these.

### Infeasibility, trade-offs and cost

* If ε = 1 is infeasible, the solver returns *infeasible*. That is the finding: "no operating plan within these capacities meets all represented allocated budgets". Method 2 certifies it (z\* > 1, proven by its bound) and finds the nearest feasible ε. **Never** report relaxed caps (ε > 1) as compliance.
* Trade-offs show up as kinks in C₁\*(ε) where the plan switches, for example recycle→landfill (F3) or wind→grid if wind is capped.
* Cost of ambition is C₁\*(ε) − C\* in £ and in % of the controllable cost. About £480 m of the total is fixed, so percentages of total cost hide the trade-off.
* PB **shadow prices**: fix the integers at a stage-1 optimum, re-solve the LP, and read the duals λ_k of the r_k ≤ ε_k rows. This gives £ per unit of allocated safe operating space, a strong thesis result.

### Advantages and limitations

* **Advantages:**
  * Transparent.
  * Keeps every PB as a separate limit.
  * Reuses existing code.
  * Directly answers "what does staying within X % of our PB share cost?".
* **Limitations:**
  * Many solves.
  * Hard caps can be infeasible.
  * The ε grid encodes the researcher's preference.
  * Under F1 the strict ε = 1 run only reproduces the cost optimum, so ε < 1 ("headroom ambition") must be framed as precaution, not as a scientific requirement.

### Complexity and linearity

Each solve adds ≤ 9 rows and no integers, so the problem stays an MILP (NP-hard as before). The number of solves is about (1 + 9 anchors) + 2 × (number of grid points). `check_allocations.py` already solves 741 IS MILPs, so a 50–200-point radial sweep is plausible. Time it rather than assume. Use an absolute tolerance for δ_C, such as £1, not a relative one: relative gaps on a £4.8 × 10⁸ objective hide £10³-scale trade-offs.

### Research outputs

* Cost–PB-use frontier and break points with the corresponding decisions.
* Which PB binds first.
* PB shadow prices.
* The comparison against the carbon-priced optimum.
* How the frontier shifts across the 4 allocation × 3 material × 3 electricity × 2 accounting scenarios.

---

## 5. Method 2: minimax normalised PB utilisation (Chebyshev)

### Mathematics

$$\textbf{Stage 1: } z^*=\min_{x\in X,\,z} z\quad\text{s.t.}\quad r_k(x)\le z\;\;\forall k\quad[\text{optionally } C(x)\le C^*+\Delta C]$$

$$\textbf{Stage 2: } \min_{x\in X} C(x)\quad\text{s.t.}\quad r_k(x)\le z^*+\delta_z\;\;\forall k$$

An optional Stage 3 is the lexicographic minimax: fix the binding indicator, then minimise the next-largest r_k, and so on. It resolves ties when one indicator, such as climate, dominates. A weighted variant is r_k ≤ z / w_k. Weights could prioritise boundaries already transgressed globally (Richardson et al. 2023).

### Why it fits

* It needs one extra variable on the same rows as method 1.
* It cannot become infeasible because of PBs.
* It still gives information when every plan is below its budgets (F1), unlike excess-based objectives.

### Infeasibility, trade-offs and cost

* **z\* ≤ 1 if and only if all represented caps can be met simultaneously.** A proven bound above 1 certifies infeasibility. An incumbent above 1 alone does not.
* **1/z\* is the allocation headroom.** It is the factor by which every allocated budget could shrink before the network necessarily transgresses. That makes it a direct measure of robustness to the choice of allocation principle. Two figures bracket z\*. The lower bound comes from §2 and the upper bound from the saved plan's climate ratio, both under attributed accounting. Under the turnover/FCE budget, z\* lies between 0.063 and 0.069. Under turnover/GVA, it lies between 0.13 and 0.14. Climate binds in both. That implies roughly 7–16× headroom. Confirm with a solve.
* Comparing individual minima r_k^min with z\* separates "impossible on its own" (r_k^min > 1) from "impossible together" (all r_k^min ≤ 1 < z\*).
* Unlike a weighted sum, it does not let one boundary compensate for another.
* With no cost cap it may "buy" tiny improvements at large cost. The optional cost cap ΔC, or method 1, handles this.

### Advantages and limitations

* **Advantages:**
  * One solve.
  * Always feasible.
  * Clear feasibility certificate.
  * Identifies the bottleneck.
  * Gives a headroom metric.
* **Limitations:**
  * Without stage 3 it ignores indicators that do not bind.
  * Very sensitive to the smallest budget, the denominator.
  * Lowering utilisation below 1 is a precautionary choice, not a compliance requirement.

### Complexity and linearity

One continuous variable, ≤ 9 rows and 2–4 solves. Still an MILP.

### Research outputs

* z\* and the bottleneck PB in each scenario.
* The headroom factor 1/z\* under each allocation principle.
* The cost of the minimax plan relative to C\*.
* Individual vs joint feasibility.

---

## 6. Method 3: PB transgression minimisation (Ehrenstein et al. 2020)

### Mathematics

Ehrenstein et al. add a non-negative slack to each budget row (impact ≤ allocated SOS + slack). They penalise only the excess, normalised by the SOS, and optimise cost and summed normalised slack lexicographically, one as primary and the other constrained. In our notation:

$$\textbf{Stage 1: } T^*=\min_{x\in X,\,s\ge0}\sum_k w_k s_k\quad\text{s.t.}\quad r_k(x)\le 1+s_k\;\;\forall k$$

$$\textbf{Stage 2: } \min_{x\in X} C(x)\quad\text{s.t.}\quad \sum_k w_k s_k\le T^*+\delta_T$$

You can also reverse the order: minimise C first, then T subject to C ≤ C\* + δ.

### Why it fits

* It is the direct literature precedent: a MILP supply chain, linear LCI × CF coefficients and allocated SOS.
* It handles over-budget systems gracefully, which is the regime Ehrenstein's hydrogen case was in. There, climate and ocean-acidification boundaries stayed exceeded in all scenarios, by about 7× to more than 50× depending on scenario and downscaling.
* It will be needed if a complete inventory or a stricter allocation pushes the network over budget.

### Infeasibility, trade-offs and cost

* Never infeasible because of PBs.
* T\* > 0 measures the overshoot that cannot be avoided.
* Burden-shifting is allowed: a 0.1 cut in one boundary's excess offsets a 0.1 rise in another. That compensation is a value judgement and must be stated.
* **Under the current budgets T\* = 0 for every feasible plan (F1).** Stage 2 then returns exactly the private-cost optimum. In the current data this method shows nothing on its own, which is why it ranks third.

### Advantages and limitations

* **Advantages:**
  * Strongest precedent.
  * Always feasible.
  * Interpretable "amount of transgression".
  * Easy to linearise.
* **Limitations:**
  * Flat at zero whenever the system is within budget, so it gives no credit for headroom.
  * Allows compensation between boundaries.
  * Sensitive to weights and to small denominators.

### Complexity and linearity

≤ 9 continuous slacks, ≤ 9 rows and 2 solves. Still an MILP.

### Research outputs

* Replication of the Ehrenstein workflow on a pharmaceutical supply chain.
* Under stress-tested budgets: which PBs remain transgressed, by how much, and at what cost to reduce them.
* How much burden shifts compared with method 2.

---

## 7. Which formulations are genuinely different and which are the same

* **Transgression minimisation ≡ one-sided weighted (Archimedean) goal programming.** With goals r_k + d_k⁻ − d_k⁺ = τ_k, d ≥ 0, and objective min Σ w_k d_k⁺, eliminating d⁻ gives r_k ≤ τ_k + d_k⁺. That is method 3 with s_k = d_k⁺ and τ_k = 1. A GP with "precautionary targets" τ_k < 1 is method 3 with scaled budgets. **It is not a fourth method.**
* **Minimax-excess GP** (min t, r_k ≤ 1 + t, t ≥ 0) has optimum max(0, z\* − 1). It carries the same information as method 2 above 1 and none below 1. Under F1 it is useless here.
* **Method 2 vs method 1 (radial).** The smallest common ε at which method 1 is feasible equals z\*. Method 2 is therefore the anchor of method 1's front. The two answer different questions: method 2 asks for the best achievable environmental position, method 1 for the cost of each position. They share the same infrastructure.
* **Method 2 vs method 3.** These are genuinely different aggregation policies: L∞, no compensation and informative below budget, against L1, compensatory and zero below budget. They can choose different plans when two boundaries trade off.
* **Lexicographic (pre-emptive) GP** sets priorities among PBs. It changes the order of solves, not the accounting model.
* **"Multi-objective optimisation"** is the umbrella term. Methods 1–3 are ways of generating or choosing points on that front.
* **Orthogonal axis: how budgets are treated vs how impacts are scalarised.** A robust or scenario version, r_{k,ω}(x) ≤ ε for all ω in a set of allocation, material and electricity scenarios, can be layered on any of the three. It stays an MILP, with |K|·|Ω| rows. It answers a different question, about normative and epistemic uncertainty in β and c, rather than being a competing scalarisation.

---

## 8. Formulations considered and not ranked

* **Monetised weighted sum** (extending the current £/tCO₂e approach to PB categories). It mixes PB quotas with monetary preference, lets boundaries compensate each other, misses unsupported discrete Pareto points, and has no defensible £ value for most PB control variables. Keep it only as the existing carbon-priced comparator.
* **Full 9-objective Pareto enumeration (AUGMECON on all k).** It needs m⁹ solves, and the controllable components are highly correlated (F2). Reduce the dimension first.
* **Chance-constrained PB caps.** They need probabilities that do not exist for normative allocation choices. They add binaries or conic structure.
* **Quadratic or squared-deviation GP.** It makes the model an MIQP for no benefit.
* **Endogenous allocation** (β depending on modelled turnover or GVA). Ratios r_k = I_k/β(x) become fractional or nonlinear and let the model enlarge its own budget. Keep β exogenous; output and demand are fixed anyway.

---

## 9. Code components that would need to change (none changed yet)

| Component | Location | Change needed |
|---|---|---|
| PB data adapter (**new**) | e.g. `05_Joint_MILP/pb_layer.py` | Load `decision_coefficients.json` and `conditional_network_budgets.json`. Select one material, accounting, electricity-balance and allocation scenario. Validate units, nulls and the route→pathway map. Return {k: (coeff by `core.index` key, const, β_k)}. |
| PB expressions | `attach_is`, [`run_joint_milp.py:151–163`](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py) | Next to `b.gwp_kg`, build `b.pb_ratio[k]` with the existing `expression()` pattern. Keep the constant term. |
| Objective switch | [`run_joint_milp.py:164–169`](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py) | Make `joint_objective` selectable: `private_cost` (methods 1 and 3, stage 2), `z` (method 2) or Σ w s (method 3). Remove the carbon term in PB runs. |
| Model factory | `main()`, [`run_joint_milp.py:204–245`](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py) | Separate "build fixed joint model" from "run the benchmark comparison" so anchors and sweeps can rebuild or modify one model. |
| Solver wrapper | `solve()`, [`run_joint_milp.py:32`](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py) | Return infeasible status instead of raising, so ε-sweeps can continue. Use objective-specific absolute gaps: £ for cost, about 1e-9 for z. |
| Validation and scoring | `score()` (172), `extract_joint()` (195), checks in `main()` (≈237–245) | Add per-indicator I_k, r_k and excess. Make the "joint ≤ benchmark" and lower-bound checks depend on the objective, since they currently assume the £ objective. Reconstruct PB values independently from the coefficients. |
| Biomass and freight scope | `bio_y`/`bio_q` vars; `n` | Fix `bio_y` to `ad_external_steam` (the gas route has no PB coefficients). Report that `n` and product freight carry no PB burden (F4). |
| IS standalone model (optional) | `build_linear_model`, [`run_master_MILP.py:1250`](../../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py) | Add `pb_k` `LinearExpression`s so the two-stage benchmark is PB-scored on the same basis. Note that `solve_model`'s cost-tie canonicalisation (line 1627) changes biomass decisions after the solve and is not PB-aware. |
| ε-sweep driver (**new**) | modelled on `run_epsilon_constraint_pareto.py` (347, 454, 761) | Port the anchor, cap, lexicographic, Pareto-filter and checkpoint logic to the joint Pyomo model. Do not reuse its standalone high/high/low IS constraints. |
| Exhaustive cross-check | `check_allocations.py` | It is cost-objective-specific. Either extend it to score PB r_k for each split, which is cheap since F4 makes PB split-invariant, or document that it validates only the cost objective. |
| Data versioning | `.gitignore:41` ignores `/07_PB/review/` | The coefficient and budget files your partner needs are **not in git**. Promote a frozen copy to `07_PB/data/` with a hash, or share it separately. |

---

## 10. Recommended first implementation

1. **PB layer and replay test.** Score the saved two-stage and joint plans. Reproduce the review package's annual subtotals, which it reports to a maximum relative error of 5.4e-10.
2. **Payoff table.** Compute C\* (private cost, carbon term removed; it is not guaranteed to equal the current carbon-priced plan) and r_k^min for each of the 9 indicators.
3. **Method 2 anchor.** Compute z\*, the bottleneck and 1/z\* in each of the 4 allocation scenarios × 2 accounting cases.
4. **Method 1 radial sweep** from ε = max r_k(x_C\*) down to z\*, with stage 2 refinement and integer-fixed duals at break points.
5. **Stress tests**, where methods 1 and 3 become informative:
   * Ehrenstein-style status-quo or tighter downscaling;
   * budgets scaled until infeasible;
   * a grid-only or wind-capped electricity case;
   * the full set of 3 electricity balances × 3 material cases.
6. **Method 3** as the literature-replication comparator in any scenario where z\* > 1.

**Expected outcome to frame in advance.** In the central data, the strict-PB optimum will equal the private-cost optimum, so the network is "within" every represented share. The interesting results are the headroom, the attributed-vs-credit reversal in waste routing and the stress-test thresholds. To give the *joint* site allocation any PB meaning, add a site-differentiated driver (F4).

---

## 11. Missing data and methodological assumptions

* **Inventory gaps** (null in `implementation_manifest.json`, not zero):
  * freight and cold-chain PB coefficients for `n` and product shipments;
  * media, buffer and pharma-grade chemicals;
  * complete filter, assembly and sterilisation inventories;
  * an exact SEBS TPE dataset (only two SBR proxies);
  * biomass gas and heat conversion;
  * reuse polishing;
  * 470 elementary flows that are not fully characterised.
* **PB coverage** (Hartmann et al. 2026): no novel entities; only one control variable each for climate and biosphere integrity; no regionalised categories, so freshwater use is not basin-specific; nitrogen needs the added N-supply flow. The characterisation factors are for ecoinvent 3.10.1, applied to a 3.12 cut-off background through audited mapping.
* **Allocation:**
  * β_k is a normative choice. The four conditional budgets differ by about 2×.
  * Ehrenstein et al. show that switching the downscaling principle changes which PBs are transgressed.
  * Hartmann's total-value factors are not additive across sectors.
  * The network-share assumptions are: turnover ≈ output, USD2019 deflation and a fixed 2022 sector reference.
* **Temporal matching:** annual flows are compared with annual budgets. The land-system SOS is a stock (land available for occupation) and is characterised through occupation flows, which needs careful temporal interpretation.
* **Credit convention (F3):** attributed vs external-credit accounting reverses the route preference. Decide which one is primary and run the other as a sensitivity.
* **Electricity basis:** 63.1, 27.1 or 52.1 GWh/yr. The current model hard-codes the batch-scaled 63.1 GWh. The others need fixed site and line terms; these are constants at fixed configuration.
* **Site neutrality (F4)** and **capacity assumptions:** recycler caps equal benchmark throughput, not commercial capacity; capacities, lines and demand are fixed. Any infeasibility finding is conditional on these.
* **Objective basis:** use private cost with no carbon price in PB runs, and recompute C\*.
* **Uncertainty in the SOS itself:** the zone of increasing risk. Targets τ < 1 are a precautionary choice and must be labelled that way.

---

## Sources

* Ehrenstein M., Galán-Martín Á., Tulus V., Guillén-Gosálbez G. (2020). *Optimising fuel supply chains within planetary boundaries: a case study of hydrogen for road transport in the UK.* Applied Energy 276, 115486. doi:10.1016/j.apenergy.2020.115486. Local copy: `~/Downloads/Optimising fuel supply chains within planetary boundaries.pdf` (method: §3.2, Eqs. 3–10; results: §5).
* Hartmann J.M., Shu D.Y., Bardow A., von der Assen N. (2026). *Allocation and characterisation factors for absolute environmental sustainability assessment.* Scientific Data 13, 970. doi:10.1038/s41597-026-07797-w. Local copy: `~/Downloads/` and `/Users/a/FYR/Paper/` (allocation principles: Eqs. 1–10; CF scope and limitations: Methods and Usage Notes).
* Mavrotas G. (2009). *Effective implementation of the ε-constraint method in multi-objective mathematical programming problems.* Applied Mathematics and Computation 213, 455–465.
* Richardson K. et al. (2023). *Earth beyond six of nine planetary boundaries.* Science Advances 9, eadh2458. Cited here only as a possible basis for priority weights.
* Repository: `05_Joint_MILP/`, `04_Industrial_Symbiosis_MILP/code/`, `07_PB/review/exploratory_readiness_20261116/`, `07_PB/review/preconstraint_audit_20261114/`.
