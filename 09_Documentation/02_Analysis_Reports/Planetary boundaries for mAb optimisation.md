# Integrating planetary boundaries into mAb optimisation

**Recommendation: calculate planetary-boundary impact coefficients outside Pyomo, then use them as fixed coefficients with separate environmental limits inside the existing joint MILP.** First establish whether those limits are attainable; then minimise private cost under them and show how results change with allocation assumptions. This adds a defensible environmental assessment to the existing engineering model without requiring a completely new optimiser. The largest obstacles are incomplete life-cycle inventories and allocating a credible share of global environmental capacity to this hypothetical chain. Passing selected limits would support a qualified statement about the assessed system and assumptions, rather than prove that the entire mAb supply chain is environmentally sustainable.

This review covers the PBAESA paper and repository, current joint-model and LCA code, parameter files, extracted inventories, saved results and the earlier local project papers. No model code or Brightway databases were changed, and no optimisation or LCA was rerun. **Verified** below means established from these sources; **proposed** identifies a methodological choice; **assumed** identifies something that needs supporting data or a scenario definition.

## 1. Start with the existing annual system and add a separate environmental layer

Planetary boundaries describe environmental conditions humanity should avoid exceeding. A supply chain needs an additional step: estimate its contribution to environmental pressure and compare that contribution with an allocated share of the corresponding safe operating space. Think of this as environmental accounting followed by budget allocation, followed by optimisation.

**Verified:** the associated publication is Hartmann, Shu, Bardow and von der Assen (2026), *Allocation and characterisation factors for absolute environmental sustainability assessment*, Scientific Data 13:970. It supplies characterisation factors for environmental burdens and economic allocation factors for sustainability thresholds. It is the methodological foundation of PBAESA, rather than a ready-made mAb optimisation model. ([Paper](https://www.nature.com/articles/s41597-026-07797-w))

Your current joint model links annual manufacturing batches to industrial-symbiosis operations. It fixes the upstream solution's site, capacity and manufacturing-line configuration before joint operational optimisation. Demand shortfalls are fixed to zero. Therefore the immediate PB extension would optimise feasible batch allocation and recovery/routing choices within that installed configuration; it would not automatically redesign the whole manufacturing network. ([Joint model](</Users/a/FYR/New Code/FYR(Code)/Joint_MILP/run_joint_milp.py:66>))

A practical sequence is as follows.

**Step 1: define the service and system boundary.** Use annual production meeting the existing mAb demand, with the same product specifications and demand satisfaction in every scenario. The current model has five unnamed demand zones, so treating all output as UK resident consumption is an explicit scenario assumption. Choose whether the study covers manufacturing plus symbiosis, delivered product, or a wider lifecycle; make exclusions visible. ([Demand representation](</Users/a/FYR/New Code/FYR(Code)/mAb_SupplyChain_model/mAb_SupplyChain_v1.py:82>))

**Step 2: complete the most consequential inventory gaps.** Reuse SuperPro quantities, but distinguish quantities already scored environmentally from quantities merely extracted. The manufacturing LCA currently builds WFI and utilities; extracted media, buffers, salts and other chemicals are not all mapped into its background demands. Product transport and cold-chain activities also lack environmental factors. These gaps matter before comparing a partial manufacturing footprint with a full product allowance. ([Manufacturing inventory](</Users/a/FYR/New Code/FYR(Code)/LCA/lca_pipeline/manufacturing_lca.py:174>), [scope disclosure](</Users/a/FYR/New Code/FYR(Code)/Joint_MILP/README.md:29>))

**Step 3: calculate PB coefficients for each activity.** Examples are burden per batch, per tonne of polymer treated, per cubic metre of water supplied or treated, and per kWh purchased. Keep the inventory, database version, units and assumptions behind every coefficient.

**Step 4: choose the supported indicators and allocate their budgets.** Start by screening PBAESA's available categories. Use hard constraints only where flow mapping and foreground coverage are adequate. Climate, consumptive bluewater use and land occupation are sensible candidates for an initial audit; their inclusion is conditional on that audit, not a finding that the current data already supports them fully.

**Step 5: add linear constraints and compare scenarios.** Solve the cost baseline, the PB-constrained problem and an infeasibility diagnostic. Finally vary allocation, electricity and credit assumptions. Report each boundary separately, including omitted pressures.

## 2. Reuse process data, but recompute environmental indicators

The data flow should have two branches: **SuperPro → Brightway/ecoinvent → PB coefficients → Pyomo**, and **population/economic accounts → allocation shares → PB budgets → Pyomo**. Keeping these branches separate makes it clear which results come from environmental science and which depend on allocation choices.

| Dataset or tool | Role | Compatibility and remaining work |
|---|---|---|
| Existing SuperPro inventories | Physical foreground quantities and costs | Reusable per-batch quantities; map missing inputs and releases |
| ecoinvent | Upstream materials, energy, water, transport and treatment inventories | Existing model uses 3.12 cutoff; PB flow matching requires an audit |
| Brightway | Calculate complete inventories and characterise them | Existing BW2.5-generation stack matches PBAESA's declared API requirements |
| PBAESA | PB characterisation methods and allocation-factor functions | Reuse methodology and data; validate implementation against the local biosphere |
| EXIOBASE / pymrio | Trade-linked economic tables and allocation calculations | Useful for sector context and repository allocation; unnecessary inside each MILP solve |
| Population, ONS and medicine-expenditure data | UK and product allocation denominators | Need consistent years, definitions and UK-demand attribution |
| Pyomo / current solver | Choose manufacturing and symbiosis operations | Add fixed coefficients, budgets and reporting expressions |

**Verified compatibility issue:** your configuration specifies ecoinvent 3.12 cutoff and a bespoke biosphere database. PBAESA's CFs target standard/prospective ecoinvent 3.10.1, and its code registers stored flow codes against the supplied biosphere database name. It does not automatically match renamed flows or assign factors to bespoke flows. Therefore compatible Brightway APIs do not establish compatible environmental data. ([Local configuration](</Users/a/FYR/New Code/FYR(Code)/parameters/lca_parameters.json:11>), [PBAESA LCIA code](https://github.com/RWTH-LTT/pbaesa/blob/main/pbaesa/lcia.py), [dependencies](https://github.com/RWTH-LTT/pbaesa/blob/main/pyproject.toml))

The proposed audit checks flow identity, compartment, sub-compartment and unit, distinguishing an intentional zero CF from an unmatched flow. Prefer validated mapping to the current 3.12 background; if that is impractical, use a separate validated 3.10.1 project and report the database-version difference. Work on a preserved Brightway project: PBAESA's nitrogen setup modifies matching nutrient-supply exchanges across the current project. ([LCIA implementation](https://github.com/RWTH-LTT/pbaesa/blob/main/pbaesa/lcia.py))

Current GWP100, AWARE water scarcity and ReCiPe endpoint results cannot be renamed PB indicators. For example, PBAESA uses climate contributions in **W/m²** and bluewater consumption in **km³/year**; AWARE's scarcity-weighted water units describe a different question. The existing route workbook stores characterised results rather than a complete elementary-flow inventory, so regenerate PB scores through Brightway. ([Current methods](</Users/a/FYR/New Code/FYR(Code)/LCA/lca_pipeline/lcia_methods.py:8>), [PBAESA units](https://github.com/RWTH-LTT/pbaesa/blob/main/pbaesa/lcia.py))

Time interpretation also matters. The underlying PB-LCIA method treats ordinary emissions as sustained annual rates. A climate coefficient links such a rate to a modelled forcing contribution; it does not predict the actual forcing caused within one operating year. Land occupation similarly uses annual production to convert m²·year per product into an occupied area. Keep each representative year's comparisons consistent; do not add annual W/m² scores across a planning horizon as if they were cumulative emissions. ([Ryberg et al., methodological foundation](https://backend.orbit.dtu.dk/ws/files/147554668/Ryberg_et_al_2018_Ecol_Indic_postprint.pdf))

Use EXIOBASE primarily for allocation and economic classification in this FYR. Adding its complete environmental footprint to an already modelled ecoinvent supply chain would duplicate upstream burdens. Any use to fill a missing category needs an explicit overlap correction. Its broad industry classification also needs a documented bridge to biopharmaceuticals; do not assume an mAb-specific industry exists. ([EXIOBASE coverage](https://exiobase.eu/about-exiobase/))

## 3. Allocate a UK share transparently, then disaggregate to the chain

**There is no uniquely scientific UK mAb entitlement.** PB science supplies the environmental allowance; allocating it among countries, sectors and products involves ethical choices. For a teaching-friendly primary scenario, use equal population shares followed by fixed final-consumption-expenditure shares. This follows a recognised allocation logic but remains a proposed choice. ([Hjalsted et al.](https://onlinelibrary.wiley.com/doi/10.1111/jiec.13050))

For each assessed indicator \(k\), define:

\[
B_{k,UK}=S_k\frac{P_{UK}}{P_W},\qquad
B_{k,bio}=B_{k,UK}\frac{F_{bio}}{F_{all}},\qquad
B_k=B_{k,bio}\frac{F_{chain}}{F_{bio}}.
\]

Here \(S_k\) is the global anthropogenic safe operating space in the selected method's indicator; \(B_{k,UK}\), \(B_{k,bio}\) and \(B_k\) are the UK, biopharmaceutical and chain allowances. \(P_{UK}\) and \(P_W\) are UK and world populations. \(F_{all}\) is total UK resident final consumption expenditure; \(F_{bio}\) is the consistently defined biopharmaceutical part; \(F_{chain}\) is the final expenditure attributable to the chain's fixed annual product service. All use a stated reference year and compatible prices.

The sector step explains the allocation hierarchy; the two expenditure fractions cancel algebraically. It does not create additional allowance. For medicines, final consumption includes government/NHS and private consumption, without counting the same expenditure twice. Overseas production supporting UK consumption remains in the footprint, while export-serving output does not belong against a UK resident-demand budget. UK manufacturing location alone cannot resolve this distinction.

ONS supply-use and health accounts can help establish denominators, but generic life-sciences turnover is not UK medicine consumption. The Office for Life Sciences' biopharma definition includes activities beyond mAb manufacturing, while NHSBSA prescribing statistics cover England rather than the entire UK and include additional product groups. Neither should be inserted directly into the formula without reconciliation. ([ONS supply-use tables](https://www.ons.gov.uk/economy/nationalaccounts/supplyandusetables), [UK Health Accounts](https://www.ons.gov.uk/peoplepopulationandcommunity/healthandsocialcare/healthcaresystem/bulletins/ukhealthaccounts/2024and2025), [OLS user guide](https://www.gov.uk/government/statistics/bioscience-and-health-technology-sector-statistics-2024-to-2025/bioscience-and-health-technology-sector-statistics-2024-to-2025-user-guide), [NHSBSA scope](https://www.nhsbsa.nhs.uk/statistical-collections/prescribing-costs-hospitals-and-community-england/prescribing-costs-hospitals-and-community-england-2020-2025))

**PBAESA offers a different, more detailed route.** Its supplied 2022 factors combine population weighting with direct or total consumption/production value. The paper recommends total FCE and total GVA for lifecycle assessments and disaggregation by attributable economic value. These total factors overlap across sectors; they are not globally additive quotas. ([Paper](https://www.nature.com/articles/s41597-026-07797-w))

If \(a_{GB,s}\) is a retrieved factor for a verified GB sector \(s\), use \(B_k=S_k a_{GB,s}d\), where \(d\) is the fixed, justified disaggregation share for your chain. **Do not multiply by UK population again:** it is already embedded in the factor. Compare FCE and GVA as separate scenarios, with matching consumption/production scope, rather than mixing them with the simpler hierarchy above. ([Allocation code](https://github.com/RWTH-LTT/pbaesa/blob/main/pbaesa/allocation.py))

No verified UK mAb expenditure share or numerical chain allowance was found in the project. Until one is established, use clearly labelled allocation scenarios. If \(\alpha\) is an assumed chain share of the UK's allowance, impose \(E_k\le\alpha B_{k,UK}\). For a fixed design, \(\alpha_{req}=\max_k(E_k/B_{k,UK})\) states the common share it would require; it does not establish that the chain deserves that share.

Hold all shares fixed before optimisation. Production cost is neither sales, FCE nor GVA, and making the budget increase with optimised expenditure would reward expensive designs. Use the method's total anthropogenic allowance; do not subtract today's global exceedance and call the negative remainder a product budget. For a partial lifecycle, reserve a justified allowance for excluded stages or describe the comparison as a partial test.

## 4. Add environmental expressions while retaining the physical MILP

Use a single budget for the joint network. Inter-site exchanges are internal flows, so each factory must not receive the complete chain allowance.

For a compact formulation, let \(a\) index activities, \(i\) index existing equipment/routes and \(k\) index selected PB indicators. The decision variables \(x_a\) are annual activity quantities—batches, treatment throughput, water flows or electricity purchases—with integers where physically necessary. Binary \(y_i\) indicates an enabled option. Existing fixed site/line decisions remain fixed in the first extension; new design freedom is optional later. These symbols summarise the existing batch, route, truck, utility and water variables. ([Current variables](</Users/a/FYR/New Code/FYR(Code)/MILP/code/run_master_MILP.py:1034>))

Define private annual cost and PB burden as:

\[
C=C_0+\sum_a c_a x_a+\sum_i g_i y_i,
\]
\[
E_k=E_{0k}+\sum_a e_{ka}x_a+\sum_i f_{ki}y_i.
\]

\(C_0\) is constant private cost; \(c_a\) and \(g_i\) are variable and fixed private-cost coefficients. \(E_{0k}\) is a constant environmental background; \(e_{ka}\) is the PB coefficient for activity \(a\); \(f_{ki}\) is an additional fixed burden for option \(i\), included only if applicable and not already counted. All coefficients and \(B_k\) are parameters calculated before solving. Constant burdens still matter for feasibility even if they cannot influence the choice.

The primary problem is:

\[
\min C\quad\text{subject to}\quad E_k\le B_k\quad\forall k,
\]

plus the existing demand, batch, material, utility, truck, treatment-capacity and route-eligibility constraints. For illustration, \(\sum_j m_j b_j\ge D\) retains product demand: \(j\) denotes site, \(b_j\) batches/year, \(m_j\) product mass/batch and \(D\) required mass/year. A capacity rule \(x_a\le U_a y_i\) uses physical annual capacity \(U_a\) for the relevant option. Preserve the detailed existing balances rather than substituting these schematic rules. ([Physical constraints](</Users/a/FYR/New Code/FYR(Code)/MILP/code/run_master_MILP.py:1094>))

Report \(R_k=E_k/B_k\), the dimensionless fraction of the allocated allowance used. \(R_k=1.2\) means 20% above that category's allocated allowance. A low water ratio cannot cancel a high climate ratio.

Industrial symbiosis needs careful accounting. Internal recovery that reduces actual purchased electricity or freshwater directly reduces the chain footprint. Retain that benefit once. External claims—avoided virgin polymer, exported heat, gas or fertiliser—depend on displaced production outside the chain. The current GWP result contains such net credits. ([Current accounting](</Users/a/FYR/New Code/FYR(Code)/Joint_MILP/README.md:28>))

**Proposed primary PB accounting:** report attributed burdens with physically modelled internal reductions, and report external avoided burdens separately as a sensitivity. A net-credit case needs an explicit expanded set of services, compatible allocation, credible displacement, quality limits and unique credit ownership. Otherwise a chain can appear to meet a small product allowance by claiming benefits for unbudgeted external services.

## 5. Use cost minimisation, with a clear infeasibility diagnostic

Cost minimisation under separate PB limits is the clearest central question: **what is the least-cost feasible way to provide the same mAb service within the selected allowances?** Your current objective includes private cost plus carbon appraisal. For this primary question use the existing private-cost expression; retain the carbon-appraisal objective as a named sensitivity. ([Objective construction](</Users/a/FYR/New Code/FYR(Code)/Joint_MILP/run_joint_milp.py:158>))

First evaluate all \(R_k\) at the cost baseline. Then impose the caps. If infeasible, introduce non-negative \(\tau\) and solve:

\[
\min\tau\quad\text{subject to}\quad E_k\le(1+\tau)B_k\quad\forall k.
\]

\(\tau\) is the largest permitted fractional exceedance. An optimum of 0.3 means the best design's worst category requires 30% above its allowance. Then minimise cost while retaining the optimal \(\tau\), allowing only a small numerical tolerance. This is a diagnosis, not PB compliance.

For a cost/environment trade-off curve, choose fixed values of \(\varepsilon\) and minimise cost with \(E_k\le(1+\varepsilon)B_k\). Positive \(\varepsilon\) explicitly allows transgression. The existing epsilon-constraint script provides a useful pattern but currently applies to the industrial-symbiosis model, so the joint runner needs its own adaptation. ([Existing analysis](</Users/a/FYR/New Code/FYR(Code)/MILP/code/run_epsilon_constraint_pareto.py:12>))

This is a manageable multi-objective approach for an FYR. A weighted sum of raw climate, water and cost is difficult to explain because units differ and weights can conceal violations. Normalised summed excesses are possible as a sensitivity, but introduce another value judgement.

A small example shows why separate caps matter. **Every number below is invented**, in arbitrary method-matched PB burden units, with no connection to actual UK allowances. Meet demand using ten batches: \(x_0\) conventional and \(x_s\) symbiosis batches, both integers, with \(x_0+x_s=10\). Let cost be \(10x_0+14x_s\) thousand pounds, climate burden \(12x_0+8x_s\le100\), and water burden \(4x_0+7x_s\le60\).

Writing \(n=x_s\), climate requires \(120-4n\le100\), so \(n\ge5\). Water requires \(40+3n\le60\), so \(n\le6\) for integer batches. The least-cost solution is **five batches of each**, costing £120,000 with climate burden 100 and water burden 55. Cost-only production breaches climate; all-symbiosis production lowers climate to 80 but raises water to 70. The environmental benefit depends on the complete set of pressures.

## 6. Implement a small audited extension and state its limits

The first changes belong in LCA preprocessing: a pinned PB method definition, the 3.12/bespoke-flow mapping audit, completed foreground inputs and an export containing each coefficient's activity, stage, unit, geography, burden/credit status and source. Keep ecological coefficients separate from allocation assumptions. Reconcile duplicated utility backgrounds for every PB indicator, following the current electricity/water reconciliation. ([Existing reconciliation](</Users/a/FYR/New Code/FYR(Code)/MILP/code/run_master_MILP.py:835>))

Next extend model data and joint Pyomo expressions with the PB index set, coefficient arrays, fixed budgets, burden ratios and objective switches. Add baseline, constrained, diagnostic and a small scenario sweep. Because all factors and budgets are fixed and flows enter linearly, this remains a MILP. Verify units, balances, complete routing and reproduction of the original baseline before assessing new choices.

Use per-batch extracted quantities carefully: source annual totals reflect 121 SuperPro batches, while saved network results use 861. Scale per-batch inputs by the model's site batches; do not multiply source annual totals by 861. Also freeze a documented input vintage because older and newer inventory workbooks coexist. ([Extracted inventory](</Users/a/FYR/New Code/FYR(Code)/SuperPro_Reports_Data_Extraction/data/processed/manufacturing_inputs_20261024.csv>), [joint inputs](</Users/a/FYR/New Code/FYR(Code)/Joint_MILP/run_joint_milp.py:22>))

The main limitations are allocation uncertainty, missing foreground materials/distribution, database mapping, recovery-credit assumptions and environmental geography. Nitrogen fixation is not wastewater nitrogen release; phosphate purchases are not phosphorus emissions. A global bluewater allowance does not establish basin-level safety. PBAESA also omits novel entities and regionalised metrics; nine pressure categories include separate N/P categories and do not imply complete coverage of all nine PBs. ([PBAESA methods](https://github.com/RWTH-LTT/pbaesa/blob/main/pbaesa/lcia.py), [repository](https://github.com/RWTH-LTT/pbaesa))

A realistic FYR deliverable is an audited indicator subset, fixed-output cost/PB trade-offs, allocation scenarios and a transparent gap statement. If no design meets every cap, report which pressures and installed-capacity restrictions prevent it. That is a useful engineering finding, provided it is not interpreted as infeasibility for every possible mAb technology.

**For your supervisor:** “I propose using PBAESA to calculate planetary-boundary coefficients for the activities already represented in our joint MILP. We would allocate fixed environmental allowances to a clearly defined annual mAb service, then minimise private cost subject to separate limits. We would test feasibility and sensitivity to allocation and symbiosis credits. The immediate priorities are checking ecoinvent compatibility and completing material and distribution inventories, so the conclusions remain explicit about their scope.”
