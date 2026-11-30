# Downscaling and optimisation

## What allocation is defensible?

### Takeaway
Science supplies PB characterisation; assigning the share is ethical. For this hypothetical FYR chain use explicit allocation scenarios, not invented UK mAb quotas. Its unnamed demand zones do not establish UK final consumption.

### Cited findings
- Hjalsted et al. allocate to individuals and then sectors/products using final consumption expenditure (FCE); they compare equal per capita, grandfathering and ability to pay, call allocation normative, and caution that spending can favour expensive nonessential goods. Annual-flow conversion depends on the chosen model. [Hjalsted 2021](https://onlinelibrary.wiley.com/doi/10.1111/jiec.13050).
- A utility study uses steady-state PB-LCIA on annual inventories and supplements global nutrient indicators with local critical loads. It distinguishes anthropogenic safe operating space from boundary minus today's already-exceeding state. [Ryberg 2021](https://onlinelibrary.wiley.com/doi/10.1111/jiec.13075).

### Inferences
Conceptual primary route, explicitly assuming UK resident demand: B_k,UK=S_k(P_UK/P_world); B_k,bio=B_k,UK(F_bio/F_all); B_k,chain=B_k,bio(F_chain/F_bio). S_k is anthropogenic safe space in the selected PB method's exact indicator and temporal convention; P is reference-year population; F is final-consumption expenditure. Include NHS/government and private medicine consumption, with no double counting inside healthcare. Shares telescope: the intermediate sector step explains the allocation but creates no extra entitlement. Freeze reference demand/prices/expenditure before optimisation; costlier choices must not enlarge their allowance. A kg of one mAb is not equivalent healthcare service to a kg of all medicines.

Include overseas burdens embodied in UK demand and imported products; exclude export-serving burdens from UK resident-budget comparison. For international demand sum destination-consumer budgets, or study a UK-demand slice. UK factory location alone does not establish UK consumption. Production GVA is a separate allocation scenario requiring coherent export and lifecycle treatment, not a plug-in replacement for FCE.

Immediate FYR: alpha=assumed bio share times assumed chain share; optimise for a range of alpha with E_k<=alpha B_k,UK. For a fixed design alpha_req=max_k(E_k/B_k,UK) is the minimum common UK share needed to accommodate all assessed categories. It does NOT show the chain deserves that share. If allocations vary by category, report category shares separately. Without product expenditure or real UK demand attribution, alpha scenarios are provisional, not absolute sustainability claims.

Grandfathering sensitivity: B_k=S_k(E_k,chain,ref/E_k,world,ref) with same-indicator, consistently scoped, fixed reference footprints. This rewards historical pressure. A 20% baseline reduction is relative improvement, not PB allocation. Needs-based healthcare allocations need externally justified values. Passing manufacturing-only pressures against a complete product budget is only a partial necessary test; add excluded lifecycle stages or reserve a justified budget share for them.

PBAESA-specific warning from companion repository review: a GB-sector allocation factor already incorporates population weighting, so do not multiply population twice. Its FCE/GVA factors are nonadditive; do not aggregate overlapping sector factors as though they partition global space. Either use explicitly reconstructed coherent shares above or a repository factor with its exact scope, never mix formulas casually.

### Gaps
No verified UK mAb PB allowance or product procurement-value denominator found. No actual numeric entitlement can yet be claimed. All-output UK consumption is an explicit assumption only.

## What datasets support allocation?

### Takeaway
Use process LCA for manufacturing choices and national accounts/optional EXIOBASE for budget allocation and checks. Turnover, GVA, final expenditure and process cost differ.

### Cited findings
- EXIOBASE is trade-linked MRIO for final-consumption footprints; standard version3 monetary tables cover44 countries plus5 RoW,200 products and163 industries. Monetary and2011 hybrid tables differ. [EXIOBASE](https://exiobase.eu/about-exiobase/).
- Developer metadata points to 00-concordances-public for NACE/COICOP/HS bridges. [Classification README](https://raw.githubusercontent.com/EXIOBASE/00-class/main/README.md).
- A primary sector-footprint technical annex places pharmaceuticals within broad chemicals-nec EXIOBASE industry, not a specific mAb industry; verify selected release concordance. [CDC Biodiversite annex](https://www.cdc-biodiversite.fr/wp-content/uploads/2022/05/Fiche-benchmark-Annexe-technique.pdf) (search extraction only).
- ONS supply-use tables supply input/output, demand and GVA. [ONS](https://www.ons.gov.uk/economy/nationalaccounts/supplyandusetables).
- Latest OLS2024/25 biopharma definition includes small molecules, vaccines/ATMPs, R&D/manufacturing contractors and suppliers; turnover is sales income, not UK resident FCE or manufacturing GVA. [OLS statistics](https://www.gov.uk/government/statistics/bioscience-and-health-technology-sector-statistics-2024-to-2025/bioscience-and-health-technology-sector-statistics-2024-to-2025).
- Standard SIC does not fully cover OLS's bespoke sector, and some turnover includes non-life-sciences activity. [OLS guide](https://www.gov.uk/government/statistics/bioscience-and-health-technology-sector-statistics-2024-to-2025/bioscience-and-health-technology-sector-statistics-2024-to-2025-user-guide).
- ONS pharmaceutical expenditure includes government/nongovernment spending, net of rebates/payback. [UK Health Accounts](https://www.ons.gov.uk/peoplepopulationandcommunity/healthandsocialcare/healthcaresystem/bulletins/ukhealthaccounts/2024and2025).
- NHSBSA covers England and includes devices/appliances/dressings, mixing community net-ingredient and hospital actual costs with rebate adjustments. [NHSBSA](https://www.nhsbsa.nhs.uk/statistical-collections/prescribing-costs-hospitals-and-community-england/prescribing-costs-hospitals-and-community-england-2020-2025).

### Inferences
Stack: SuperPro -> existing Brightway/ecoinvent -> PB method -> fixed coefficients -> Pyomo. Separate population/accounts -> budget scenarios -> Pyomo. EXIOBASE is optional for trade, denominators, global pressure and screening gaps, not automatically necessary for a process PB pilot. Never add a complete MRIO spend footprint to the same process supply chain: add only documented missing categories. A deliberate classification bridge is needed. Use aligned reference years/price bases and preserve future-grid assumptions separately.

### Gaps
UK-wide confidential product-level mAb spending may be the largest allocation gap. Existing project compatibility is covered by local-model researcher.

## What optimisation is recommended?

### Takeaway
Minimise cost under separate PB caps when feasible; diagnose feasibility and show cost/transgression tradeoffs when infeasible. Keep each category visible.

### Cited findings
- PB energy optimisation found no solution meeting every modelled cap, though seven of eight could be met at greater cost. [Algunaibet2019](https://pubs.rsc.org/en/content/articlelanding/2019/EE/C8EE03423K) (abstract reviewed; full HTML403).
- JRC research distinguishes production/consumption and uncertainty in mapping PBs to LCIA. Water metrics differ substantively. [Sala2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7315131/).

### Inferences
Keep existing demand, balances, capacity, distance and route eligibility. E_k=e_k,0+sum_a e_k,a x_a+sum_j f_k,j y_j, with fixed coefficients computed offline and no duplicated fixed/activity burdens. Match annual or steady-state conventions; annualise capital once if annual budgets.

First solve cost baseline and report R_k=E_k/B_k. Central case: min C subject E_k<=B_k. Feasibility: tau>=0, E_k<=(1+tau)B_k; minimise tau then minimise cost holding tau<=tau_star+tolerance. Tau0 means caps attainable; tau0.3 means best worst excess30%. Pareto: externally choose epsilon and minimise C with E_k<=(1+epsilon)B_k, reporting positive epsilon as departure, not a new boundary. All remain MILP with fixed budgets. Alternative sum of positive normalized slacks needs subjective weights and risks correlated-indicator double weighting. Do not sum raw units or allow low pressure in one category to cancel another's exceedance. Fixed demand prevents zero-production solutions. A few allocation/grid/credit scenarios are realistic; robust optimisation optional.

Worked example, ALL INVENTED in method-matched annual indicator units: fixed100 batches, recovery fraction r=n/100, integer0<=n<=100. Conventional costGBP10000, climate120,nutrient6; recovery costGBP12000,climate80,nutrient10. Budgets climate100,nutrient8. C=10000+2000r; E_C=120-40r; E_N=6+4r. Climate requires r>=0.5; nutrient requires r<=0.5. Thus50 recovery batches meets both atGBP11000. Cost-only breaches climate20%; climate-only breaches nutrients25%. This teaches burden shifting without claiming impacts cancel. No number is a real UK/mAb PB estimate.

### Gaps
Actual PBAESA categories/units require repository review. DALY/PDF endpoints cannot be renamed PBs. Global water allowances do not replace basin/month constraints. Missing novel-entity/biodiversity coverage prevents all-nine-PB claims.
