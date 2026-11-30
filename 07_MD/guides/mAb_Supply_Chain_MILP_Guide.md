# mAb Supply Chain MILP Guide

A code-based study guide for a chemical engineering student learning mixed-integer linear programming.

**Primary source:** `mAb_SupplyChain_model/mAb_SupplyChain_v1.py`, especially `create_mab_supply_chain_model()`. Reviewed on 3 November 2026. The Python code takes precedence over comments, papers and earlier explanations.

**How to use this guide:** Read Sections 1–3 first, use Section 4 as a variable dictionary, then study the objective in Section 5 and the grouped constraint reference in Section 6. The complete mathematical model is described here; no earlier conversation is required.

**Notation policy:** Code names appear in monospace. Mathematical symbols are explicitly mapped to them. All indices are retained in the reference equations. Examples that omit singleton indices are labelled as simplified examples. Currency and physical units below describe the intended interpretation; the Pyomo declarations do not attach unit objects.

**Source fingerprint (SHA-256):** `b2b02212047a2f813493fb079f2f9876814298b0e0ecc381ca97c6aea5cc7c25`. Line references identify this reviewed version.

## 1. Understanding the Supply Chain Model as a Whole

### 1.1 The question the model answers

**Where should an illustrative mAb producer manufacture its annual output, how much capacity should it use, and how should it distribute the product at minimum annual cost?**

The required aggregate demand is 4,000 kg of final monoclonal antibody (mAb) per year. The model represents a portfolio using one product category, `mAb`. It does not distinguish individual medicines, formulations or customer-specific products.

It is a network-design and annual production-allocation MILP. “Mixed-integer” means that it combines yes/no facility decisions, whole batch counts, and continuous quantities such as time and transport flow. “Linear” means that variables enter as weighted sums: a parameter multiplying a variable is allowed; a variable multiplying another variable is absent.

### 1.2 Physical supply chain

`USP` means upstream processing, `DSP` downstream processing, and `FF` fill and finish.

```mermaid
flowchart LR
    subgraph J1["Candidate site j1"]
        U1["USP: up to 4 lines"] --> D1["DSP: up to 4 lines"] --> G1["FF: up to 4 lines"]
    end
    subgraph J2["Candidate site j2"]
        U2["USP: up to 4 lines"] --> D2["DSP: up to 4 lines"] --> G2["FF: up to 4 lines"]
    end
    subgraph J3["Candidate site j3"]
        U3["USP: up to 4 lines"] --> D3["DSP: up to 4 lines"] --> G3["FF: up to 4 lines"]
    end
    G1 --> K1["Storage k1"]
    G2 --> K1
    G3 --> K1
    K1 --> L1["Demand l1: 800 kg/year"]
    K1 --> L2["Demand l2: 800 kg/year"]
    K1 --> L3["Demand l3: 800 kg/year"]
    K1 --> L4["Demand l4: 800 kg/year"]
    K1 --> L5["Demand l5: 800 kg/year"]
```

| Part | Physical interpretation | What the model tracks |
| --- | --- | --- |
| USP | Cells produce the antibody | Batch count, allocated time, final-product-equivalent output |
| DSP | Antibody is separated and purified | Batch count, allocated time, final-product-equivalent output |
| FF | Product is filled/finished | Completed batch count and output |
| Storage | Intermediate distribution node | Receipts, dispatches, handling cost and ending stock |
| Demand zones | Customer regions | Supplied quantity and possible unmet demand |

Only finished product is transported between manufacturing and storage. There are no inter-site USP-to-DSP transfers, no direct factory-to-customer arcs, and no movement between manufacturing sites.

### 1.3 Candidate lines and interaction between stages

Each of the three sites has four candidate USP lines, four candidate DSP lines, and four candidate FF lines: at most 12 candidate stage lines at a site. A “line” is a modelled capacity unit; it is not a complete equipment-level description or necessarily a single vessel.

**The number of productive lines can differ between stages.** A simplified feasible example for 300 annual site batches is:

| Stage | Productive lines | Example batch allocation |
| --- | --- | --- |
| USP | 3 | 100 + 100 + 100 |
| DSP | 1 | 300 |
| FF | 1 | 300 |

Each stage processes 300 batches in total. The number of lines differs because their annual capacities differ. The formulation balances stage totals; it does not pair each USP line with one specific DSP or filling line.

“Enabled”, “product-assigned” and “allocated to production” are separate binary decisions. Exported enabled-line counts can include unused lines; see Sections 4 and 6.

### 1.4 Time horizon and deterministic assumptions

| Feature | Implemented meaning |
| --- | --- |
| `T = [1]` | One representative annual period, not a 15-year production plan |
| `S = ["S1"]` | One set of assumed operating conditions |
| `phi["S1"] = 1.0` | That scenario has all the probability weight |
| `A = ["L"]` | Only the 1,000 L process scale is available |
| `I = ["mAb"]` | One aggregate product |
| Ending inventories | Forced to zero at every modelled location/stage |
| Batch yield | Fixed final-product-equivalent output; not uncertain |
| Demand | Fixed, not forecast or optimised within this run |

Probability 1 means the optimisation considers only this case. It does not establish certainty about real-world demand, costs or performance. Scenario-indexed variables remain in the inherited formulation, but the executed case is deterministic.

The inventory rules contain branches for later periods, but `T=[1]` means those branches do not generate constraints. The code is not a detailed batch-by-batch schedule: there are no individual start-time or cross-stage precedence variables.

Sources: `create_mab_supply_chain_model()`, lines 69–115 and 422–465; `build_first_mab_input_data()`, lines 649–677.

### 1.5 Model flow, outputs and downstream use

```text
Fixed inputs
    → simultaneous facility, batch and distribution decisions
    → constraints define feasible choices
    → annual cost objective ranks feasible choices
    → MILP solver chooses a solution
    → allocation CSV and printed cost/supply results
    → downstream Industrial Symbiosis optimisation
```

`run_first_mab_case()` (lines 935–998) builds the inputs, builds the model, solves it, extracts results and writes `mAb_SupplyChain_model/results/mab_supply_chain_superpro_v2_results.csv`. It accepts solver termination of either `optimal` or `feasible`; feasible termination alone does not certify optimality.

`solve_mab_model()` (lines 885–905) tries GAMS/CPLEX and then HiGHS in automatic mode. `IS_SUPPLY_SOLVER` can select the interface. HiGHS receives a relative MIP gap of \(10^{-9}\).

The compact CSV exports manufacturing site, scale, open-site flag, enabled USP/DSP/FF line counts, and annual completed batches. Cost and kg supplied are printed rather than included as CSV columns. The supplied canonical CSV outside `results/` is not overwritten by the normal script.

The downstream `MILP/code/run_master_MILP.py` reads site IDs, open-site flags and annual batches in `load_model_data()` (lines 351–373). It does not use the line-count columns to reconstruct manufacturing capacities. It retains the imported allocation for its baseline, but optimised cases preserve the two high allocations and one low allocation while choosing which active site receives the low allocation (`build_linear_model()`, lines 1034–1038 and 1084–1094).

Thus the downstream model retains the current pattern 328/328/205 and total 861, but can move the 205-batch allocation between open sites. It combines batch counts with separate per-batch SuperPro/LCA inventories to calculate electricity, water, plastic and biomass quantities. Those inventories are not generated by this supply-chain script.

The master runner checks fresh open-site and batch allocations against the supplied canonical allocation before continuing (`run_all.py`, lines 251–271).

### 1.6 Verified numerical illustration

An in-memory solve of the unchanged model using HiGHS terminated optimally and reproduced:

| Site | Open | Completed batches/year |
| --- | --- | --- |
| j1 | 1 | 328 |
| j2 | 1 | 328 |
| j3 | 1 | 205 |
| **Total** | **3** | **861** |

\[
\left\lceil \frac{4,000}{4.65}\right\rceil=861,\qquad
861(4.65)=4,003.65\ \text{kg/year}.
\]

Here the ceiling rounds demand up to a whole number of completed batches. Demand is a lower bound and ending inventory is zero, so the extra 3.65 kg is counted as supplied product. The verified solve had zero shortage and an annual cost of approximately USD 464.134 million. Section 5 gives the cost breakdown. These are solution results, not fixed inputs.

## 2. What Decisions Does the Model Make?

### 2.1 Facility configuration

The model decides whether to enable manufacturing sites, the sole available scale at each site, manufacturing lines and the storage node. Binary variables encode the choices: 1 means enabled/selected, 0 means not enabled/selected.

It distinguishes:

1. `Z_*`: enable a stage line.
2. `M_*`: assign that line to the product.
3. `W_*`: allocate it to scenario-specific production.

Fixed facility and capital costs are charged using `M_*`, not `Z_*`. The inequalities linking these flags permit a line to be enabled without being product-assigned or productive. Consequently, the phrase “active line” needs qualification.

### 2.2 Production allocation

The model chooses integer `B_u`, `B_d` and `B_g` batch counts for each site, scale, line, product and scenario. It also chooses continuous time allocations `T_u`, `T_d` and `T_g`.

For a 300-batch site, one possible allocation is 100 batches on each of three USP lines, 300 on one DSP line, and 300 on one FF line. These are stage totals, not 900 distinct final batches: the same annual batch-equivalent throughput passes through all three stages.

A stage's processing time links batch count to line availability. For example, an allocated USP line producing 100 batches requires:

\[
T^u=27.46875+2.5(100-1)=274.96875\ \text{days}.
\]

Here \(T^u\) is USP allocated time, 27.46875 days is the first-batch duration, and 2.5 days is the spacing of later batches. This fits the 329-day allowance.

### 2.3 Distribution allocation

The model enables links `X_jk` and `X_kl`, then chooses continuous batch-equivalent flows `Q_jk` and `Q_kl`.

For example, shipping 100 batch equivalents from a manufacturing site to storage represents:

\[
100\times4.65=465\ \text{kg}.
\]

A shipment may be fractional in batch equivalents. This is deliberate in the formulation: batch production is integer, but product can be divided among destinations. No integer truck journeys or shipment counts are modelled here.

`Sales` records delivered demand units, which are kg in the present case. `Slack` records unmet demand. Sales are not multiplied by a selling price: this is cost minimisation, not profit maximisation.

### 2.4 These choices are simultaneous

The model does not first choose sites, then fix batches, then optimise transport. It chooses all variables together subject to the constraints.

A distant site might offer useful capacity but cause higher freight cost. An extra product-assigned line increases fixed cost but may avoid shortages. The optimiser weighs these consequences in one problem. The diagrams show physical flow, not the order in which the solver makes decisions.

## 3. Known Inputs: Sets and Parameters

### 3.1 Sets and indices

The sets below are Python lists passed into Pyomo components, rather than separately declared `pyo.Set` components.

| Mathematical set | Index | Code name and members | Meaning |
| --- | --- | --- | --- |
| \(\mathcal T\) | \(t\) | `T = [1]` | Annual periods |
| \(\mathcal J\) | \(j\) | `J = ['j1','j2','j3']` | Candidate manufacturing sites |
| \(\mathcal A\) | \(a\) | `A = ['L']` | Available scales; L denotes the 1,000 L case |
| \(\mathcal I\) | \(i\) | `I = ['mAb']` | Product categories |
| \(\mathcal U\) | \(u\) | `U = [1,2,3,4]` | USP line labels at each site/scale |
| \(\mathcal D\) | \(d\) | `D = [1,2,3,4]` | DSP line labels at each site/scale |
| \(\mathcal G\) | \(g\) | `G = [1,2,3,4]` | FF line labels at each site/scale |
| \(\mathcal K\) | \(k\) | `K = ['k1']` | Storage candidates |
| \(\mathcal L\) | \(l\) | `L = ['l1','l2','l3','l4','l5']` | Demand zones |
| \(\mathcal S\) | \(s\) | `S = ['S1']` | Scenarios |

There is no separate stage set in the Python code. This guide sometimes uses \(h\in\{u,d,g\}\) as a shorthand for the three separately implemented stages; it does not add a model set.

The code uses `L` both as a scale label inside `A` and as the variable name of the demand-zone list. They have different meanings. Likewise the line set `D` is different from demand parameter `D_l`.

**Reading indices:** `B_u[t,j,a,u,i,s]` means “USP batches in period \(t\), at site \(j\), scale \(a\), on line \(u\), for product \(i\), in scenario \(s\).”

Source: `create_mab_supply_chain_model()`, lines 74–86; `build_first_mab_input_data()`, lines 649–652.

### 3.2 Demand, scenario and unit parameters

| Mathematical symbol | Code input | Actual value | Units | Meaning/source lines |
| --- | --- | --- | --- | --- |
| \(D^{tot}_t\) | `total_demand_mab[t]` | `{1: 4000.0}` | kg/year | Network demand; 661–663 |
| \(D_{tli}\) | `D_l[t,l,i]` | 800 for each of five zones | kg in the annual period | Total divided by 5; 92–97 |
| \(\phi_s\) | `phi[s]` from `scenario_probability` | 1.0 for S1 | Dimensionless | Scenario weight; 85–86, 649–650 |
| \(p_i\) | `product_unit[i]` | 1.0 for mAb | kg/demand unit | Conversion to customer demand units; 104 |
| \(x^g_{ais}\) | `x_g[a,i,s]` | 4.65 | kg final mAb/batch | Final batch output; 668, 765–766 |
| \(x^d_{ais}\) | `x_d[a,i,s]` | Same dictionary/value as `x_g` | kg final mAb equivalent/batch | Alias; 114 |
| \(x^u_{ais}\) | `x_u[a,i,s]` | Same dictionary/value as `x_d` | kg final mAb equivalent/batch | Alias; 115 |

With \(p_i=1\), demand-unit quantities numerically equal kg. The formulas retain division by \(p_i\) exactly where present in the code.

There are no explicit stage recovery fractions, cell titres, raw-material mass balances or product degradation parameters in this formulation. They must not be inferred from the stage names. The single 4.65 kg completed-batch output is the implemented yield basis.

### 3.3 Time parameters and resulting capacities

| Mathematical symbol | Code input | Exact assigned value | Units | Source lines |
| --- | --- | --- | --- | --- |
| \(T_{\min}\) | `T_MINu` | 0 | days | 105 |
| \(T_{\max}\) | `T_MAX` | 329 | days | 106 |
| \(H\) | `H_ja` | 329, scalar despite its name | days/line-period | 111 |
| \(r^u_{si}\) | `r_u[s,i]` | 2.50 | days between batches | 669, 759 |
| \(r^d\) | `r_d` | 1 | days between batches | 109 |
| \(r^g\) | `r_g` | 1 | days between batches | 110 |
| \(\alpha^u_{si}\) | `alpha_u[s,i]` | \(659.25/24=27.46875\) | days | 675, 761 |
| \(\alpha^d_{si}\) | `alpha_d[s,i]` | \((691.58-656.25)/24=1.472083333\ldots\) | days | 676, 762 |
| \(\alpha^g_{si}\) | `alpha_g[s,i]` | \((694.83-691.58)/24=0.135416666\ldots\) | days | 677, 763 |
| Validation target | `SUPERPRO_BATCHES_PER_YEAR` | 121 | USP batches/line-year | 670 |
| Validation horizon | `SUPERPRO_OPERATING_HORIZON_DAYS` | 329 | days | 671 |

For an allocated line, the maximum positive batch count implied by the equations is:

\[
B^{h,\max}=\left\lfloor1+\frac{T_{\max}-\alpha^h}{r^h}\right\rfloor.
\]

Here \(B^{h,\max}\) is the derived annual capacity of one stage line; \(\alpha^h\) and \(r^h\) are its first-batch duration and cycle spacing.

| Derived capacity | USP | DSP | FF |
| --- | --- | --- | --- |
| Batches per line-year | 121 | 328 | 329 |
| Final mAb equivalent per line-year | 562.65 kg | 1,525.20 kg | 1,529.85 kg |

These are derived values, not additional constraints. The input-building function checks that the USP timing assumptions reproduce the target 121 (`calculated_batches_per_year`, lines 810–822). The validation horizon and the actual model horizon are separately hard-coded as 329; changing just one would not update the other.

### 3.4 Manufacturing cost parameters

The dictionary indices for all stage cost inputs are \((a,i,s)\), not \((j,a,i,s)\). Costs therefore do not vary between candidate sites in this case.

| Code parameter family | Meaning | USP value | DSP value | FF value | Units |
| --- | --- | --- | --- | --- | --- |
| `C_LABju / C_LABjd / C_LABjg` | Labour per processed batch | 38,226.31404958678 | 11,488.900826446281 | 0 | USD/batch |
| `C_VARju / C_VARjd / C_VARjg` | Other variable cost per processed batch | 47,843.82644628099 | 98,406.19834710743 | 0 | USD/batch |
| `C_FACju / C_FACjd / C_FACjg` | Annual facility cost per product-assigned stage line | 16,951,300 | 7,855,864 | 0 | USD/line-year |
| Upfront capital constants | Investment before annualisation | 123,832,934 | 57,327,536 | 0 | USD/line |
| `C_CAPju / C_CAPjd / C_CAPjg` | Annualised capital per product-assigned stage line | 14,467,345.32731220 approximately | 6,697,549.94318330 approximately | 0 | USD/line-year |

For equations, this guide denotes these dictionaries by \(c^{LAB,h}_{ais}\), \(c^{VAR,h}_{ais}\), \(c^{FAC,h}_{ais}\), and \(c^{CAP,h}_{ais}\), respectively, with \(h=u,d,g\).

Sources: stage constants at lines 719–753 and dictionary assignments at lines 768–807. The formula, rather than the rounded displayed annual capital numbers, defines the exact values.

The code excludes waste treatment/disposal from `C_VAR*` because routing costs are represented in the later Industrial Symbiosis stage. Filling-stage manufacturing coefficients are explicitly zero; this is an implemented assumption, not evidence that real filling has no cost. Currency remains SuperPro's stated 2019 USD basis without inflation adjustment.

### 3.5 Capital annualisation

| Input | Code name | Value | Meaning |
| --- | --- | --- | --- |
| Lifetime \(n\) | `CAPITAL_LIFETIME_YEARS` | 15 years | Assumed equipment/facility life |
| Discount rate \(\rho\) | `DISCOUNT_RATE` | 0.08 per year | Financial annualisation assumption |
| Capital recovery factor \(f\) | `capital_recovery_factor` | Approximately 0.116829544936 | Converts upfront cost to annual equivalent |

\[
f=\frac{\rho(1+\rho)^n}{(1+\rho)^n-1},\qquad
c^{CAP,h}_{ais}=fK^h.
\]

Here \(K^h\) is the stage's upfront capital per line. The 15-year assumption is used only to annualise investment; it does not create 15 production periods. Sources: lines 698–708 and 736–753.

### 3.6 Distance, transport and handling parameters

| Symbol | Code input | Value | Units/meaning |
| --- | --- | --- | --- |
| \(d^{JK}_{jk}\) | `D_jk[j,k]` | j1→k1: 538; j2→k1: 799; j3→k1: 984 | km |
| \(d^{KL}_{kl}\) | `D_kl[k,l]` | k1→l1: 1640; l2: 1878; l3: 632; l4: 905; l5: 1140 | km |
| \(c^{TR}\) | `t_c` | 0.05 | USD/kg-km in the current unit convention |
| \(c^{ST}\) | `t_s` | 0.4 | USD/kg handled |
| \(Q_{\min}\) | `Q_min` | 0 | Minimum batch-equivalent flow if a link is enabled |
| \(Q_{\max}\) | `Q_max` | 1,000,000 | Big-M upper bound in batch equivalents per link/scenario/period |

Sources: lines 99–113. Distances are illustrative inputs, not verified real pharmaceutical locations. Storage has a variable handling charge but no fixed opening cost, volume capacity or dwell-time cost in the implementation. There is no cold-chain loss, lead time or truck-payload input in this model.

### 3.7 Other numerical settings and assumptions

| Input/setting | Actual implementation | Meaning |
| --- | --- | --- |
| Site-opening coefficient | 100 in `cost_rule` | USD per open manufacturing site in the current one-year, one-product, one-scenario case |
| Unmet-demand coefficient | \(10^{12}\) in `objective_rule` | Penalty per missing demand unit; kg here |
| `sales_activation` | `False` in `run_first_mab_case()` | Allows shortage with a penalty; `True` instead enforces demand without shortage |
| Inventory upper bounds | 0 for all five inventory families | Nonnegative ending inventories are forced to zero |
| Candidate scale size | 1,000 L, represented by label L | Describes the chosen process; no separate 1,000 L vessel-volume constraint is constructed |
| `IS_SUPPLY_SOLVER` default | `auto` | Execution setting; not a mathematical parameter |
| HiGHS relative MIP gap | \(10^{-9}\) | Solver stopping tolerance, not a physical capacity |
| `initialize=1` on some cost variables | Initial guess 1 | Does not fix their value or create a USD 1 cost |
| Commented `model.missed_MAX` | Not constructed | The commented value 0 has no effect |

Sources: lines 172–186, 198–201, 573–621, 885–901 and 959.

### 3.8 Input provenance and the input/decision distinction

All mathematical input dictionaries and scalars are assigned in this Python file. The script does not read a spreadsheet, JSON parameter file or CSV to construct the upstream model. Comments identify process performance and costs as SuperPro-derived, but automatic provenance checks against the original reports are absent, except for the arithmetic USP throughput assertion.

| Known before solving | Chosen/calculated within the optimisation |
| --- | --- |
| Candidate sites and line labels | Which flags become 1 |
| 4,000 kg demand and 4.65 kg/batch | Batch counts needed to supply demand |
| Timing coefficients and available days | Time allocated to each line |
| Cost coefficients and distances | Resulting total costs |
| Transport arcs available in the index sets | Enabled arcs and shipment quantities |

The model's `demand` variable is an exception in naming only: a constraint fixes it to the input demand. It is not an adjustable demand forecast.

There are no additional numerical yield/capacity/cost parameters loaded from the papers or `parameters/MILP_central_params.json` by this upstream script. Missing real-world detail is a scope limitation, not a number to infer.

## 4. Decision Variables

### 4.1 Variable types and notation

| Type | Meaning | Example |
| --- | --- | --- |
| Binary | Value 0 or 1 | Whether a site or line is enabled |
| Nonnegative integer | 0, 1, 2, ... | Number of batches |
| Nonnegative continuous | Any real value at least 0 | Time, flow, inventory or shortage |
| Continuous real | Any real value before its defining constraints are applied | Many accounting totals |

`pyo.Var(...)` without `within=...` defaults to real-valued continuous variables. Initial values do not change variable domains.

The following glossary contains **all 58 variable components declared by the model**. Mathematical notation maps one-to-one to code names. Indices are shown in the exact declaration order; all range over the sets in Section 3.1. Accounting totals are included even though their equalities determine them rather than leaving them independent physical choices.

| Mathematical notation | Pyomo variable | Type | Indices | Units | Simple explanation | Role in the MILP |
| --- | --- | --- | --- | --- | --- | --- |
| \(Y^A_{tja}\) | `Y_ja` (line 121) | Binary | t, j, a | 0/1 | Choose a scale at a manufacturing site. | Facility configuration. |
| \(Y^J_{tj}\) | `Y_j` (line 122) | Binary | t, j | 0/1 | Manufacturing site enabled. | Triggers site charge and permits outbound links. |
| \(Y^K_{tk}\) | `Y_k` (line 123) | Binary | t, k | 0/1 | Storage node enabled. | Permits storage-to-demand links. |
| \(X^{JK}_{tjk}\) | `X_jk` (line 125) | Binary | t, j, k | 0/1 | Manufacturing-to-storage link enabled. | Gates the corresponding shipment flow. |
| \(X^{KL}_{tkl}\) | `X_kl` (line 126) | Binary | t, k, l | 0/1 | Storage-to-demand link enabled. | Gates the corresponding shipment flow. |
| \(Z^u_{tjau}\) | `Z_u` (line 128) | Binary | t, j, a, u | 0/1 | USP line enabled. | An upper permission flag; can be 1 without production. |
| \(Z^d_{tjad}\) | `Z_d` (line 129) | Binary | t, j, a, d | 0/1 | DSP line enabled. | An upper permission flag; can be 1 without production. |
| \(Z^g_{tjag}\) | `Z_g` (line 130) | Binary | t, j, a, g | 0/1 | FF line enabled. | An upper permission flag; can be 1 without production. |
| \(M^u_{tjaui}\) | `M_u` (line 132) | Binary | t, j, a, u, i | 0/1 | USP line assigned to product i. | Triggers product-specific annual facility and capital charges. |
| \(M^d_{tjadi}\) | `M_d` (line 133) | Binary | t, j, a, d, i | 0/1 | DSP line assigned to product i. | Triggers product-specific annual facility and capital charges. |
| \(M^g_{tjagi}\) | `M_g` (line 134) | Binary | t, j, a, g, i | 0/1 | FF line assigned to product i. | Triggers product-specific annual facility and capital charges. |
| \(W^u_{tjauis}\) | `W_u` (line 136) | Binary | t, j, a, u, i, s | 0/1 | USP line allocated to product i in scenario s. | Controls available time through T <= T_MAX W. |
| \(W^d_{tjadis}\) | `W_d` (line 137) | Binary | t, j, a, d, i, s | 0/1 | DSP line allocated to product i in scenario s. | Controls available time through T <= T_MAX W. |
| \(W^g_{tjagis}\) | `W_g` (line 138) | Binary | t, j, a, g, i, s | 0/1 | FF line allocated to product i in scenario s. | Controls available time through T <= T_MAX W. |
| \(B^u_{tjauis}\) | `B_u` (line 140) | Nonnegative integer | t, j, a, u, i, s | batches | Batches processed on this USP line. | Integer production allocation; stage balances conserve totals. |
| \(P^u_{tjauis}\) | `P_u` (line 141) | Nonnegative continuous | t, j, a, u, i, s | demand units; kg final equivalent here | USP output expressed in final-product-equivalent units. | Defined from B and yield; used in line-production ordering. |
| \(T^u_{tjauis}\) | `T_u` (line 142) | Nonnegative continuous | t, j, a, u, i, s | days | Time allocated to this USP line/product/scenario. | Linked by equality to B, W, first-batch duration and spacing. |
| \(I^u_{tjais}\) | `I_u` (line 143) | Nonnegative continuous | t, j, a, i, s | batch equivalents | Ending stock between USP and DSP. | Annual material balance; forced to zero. |
| \(B^d_{tjadis}\) | `B_d` (line 145) | Nonnegative integer | t, j, a, d, i, s | batches | Batches processed on this DSP line. | Integer production allocation; stage balances conserve totals. |
| \(P^d_{tjadis}\) | `P_d` (line 146) | Nonnegative continuous | t, j, a, d, i, s | demand units; kg final equivalent here | DSP output expressed in final-product-equivalent units. | Defined from B and yield; used in line-production ordering. |
| \(T^d_{tjadis}\) | `T_d` (line 147) | Nonnegative continuous | t, j, a, d, i, s | days | Time allocated to this DSP line/product/scenario. | Linked by equality to B, W, first-batch duration and spacing. |
| \(I^d_{tjais}\) | `I_d` (line 148) | Nonnegative continuous | t, j, a, i, s | batch equivalents | Ending stock between DSP and FF. | Annual material balance; forced to zero. |
| \(B^g_{tjagis}\) | `B_g` (line 150) | Nonnegative integer | t, j, a, g, i, s | batches | Batches processed on this FF line. | Integer production allocation; stage balances conserve totals. |
| \(P^g_{tjagis}\) | `P_g` (line 151) | Nonnegative continuous | t, j, a, g, i, s | demand units; kg final equivalent here | FF output expressed in final-product-equivalent units. | Defined from B and yield; used in line-production ordering. |
| \(T^g_{tjagis}\) | `T_g` (line 152) | Nonnegative continuous | t, j, a, g, i, s | days | Time allocated to this FF line/product/scenario. | Linked by equality to B, W, first-batch duration and spacing. |
| \(I^g_{tjais}\) | `I_g` (line 153) | Nonnegative continuous | t, j, a, i, s | batch equivalents | Ending stock finished at the manufacturing site. | Annual material balance; forced to zero. |
| \(Q^{JK}_{tjkais}\) | `Q_jk` (line 155) | Nonnegative continuous | t, j, k, a, i, s | batch equivalents | Product shipped from manufacturing to storage. | Physical distribution flow; continuous, not whole shipments. |
| \(I^K_{tkais}\) | `I_k` (line 156) | Nonnegative continuous | t, k, a, i, s | batch equivalents | Ending stock at storage. | Flow balance; forced to zero. |
| \(F^{JK}_{tjkis}\) | `transport_jk` (line 157) | Nonnegative continuous | t, j, k, i, s | demand units; kg here | Manufacturing-to-storage flow after unit conversion. | Reporting quantity defined from Q_jk. |
| \(F^{KL}_{tklis}\) | `transport_kl` (line 158) | Nonnegative continuous | t, k, l, i, s | demand units; kg here | Storage-to-zone flow after unit conversion. | Reporting quantity defined from Q_kl. |
| \(Q^{KL}_{tklais}\) | `Q_kl` (line 159) | Nonnegative continuous | t, k, l, a, i, s | batch equivalents | Product shipped from storage to a demand zone. | Physical distribution flow; drives handling and freight. |
| \(I^L_{tlais}\) | `I_l` (line 161) | Nonnegative continuous | t, l, a, i, s | batch equivalents | Ending stock at a demand zone. | Receipt-to-supply balance; forced to zero. |
| \(S^L_{tlais}\) | `S_l` (line 162) | Nonnegative continuous | t, l, a, i, s | batch equivalents | Product supplied at a demand zone, by scale. | Converted to Sales demand units. |
| \(V_{tlis}\) | `Sales` (line 163) | Nonnegative continuous | t, l, i, s | demand units; kg here | Delivered product at a demand zone. | Used in demand satisfaction; no sales revenue. |
| \(U_{tlis}\) | `Slack` (line 164) | Nonnegative continuous | t, l, i, s | demand units; kg here | Unmet demand. | Penalised when sales_activation=False; unused when True. |
| \(ES_{i}\) | `expected_sales` (line 165) | Nonnegative continuous | i | demand units; kg here | Scenario-weighted supplied quantity, summed over periods/zones. | Reporting total, not a revenue variable. |
| \(\mathsf{TC\_CAPj}_{tsi}\) | `TC_CAPj` (line 167) | Continuous real | t, s, i | USD/annual period | Network annualised manufacturing capital cost. | Sum of site capital costs. |
| \(\mathsf{TC\_OPj}_{tsi}\) | `TC_OPj` (line 168) | Continuous real | t, s, i | USD/annual period | Network manufacturing operating cost. | Sum of site operating costs. |
| \(\mathsf{TC\_OPk}_{ts}\) | `TC_OPk` (line 169) | Continuous real | t, s | USD/annual period | Network storage handling cost. | Sum across storage nodes. |
| \(\mathsf{TC\_freight}_{ts}\) | `TC_freight` (line 170) | Continuous real | t, s | USD/annual period | Total freight cost for both network legs. | Aggregates arc freight costs. |
| \(\mathsf{C\_CAPj}_{tjsi}\) | `C_CAPj` (line 172) | Nonnegative continuous | t, j, s, i | USD/annual period | Annualised capital cost at a manufacturing site. | Equality-defined from product-assignment flags M. |
| \(\mathsf{C\_OPj}_{tjsi}\) | `C_OPj` (line 173) | Nonnegative continuous | t, j, s, i | USD/annual period | Manufacturing operating cost at a site. | Labour + variable batch cost + annual facility costs. |
| \(\mathsf{C\_VARj}_{s}\) | `C_VARj` (line 174) | Nonnegative continuous | s | nominal USD; undefined | Unused variable labelled as variable-cost reporting. | Absent from every constraint and objective. |
| \(\mathsf{C\_FACj}_{s}\) | `C_FACj` (line 175) | Nonnegative continuous | s | nominal USD; undefined | Unused variable labelled as facility-cost reporting. | Absent from every constraint and objective. |
| \(\mathsf{C\_LABj}_{s}\) | `C_LABj` (line 176) | Nonnegative continuous | s | nominal USD; undefined | Unused variable labelled as labour-cost reporting. | Absent from every constraint and objective. |
| \(\mathsf{C\_OPk}_{tks}\) | `C_OPk` (line 177) | Nonnegative continuous | t, k, s | USD/annual period | Storage handling cost at a storage node. | Computed from outgoing product flow. |
| \(\mathsf{C\_freight\_jk}_{tjks}\) | `C_freight_jk` (line 178) | Nonnegative continuous | t, j, k, s | USD/annual period | Freight cost on a manufacturing-to-storage arc. | Distance × rate × converted quantity. |
| \(\mathsf{C\_freight\_kl}_{tkls}\) | `C_freight_kl` (line 179) | Nonnegative continuous | t, k, l, s | USD/annual period | Freight cost on a storage-to-zone arc. | Distance × rate × converted quantity. |
| \(\mathsf{total\_demand}_{ts}\) | `total_demand` (line 180) | Continuous real | t, s | nominal demand units; undefined | Unused total-demand variable. | No equation computes or uses it. |
| \(\mathsf{total\_lines}_{ts}\) | `total_lines` (line 181) | Continuous real | t, s | nominal line count; undefined | Unused total-line variable. | No equation computes or uses it. |
| \(C_{si}\) | `cost` (line 185) | Nonnegative continuous | s, i | USD over modelled horizon | Operating, freight, storage and site-charge subtotal. | Enters expected cost; excludes capital and shortage. |
| \(\mathsf{transport\_cost}_{s}\) | `transport_cost` (line 187) | Continuous real | s | USD over modelled horizon | Freight subtotal over periods. | Reporting alias; not an additional cost charge. |
| \(\mathsf{storage\_cost}_{s}\) | `storage_cost` (line 188) | Continuous real | s | USD over modelled horizon | Storage subtotal over periods. | Reporting alias; not an additional cost charge. |
| \(\mathsf{manufacturing\_cost}_{si}\) | `manufacturing_cost` (line 189) | Continuous real | s, i | USD over modelled horizon | Manufacturing operating subtotal. | Includes facility costs; excludes capital, freight, storage, shortage. |
| \(\mathsf{production\_cost}_{si}\) | `production_cost` (line 190) | Continuous real | s, i | USD over modelled horizon | Labour and variable batch cost subtotal. | Reporting subset of manufacturing_cost; do not add both. |
| \(CR_{si}\) | `capital_risk` (line 191) | Continuous real | s, i | USD over modelled horizon | Annualised capital subtotal. | Despite the name, no risk measure is calculated. |
| \(\widehat D_{tli}\) | `demand` (line 193) | Continuous real | t, l, i | demand units; kg here | A variable constrained equal to fixed demand input. | Reporting copy; does not make demand adjustable. |
| \(E\) | `expected_cost` (line 196) | Continuous real | scalar | USD over modelled horizon | Probability-weighted operating-plus-capital cost. | Base objective; excludes Slack penalty. |

### 4.2 The three line flags: Z, M and W

For a particular USP line, the activation chain is:

\[
W^u_{tjauis}\le M^u_{tjaui}\le Z^u_{tjau}\le Y^A_{tja}.
\]

Here \(W^u\) allocates production in a scenario, \(M^u\) assigns the product, \(Z^u\) enables the line, and \(Y^A\) selects the site's scale.

| Example values | Interpretation |
| --- | --- |
| Z=0, M=0, W=0 | Line unavailable to production |
| Z=1, M=0, W=0 | Enabled line, but no product assignment or batches |
| Z=1, M=1, W=0 | Product-assigned line not allocated in this scenario; its fixed costs are still charged |
| Z=1, M=1, W=1 | Line allocated to this product/scenario; its batch and time equations apply |

The last row does not universally guarantee positive batches. With USP/DSP timing coefficients, W=1 and B=0 can satisfy the timing equation at positive T. There is no explicit B >= W constraint. This is discussed in Section 6.11.

There are no standalone costs for Z, W, X or Y_k. M triggers line capital/facility costs; B triggers labour/variable costs; Y_j triggers the small site charge.

### 4.3 How batch counts and times interact

For an allocated line (W=1), \(T=\alpha+r(B-1)\). If W=0, the time bound forces T=0, and the batch equation forces B=0.

A simplified USP example with B=121 requires:

\[
T=27.46875+2.5(121-1)=327.46875\ \text{days}.
\]

B=122 would need 329.96875 days and violate the 329-day limit. This is why capacity is 121 even though some of the 329 days remain unused at B=121.

There is no general rule summing product-specific times across products on a line. That omission does not create competition in the executed single-product case, but matters before expanding the product set.

### 4.4 How production becomes a shipment

Finished batches feed Q_jk through a batch-equivalent inventory balance; Q_jk and Q_kl are then converted to demand units through multiplication by x_g/p_i. Sales uses the same conversion.

For 10 finished batches, the factory must send 10 batch equivalents because its ending inventory is zero. Storage could split them into 6 and 4 batch equivalents, representing 27.9 and 18.6 kg. Batch integrality does not require transport integrality.

### 4.5 Reporting variables and unused variables

`transport_jk`, `transport_kl`, `expected_sales` and several cost subtotals report consequences of production and distribution. They do not add a second charge or an extra physical operation.

The following five components do not appear in any constraint or objective:

- `C_VARj`
- `C_FACj`
- `C_LABj`
- `total_demand`
- `total_lines`

Their intended meanings can be guessed from their names, but the code does not calculate them. Their numerical values should not be interpreted as results; unused real-valued variables may remain uninitialised. The input `total_demand_mab` is different from the unused variable `total_demand`.

By contrast, `model.demand` is used in the `actual` equality and therefore is defined, although it simply duplicates a parameter.

## 5. Objective Function

### 5.1 Exact top-level objective

Define \(E\) as `expected_cost`, \(U_{tlis}\) as `Slack[t,l,i,s]`, and \(\lambda=10^{12}\) as the shortage coefficient. The objective is:

\[
\min
\begin{cases}
E,&\text{if sales_activation is True},\\[2mm]
E+\lambda\displaystyle\sum_{t\in\mathcal T}
\sum_{l\in\mathcal L}\sum_{i\in\mathcal I}\sum_{s\in\mathcal S}U_{tlis},
&\text{otherwise}.
\end{cases}
\]

`run_first_mab_case()` passes `sales_activation=False`, so the second branch is executed. The shortage penalty is **not probability-weighted** in the code, whereas E is. With one scenario of probability 1 this distinction has no numerical effect.

Exact code, `objective_rule()`, lines 616–621:

```python
def objective_rule(model):
    if sales_activation == True:
        return model.expected_cost
    return model.expected_cost + sum((model.Slack[t, l, i, s] * 1e12) for t in T for l in L for i in I for s in S)

model.objective1 = pyo.Objective(rule=objective_rule)
```

Pyomo's omitted `sense` defaults to minimisation. The printed `expected_cost` excludes the penalty; it equals the full objective only if the penalty is zero, as in the verified solve.

### 5.2 Expected cost and its exact subtotals

Let \(C_{si}\) denote `cost[s,i]` and \(CR_{si}\) denote `capital_risk[s,i]`. Then:

\[
E=\sum_{i\in\mathcal I}\sum_{s\in\mathcal S}
\phi_s(C_{si}+CR_{si}).
\]

Here \(\phi_s\) is scenario probability, equal to 1 for S1.

The cost subtotal is:

\[
C_{si}=
\sum_{t\in\mathcal T}
\left(
\mathsf{TC\_OPj}_{tsi}+
\mathsf{TC\_freight}_{ts}+
\mathsf{TC\_OPk}_{ts}
\right)
+100\sum_{j\in\mathcal J}Y^J_{1j}.
\]

The three TC variables are network manufacturing operating, freight and storage costs, respectively. \(Y^J_{1j}\) is manufacturing-site activation specifically at period 1. This index is hard-coded in the implementation.

The capital subtotal is:

\[
CR_{si}=\sum_{t\in\mathcal T}\mathsf{TC\_CAPj}_{tsi}.
\]

`capital_risk` is a capital-cost total. No risk penalty, variance, CVaR or other risk measure is calculated.

Sources: `cost_rule()`, lines 198–201; `capital_risk_rule()`, lines 205–206; `expected_cost_rule()`, lines 598–600.

### 5.3 Capital costs

For site j:

\[
\begin{aligned}
\mathsf{C\_CAPj}_{tjsi}={}&
\sum_{a\in\mathcal A}\sum_{u\in\mathcal U}
c^{CAP,u}_{ais}M^u_{tjaui}\\
&+\sum_{a\in\mathcal A}\sum_{d\in\mathcal D}
c^{CAP,d}_{ais}M^d_{tjadi}\\
&+\sum_{a\in\mathcal A}\sum_{g\in\mathcal G}
c^{CAP,g}_{ais}M^g_{tjagi},\\
\mathsf{TC\_CAPj}_{tsi}={}&
\sum_{j\in\mathcal J}\mathsf{C\_CAPj}_{tjsi}.
\end{aligned}
\]

Here c_CAP coefficients are annualised capital per product-assigned stage line, M flags product assignment, C_CAPj is the site total, and TC_CAPj is the network total.

**Physical meaning:** Pay an annual equivalent of investment for each product-assigned line. The optimiser is encouraged to use fewer costly USP/DSP lines while maintaining sufficient capacity.

Source: `capital_cost_rule()`, lines 230–234; `total_capital_cost_rule()`, lines 225–226.

### 5.4 Labour, variable costs and facility operating costs

For a site:

\[
\begin{aligned}
\mathsf{C\_OPj}_{tjsi}={}&
\sum_{a\in\mathcal A}\sum_{u\in\mathcal U}
\left[
(c^{LAB,u}_{ais}+c^{VAR,u}_{ais})B^u_{tjauis}
+c^{FAC,u}_{ais}M^u_{tjaui}
\right]\\
&+\sum_{a\in\mathcal A}\sum_{d\in\mathcal D}
\left[
(c^{LAB,d}_{ais}+c^{VAR,d}_{ais})B^d_{tjadis}
+c^{FAC,d}_{ais}M^d_{tjadi}
\right]\\
&+\sum_{a\in\mathcal A}\sum_{g\in\mathcal G}
\left[
(c^{LAB,g}_{ais}+c^{VAR,g}_{ais})B^g_{tjagis}
+c^{FAC,g}_{ais}M^g_{tjagi}
\right],\\
\mathsf{TC\_OPj}_{tsi}={}&
\sum_{j\in\mathcal J}\mathsf{C\_OPj}_{tjsi}.
\end{aligned}
\]

Here c_LAB and c_VAR are costs per processed batch, B is batch count, c_FAC is annual facility operating cost per assigned line, and M is the assignment flag.

**Physical meaning:** Processing another batch costs labour and consumables/other variable expenditure. Assigning another line adds an annual facility charge even if its batch count is small.

For a completed batch passing through all stages, total labour plus variable manufacturing cost is approximately USD 195,965.24. This is a derived sum, excluding fixed facility/capital costs, transport and handling.

`production_cost` reports only the labour/variable terms; `manufacturing_cost` reports the whole operating cost including facility terms. Adding both would double count. There is no separate addition of these reporting aliases to the objective.

Source: `operating_cost_rule()`, lines 254–280; `total_operating_cost_rule()`, lines 238–239; `total_varlab_cost_rule()`, lines 243–250.

### 5.5 Storage handling costs

\[
\mathsf{C\_OPk}_{tks}=
\sum_{a\in\mathcal A}\sum_{i\in\mathcal I}\sum_{l\in\mathcal L}
c^{ST}Q^{KL}_{tkl ais}x^g_{ais},
\qquad
\mathsf{TC\_OPk}_{ts}=\sum_{k\in\mathcal K}\mathsf{C\_OPk}_{tks}.
\]

The spaces in \(tkl ais\) only separate indices for readability: the exact order is \((t,k,l,a,i,s)\). \(Q^{KL}\) is outgoing batch-equivalent flow, \(x^g\) is kg/batch and \(c^{ST}=0.4\) USD/kg.

**Physical meaning:** Storage incurs a charge for product handled. It is not a charge for stock held for a specified number of days. No p_i division appears in this cost formula.

This encourages less unnecessary throughput, but does not create a fixed cost for opening k1. Source: `operating_storage_cost_rule()`, lines 289–291; `total_operating_storage_cost_rule()`, lines 284–285.

### 5.6 Transportation costs

\[
\mathsf{C\_freight\_jk}_{tjks}=
\sum_{a\in\mathcal A}\sum_{i\in\mathcal I}
d^{JK}_{jk}c^{TR}\frac{x^g_{ais}}{p_i}Q^{JK}_{tjkais},
\]

\[
\mathsf{C\_freight\_kl}_{tkls}=
\sum_{a\in\mathcal A}\sum_{i\in\mathcal I}
d^{KL}_{kl}c^{TR}\frac{x^g_{ais}}{p_i}Q^{KL}_{tkl ais},
\]

\[
\mathsf{TC\_freight}_{ts}=
\sum_{j\in\mathcal J}\sum_{k\in\mathcal K}\mathsf{C\_freight\_jk}_{tjks}
+\sum_{k\in\mathcal K}\sum_{l\in\mathcal L}\mathsf{C\_freight\_kl}_{tkls}.
\]

Here d is distance, c_TR is the transport rate, x_g/p_i converts batch equivalents to demand units, and Q is batch-equivalent flow.

**Physical meaning:** Longer distances and larger flows cost more. This favours j1 over j2/j3 on the factory-to-storage leg when manufacturing costs and capacity otherwise permit.

The exact code divides by p_i in freight costs but not in storage handling costs. With p_i=1 they are consistent numerically; changing the demand-unit convention requires a unit review.

Sources: `freight_cost_jk_rule()`, lines 301–303; `freight_cost_kl_rule()`, lines 307–309; `total_freight_cost_rule()`, lines 295–297.

### 5.7 Other terms and terms that are absent

The site charge is \(100\sum_jY^J_{1j}\), inside each scenario/product cost subtotal. In the current case it adds USD 300 when all three sites open.

The shortage charge is \(\lambda\sum_{t,l,i,s}U_{tlis}\), with \(\lambda=10^{12}\). Missing 1 kg adds one trillion cost units. This is a very large finite penalty, not an explicit lexicographic priority.

The upstream objective includes no product revenue, environmental impacts, waste-routing costs, carbon prices, transport-link fixed charges or storage-opening investment. Such terms must not be imported from the Industrial Symbiosis model or papers.

The structure repeats full freight and storage totals for each product i in C_si, and repeats the site charge per product/scenario before scenario weighting. With one product this is harmless; a multi-product extension must review this accounting rather than assuming it generalises correctly.

### 5.8 Worked example: an extra line versus further transport

This illustration isolates two implemented cost terms; it is not an alternative solved optimum.

Suppose 100 completed batches could be sourced at j1 instead of j3 without changing total network production. They represent 465 kg. The distance saving to storage is 984−538=446 km.

\[
\Delta C_{\text{freight}}=
100(4.65)(446)(0.05)
=\$10,369.50.
\]

Here \(\Delta C_{\text{freight}}\) is the reduction in factory-to-storage freight cost. Storage-to-customer freight and handling are unchanged if customer deliveries stay the same.

If sourcing these batches at j1 instead required an additional product-assigned USP line, its annual fixed facility-plus-capital charge would be:

\[
\Delta C_{\text{USP fixed}}=
16,951,300+14,467,345.33
=\$31,418,645.33.
\]

Paying roughly USD 31.4 million to save roughly USD 10,370 would not be attractive on these terms alone. If the move also needs another DSP line, its additional cost must be included. If existing spare capacity suffices, there is no additional line charge and the freight saving matters. The full model checks capacity and all other costs simultaneously.

### 5.9 Verified cost breakdown

| Component | USD/year, rounded |
| --- | --- |
| Labour plus variable batch manufacturing | 168,726,071.36 |
| Facility operating costs | 159,177,992.00 |
| Annualised manufacturing capital | 135,831,412.45 |
| Freight | 396,774.86 |
| Storage handling | 1,601.46 |
| Manufacturing-site charge | 300.00 |
| Shortage penalty | 0.00 |
| **Total** | **464,134,152.12** |

The facility-cost subtotal is manufacturing_cost minus production_cost. The independently rounded rows sum to USD 464,134,152.13; the total is rounded from the unrounded objective, hence the one-cent difference.

In this verified solution, eight USP and three DSP product assignments carry the positive fixed line costs. Exported Z counts are nine USP and nine DSP lines, showing why they must not be interpreted as cost-bearing or productive-line counts. Zero-cost filling assignments are not unique.

## 6. Constraints

### 6.1 How to read this reference

This section documents **every one of the 68 constructed constraint components**, grouped by purpose. Some components contain multiple indexed rows; the current model has 426 constructed constraint rows in total.

For each entry:

- **Component** is the exact Pyomo name attached to `model`.
- **Rule** is the Python function implementing it.
- **Indices** give the exact component index order. Each index ranges over the matching set in Section 3.1.
- **Equation** retains every variable/parameter index in the code. Dummy summation order may be rearranged without changing the algebra.
- **Symbols** recalls the meanings; full variable domains and units are in Section 4.
- **Code** gives the exact source rule, so the guide remains useful without the repository.

All equations apply for every tuple in the declared component index set, except explicitly skipped first-line cases. A scalar component has no external index. A space in an index such as \(tkl ais\) is only a visual separator, not an extra variable.

The objective itself is a `pyo.Objective`, not a constraint, and is documented in Section 5.

**Important:** Nonnegative/integer/binary variable domains also restrict feasibility, but they are declarations rather than named Constraint components.

### 6.2 Facility and line activation

These constraints create permissions. They do not require every enabled line to produce, nor every open site to enable all four lines.

#### `existence`

**Rule/source:** [`manufacturing_existence_rule`; lines 315–316](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L315). **Indices:** `(t, j) over (T, J)`. **Constructed rows:** 3.

$$
\sum_{a\in\mathcal A}Y^A_{tja}=Y^J_{tj}
$$

**Symbols:** Y^A: site-scale selection; Y^J: manufacturing-site activation.

**Meaning / why it is present:** A site is enabled exactly when one scale is selected. With one scale this is simply Y_ja = Y_j. Because Y_j is binary, multiple scales could not be selected simultaneously if more were added.

**Example:** For j1, Y_j=0 forces its only Y_ja to 0. Y_j=1 forces that scale flag to 1.

<details>
<summary>Exact Pyomo rule</summary>

```python
def manufacturing_existence_rule(model, t, j):
    return sum((model.Y_ja[t, j, a]) for a in A) == model.Y_j[t, j]
```

</details>

#### `usp_scale_selection`

**Rule/source:** [`usp_scale_selection_rule`; lines 320–321](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L320). **Indices:** `(t, j, a, u, s) over (T, J, A, U, S)`. **Constructed rows:** 12.

$$
Z^u_{tjau}\le Y^A_{tja}
$$

**Symbols:** Z^u: stage-line activation; Y^A: site-scale selection.

**Meaning / why it is present:** An enabled USP line requires the site/scale to be selected.

**Implementation note:** The component is indexed by scenario s although neither variable contains s. More than one scenario would create duplicate copies of this inequality.

<details>
<summary>Exact Pyomo rule</summary>

```python
def usp_scale_selection_rule(model, t, j, a, u, s):
    return model.Z_u[t, j, a, u] <= model.Y_ja[t, j, a]
```

</details>

#### `usp_product_allocation`

**Rule/source:** [`usp_product_allocation_rule`; lines 377–378](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L377). **Indices:** `(t, j, a, u, i) over (T, J, A, U, I)`. **Constructed rows:** 12.

$$
M^u_{tjaui}\le Z^u_{tjau}
$$

**Symbols:** M^u: product assignment; Z^u: line activation.

**Meaning / why it is present:** A product can be assigned to this USP line only if the line is enabled. Positive line fixed costs attach to M, not Z.

<details>
<summary>Exact Pyomo rule</summary>

```python
def usp_product_allocation_rule(model, t, j, a, u, i):
    return model.M_u[t, j, a, u, i] <= model.Z_u[t, j, a, u]
```

</details>

#### `usp_product_compatible`

**Rule/source:** [`usp_product_compatible_rule`; lines 392–393](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L392). **Indices:** `(t, j, a, u, i, s) over (T, J, A, U, I, S)`. **Constructed rows:** 12.

$$
W^u_{tjauis}\le M^u_{tjaui}
$$

**Symbols:** W^u: scenario production-allocation flag; M^u: product assignment.

**Meaning / why it is present:** Scenario-specific USP production allocation requires an existing product assignment.

**Implementation note:** There is no equality requiring Z=M=W, and no separate sum-over-products exclusivity constraint.

<details>
<summary>Exact Pyomo rule</summary>

```python
def usp_product_compatible_rule(model, t, j, a, u, i, s):
    return model.W_u[t, j, a, u, i, s] <= model.M_u[t, j, a, u, i]
```

</details>

#### `dsp_scale_selection`

**Rule/source:** [`dsp_scale_selection_rule`; lines 325–326](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L325). **Indices:** `(t, j, a, d, s) over (T, J, A, D, S)`. **Constructed rows:** 12.

$$
Z^d_{tjad}\le Y^A_{tja}
$$

**Symbols:** Z^d: stage-line activation; Y^A: site-scale selection.

**Meaning / why it is present:** An enabled DSP line requires the site/scale to be selected.

**Implementation note:** The component is indexed by scenario s although neither variable contains s. More than one scenario would create duplicate copies of this inequality.

<details>
<summary>Exact Pyomo rule</summary>

```python
def dsp_scale_selection_rule(model, t, j, a, d, s):
    return model.Z_d[t, j, a, d] <= model.Y_ja[t, j, a]
```

</details>

#### `dsp_product_allocation`

**Rule/source:** [`dsp_product_allocation_rule`; lines 382–383](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L382). **Indices:** `(t, j, a, d, i) over (T, J, A, D, I)`. **Constructed rows:** 12.

$$
M^d_{tjadi}\le Z^d_{tjad}
$$

**Symbols:** M^d: product assignment; Z^d: line activation.

**Meaning / why it is present:** A product can be assigned to this DSP line only if the line is enabled. Positive line fixed costs attach to M, not Z.

<details>
<summary>Exact Pyomo rule</summary>

```python
def dsp_product_allocation_rule(model, t, j, a, d, i):
    return model.M_d[t, j, a, d, i] <= model.Z_d[t, j, a, d]
```

</details>

#### `dsp_product_compatible`

**Rule/source:** [`dsp_product_compatible_rule`; lines 397–398](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L397). **Indices:** `(t, j, a, d, i, s) over (T, J, A, D, I, S)`. **Constructed rows:** 12.

$$
W^d_{tjadis}\le M^d_{tjadi}
$$

**Symbols:** W^d: scenario production-allocation flag; M^d: product assignment.

**Meaning / why it is present:** Scenario-specific DSP production allocation requires an existing product assignment.

**Implementation note:** There is no equality requiring Z=M=W, and no separate sum-over-products exclusivity constraint.

<details>
<summary>Exact Pyomo rule</summary>

```python
def dsp_product_compatible_rule(model, t, j, a, d, i, s):
    return model.W_d[t, j, a, d, i, s] <= model.M_d[t, j, a, d, i]
```

</details>

#### `ff_scale_selection`

**Rule/source:** [`ff_scale_selection_rule`; lines 330–331](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L330). **Indices:** `(t, j, a, g, s) over (T, J, A, G, S)`. **Constructed rows:** 12.

$$
Z^g_{tjag}\le Y^A_{tja}
$$

**Symbols:** Z^g: stage-line activation; Y^A: site-scale selection.

**Meaning / why it is present:** An enabled FF line requires the site/scale to be selected.

**Implementation note:** The component is indexed by scenario s although neither variable contains s. More than one scenario would create duplicate copies of this inequality.

<details>
<summary>Exact Pyomo rule</summary>

```python
def ff_scale_selection_rule(model, t, j, a, g, s):
    return model.Z_g[t, j, a, g] <= model.Y_ja[t, j, a]
```

</details>

#### `ff_product_allocation`

**Rule/source:** [`ff_product_allocation_rule`; lines 387–388](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L387). **Indices:** `(t, j, a, g, i) over (T, J, A, G, I)`. **Constructed rows:** 12.

$$
M^g_{tjagi}\le Z^g_{tjag}
$$

**Symbols:** M^g: product assignment; Z^g: line activation.

**Meaning / why it is present:** A product can be assigned to this FF line only if the line is enabled. Positive line fixed costs attach to M, not Z.

<details>
<summary>Exact Pyomo rule</summary>

```python
def ff_product_allocation_rule(model, t, j, a, g, i):
    return model.M_g[t, j, a, g, i] <= model.Z_g[t, j, a, g]
```

</details>

#### `ff_product_compatible`

**Rule/source:** [`ff_product_compatible_rule`; lines 402–403](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L402). **Indices:** `(t, j, a, g, i, s) over (T, J, A, G, I, S)`. **Constructed rows:** 12.

$$
W^g_{tjagis}\le M^g_{tjagi}
$$

**Symbols:** W^g: scenario production-allocation flag; M^g: product assignment.

**Meaning / why it is present:** Scenario-specific FF production allocation requires an existing product assignment.

**Implementation note:** There is no equality requiring Z=M=W, and no separate sum-over-products exclusivity constraint.

<details>
<summary>Exact Pyomo rule</summary>

```python
def ff_product_compatible_rule(model, t, j, a, g, i, s):
    return model.W_g[t, j, a, g, i, s] <= model.M_g[t, j, a, g, i]
```

</details>

### 6.3 Line ordering and equivalent-solution reduction

Lines within a stage have identical coefficients in this case. These rules choose a consistent ordering to reduce equivalent solutions. They are not physical material balances.

#### `degeneracy_usp`

**Rule/source:** [`degeneracy_usp_rule`; lines 335–338](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L335). **Indices:** `(t, j, a, u) over (T, J, A, U)`. **Constructed rows:** 9.

$$
Z^u_{tjau}\le Z^u_{tja(u-1)},\qquad u>1
$$

**Symbols:** Z^u: enabled-line flag; u: stage line label.

**Meaning / why it is present:** Enable lower-numbered USP lines before higher-numbered ones.

**Example:** Line 3 cannot be enabled unless line 2 is enabled; line 2 requires line 1.

**Implementation note:** For line 1 the rule returns pyo.Constraint.Skip; there is no row for that index.

<details>
<summary>Exact Pyomo rule</summary>

```python
def degeneracy_usp_rule(model, t, j, a, u):
    if u > 1:
        return model.Z_u[t, j, a, u] <= model.Z_u[t, j, a, u - 1]
    return pyo.Constraint.Skip
```

</details>

#### `production_order_usp`

**Rule/source:** [`production_order_usp_rule`; lines 356–359](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L356). **Indices:** `(t, j, a, u, i, s) over (T, J, A, U, I, S)`. **Constructed rows:** 9.

$$
P^u_{tjauis}\le P^u_{tja(u-1)is},\qquad u>1
$$

**Symbols:** P^u: final-product-equivalent output; u: line label.

**Meaning / why it is present:** Output on later-numbered USP lines cannot exceed output on the preceding line.

**Example:** An allocation [100,100,100,0] satisfies the ordering; [50,100,0,0] does not.

**Implementation note:** The first-line index is skipped. With identical positive output per batch, this also orders batch counts.

<details>
<summary>Exact Pyomo rule</summary>

```python
def production_order_usp_rule(model, t, j, a, u, i, s):
    if u > 1:
        return model.P_u[t, j, a, u, i, s] <= model.P_u[t, j, a, u - 1, i, s]
    return pyo.Constraint.Skip
```

</details>

#### `degeneracy_dsp`

**Rule/source:** [`degeneracy_dsp_rule`; lines 342–345](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L342). **Indices:** `(t, j, a, d) over (T, J, A, D)`. **Constructed rows:** 9.

$$
Z^d_{tjad}\le Z^d_{tja(d-1)},\qquad d>1
$$

**Symbols:** Z^d: enabled-line flag; d: stage line label.

**Meaning / why it is present:** Enable lower-numbered DSP lines before higher-numbered ones.

**Example:** Line 3 cannot be enabled unless line 2 is enabled; line 2 requires line 1.

**Implementation note:** For line 1 the rule returns pyo.Constraint.Skip; there is no row for that index.

<details>
<summary>Exact Pyomo rule</summary>

```python
def degeneracy_dsp_rule(model, t, j, a, d):
    if d > 1:
        return model.Z_d[t, j, a, d] <= model.Z_d[t, j, a, d - 1]
    return pyo.Constraint.Skip
```

</details>

#### `production_order_dsp`

**Rule/source:** [`production_order_dsp_rule`; lines 363–366](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L363). **Indices:** `(t, j, a, d, i, s) over (T, J, A, D, I, S)`. **Constructed rows:** 9.

$$
P^d_{tjadis}\le P^d_{tja(d-1)is},\qquad d>1
$$

**Symbols:** P^d: final-product-equivalent output; d: line label.

**Meaning / why it is present:** Output on later-numbered DSP lines cannot exceed output on the preceding line.

**Example:** An allocation [100,100,100,0] satisfies the ordering; [50,100,0,0] does not.

**Implementation note:** The first-line index is skipped. With identical positive output per batch, this also orders batch counts.

<details>
<summary>Exact Pyomo rule</summary>

```python
def production_order_dsp_rule(model, t, j, a, d, i, s):
    if d > 1:
        return model.P_d[t, j, a, d, i, s] <= model.P_d[t, j, a, d - 1, i, s]
    return pyo.Constraint.Skip
```

</details>

#### `degeneracy_ff`

**Rule/source:** [`degeneracy_ff_rule`; lines 349–352](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L349). **Indices:** `(t, j, a, g) over (T, J, A, G)`. **Constructed rows:** 9.

$$
Z^g_{tjag}\le Z^g_{tja(g-1)},\qquad g>1
$$

**Symbols:** Z^g: enabled-line flag; g: stage line label.

**Meaning / why it is present:** Enable lower-numbered FF lines before higher-numbered ones.

**Example:** Line 3 cannot be enabled unless line 2 is enabled; line 2 requires line 1.

**Implementation note:** For line 1 the rule returns pyo.Constraint.Skip; there is no row for that index.

<details>
<summary>Exact Pyomo rule</summary>

```python
def degeneracy_ff_rule(model, t, j, a, g):
    if g > 1:
        return model.Z_g[t, j, a, g] <= model.Z_g[t, j, a, g - 1]
    return pyo.Constraint.Skip
```

</details>

#### `production_order_ff`

**Rule/source:** [`production_order_ff_rule`; lines 370–373](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L370). **Indices:** `(t, j, a, g, i, s) over (T, J, A, G, I, S)`. **Constructed rows:** 9.

$$
P^g_{tjagis}\le P^g_{tja(g-1)is},\qquad g>1
$$

**Symbols:** P^g: final-product-equivalent output; g: line label.

**Meaning / why it is present:** Output on later-numbered FF lines cannot exceed output on the preceding line.

**Example:** An allocation [100,100,100,0] satisfies the ordering; [50,100,0,0] does not.

**Implementation note:** The first-line index is skipped. With identical positive output per batch, this also orders batch counts.

<details>
<summary>Exact Pyomo rule</summary>

```python
def production_order_ff_rule(model, t, j, a, g, i, s):
    if g > 1:
        return model.P_g[t, j, a, g, i, s] <= model.P_g[t, j, a, g - 1, i, s]
    return pyo.Constraint.Skip
```

</details>

### 6.4 Operating time and time-activation bounds

Time bounds combine binary line allocation with a continuous operating-time variable. T_MAX is a physically meaningful Big-M of 329 days.

#### `usp_time_allocation_max`

**Rule/source:** [`usp_time_allocation_max_rule`; lines 484–485](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L484). **Indices:** `(t, j, a, u, i, s) over (T, J, A, U, I, S)`. **Constructed rows:** 12.

$$
T^u_{tjauis}\le T_{\max}W^u_{tjauis}
$$

**Symbols:** T^u: allocated days; W^u: allocation binary; T_max=329 days.

**Meaning / why it is present:** No time can be allocated when W=0. When W=1 the line/product/scenario has at most 329 days.

**Example:** W=0 implies T=0 because time is nonnegative. W=1 permits T up to 329.

<details>
<summary>Exact Pyomo rule</summary>

```python
def usp_time_allocation_max_rule(model, t, j, a, u, i, s):
    return model.T_u[t, j, a, u, i, s] <= T_MAX * model.W_u[t, j, a, u, i, s]
```

</details>

#### `usp_time_allocation_min`

**Rule/source:** [`usp_time_allocation_min_rule`; lines 489–490](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L489). **Indices:** `(t, j, a, u, i, s) over (T, J, A, U, I, S)`. **Constructed rows:** 12.

$$
T_{\min}W^u_{tjauis}\le T^u_{tjauis}
$$

**Symbols:** T^u: allocated days; W^u: allocation binary; T_min=0 days.

**Meaning / why it is present:** Would enforce minimum allocated time if T_MINu were positive. Its actual value is zero.

**Implementation note:** Redundant with the nonnegative domain of T in this case.

<details>
<summary>Exact Pyomo rule</summary>

```python
def usp_time_allocation_min_rule(model, t, j, a, u, i, s):
    return T_MINu * model.W_u[t, j, a, u, i, s] <= model.T_u[t, j, a, u, i, s]
```

</details>

#### `dsp_time_allocation_max`

**Rule/source:** [`dsp_time_allocation_max_rule`; lines 499–500](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L499). **Indices:** `(t, j, a, d, i, s) over (T, J, A, D, I, S)`. **Constructed rows:** 12.

$$
T^d_{tjadis}\le T_{\max}W^d_{tjadis}
$$

**Symbols:** T^d: allocated days; W^d: allocation binary; T_max=329 days.

**Meaning / why it is present:** No time can be allocated when W=0. When W=1 the line/product/scenario has at most 329 days.

**Example:** W=0 implies T=0 because time is nonnegative. W=1 permits T up to 329.

<details>
<summary>Exact Pyomo rule</summary>

```python
def dsp_time_allocation_max_rule(model, t, j, a, d, i, s):
    return model.T_d[t, j, a, d, i, s] <= T_MAX * model.W_d[t, j, a, d, i, s]
```

</details>

#### `dsp_time_allocation_min`

**Rule/source:** [`dsp_time_allocation_min_rule`; lines 504–505](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L504). **Indices:** `(t, j, a, d, i, s) over (T, J, A, D, I, S)`. **Constructed rows:** 12.

$$
T_{\min}W^d_{tjadis}\le T^d_{tjadis}
$$

**Symbols:** T^d: allocated days; W^d: allocation binary; T_min=0 days.

**Meaning / why it is present:** Would enforce minimum allocated time if T_MINu were positive. Its actual value is zero.

**Implementation note:** Redundant with the nonnegative domain of T in this case.

<details>
<summary>Exact Pyomo rule</summary>

```python
def dsp_time_allocation_min_rule(model, t, j, a, d, i, s):
    return T_MINu * model.W_d[t, j, a, d, i, s] <= model.T_d[t, j, a, d, i, s]
```

</details>

#### `ff_time_allocation_max`

**Rule/source:** [`ff_time_allocation_max_rule`; lines 509–510](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L509). **Indices:** `(t, j, a, g, i, s) over (T, J, A, G, I, S)`. **Constructed rows:** 12.

$$
T^g_{tjagis}\le T_{\max}W^g_{tjagis}
$$

**Symbols:** T^g: allocated days; W^g: allocation binary; T_max=329 days.

**Meaning / why it is present:** No time can be allocated when W=0. When W=1 the line/product/scenario has at most 329 days.

**Example:** W=0 implies T=0 because time is nonnegative. W=1 permits T up to 329.

<details>
<summary>Exact Pyomo rule</summary>

```python
def ff_time_allocation_max_rule(model, t, j, a, g, i, s):
    return model.T_g[t, j, a, g, i, s] <= T_MAX * model.W_g[t, j, a, g, i, s]
```

</details>

#### `ff_time_allocation_min`

**Rule/source:** [`ff_time_allocation_min_rule`; lines 514–515](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L514). **Indices:** `(t, j, a, g, i, s) over (T, J, A, G, I, S)`. **Constructed rows:** 12.

$$
T^g_{tjagis}\ge T_{\min}W^g_{tjagis}
$$

**Symbols:** T^g: allocated days; W^g: allocation binary; T_min=0 days.

**Meaning / why it is present:** Would enforce minimum allocated time if T_MINu were positive. Its actual value is zero.

**Implementation note:** Redundant with the nonnegative domain of T in this case.

<details>
<summary>Exact Pyomo rule</summary>

```python
def ff_time_allocation_min_rule(model, t, j, a, g, i, s):
    return model.T_g[t, j, a, g, i, s] >= T_MINu * model.W_g[t, j, a, g, i, s]
```

</details>

#### `max_utilisation_rule`

**Rule/source:** [`max_utilisation_rule`; lines 494–495](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L494). **Indices:** `(t, j, a, u, s, i) over (T, J, A, U, S, I)`. **Constructed rows:** 12.

$$
T^u_{tjauis}-H\le0
$$

**Symbols:** T^u: allocated USP days; H=H_ja=329 days.

**Meaning / why it is present:** Imposes a separate 329-day ceiling on each USP line/product/scenario.

**Implementation note:** The exact component index order is (t,j,a,u,s,i), although T_u itself is indexed (t,j,a,u,i,s). With H=T_MAX=329 and binary W, this is implied by usp_time_allocation_max and is redundant.

<details>
<summary>Exact Pyomo rule</summary>

```python
def max_utilisation_rule(model, t, j, a, u, s, i):
    return model.T_u[t, j, a, u, i, s] - H_ja <= 0
```

</details>

### 6.5 Batch counts, product output and unit conversion

These equalities connect the operating-time representation to integer production, and convert batch equivalents into final-product demand units. P and transport reporting quantities are not alternative independent sources of product.

#### `ff_batches`

**Rule/source:** [`ff_batches_rule`; lines 519–522](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L519). **Indices:** `(t, j, a, g, i, s) over (T, J, A, G, I, S)`. **Constructed rows:** 12.

$$
B^g_{tjagis}=W^g_{tjagis}+\frac{T^g_{tjagis}-\alpha^g_{si}W^g_{tjagis}}{r^g}
$$

**Symbols:** B^g: integer batches; W^g: allocation binary; T^g: days; alpha^g: first-batch duration; r: stage cycle spacing.

**Meaning / why it is present:** Defines the batch/time relationship exactly. For W=1, T=alpha+r(B−1); for W=0 the time bound and this equality imply B=0.

**Example:** FF B=329 and W=1 require T=328.135416... days.

**Implementation note:** The source includes the comment “Need to recheck this expression”. The equality is nevertheless active and is documented as implemented.

<details>
<summary>Exact Pyomo rule</summary>

```python
def ff_batches_rule(model, t, j, a, g, i, s):
    return model.B_g[t, j, a, g, i, s] == model.W_g[t, j, a, g, i, s] + 1 / r_g * (
                model.T_g[t, j, a, g, i, s] - alpha_g[s, i] * model.W_g[
            t, j, a, g, i, s])  #### Need to recheck this expression
```

</details>

#### `usp_batches`

**Rule/source:** [`usp_batches_rule`; lines 526–528](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L526). **Indices:** `(t, j, a, u, i, s) over (T, J, A, U, I, S)`. **Constructed rows:** 12.

$$
B^u_{tjauis}=W^u_{tjauis}+\frac{T^u_{tjauis}-\alpha^u_{si}W^u_{tjauis}}{r^u_{si}}
$$

**Symbols:** B^u: integer batches; W^u: allocation binary; T^u: days; alpha^u: first-batch duration; r: stage cycle spacing.

**Meaning / why it is present:** Defines the batch/time relationship exactly. For W=1, T=alpha+r(B−1); for W=0 the time bound and this equality imply B=0.

**Example:** USP B=121 and W=1 require T=327.46875 days.

**Implementation note:** W=1 does not force positive B: B=0 can satisfy this equality with T=alpha−r, which is positive for this stage.

<details>
<summary>Exact Pyomo rule</summary>

```python
def usp_batches_rule(model, t, j, a, u, i, s):
    return model.B_u[t, j, a, u, i, s] == model.W_u[t, j, a, u, i, s] + 1 / r_u[s, i] * (
                model.T_u[t, j, a, u, i, s] - alpha_u[s, i] * model.W_u[t, j, a, u, i, s])
```

</details>

#### `dsp_batches`

**Rule/source:** [`dsp_batches_rule`; lines 532–534](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L532). **Indices:** `(t, j, a, d, i, s) over (T, J, A, D, I, S)`. **Constructed rows:** 12.

$$
B^d_{tjadis}=W^d_{tjadis}+\frac{T^d_{tjadis}-\alpha^d_{si}W^d_{tjadis}}{r^d}
$$

**Symbols:** B^d: integer batches; W^d: allocation binary; T^d: days; alpha^d: first-batch duration; r: stage cycle spacing.

**Meaning / why it is present:** Defines the batch/time relationship exactly. For W=1, T=alpha+r(B−1); for W=0 the time bound and this equality imply B=0.

**Example:** DSP B=328 and W=1 require T=328.472083... days.

**Implementation note:** W=1 does not force positive B: B=0 can satisfy this equality with T=alpha−r, which is positive for this stage.

<details>
<summary>Exact Pyomo rule</summary>

```python
def dsp_batches_rule(model, t, j, a, d, i, s):
    return model.B_d[t, j, a, d, i, s] == model.W_d[t, j, a, d, i, s] + 1 / r_d * (
                model.T_d[t, j, a, d, i, s] - alpha_d[s, i] * model.W_d[t, j, a, d, i, s])
```

</details>

#### `usp_mass_produced`

**Rule/source:** [`usp_mass_produced_rule`; lines 538–539](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L538). **Indices:** `(t, j, a, u, i, s) over (T, J, A, U, I, S)`. **Constructed rows:** 12.

$$
P^u_{tjauis}=B^u_{tjauis}\frac{x^u_{ais}}{p_i}
$$

**Symbols:** P^u: output in demand units (kg here); B^u: batches; x^u=4.65 kg/batch; p_i=1 kg/demand unit.

**Meaning / why it is present:** Converts processed batches to final mAb-equivalent demand units. Stage yields are aliases, not separate loss factors.

**Example:** 10 batches give 46.5 kg-equivalent output. This same conversion applies at all three stages.

<details>
<summary>Exact Pyomo rule</summary>

```python
def usp_mass_produced_rule(model, t, j, a, u, i, s):
    return model.P_u[t, j, a, u, i, s] == model.B_u[t, j, a, u, i, s] * x_u[a, i, s] / product_unit[i]
```

</details>

#### `dsp_mass_produced`

**Rule/source:** [`dsp_mass_produced_rule`; lines 543–544](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L543). **Indices:** `(t, j, a, d, i, s) over (T, J, A, D, I, S)`. **Constructed rows:** 12.

$$
P^d_{tjadis}=B^d_{tjadis}\frac{x^d_{ais}}{p_i}
$$

**Symbols:** P^d: output in demand units (kg here); B^d: batches; x^d=4.65 kg/batch; p_i=1 kg/demand unit.

**Meaning / why it is present:** Converts processed batches to final mAb-equivalent demand units. Stage yields are aliases, not separate loss factors.

**Example:** 10 batches give 46.5 kg-equivalent output. This same conversion applies at all three stages.

<details>
<summary>Exact Pyomo rule</summary>

```python
def dsp_mass_produced_rule(model, t, j, a, d, i, s):
    return model.P_d[t, j, a, d, i, s] == model.B_d[t, j, a, d, i, s] * x_d[a, i, s] / product_unit[i]
```

</details>

#### `ff_mass_produced`

**Rule/source:** [`ff_mass_produced_rule`; lines 548–549](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L548). **Indices:** `(t, j, a, g, i, s) over (T, J, A, G, I, S)`. **Constructed rows:** 12.

$$
P^g_{tjagis}=B^g_{tjagis}\frac{x^g_{ais}}{p_i}
$$

**Symbols:** P^g: output in demand units (kg here); B^g: batches; x^g=4.65 kg/batch; p_i=1 kg/demand unit.

**Meaning / why it is present:** Converts processed batches to final mAb-equivalent demand units. Stage yields are aliases, not separate loss factors.

**Example:** 10 batches give 46.5 kg-equivalent output. This same conversion applies at all three stages.

<details>
<summary>Exact Pyomo rule</summary>

```python
def ff_mass_produced_rule(model, t, j, a, g, i, s):
    return model.P_g[t, j, a, g, i, s] == model.B_g[t, j, a, g, i, s] * x_g[a, i, s] / product_unit[i]
```

</details>

#### `transport_flow_jk`

**Rule/source:** [`transport_flow_jk_rule`; lines 467–469](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L467). **Indices:** `(t, j, k, i, s) over (T, J, K, I, S)`. **Constructed rows:** 3.

$$
F^{JK}_{tjkis}=\sum_{a\in\mathcal A}Q^{JK}_{tjkais}\frac{x^g_{ais}}{p_i}
$$

**Symbols:** F^JK: transport_jk in demand units; Q^JK: batch equivalents; x^g/p_i: demand units per batch.

**Meaning / why it is present:** Defines a converted manufacturing-to-storage flow for reporting.

**Example:** 100 batch equivalents correspond to 465 kg.

**Implementation note:** Physical conservation and freight equations use Q directly; F is not an extra shipment.

<details>
<summary>Exact Pyomo rule</summary>

```python
def transport_flow_jk_rule(model, t, j, k, i, s):
    return model.transport_jk[t, j, k, i, s] == sum(
        (model.Q_jk[t, j, k, a, i, s] * x_g[a, i, s] / product_unit[i]) for a in A)
```

</details>

#### `transport_flow_kl`

**Rule/source:** [`transport_flow_kl_rule`; lines 473–475](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L473). **Indices:** `(t, k, l, i, s) over (T, K, L, I, S)`. **Constructed rows:** 5.

$$
F^{KL}_{tklis}=\sum_{a\in\mathcal A}Q^{KL}_{tkl ais}\frac{x^g_{ais}}{p_i}
$$

**Symbols:** F^KL: transport_kl in demand units; Q^KL: batch equivalents; x^g/p_i: conversion.

**Meaning / why it is present:** Defines a converted storage-to-customer flow for reporting.

**Implementation note:** Index tkl ais is (t,k,l,a,i,s). Physical balances use Q.

<details>
<summary>Exact Pyomo rule</summary>

```python
def transport_flow_kl_rule(model, t, k, l, i, s):
    return model.transport_kl[t, k, l, i, s] == sum(
        (model.Q_kl[t, k, l, a, i, s] * x_g[a, i, s] / product_unit[i]) for a in A)
```

</details>

#### `sales_product`

**Rule/source:** [`sales_product_rule`; lines 479–480](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L479). **Indices:** `(t, l, i, s) over (T, L, I, S)`. **Constructed rows:** 5.

$$
V_{tlis}=\sum_{a\in\mathcal A}S^L_{tlais}\frac{x^g_{ais}}{p_i}
$$

**Symbols:** V: Sales in demand units (kg here); S^L: supplied batch equivalents; x^g/p_i: conversion.

**Meaning / why it is present:** Converts supplied batch equivalents into the delivered quantity used in demand satisfaction.

**Example:** Supplying 800/4.65 = 172.04301075... batch equivalents provides 800 kg.

<details>
<summary>Exact Pyomo rule</summary>

```python
def sales_product_rule(model, t, l, i, s):
    return model.Sales[t, l, i, s] == sum((model.S_l[t, l, a, i, s] * x_g[a, i, s] / product_unit[i]) for a in A)
```

</details>

### 6.6 Manufacturing, storage and demand-zone balances

The first-period branches assume no opening inventory. The equations below preserve both branches in the source. Only t=1 is instantiated because T=[1]. Inventories are continuous batch equivalents and are separately forced to zero.

#### `inventory_ud`

**Rule/source:** [`inventory_ud_rule`; lines 422–427](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L422). **Indices:** `(t, j, a, i, s) over (T, J, A, I, S)`. **Constructed rows:** 3.

$$
I^u_{tjais}=\begin{cases}\sum_{u\in\mathcal U}B^u_{tjauis}-\sum_{d\in\mathcal D}B^d_{tjadis},&t=1,\\ I^u_{(t-1)jais}+\sum_{u\in\mathcal U}B^u_{tjauis}-\sum_{d\in\mathcal D}B^d_{tjadis},&t>1.\end{cases}
$$

**Symbols:** I^u: ending inventory in batch equivalents; B: processed batches; Q: shipped batch equivalents; S^L: supplied batch equivalents, where present.

**Meaning / why it is present:** USP output minus DSP throughput at the same site. USP and DSP batch totals must match when ending USP inventory is zero.

**Example:** At one site, 100 USP batches and 90 DSP batches would require I_u=10, which the zero-inventory bound forbids.

**Implementation note:** No later-period rows exist in the current model. The algebraic t>1 branch would require a valid preceding period if the time set were changed.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_ud_rule(model, t, j, a, i, s):
    if t == 1:
        return model.I_u[t, j, a, i, s] == sum((model.B_u[t, j, a, u, i, s]) for u in U) - sum(
            (model.B_d[t, j, a, d, i, s]) for d in D)
    return model.I_u[t, j, a, i, s] == model.I_u[t - 1, j, a, i, s] + sum(
        (model.B_u[t, j, a, u, i, s]) for u in U) - sum((model.B_d[t, j, a, d, i, s]) for d in D)
```

</details>

#### `inventory_dg`

**Rule/source:** [`inventory_dg_rule`; lines 431–436](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L431). **Indices:** `(t, j, a, i, s) over (T, J, A, I, S)`. **Constructed rows:** 3.

$$
I^d_{tjais}=\begin{cases}\sum_{d\in\mathcal D}B^d_{tjadis}-\sum_{g\in\mathcal G}B^g_{tjagis},&t=1,\\ I^d_{(t-1)jais}+\sum_{d\in\mathcal D}B^d_{tjadis}-\sum_{g\in\mathcal G}B^g_{tjagis},&t>1.\end{cases}
$$

**Symbols:** I^d: ending inventory in batch equivalents; B: processed batches; Q: shipped batch equivalents; S^L: supplied batch equivalents, where present.

**Meaning / why it is present:** DSP output minus filling throughput at the same site. Purified batches cannot disappear or become finished without matching stage throughput.

**Implementation note:** No later-period rows exist in the current model. The algebraic t>1 branch would require a valid preceding period if the time set were changed.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_dg_rule(model, t, j, a, i, s):
    if t == 1:
        return model.I_d[t, j, a, i, s] == + sum((model.B_d[t, j, a, d, i, s]) for d in D) - sum(
            (model.B_g[t, j, a, g, i, s]) for g in G)
    return model.I_d[t, j, a, i, s] == model.I_d[t - 1, j, a, i, s] + sum(
        (model.B_d[t, j, a, d, i, s]) for d in D) - sum((model.B_g[t, j, a, g, i, s]) for g in G)
```

</details>

#### `inventory_j`

**Rule/source:** [`inventory_j_rule`; lines 440–445](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L440). **Indices:** `(t, j, a, i, s) over (T, J, A, I, S)`. **Constructed rows:** 3.

$$
I^g_{tjais}=\begin{cases}\sum_{g\in\mathcal G}B^g_{tjagis}-\sum_{k\in\mathcal K}Q^{JK}_{tjkais},&t=1,\\ I^g_{(t-1)jais}+\sum_{g\in\mathcal G}B^g_{tjagis}-\sum_{k\in\mathcal K}Q^{JK}_{tjkais},&t>1.\end{cases}
$$

**Symbols:** I^g: ending inventory in batch equivalents; B: processed batches; Q: shipped batch equivalents; S^L: supplied batch equivalents, where present.

**Meaning / why it is present:** Finished batches minus manufacturing-to-storage shipments. Every completed batch equivalent leaves the factory when ending finished stock is zero.

**Implementation note:** No later-period rows exist in the current model. The algebraic t>1 branch would require a valid preceding period if the time set were changed.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_j_rule(model, t, j, a, i, s):
    if t == 1:
        return model.I_g[t, j, a, i, s] == + sum((model.B_g[t, j, a, g, i, s]) for g in G) - sum(
            (model.Q_jk[t, j, k, a, i, s]) for k in K)
    return model.I_g[t, j, a, i, s] == model.I_g[t - 1, j, a, i, s] + sum(
        (model.B_g[t, j, a, g, i, s]) for g in G) - sum((model.Q_jk[t, j, k, a, i, s]) for k in K)
```

</details>

#### `inventory_k`

**Rule/source:** [`inventory_k_rule`; lines 449–454](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L449). **Indices:** `(t, k, a, i, s) over (T, K, A, I, S)`. **Constructed rows:** 1.

$$
I^K_{tkais}=\begin{cases}\sum_{j\in\mathcal J}Q^{JK}_{tjkais}-\sum_{l\in\mathcal L}Q^{KL}_{tkl ais},&t=1,\\ I^K_{(t-1)kais}+\sum_{j\in\mathcal J}Q^{JK}_{tjkais}-\sum_{l\in\mathcal L}Q^{KL}_{tkl ais},&t>1.\end{cases}
$$

**Symbols:** I^K: ending inventory in batch equivalents; B: processed batches; Q: shipped batch equivalents; S^L: supplied batch equivalents, where present.

**Meaning / why it is present:** Receipts at storage minus shipments to demand zones. Storage cannot create product; zero ending stock makes receipts equal dispatches.

**Implementation note:** No later-period rows exist in the current model. The algebraic t>1 branch would require a valid preceding period if the time set were changed.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_k_rule(model, t, k, a, i, s):
    if t == 1:
        return model.I_k[t, k, a, i, s] == + sum((model.Q_jk[t, j, k, a, i, s]) for j in J) - sum(
            (model.Q_kl[t, k, l, a, i, s]) for l in L)
    return model.I_k[t, k, a, i, s] == model.I_k[t - 1, k, a, i, s] + sum(
        (model.Q_jk[t, j, k, a, i, s]) for j in J) - sum((model.Q_kl[t, k, l, a, i, s]) for l in L)
```

</details>

#### `inventory_l`

**Rule/source:** [`inventory_l_rule`; lines 458–463](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L458). **Indices:** `(t, l, a, i, s) over (T, L, A, I, S)`. **Constructed rows:** 5.

$$
I^L_{tlais}=\begin{cases}\sum_{k\in\mathcal K}Q^{KL}_{tkl ais}-S^L_{tlais},&t=1,\\ I^L_{(t-1)lais}+\sum_{k\in\mathcal K}Q^{KL}_{tkl ais}-S^L_{tlais},&t>1.\end{cases}
$$

**Symbols:** I^L: ending inventory in batch equivalents; B: processed batches; Q: shipped batch equivalents; S^L: supplied batch equivalents, where present.

**Meaning / why it is present:** Receipts at a demand zone minus supplied batch equivalents. Customer supply must come from actual deliveries.

**Implementation note:** No later-period rows exist in the current model. The algebraic t>1 branch would require a valid preceding period if the time set were changed.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_l_rule(model, t, l, a, i, s):
    if t == 1:
        return model.I_l[t, l, a, i, s] == + sum((model.Q_kl[t, k, l, a, i, s]) for k in K) - model.S_l[
            t, l, a, i, s]
    return model.I_l[t, l, a, i, s] == model.I_l[t - 1, l, a, i, s] + sum(
        (model.Q_kl[t, k, l, a, i, s]) for k in K) - model.S_l[t, l, a, i, s]
```

</details>

### 6.7 Zero ending inventories

All five inventory families have nonnegative domains. An upper bound of zero therefore fixes them to zero. These are annual ending-stock restrictions, not proof that no material is ever temporarily held during manufacturing.

#### `inventory_max_usp`

**Rule/source:** [`inventory_max_usp_rule`; lines 573–574](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L573). **Indices:** `(t, j, a, i, s) over (T, J, A, I, S)`. **Constructed rows:** 3.

$$
I^u_{tjais}\le0
$$

**Symbols:** I^u: nonnegative ending inventory in batch equivalents.

**Meaning / why it is present:** Forces ending stock between USP and DSP to zero together with I >= 0.

**Implementation note:** There is no storage-capacity design decision, positive safety stock requirement or inventory holding-cost term.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_max_usp_rule(model, t, j, a, i, s):
    return model.I_u[t, j, a, i, s] <= 0
```

</details>

#### `inventory_max_dsp`

**Rule/source:** [`inventory_max_dsp_rule`; lines 578–579](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L578). **Indices:** `(t, j, a, i, s) over (T, J, A, I, S)`. **Constructed rows:** 3.

$$
I^d_{tjais}\le0
$$

**Symbols:** I^d: nonnegative ending inventory in batch equivalents.

**Meaning / why it is present:** Forces ending stock between DSP and filling to zero together with I >= 0.

**Implementation note:** There is no storage-capacity design decision, positive safety stock requirement or inventory holding-cost term.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_max_dsp_rule(model, t, j, a, i, s):
    return model.I_d[t, j, a, i, s] <= 0
```

</details>

#### `inventory_max_ff`

**Rule/source:** [`inventory_max_ff_rule`; lines 583–584](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L583). **Indices:** `(t, j, a, i, s) over (T, J, A, I, S)`. **Constructed rows:** 3.

$$
I^g_{tjais}\le0
$$

**Symbols:** I^g: nonnegative ending inventory in batch equivalents.

**Meaning / why it is present:** Forces ending stock at the finished-product factory node to zero together with I >= 0.

**Implementation note:** There is no storage-capacity design decision, positive safety stock requirement or inventory holding-cost term.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_max_ff_rule(model, t, j, a, i, s):
    return model.I_g[t, j, a, i, s] <= 0
```

</details>

#### `inventory_max_stor`

**Rule/source:** [`inventory_max_stor_rule`; lines 588–589](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L588). **Indices:** `(t, k, a, i, s) over (T, K, A, I, S)`. **Constructed rows:** 1.

$$
I^K_{tkais}\le0
$$

**Symbols:** I^K: nonnegative ending inventory in batch equivalents.

**Meaning / why it is present:** Forces ending stock at storage to zero together with I >= 0.

**Implementation note:** There is no storage-capacity design decision, positive safety stock requirement or inventory holding-cost term.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_max_stor_rule(model, t, k, a, i, s):
    return model.I_k[t, k, a, i, s] <= 0
```

</details>

#### `inventory_max_demand`

**Rule/source:** [`inventory_max_demand_rule`; lines 593–594](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L593). **Indices:** `(t, l, a, i, s) over (T, L, A, I, S)`. **Constructed rows:** 5.

$$
I^L_{tlais}\le0
$$

**Symbols:** I^L: nonnegative ending inventory in batch equivalents.

**Meaning / why it is present:** Forces ending stock at the demand zone to zero together with I >= 0.

**Implementation note:** There is no storage-capacity design decision, positive safety stock requirement or inventory holding-cost term.

<details>
<summary>Exact Pyomo rule</summary>

```python
def inventory_max_demand_rule(model, t, l, a, i, s):
    return model.I_l[t, l, a, i, s] <= 0
```

</details>

### 6.8 Transport links and shipment bounds

Binary link flags permit nonnegative continuous Q flows. Q is in batch equivalents, not kg and not vehicle journeys.

#### `network_link_jk`

**Rule/source:** [`network_link_jk_rule`; lines 407–408](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L407). **Indices:** `(t, j, k) over (T, J, K)`. **Constructed rows:** 3.

$$
X^{JK}_{tjk}\le Y^J_{tj}
$$

**Symbols:** X^JK: factory-to-storage link binary; Y^J: manufacturing-site binary.

**Meaning / why it is present:** An enabled manufacturing-to-storage arc requires its manufacturing origin to be enabled.

**Example:** Y_j=0 forces every outgoing X_jk=0.

**Implementation note:** No explicit X_jk <= Y_k constraint is present. With zero storage inventory and outgoing arcs gated by Y_k, positive inflow still cannot occur at a closed storage node in the current model.

<details>
<summary>Exact Pyomo rule</summary>

```python
def network_link_jk_rule(model, t, j, k):
    return model.X_jk[t, j, k] <= model.Y_j[t, j]
```

</details>

#### `network_link_kl`

**Rule/source:** [`network_link_kl_rule`; lines 412–413](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L412). **Indices:** `(t, k, l) over (T, K, L)`. **Constructed rows:** 5.

$$
X^{KL}_{tkl}\le Y^K_{tk}
$$

**Symbols:** X^KL: storage-to-zone link binary; Y^K: storage activation binary.

**Meaning / why it is present:** An enabled storage-to-demand arc requires its storage origin to be enabled.

<details>
<summary>Exact Pyomo rule</summary>

```python
def network_link_kl_rule(model, t, k, l):
    return model.X_kl[t, k, l] <= model.Y_k[t, k]
```

</details>

#### `sourcing_link_jk`

**Rule/source:** [`sourcing_link_jk_rule`; lines 417–418](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L417). **Indices:** `(t, k) over (T, K)`. **Constructed rows:** 1.

$$
\sum_{j\in\mathcal J}X^{JK}_{tjk}\ge Y^K_{tk}
$$

**Symbols:** X^JK: incoming link binaries; Y^K: storage activation.

**Meaning / why it is present:** An open storage node must have at least one enabled incoming manufacturing link.

**Implementation note:** An enabled incoming link need not carry positive flow because the minimum shipment is zero. If storage were closed, this inequality alone would not close incoming links.

<details>
<summary>Exact Pyomo rule</summary>

```python
def sourcing_link_jk_rule(model, t, k):
    return sum((model.X_jk[t, j, k]) for j in J) >= model.Y_k[t, k]
```

</details>

#### `min_transport_jk`

**Rule/source:** [`min_transport_jk_rule`; lines 553–554](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L553). **Indices:** `(t, j, k, s) over (T, J, K, S)`. **Constructed rows:** 3.

$$
Q_{\min}X^{JK}_{tjk}\le\sum_{i\in\mathcal I}\sum_{a\in\mathcal A}Q^{JK}_{tjkais}
$$

**Symbols:** Q_min=0; X^JK: link binary; Q^JK: nonnegative batch-equivalent flows.

**Meaning / why it is present:** Nominal lower shipment bound for an enabled manufacturing-to-storage link.

**Implementation note:** With Q_min=0 this is redundant with Q >= 0; it does not force an enabled link to be used.

<details>
<summary>Exact Pyomo rule</summary>

```python
def min_transport_jk_rule(model, t, j, k, s):
    return Q_min * model.X_jk[t, j, k] <= sum((model.Q_jk[t, j, k, a, i, s]) for i in I for a in A)
```

</details>

#### `max_transport_jk`

**Rule/source:** [`max_transport_jk_rule`; lines 558–559](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L558). **Indices:** `(t, j, k, s) over (T, J, K, S)`. **Constructed rows:** 3.

$$
\sum_{i\in\mathcal I}\sum_{a\in\mathcal A}Q^{JK}_{tjkais}\le Q_{\max}X^{JK}_{tjk}
$$

**Symbols:** Q_max=1,000,000 batch equivalents; X^JK: link binary; Q^JK: flow.

**Meaning / why it is present:** Closes the shipment flow when the link binary is zero.

**Example:** X=0 gives Q=0. X=1 allows the aggregate flow up to 1,000,000.

**Implementation note:** This is a Big-M activation bound, not truck capacity.

<details>
<summary>Exact Pyomo rule</summary>

```python
def max_transport_jk_rule(model, t, j, k, s):
    return sum((model.Q_jk[t, j, k, a, i, s]) for i in I for a in A) <= Q_max * model.X_jk[t, j, k]
```

</details>

#### `min_transport_kl`

**Rule/source:** [`min_transport_kl_rule`; lines 563–564](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L563). **Indices:** `(t, k, l, s) over (T, K, L, S)`. **Constructed rows:** 5.

$$
Q_{\min}X^{KL}_{tkl}\le\sum_{i\in\mathcal I}\sum_{a\in\mathcal A}Q^{KL}_{tkl ais}
$$

**Symbols:** Q_min=0; X^KL: link binary; Q^KL: nonnegative batch-equivalent flows.

**Meaning / why it is present:** Nominal lower shipment bound for an enabled storage-to-zone link.

**Implementation note:** Redundant at the actual value Q_min=0.

<details>
<summary>Exact Pyomo rule</summary>

```python
def min_transport_kl_rule(model, t, k, l, s):
    return Q_min * model.X_kl[t, k, l] <= sum((model.Q_kl[t, k, l, a, i, s]) for i in I for a in A)
```

</details>

#### `max_transport_kl`

**Rule/source:** [`max_transport_kl_rule`; lines 568–569](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L568). **Indices:** `(t, k, l, s) over (T, K, L, S)`. **Constructed rows:** 5.

$$
\sum_{i\in\mathcal I}\sum_{a\in\mathcal A}Q^{KL}_{tkl ais}\le Q_{\max}X^{KL}_{tkl}
$$

**Symbols:** Q_max=1,000,000 batch equivalents; X^KL: link binary; Q^KL: flow.

**Meaning / why it is present:** Closes customer-directed flow when the storage-to-zone link is disabled.

**Implementation note:** The sum is over products and scales, not over scenarios. Each scenario has a separate bound.

<details>
<summary>Exact Pyomo rule</summary>

```python
def max_transport_kl_rule(model, t, k, l, s):
    return sum((model.Q_kl[t, k, l, a, i, s]) for i in I for a in A) <= Q_max * model.X_kl[t, k, l]
```

</details>

### 6.9 Customer demand and supply reporting

The model supplies a minimum quantity. It does not cap sales at demand or optimise selling prices.

#### `missed_deliveries`

**Rule/source:** [`missed_deliveries_rule`; lines 604–607](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L604). **Indices:** `(t, l, i, s) over (T, L, I, S)`. **Constructed rows:** 5.

$$
\begin{cases}D_{tli}\le V_{tlis},&\text{sales_activation=True},\\D_{tli}\le V_{tlis}+U_{tlis},&\text{otherwise}.\end{cases}
$$

**Symbols:** D: fixed zone demand, 800 kg; V: Sales delivered kg; U: Slack unmet kg.

**Meaning / why it is present:** With the executed False setting, unmet demand can be covered by Slack but incurs the objective penalty. True instead enforces supply without Slack.

**Example:** Sales=799 and Slack=1 satisfy demand but add a 10^12 penalty. Sales=801 and Slack=0 also satisfy it.

**Implementation note:** Only the chosen Python branch is constructed. The unused branch is not a deactivated Pyomo constraint. Sales can exceed D.

<details>
<summary>Exact Pyomo rule</summary>

```python
def missed_deliveries_rule(model, t, l, i, s):
    if sales_activation == True:
        return D_l[t, l, i] <= model.Sales[t, l, i, s]
    return D_l[t, l, i] <= model.Sales[t, l, i, s] + model.Slack[t, l, i, s]
```

</details>

#### `actual`

**Rule/source:** [`actual_demand`; lines 611–612](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L611). **Indices:** `(t, l, i) over (T, L, I)`. **Constructed rows:** 5.

$$
\widehat D_{tli}=D_{tli}
$$

**Symbols:** D-hat: model.demand variable; D: input D_l dictionary.

**Meaning / why it is present:** Fixes the reporting variable demand to the known demand parameter.

**Implementation note:** This equality is redundant for the physical optimisation because demand satisfaction directly uses D_l, not model.demand.

<details>
<summary>Exact Pyomo rule</summary>

```python
def actual_demand(model, t, l, i):
    return + model.demand[t, l, i] == D_l[t, l, i]
```

</details>

#### `expected_saleszzz`

**Rule/source:** [`expected_sales_rule`; lines 623–624](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L623). **Indices:** `(i) over (I)`. **Constructed rows:** 1.

$$
ES_i=\sum_{s\in\mathcal S}\sum_{t\in\mathcal T}\sum_{l\in\mathcal L}\phi_sV_{tlis}
$$

**Symbols:** ES: expected_sales; phi: scenario probabilities; V: Sales.

**Meaning / why it is present:** Calculates scenario-weighted supplied quantity for each product.

**Example:** For one scenario of weight 1, expected_sales is simply total supplied kg across all zones.

**Implementation note:** A reporting equality; it does not impose an additional demand target or revenue term.

<details>
<summary>Exact Pyomo rule</summary>

```python
def expected_sales_rule(model, i):
    return model.expected_sales[i] == sum((phi[s] * model.Sales[t, l, i, s]) for s in S for t in T for l in L)
```

</details>

### 6.10 Cost definitions and objective-accounting equalities

These are genuine Pyomo Constraint components, even though they calculate costs rather than express engineering restrictions. Cost symbols use the exact code names from Section 4, with their declared indices. Inputs c_LAB, c_VAR, c_FAC and c_CAP are defined in Section 3.4; d, c_TR, c_ST, x and p in Sections 3.2 and 3.6. Reporting subtotals must not be added a second time.

#### `COST`

**Rule/source:** [`cost_rule`; lines 198–201](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L198). **Indices:** `(s, i) over (S, I)`. **Constructed rows:** 1.

$$
C_{si}=\sum_{t\in\mathcal T}(\mathsf{TC\_OPj}_{tsi}+\mathsf{TC\_freight}_{ts}+\mathsf{TC\_OPk}_{ts})+100\sum_{j\in\mathcal J}Y^J_{1j}
$$

**Symbols:** C: cost; TC_OPj: manufacturing operating cost; TC_freight: freight; TC_OPk: handling; Y^J: site activation.

**Meaning / why it is present:** Defines the non-capital subtotal used by expected_cost.

**Implementation note:** The site charge explicitly uses period 1. Freight/storage totals have no product index but are included inside every product subtotal.

<details>
<summary>Exact Pyomo rule</summary>

```python
def cost_rule(model, s, i):
    return model.cost[s, i] == + sum(
        (model.TC_OPj[t, s, i] + model.TC_freight[t, s] + model.TC_OPk[t, s]) for t in T) + 100 * sum(
        (model.Y_j[1, j]) for j in J)
```

</details>

#### `capital_riskkk`

**Rule/source:** [`capital_risk_rule`; lines 205–206](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L205). **Indices:** `(s, i) over (S, I)`. **Constructed rows:** 1.

$$
CR_{si}=\sum_{t\in\mathcal T}\mathsf{TC\_CAPj}_{tsi}
$$

**Symbols:** CR: capital_risk reporting/aggregation variable; TC_CAPj: network annualised capital.

**Meaning / why it is present:** Totals annualised manufacturing capital across periods.

**Implementation note:** The unusual component name and “risk” label do not introduce a risk model.

<details>
<summary>Exact Pyomo rule</summary>

```python
def capital_risk_rule(model, s, i):
    return model.capital_risk[s, i] == sum(model.TC_CAPj[t, s, i] for t in T)
```

</details>

#### `transport_cost_cons`

**Rule/source:** [`transport_rule`; lines 210–211](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L210). **Indices:** `(s) over (S)`. **Constructed rows:** 1.

$$
\mathsf{transport\_cost}_{s}=\sum_{t\in\mathcal T}\mathsf{TC\_freight}_{ts}
$$

**Symbols:** transport_cost: total freight reporting alias; TC_freight: period freight.

**Meaning / why it is present:** Defines the freight reporting subtotal.

**Implementation note:** This alias is not added separately to the objective.

<details>
<summary>Exact Pyomo rule</summary>

```python
def transport_rule(model, s):
    return model.transport_cost[s] == sum((model.TC_freight[t, s]) for t in T)
```

</details>

#### `manufacturing_cost_cons`

**Rule/source:** [`manufacturing_rule`; lines 215–216](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L215). **Indices:** `(s, i) over (S, I)`. **Constructed rows:** 1.

$$
\mathsf{manufacturing\_cost}_{si}=\sum_{t\in\mathcal T}\mathsf{TC\_OPj}_{tsi}
$$

**Symbols:** manufacturing_cost: reporting alias; TC_OPj: network operating cost.

**Meaning / why it is present:** Defines manufacturing operating cost over periods.

**Implementation note:** Includes facility operating costs but not capital, freight, handling or shortage.

<details>
<summary>Exact Pyomo rule</summary>

```python
def manufacturing_rule(model, s, i):
    return model.manufacturing_cost[s, i] == sum((model.TC_OPj[t, s, i]) for t in T)
```

</details>

#### `storage_cost_cons`

**Rule/source:** [`storage_rule`; lines 220–221](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L220). **Indices:** `(s) over (S)`. **Constructed rows:** 1.

$$
\mathsf{storage\_cost}_{s}=\sum_{t\in\mathcal T}\mathsf{TC\_OPk}_{ts}
$$

**Symbols:** storage_cost: reporting alias; TC_OPk: period storage handling.

**Meaning / why it is present:** Defines the handling-cost reporting subtotal.

**Implementation note:** Not an additional charge beyond TC_OPk already included in COST.

<details>
<summary>Exact Pyomo rule</summary>

```python
def storage_rule(model, s):
    return model.storage_cost[s] == sum((model.TC_OPk[t, s]) for t in T)
```

</details>

#### `total_capital_cost_constraint`

**Rule/source:** [`total_capital_cost_rule`; lines 225–226](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L225). **Indices:** `(t, s, i) over (T, S, I)`. **Constructed rows:** 1.

$$
\mathsf{TC\_CAPj}_{tsi}=\sum_{j\in\mathcal J}\mathsf{C\_CAPj}_{tjsi}
$$

**Symbols:** TC_CAPj: network capital total; C_CAPj: site capital cost.

**Meaning / why it is present:** Adds site annualised capital costs to the network total.

<details>
<summary>Exact Pyomo rule</summary>

```python
def total_capital_cost_rule(model, t, s, i):
    return model.TC_CAPj[t, s, i] == sum((model.C_CAPj[t, j, s, i]) for j in J)
```

</details>

#### `capital_cost`

**Rule/source:** [`capital_cost_rule`; lines 230–234](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L230). **Indices:** `(t, j, s, i) over (T, J, S, I)`. **Constructed rows:** 3.

$$
\mathsf{C\_CAPj}_{tjsi}=\sum_{a\in\mathcal A}\sum_{u\in\mathcal U}c^{CAP,u}_{ais}M^u_{tjaui}+\sum_{a\in\mathcal A}\sum_{d\in\mathcal D}c^{CAP,d}_{ais}M^d_{tjadi}+\sum_{a\in\mathcal A}\sum_{g\in\mathcal G}c^{CAP,g}_{ais}M^g_{tjagi}
$$

**Symbols:** C_CAPj: site capital cost; c_CAP: annualised capital coefficient per stage line; M: product assignment.

**Meaning / why it is present:** Charges annualised capital for each product-assigned stage line.

**Example:** Assigning one additional USP line adds approximately USD 14.467 million/year in capital cost.

<details>
<summary>Exact Pyomo rule</summary>

```python
def capital_cost_rule(model, t, j, s, i):
    return model.C_CAPj[t, j, s, i] == sum(
        (C_CAPju[a, i, s] * model.M_u[t, j, a, u, i]) for a in A for u in U) + sum(
        (C_CAPjd[a, i, s] * model.M_d[t, j, a, d, i]) for a in A for d in D) + sum(
        (C_CAPjg[a, i, s] * model.M_g[t, j, a, g, i]) for a in A for g in G)
```

</details>

#### `total_operating_cost`

**Rule/source:** [`total_operating_cost_rule`; lines 238–239](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L238). **Indices:** `(t, s, i) over (T, S, I)`. **Constructed rows:** 1.

$$
\mathsf{TC\_OPj}_{tsi}=\sum_{j\in\mathcal J}\mathsf{C\_OPj}_{tjsi}
$$

**Symbols:** TC_OPj: network operating total; C_OPj: site operating cost.

**Meaning / why it is present:** Adds manufacturing-site operating costs to the network total.

<details>
<summary>Exact Pyomo rule</summary>

```python
def total_operating_cost_rule(model, t, s, i):
    return model.TC_OPj[t, s, i] == sum((model.C_OPj[t, j, s, i]) for j in J)
```

</details>

#### `total_varlab_cost`

**Rule/source:** [`total_varlab_cost_rule`; lines 243–250](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L243). **Indices:** `(s, i) over (S, I)`. **Constructed rows:** 1.

$$
\mathsf{production\_cost}_{si}=\sum_{a\in\mathcal A}\sum_{u\in\mathcal U}\sum_{j\in\mathcal J}\sum_{t\in\mathcal T}(c^{LAB,u}_{ais}+c^{VAR,u}_{ais})B^u_{tjauis}+\sum_{a\in\mathcal A}\sum_{d\in\mathcal D}\sum_{j\in\mathcal J}\sum_{t\in\mathcal T}(c^{LAB,d}_{ais}+c^{VAR,d}_{ais})B^d_{tjadis}+\sum_{a\in\mathcal A}\sum_{g\in\mathcal G}\sum_{j\in\mathcal J}\sum_{t\in\mathcal T}(c^{LAB,g}_{ais}+c^{VAR,g}_{ais})B^g_{tjagis}
$$

**Symbols:** production_cost: reporting subtotal; c_LAB/c_VAR: costs per batch; B: batch count.

**Meaning / why it is present:** Reports batch-dependent labour plus variable manufacturing costs across stages, sites and periods.

**Implementation note:** It excludes facility and capital costs. The source has an extra unary plus before the final sum; it does not change the algebra.

<details>
<summary>Exact Pyomo rule</summary>

```python
def total_varlab_cost_rule(model, s, i):
    return model.production_cost[s, i] == sum(
        (C_LABju[a, i, s] * model.B_u[t, j, a, u, i, s] + C_VARju[a, i, s] * model.B_u[t, j, a, u, i, s]) for a in A
        for u in U for j in J for t in T) + sum(
        (C_LABjd[a, i, s] * model.B_d[t, j, a, d, i, s] + C_VARjd[a, i, s] * model.B_d[t, j, a, d, i, s]) for a in A
        for t in T for d in D for j in J) + + sum(
        (C_LABjg[a, i, s] * model.B_g[t, j, a, g, i, s] + C_VARjg[a, i, s] * model.B_g[t, j, a, g, i, s]) for a in A
        for g in G for j in J for t in T)
```

</details>

#### `operating_cost`

**Rule/source:** [`operating_cost_rule`; lines 254–280](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L254). **Indices:** `(t, j, s, i) over (T, J, S, I)`. **Constructed rows:** 3.

$$
\mathsf{C\_OPj}_{tjsi}=\sum_{a\in\mathcal A}\sum_{u\in\mathcal U}\left[(c^{LAB,u}_{ais}+c^{VAR,u}_{ais})B^u_{tjauis}+c^{FAC,u}_{ais}M^u_{tjaui}\right]+\sum_{a\in\mathcal A}\sum_{d\in\mathcal D}\left[(c^{LAB,d}_{ais}+c^{VAR,d}_{ais})B^d_{tjadis}+c^{FAC,d}_{ais}M^d_{tjadi}\right]+\sum_{a\in\mathcal A}\sum_{g\in\mathcal G}\left[(c^{LAB,g}_{ais}+c^{VAR,g}_{ais})B^g_{tjagis}+c^{FAC,g}_{ais}M^g_{tjagi}\right]
$$

**Symbols:** C_OPj: site operating cost; c_LAB, c_VAR: per-batch coefficients; B: batches; c_FAC: assigned-line annual operating coefficient; M: assignment.

**Meaning / why it is present:** Defines all manufacturing operating costs at one site: batch-dependent labour/variable costs plus annual assigned-line facility costs.

**Implementation note:** No explicit waste-treatment/disposal term is added here; those costs were excluded when defining variable-cost inputs.

<details>
<summary>Exact Pyomo rule</summary>

```python
def operating_cost_rule(model, t, j, s, i):
    return model.C_OPj[t, j, s, i] == (sum((C_LABju[a, i, s] * model.B_u[t, j, a, u, i, s] + C_VARju[a, i, s] *
                                            model.B_u[t, j, a, u, i, s] + C_FACju[a, i, s] * model.M_u[
                                                t, j, a, u, i]) for a in A for u in U) + sum((C_LABjd[a, i, s] *
                                                                                              model.B_d[
                                                                                                  t, j, a, d, i, s] +
                                                                                              C_VARjd[a, i, s] *
                                                                                              model.B_d[
                                                                                                  t, j, a, d, i, s] +
                                                                                              C_FACjd[a, i, s] *
                                                                                              model.M_d[
                                                                                                  t, j, a, d, i])
                                                                                             for a in A for d in
                                                                                             D) + sum((C_LABjg[
                                                                                                           a, i, s] *
                                                                                                       model.B_g[
                                                                                                           t, j, a, g, i, s] +
                                                                                                       C_VARjg[
                                                                                                           a, i, s] *
                                                                                                       model.B_g[
                                                                                                           t, j, a, g, i, s] +
                                                                                                       C_FACjg[
                                                                                                           a, i, s] *
                                                                                                       model.M_g[
                                                                                                           t, j, a, g, i])
                                                                                                      for a in A for
                                                                                                      g in G))
```

</details>

#### `total_operating_storage_cost`

**Rule/source:** [`total_operating_storage_cost_rule`; lines 284–285](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L284). **Indices:** `(t, s) over (T, S)`. **Constructed rows:** 1.

$$
\mathsf{TC\_OPk}_{ts}=\sum_{k\in\mathcal K}\mathsf{C\_OPk}_{tks}
$$

**Symbols:** TC_OPk: network handling total; C_OPk: storage-node handling cost.

**Meaning / why it is present:** Aggregates handling costs over storage nodes.

<details>
<summary>Exact Pyomo rule</summary>

```python
def total_operating_storage_cost_rule(model, t, s):
    return model.TC_OPk[t, s] == sum((model.C_OPk[t, k, s]) for k in K)
```

</details>

#### `operating_storage_cost`

**Rule/source:** [`operating_storage_cost_rule`; lines 289–291](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L289). **Indices:** `(t, k, s) over (T, K, S)`. **Constructed rows:** 1.

$$
\mathsf{C\_OPk}_{tks}=\sum_{a\in\mathcal A}\sum_{i\in\mathcal I}\sum_{l\in\mathcal L}c^{ST}Q^{KL}_{tkl ais}x^g_{ais}
$$

**Symbols:** C_OPk: handling cost; c_ST=0.4 USD/kg; Q^KL: batch equivalents; x^g: kg/batch.

**Meaning / why it is present:** Charges handling on all product dispatched from the storage node.

**Example:** Handling 100 batch equivalents costs 0.4 × 100 × 4.65 = USD 186.

**Implementation note:** No division by p_i and no multiplier Y_k are present in this equation; positive flow indirectly requires storage activation.

<details>
<summary>Exact Pyomo rule</summary>

```python
def operating_storage_cost_rule(model, t, k, s):
    return model.C_OPk[t, k, s] == sum(
        (t_s * model.Q_kl[t, k, l, a, i, s] * x_g[a, i, s]) for a in A for i in I for l in L)
```

</details>

#### `total_freight_cost`

**Rule/source:** [`total_freight_cost_rule`; lines 295–297](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L295). **Indices:** `(t, s) over (T, S)`. **Constructed rows:** 1.

$$
\mathsf{TC\_freight}_{ts}=\sum_{j\in\mathcal J}\sum_{k\in\mathcal K}\mathsf{C\_freight\_jk}_{tjks}+\sum_{k\in\mathcal K}\sum_{l\in\mathcal L}\mathsf{C\_freight\_kl}_{tkls}
$$

**Symbols:** TC_freight: network freight; C_freight_jk and C_freight_kl: arc costs.

**Meaning / why it is present:** Adds freight costs on both legs of the supply chain.

<details>
<summary>Exact Pyomo rule</summary>

```python
def total_freight_cost_rule(model, t, s):
    return model.TC_freight[t, s] == sum((model.C_freight_jk[t, j, k, s]) for j in J for k in K) + sum(
        (model.C_freight_kl[t, k, l, s]) for k in K for l in L)
```

</details>

#### `freight_jk_cost`

**Rule/source:** [`freight_cost_jk_rule`; lines 301–303](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L301). **Indices:** `(t, j, k, s) over (T, J, K, S)`. **Constructed rows:** 3.

$$
\mathsf{C\_freight\_jk}_{tjks}=\sum_{a\in\mathcal A}\sum_{i\in\mathcal I}d^{JK}_{jk}c^{TR}\frac{x^g_{ais}}{p_i}Q^{JK}_{tjkais}
$$

**Symbols:** d^JK: km; c_TR: freight rate; x^g/p_i: conversion; Q^JK: batch equivalents.

**Meaning / why it is present:** Computes manufacturing-to-storage freight cost from distance and converted quantity.

**Example:** One batch equivalent from j1 to k1 costs 538 × 0.05 × 4.65 = USD 125.085.

<details>
<summary>Exact Pyomo rule</summary>

```python
def freight_cost_jk_rule(model, t, j, k, s):
    return model.C_freight_jk[t, j, k, s] == sum(
        (D_jk[j, k] * t_c * x_g[a, i, s] / product_unit[i] * model.Q_jk[t, j, k, a, i, s]) for a in A for i in I)
```

</details>

#### `freight_kl_cost`

**Rule/source:** [`freight_cost_kl_rule`; lines 307–309](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L307). **Indices:** `(t, k, l, s) over (T, K, L, S)`. **Constructed rows:** 5.

$$
\mathsf{C\_freight\_kl}_{tkls}=\sum_{a\in\mathcal A}\sum_{i\in\mathcal I}d^{KL}_{kl}c^{TR}\frac{x^g_{ais}}{p_i}Q^{KL}_{tkl ais}
$$

**Symbols:** d^KL: distance; c_TR: freight rate; x^g/p_i: conversion; Q^KL: batch-equivalent flow.

**Meaning / why it is present:** Computes storage-to-zone freight cost.

<details>
<summary>Exact Pyomo rule</summary>

```python
def freight_cost_kl_rule(model, t, k, l, s):
    return model.C_freight_kl[t, k, l, s] == sum(
        (D_kl[k, l] * t_c * x_g[a, i, s] / product_unit[i] * model.Q_kl[t, k, l, a, i, s]) for a in A for i in I)
```

</details>

#### `expect_cost`

**Rule/source:** [`expected_cost_rule`; lines 598–600](../../03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py#L598). **Indices:** `scalar`. **Constructed rows:** 1.

$$
E=\sum_{i\in\mathcal I}\sum_{s\in\mathcal S}\phi_s(C_{si}+CR_{si})
$$

**Symbols:** E: expected_cost; phi: scenario probability; C: operating/freight/handling/site subtotal; CR: annualised capital.

**Meaning / why it is present:** Defines the probability-weighted non-shortage cost that enters the objective.

**Implementation note:** Slack penalties are added only in objective_rule, not in this equality.

<details>
<summary>Exact Pyomo rule</summary>

```python
def expected_cost_rule(model):
    return model.expected_cost == sum(
        (phi[s] * (model.cost[s, i] + model.capital_risk[s, i])) for i in I for s in S)
```

</details>

### 6.11 Big-M constraints and implementation issues

**Big-M in simple terms:** a fixed upper bound connects a yes/no variable with a continuous quantity:

\[
0\le q\le Mx,\qquad x\in\{0,1\}.
\]

Here q is a nonnegative quantity, x is a binary permission flag, and M is a valid upper bound. If x=0, q must be zero. If x=1, q can be positive up to M. A value that is too small excludes feasible operation; a much larger value than necessary can make intermediate solver relaxations less informative.

The model uses Q_max=1,000,000 for transport activation and T_MAX=329 for production-time activation. The latter is actual annual availability; the former is much looser than the network's achievable production.

The following are observations about the existing code, not corrections.

| Finding | Evidence in code | Consequence |
| --- | --- | --- |
| Five unused variable components | C_VARj, C_FACj, C_LABj, total_demand, total_lines; lines 174–181 | They do not determine costs, demand or line counts and should not be interpreted as results. |
| Enabled-line counts can exceed productive/assigned lines | Z, M and W linked only by <=, lines 320–405; extraction sums Z, lines 914–916 | A CSV can report three DSP lines at a site even though only one has batches and fixed cost. |
| Zero-cost filling assignments | Filling labour, variable, facility and capital coefficients zero; lines 722–739 | Filling configurations need not be unique optimum designs. |
| W=1 does not always require a positive batch | Batch equalities, lines 519–536; no B>=W constraint | USP/DSP can have W=1, B=0 at T=alpha−r. For FF, that combination would require negative T and is excluded. |
| Redundant minimum-time rules | T_MINu=0; lines 105,489–515 | They repeat nonnegative time domains. |
| Redundant minimum-flow rules | Q_min=0; lines 107,553–566 | Enabled routes need not carry product. |
| Redundant USP utilisation ceiling | H_ja=T_MAX=329; lines 106,111,494–497 | The upper time-activation bound already implies it. |
| Scenario duplication in scale selection | Rules indexed by S, but Y and Z have no s index; lines 320–333 | Multiple scenarios would repeat identical inequalities. |
| First-line ordering rows skipped | Constraint.Skip in six rules; lines 335–375 | Intentional: line 1 has no predecessor. |
| Later-period balances not instantiated | T=[1]; lines 74,422–465 | No inter-year inventory/investment trajectory is modelled. |
| Demand-service branch selected in Python | sales_activation=False at line 959; rules at 604–619 | The True branch is never constructed in this run, rather than being deactivated later. No explicit component deactivation occurs. |
| Demand can be exceeded | missed_deliveries is a lower-bound rule; lines 604–609 | Whole-batch excess is counted as delivered because no stock remains. |
| Shortage allowed at a finite high price | False branch and 10^12 penalty; lines 604–619 | Demand satisfaction is not a hard restriction in the executed feasible set. The verified optimum has no shortage. |
| Potential numerical scaling concern | 10^12 shortage coefficient versus 0.4 handling and 100 site coefficients | The coefficient range is large, although this verification solve satisfied constraints within numerical tolerance. |
| Slack unused if sales_activation=True | No Slack term in that objective or demand branch | The variable remains declared but is unused under that setting. |
| No explicit X_jk<=Y_k gate | network_link_jk only uses Y_j; lines 407–420 | Positive inflow to closed storage is prevented indirectly by zero-inventory balance and outgoing gates in the current model. |
| No shared sum of product times on a line | Time limits are per line/product/scenario; lines 484–517 | Before adding products, shared-capacity and assignment restrictions require review. Current I contains one product. |
| Full freight/storage totals repeated by product | cost_rule, lines 198–201; those totals have no i index | Harmless here with one product, but not general multi-product accounting. |
| Hard-coded period-1 site charge | Y_j[1,j], line 201 | Not a general investment-timing or annual site-charge formulation. |
| Capital charged through M | capital_cost_rule, lines 230–234 | Product assignment, not Z activation, determines capital charges. Multiple products would require shared-hardware accounting review. |
| Demand-unit conventions depend on p_i=1 | Production/freight divide by product_unit; storage handling does not | Numerically consistent here; changing units requires review. |
| No explicit stage yield losses | x_d=x_g and x_u=x_d; lines 114–115 | All stages track final mAb-equivalent batch output. |
| All ending inventories zero | lines 573–596 and nonnegative domains | No positive annual ending stock or safety-stock policy. |
| Annual flow balances, not a detailed schedule | No individual batch start or transfer-time variables | Annual feasibility does not independently establish equipment-level scheduling feasibility. |
| FF timing comment flags uncertainty | “Need to recheck this expression”, line 522 | The equality is still active. Physical adequacy requires separate process review. |
| Reporting names can mislead | capital_risk, expected_cost, production_cost, manufacturing_cost | They mean capital total, cost excluding shortage, batch-cost subtotal, and manufacturing operating subtotal, respectively. |
| Commented parameter is absent | model.missed_MAX is commented at line 186 | No such active parameter or shortage bound is constructed. |
| initialize=1 is only an initial value | Cost declarations, lines 172–179 | Costs are not fixed at 1 and no extra unit charge is added. |
| Limited input validation | Model builder accepts dictionaries; input builder checks USP throughput arithmetic | Probability normalisation and future scenario inputs are not generally validated. |
| Lifetime differs from planning horizon | n=15 for annualisation, T=[1] | One annual operating decision is made, not 15 years of decisions. |
| Upstream inputs are hard-coded | Input builder and model-builder assignments | Workbook changes do not automatically update this formulation. |

**Absent from the current model:** explicit delivery lead times, daily inventory profiles, safety stock, transport vehicle counts, cold-chain losses, separate named mAb products, raw-material purchasing, waste routing, environmental objectives, tax and selling prices. These must not be inferred from papers or from the downstream model.

### 6.12 Potential future improvements — not implemented

None of the following changes has been made:

1. Clarify Z/M/W semantics and report enabled, assigned and positive-batch lines separately.
2. Remove unused variables and unnecessary accounting clutter if appropriate.
3. Check the physical validity of the stage timing equations, overlapping recipes and the commented FF expression against process schedules.
4. Tighten transport bounds from verified capacities. In this single-product case, each site has at most 4×121=484 USP batches and the network at most 1,452; revised bounds must respect the actual index structure.
5. Review shortage scaling or deliberately formulate a service-priority optimisation.
6. Before adding products, implement shared-resource time limits and revise capital/freight/storage aggregation.
7. Before adding periods, define investment timing, initial stocks, inter-period policies and discounting.
8. If demand must be exact, explicitly model the destination of whole-batch excess rather than assuming it is supplied.
9. Load and validate changing inputs in a controlled way rather than assuming Python constants follow source workbooks automatically.

These are possible FYR development topics. They are not existing model features.

### 6.13 Verification and reference checklist

| Check | Result |
| --- | --- |
| Parse variable declarations | All 58 pyo.Var components listed in Section 4 |
| Parse constraint declarations | All 68 pyo.Constraint components documented once as individual entries |
| Build current case in memory | 314 scalar variables; 426 constructed constraint rows |
| Identify unused variables | Exactly the five components listed above |
| Check polynomial degrees | Constructed constraint bodies all have degree at most 1 |
| Solve unchanged model with HiGHS | Optimal termination; 328/328/205 batches |
| Demand shortfall | Zero at every zone |
| Supplied product | Approximately 4,003.65 kg/year |
| Largest absolute constraint violation | Approximately \(2.98\times10^{-8}\), in the native units of the relevant row |
| Original source modification | None; source fingerprint checked before and after |
| Verification scope | Code consistency and reproduced deterministic solve, not independent validation of real-world assumptions |

Verification called the input builder, model builder, solver and extraction functions directly. It did not call the export runner, overwrite the supplied CSV, or change the original Python model. Values such as 204.9999999999986 represent integer results within solver tolerance; explanatory tables round them to 205.

For another AI reading this guide: retain the implemented indices and distinguish parameters, physical variables and accounting variables. Section 6.11 describes existing behaviour; Section 6.12 lists possible future changes.

