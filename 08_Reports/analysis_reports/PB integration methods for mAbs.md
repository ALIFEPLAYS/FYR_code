**PB integration methods for your mAb MILP**

**Recommendation: investigate ε-constraint optimisation first, use minimax PB utilisation as the initial feasibility diagnostic, and compare positive-transgression minimisation as the Ehrenstein-based alternative.** These formulations preserve the existing MILP structure when PB impacts are affine and allocated budgets are fixed parameters. The immediate implementation requirement is a validated connection between the prepared PB coefficients and the joint decision variables. Your repository already contains much of that preparation, including conditional budgets, but it does not yet contain a PB-constrained joint optimisation. Moreover, the latest partial PB reconstruction lies below its conditional budgets, so a transgression-only objective could have a large zero-valued region. That finding makes environmental headroom and cost frontiers especially useful research questions; it does not establish absolute sustainability.

This assessment inspected the implemented model, its saved outputs, and the newer PB review packages. No optimisation or LCA calculation was rerun, and no code or model outputs were modified. Numerical PB ratios below are read-only arithmetic on existing files, not newly solved results.

| Rank and formulation | Mathematical policy | Why it fits this model | Infeasibility and cost | Added model size; principal limitation |
|---|---|---|---|---|
| **1. ε-constraint cost–PB optimisation** | Minimise private cost subject to an individual cap on every assessed PB ratio; vary selected caps to construct trade-off curves. | Fits the existing affine expression architecture and builds on your standalone cost–GWP ε-constraint work. Directly answers what stronger environmental performance costs. | Strict caps can be infeasible. Diagnose this explicitly; relaxed caps describe exceedance, not compliance. | $K$ linear rows, no new integer variables per solve. Many solves are needed; a radial sweep is only a projection of the full Pareto surface. |
| **2. Minimax normalised PB utilisation** | Minimise the largest impact/budget ratio, optionally under a private-cost ceiling. | Remains informative even when every ratio is below one; identifies the limiting PB and smallest achievable worst utilisation. | Does not make an otherwise feasible physical/cost-capped model infeasible. An optimum at or below one establishes simultaneous satisfaction of the represented caps. | One continuous variable and $K$ rows. Focuses on the worst indicator and requires refinement to distinguish ties. |
| **3. Sum of positive normalised transgressions** | Minimise weighted positive exceedances above impact/budget ratio one, with an optional cost ceiling. | Closest direct adaptation of Ehrenstein; a useful comparator when complete inventories or stricter allocations produce unavoidable exceedance. | Unbounded environmental slacks absorb PB infeasibility while retaining service constraints. Use a cost ceiling or cost/environment frontier. | $K$ continuous variables and $K$ rows. Zero below all limits; permits trade-offs among exceeded boundaries. Equivalent to one-sided weighted goal programming. |

Here $K$ denotes the assessed indicators, currently nine in the prepared package. All three remain MILPs and retain the original mixed-integer computational difficulty; the small number of added rows does not guarantee short solve times.

**What your joint model actually does.** The implemented problem is a deterministic annual operating model with three manufacturing sites, one storage node, five demand zones, one aggregate mAb product, and a 1,000 L scale. Demand is 4,000 kg/year and output is 4.65 kg/batch. The industrial-symbiosis model fixes annual production at 861 batches, corresponding to 4,003.65 kg. The original supply model is solved first, after which site, scale, storage and line assignments are fixed. The joint model retains operational choices such as integer batch allocations, product assignments, operating times, shipments and symbiosis flows. It is therefore a joint operational optimisation within inherited capacity, rather than unrestricted network redesign. [Supply sets and variables](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py:74), [annual inputs](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py:638), [capacity-fixing logic](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py:70).

The supply-chain constraints enforce manufacturing-stage balances, time and batch-cycle limits, shipment balances, zero inventories and demand fulfilment. Demand shortfall is fixed to zero. The symbiosis block adds polymer routing $x$, grid/wind electricity $E$, integer truck journeys $n$, biomass destination binaries and route mass $bio_q$, fresh utility water $f$, wastewater treatment/reuse $qDIR,qREU$, recovered water and discharge. Constraints conserve waste, respect route eligibility and shared recycling capacities, enforce payload limits and site water/electricity balances, and select biomass destinations. Crucially, each site's symbiosis batch variable $B_j$ is linked to completed fill-and-finish batches, so relocating manufacture relocates its waste and utility requirements. [Supply constraints](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py:422), [IS variables and constraints](../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py:1034), [joint linkage](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py:110).

The current objective is

\[
\min\; C$x$+\text{shortage penalty}+p_{CO_2}\,GWP$x$/1000,
\]

where `private_cost` $C$ equals currency-converted upstream expected cost, minus the original electricity bill, plus symbiosis cash cost. Removing that electricity bill prevents double charging when the joint model chooses its electricity source. The saved carbon value is £328.714056/tCO₂e. This is monetary cost plus monetised climate impact; **it is not multi-PB optimisation**. Freshwater withdrawal, circularity/residual quantities and post-solve DALY/ecosystem damages do not become PB objectives merely because they are available. In particular, freshwater withdrawal is not interchangeable with a PB-characterised freshwater indicator. [Objective](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py:151), [environmental expression registry](../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py:1250), [endpoint evaluation](../../03_Sequential_Modelling/industrial_symbiosis/code/run_master_MILP.py:2027).

For the proposed study, use **private cost** as the economic criterion and retain the present carbon-priced solution as a benchmark. Otherwise, a PB experiment also inherits an additional climate preference, making interpretation harder. Preserve full demand service in all formulations: permitting unmet demand to remove environmental pressure would change the functional service being compared.

**The common mathematical layer.** Let $x\in X$ represent the existing joint physical feasible region. For indicator $k$, define the annual-system impact and normalised utilisation as

\[
I_k$x$=a_k^\top x+b_k,\qquad
r_k$x$=\frac{I_k$x$}{\beta_k},\qquad \beta_k>0.
\]

Here $\beta_k$ is the allocated safe operating space for the same functional service, period, geographical scope and characterisation convention. The annual activity inventory can produce different PB control-variable units; it should not be compared with a conventional LCIA number bearing a similar name. Constants $b_k$ must remain in caps, ratios and reported totals, even when they do not affect an unconstrained objective's minimiser.

Your November 16 package already contains **186 coefficient records: three material cases × two accounting cases × 31 records**, each carrying nine indicators. A selected case covers batch $B$, wind/grid $E$, polymer routing $x$, fresh water $f$, direct/reuse wastewater treatment, and one biomass route. An indicative expression is

\[
\begin{aligned}
I_k$x$={}&a^B_k\sum_j B_j+\sum_{j,e}a^E_{ke}E_{je}
+\sum_{j,p,r,\ell}a^x_{kpr}x_{jpr\ell}\\
&+a^f_k\sum_j f_j+a^q_k\sum_j(qDIR_j+qREU_j)
+a^{bio}_k\sum_j bio\_q_{j,external}+b_k.
\end{aligned}
\]

This is an integration template, not a claim that the current inventory is complete. The exported batch factors include represented non-electric utilities, chemicals and partial fabrication; polymer factors already include virgin resin and relevant treatment/autoclaving; electricity is separate. Reintroducing stage totals or old GWP adders would double count. Preserve original route eligibility even where a coefficient exists. [Coefficient contract](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/README.md:43), [coefficient construction](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/prepare_coefficients.py:99).

Use a fixed budget vector for each allocation scenario. The newer review supplies four conditional budget cases even though the older production allocation configuration remains incomplete. Do not allow the optimiser to enlarge its entitlement by choosing an advantageous accounting denominator. Decision-dependent budgets can also make normalised objectives fractional or bilinear. The prepared raw PB coefficients can be extremely small, so normalise rows before solving and set tolerances in dimensionless units. [Conditional budgets](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/conditional_network_budgets.json:1), [allocation assumptions](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/allocation_review.json:91).

**1. ε-constraint optimisation: the main research framework.** Solve

\[
\min_{x\in X} C$x$
\quad\text{subject to}\quad r_k$x$\le\varepsilon_k\quad\forall k.
\]

Setting every $\varepsilon_k=1$ asks for the cheapest design satisfying every represented allocated limit. Varying selected caps reveals the incremental cost of environmental improvement and the associated switches in batch allocation, power source, recycling, biomass and water treatment. A common scalar $\varepsilon_k=\varepsilon$ gives an interpretable cost-versus-worst-utilisation curve. It does **not** enumerate the full multidimensional PB Pareto surface.

Your existing ε-constraint code already constructs private-cost/GWP anchors and refines tied cost optima. However, it solves the standalone IS problem; its feasible set must not replace the joint supply-chain model. Reuse its orchestration ideas and affine-cap handling. A suitable refinement is to retain (C$x$\le C_{opt}+\tau_C) and minimise a strictly positive weighted sum of the PB ratios. With zero tolerance this removes environmentally dominated ties at the selected cost; a nonzero tolerance deliberately permits a small cost increase. Mavrotas provides the relevant augmented ε-constraint precedent. [Existing ε driver](../../03_Sequential_Modelling/industrial_symbiosis/code/run_epsilon_constraint_pareto.py:12), [affine cap helper](../../03_Sequential_Modelling/industrial_symbiosis/code/run_epsilon_constraint_pareto.py:347), [Mavrotas, 2009](https://doi.org/10.1016/j.amc.2009.03.037).

The main limitation is infeasibility at strict caps. Record it explicitly, diagnose it with method 2, and only then explore transparently relaxed caps or a cost–transgression frontier. An $\varepsilon>1$ result is not compliant. Conversely, an $\varepsilon<1$ target represents additional environmental ambition, not a revised scientific PB. If the private-cost optimum already satisfies all audited limits, an unchanged solution is a meaningful finding; do not shrink allocations merely to force visible changes.

Each solve adds $K$ linear constraints and no new integer variables. A sweep of $N$ cap settings needs approximately $N$ solves, or more with lexicographic refinement. A full grid with $m$ values for each of $K$ indicators can require $m^K$ solves, so targeted or adaptive exploration is preferable. Useful outputs include cost premiums, discontinuous decision changes, binding indicators and environmental trade-offs along selected frontier slices.

**2. Minimax utilisation: the most informative first diagnostic.** Compute the private-cost anchor (C_{min}=\min_{x\in X}C$x$), then solve

\[
\min_{x,z} z
\quad\text{subject to}\quad x\in X,\;r_k$x$\le z\;\forall k,\;z\ge0,
\]
\[
C$x$\le C_{min}+\Delta C\qquad\text{if an affordability limit is intended.}
\]

The nonnegative $z$ is appropriate to the primary attributed coefficients, which are nonnegative. Net-credit cases need a separately stated interpretation. A value $z^*=0.8$ means the worst represented burden uses 80% of its allocation; $z^*=1.4$ means the best achievable worst ratio is 140%. Without a cost ceiling, this measures the technological/operational limit within $X$. With one, it measures that limit at the chosen affordability level. Follow it with cost minimisation subject to $z\le z^*+\tau_z$; an additional positive-weight impact refinement can resolve remaining environmental ties.

Provided the original physical/cost-capped set is feasible, $z^*\le1$ **if and only if** the represented PB caps can be satisfied together. Solver evidence matters: a feasible incumbent with all ratios at or below one proves feasibility; a certified lower bound above one proves impossibility within the model. An incumbent above one, without such a bound, does not. Separate solves of $\min_X r_k$ identify individually impossible boundaries; individually feasible minima do not establish simultaneous feasibility.

This formulation avoids concentrating a severe relative burden in one boundary simply to reduce total excess elsewhere. It remains responsive below the thresholds, unlike minimax *excess*, which would constrain $r_k\le1+t,\;t\ge0$ and become flat at zero. Its limitations are sensitivity to allocated denominators, dominance by one bottleneck and indifference among nonbinding indicators. An unrestricted environmental optimum can also pay greatly for a small improvement; the cost ceiling or a cost–$z$ frontier addresses that. It adds one continuous variable and $K$ rows. The Chebyshev connection is methodological; this proposed PB-ratio adaptation is not a claim that Ehrenstein implemented it. General discrete multiobjective results also explain why weighted sums can miss unsupported compromises and why Chebyshev ties need care. [Helfrich et al., 2023](https://link.springer.com/article/10.1007/s10898-023-01284-x).

**3. Positive transgression minimisation: the direct literature comparator.** Introduce

\[
s_k\ge r_k$x$-1,\qquad s_k\ge0,
\]
\[
\min_{x,s}T=\sum_k w_k s_k,\qquad w_k>0,\qquad x\in X,
\]

with the same optional private-cost ceiling. Then minimise cost while retaining $T\le T^*+\tau_T$. At the environmental optimum, the slacks equal positive normalised exceedance. Recompute actual excesses from impacts when reporting, since auxiliary slacks in later stages need not be individually tight.

Ehrenstein's fuel-chain formulation uses impact divided by allocated safe operating space, nonnegative slack in each PB limit, and cost alongside the sum of normalised slacks, with sequential objective refinement. Exact equations were checked in the author's thesis chapter reproducing this work; the original article PDF was not directly retrievable. Its hydrogen case could not meet every considered limit simultaneously, which is precedent for handling infeasibility, not evidence that your mAb model is infeasible. [Ehrenstein et al., 2020](https://doi.org/10.1016/j.apenergy.2020.115486), [author thesis, Chapter 4, equations 4.8–4.10](https://spiral.imperial.ac.uk/bitstreams/e0f1760f-068c-4dda-87d1-92b8d1485da8/download).

With a feasible physical/cost-capped set and unbounded PB slacks, environmental targets cannot themselves make this formulation infeasible. A zero optimum means all represented limits are satisfied; a positive certified optimum measures unavoidable aggregate exceedance under the stated assumptions. It adds $K$ continuous variables and $K$ rows. It produces a boundary-by-boundary overshoot decomposition and a cost–excess frontier, useful for comparison with the fuel-chain literature.

Its main weakness here is that every below-budget design receives zero excess. It also permits compensation among *positive* violations: a reduction in one can justify increased violation of another. Below-limit headroom does not cancel overshoot, which is preferable to summing signed deviations, but the weighted total still encodes a preference rather than physical substitutability between Earth-system processes. Equal weights are a transparent starting scenario, not an objectively neutral ecological judgement.

The equivalence to goal programming is exact for

\[
r_k+d_k^- -d_k^+=1,\qquad d_k^-,d_k^+\ge0,
\qquad\min\sum_k w_kd_k^+.
\]

Eliminating the underachievement variables gives the positive-transgression formulation. Therefore **do not rank this and one-sided weighted goal programming as separate methods**. Symmetric goal penalties would also penalise being below a PB target, which is usually inappropriate. Minimax utilisation uses a different aggregation policy, while ε-constraint is a framework that can itself constrain utilisation or transgression. These are three useful formulations, not three mathematically unrelated families; generic “multi-objective optimisation” is their umbrella.

**What the existing PB numbers do—and do not—show.** Dividing the November 16 `joint`/`attributed` legacy reconstruction by the four November 14 budget vectors gives maximum ratios of approximately **0.06910, 0.14169, 0.06737 and 0.06065**. Climate is the largest in each case, and all 36 indicator–allocation combinations are below one. Consequently, positive transgression evaluated at this recorded point is already zero. [Reconstructed impacts](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/legacy_reconstruction_check.json:1), [conditional budgets](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/conditional_network_budgets.json:1).

These are **partial-inventory, conditional-allocation arithmetic**, not a complete feasibility result. There is also a provenance distinction to resolve: this PB comparison uses batches 328/328/205, whereas the saved joint optimisation comparison reports 320/320/221. Neither should silently stand in for a newly established private-cost optimum. Replay the eventual common PB expression layer against the exact solution, inputs and scenario used in each optimisation. [PB comparison scope](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/README.md:39), [saved joint comparison](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/results/comparison.csv:3).

**Code components requiring modification when implementation is authorised.**

| Existing component | Proposed change and reason |
|---|---|
| [`attach_is()` and affine expression helper](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py:110) | Attach a validated PB block using `core.index` and `symbiosis.flow`, retaining the completed-batch linkage and all fixed contributions. Select versioned coefficients and budgets before creating objectives. |
| [Joint objective construction](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py:151) | Deactivate the current objective for PB experiments; expose private-cost, ε-cap, minimax and positive-excess modes explicitly. |
| [Joint solve helper](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py:32) | Handle infeasible cap points and nonoptimal termination explicitly; report incumbents, bounds and gaps in the correct objective units. Reassess tolerances after normalisation. |
| [`score()`/extraction and `main()` audits](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/run_joint_milp.py:172) | Replace hardcoded cost-plus-carbon comparisons with objective-aware checks. Export each burden, budget, ratio and excess, plus private cost, decisions, scenario identifiers and solver evidence. |
| [Existing ε-constraint driver](../../03_Sequential_Modelling/industrial_symbiosis/code/run_epsilon_constraint_pareto.py:347) | Reuse payoff-anchor, affine-cap and tie-refinement patterns in a joint-model experiment driver; do not inherit the standalone allocation restrictions. |
| [PB coefficient manifest](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/implementation_manifest.json:24) and [allocation checks](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/check_allocations.py:12) | Validate coverage for every enabled decision, reject unsupported routes or obtain coefficients, and independently reconstruct PB totals from solved decisions. Existing objective-specific checks are insufficient. |

The existing joint solver uses HiGHS. All three proposals add only linear expressions, continuous auxiliaries and constraints; no new discrete decisions are intrinsically required. Nevertheless, the original batch, truck and binary choices leave the problem NP-hard. No runtime comparison can be claimed without experiments. Fixed finite uncertainty scenarios can later be imposed together, adding roughly $K|\Omega|$ rows and preserving MILP linearity, but robust optimisation is best treated as an extension once the uncertainty assumptions are defensible. Allocation philosophies are normative scenarios, not automatically random variables with known probabilities.

**Missing data and assumptions that matter before interpreting results.** Hartmann supplies characterisation and allocation methods, not an optimisation algorithm. Its total-value allocation factors are nonadditive across sectors; system scope and functional units must match. The data are tied to ecoinvent 3.10.1, while your local background is 3.12 with audited mappings. Nitrogen requires the intended N-supply flow, and the published coverage does not include novel entities or regionalised categories. These issues affect whether a ratio has the intended meaning, independently of whether the solver can compute it. [Hartmann et al., 2026](https://www.nature.com/articles/s41597-026-07797-w), [accessible full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC13333010/).

The prepared nine indicators span aerosol loading, biosphere integrity, climate, freshwater, land-system change, nitrogen, ocean acidification, phosphorus and ozone depletion. Nitrogen and phosphorus belong to one PB domain, so **nine indicators do not mean all nine PB domains**. Unsupported terms include the alternative biomass gas route, vehicle-based freight and cold chain, together with incomplete media/buffer, reuse-polishing and fabrication inventories. Newer partial fabrication factors improve the earlier package but do not establish complete coverage. Uncharacterised flows and proxy TPE materials must remain explicit limitations. An optimiser must not exploit an omitted route as if its impact were zero; restricting such routes creates a clearly labelled restricted exploratory model, while a full assessment requires their inventories. [Unresolved terms](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/implementation_manifest.json:70), [coverage qualification](../../04_Planetary_Boundaries/README.md:106).

Use attributed burdens as the primary accounting case and show external avoided-burden credits separately. Recycling and energy credits can change signs without breaking linearity, but their entitlement to offset absolute pressure is a methodological choice. Avoid duplicate virgin-material or water credits. Likewise, the three prepared electricity-balance interpretations are exogenous scenarios, not options from which the optimiser should select the most favourable accounting rule. Their annual electricity totals differ substantially. Conditional allocation assumptions, electricity interpretation, credit convention and missing burdens can dominate the difference between objective functions. [Accounting branches](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/prepare_coefficients.py:108), [electricity scenarios](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/README.md:7).

**Recommended investigation order.** First reconcile solution provenance and validate the common PB expression/budget layer, using a declared restricted scope where necessary. Next establish the private-cost anchor and individual-indicator minima, then run minimax utilisation without a cost ceiling to diagnose simultaneous feasibility and with explicit cost allowances to measure affordability. Use ε-constraint optimisation as the main implementation and research framework: test actual limits first, then selected frontier slices. Add positive-transgression minimisation as the literature comparator and as a useful response when complete accounting or allocation scenarios introduce exceedance.

Report absolute incremental cost as well as percentage cost: the saved joint private cost is about £480 million/year ([saved joint comparison](../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/results/comparison.csv:3)), so a small percentage of total expenditure can conceal substantial discretionary symbiosis spending. Publish complete indicator profiles beside every scalar objective, and describe any infeasibility as conditional on the fixed network, technologies, capacities, service, accounting and allocation assumptions. This sequence can establish whether PB integration changes operational choices, which burdens the existing decisions cannot materially reduce, and whether apparent environmental limitations come from technology, affordability or the chosen allocation—without mistaking a favourable partial footprint for demonstrated planetary sustainability.
