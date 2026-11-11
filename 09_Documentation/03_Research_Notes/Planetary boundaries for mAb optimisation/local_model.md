# Existing FYR model and data compatibility

## What model and study are actually present?

### Takeaway
The existing joint model is an appropriate linear decision framework for PB coefficients and caps. It is a fixed-capacity annual integration, not a fresh optimisation of plant openings and installed capacities. Current code/data differ materially from the older project PDFs; use current code as implementation baseline and distinguish saved numerical outputs from fresh validation.

### Cited Findings
- `Joint_MILP/run_joint_milp.py` imports upstream Pyomo and sparse industrial-symbiosis models. `original_supply` solves upstream, fixes all demand shortfalls to zero, then fixes site activation, scale, storage activation, line activation and product-assigned lines. W allocation binaries, time and annual batches remain free. `completed` sums fill-and-finish batches. — [Source](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/run_joint_milp.py:66), [Source](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/run_joint_milp.py:70)
- `attach_is` lifts sparse IS variables into Pyomo `symbiosis.flow`, removes only historical one-low-site/allocation equalities, retains physical rules and links site IS batches to completed supply-chain batches. — [Source](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/run_joint_milp.py:110)
- Current private cost is supply-chain cost converted USD2019 to GBP2026, minus embedded electricity charge, plus IS cost; carbon appraisal is added at £328.714056/tCO2e. `model.private_cost` is available separately. There are no PB constraints. This appraisal is not necessarily an actual cash tax. — [Source](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/run_joint_milp.py:158), [Source](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/README.md:24)
- Study represents hypothetical portfolio producer, annual4000kg demand, one representative year, three candidate sites, one storage node, five unnamed equally sized demand zones, illustrative distances. Output4.65kg/batch. Sites represent Oxford/Cambridge/Slough; demand zones l1–l5 have no verified UK consumption geography. — [Source](/Users/a/FYR/New%20Code/FYR(Code)/mAb_SupplyChain_model/mAb_SupplyChain_v1.py:8), [Demand zones](/Users/a/FYR/New%20Code/FYR(Code)/mAb_SupplyChain_model/mAb_SupplyChain_v1.py:82), [Batch basis](/Users/a/FYR/New%20Code/FYR(Code)/mAb_SupplyChain_model/mAb_SupplyChain_v1.py:660)
- Saved comparison:861batches/year and4003.65kg/year delivered; two-stage328/328/205 batches, joint320/320/221. Saved joint privatecost£479755596.88/y,GWP4628.665637tCO2e/y,waterwithdrawal9475.45998m3/y. Read from existing results, not regenerated. — [Comparison](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/results/comparison.csv), [Sites](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/results/site_decisions.csv)
- Shared recycler capacities default to benchmark throughput without measured limits: scenario ceilings, not verified capacity. — [Source](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/run_joint_milp.py:219)
- Cian Linehan Sep2026 paper, *Industrial Symbiosis for Biopharmaceutical Manufacturing: Life Cycle–Informed Optimisation of Single-Use Plastics, Water and Energy Resource Exchange Networks*, PDFp3 describes annual two-stage optimisation with ecoinvent3.11cutoff/ReCiPe2016GWP; PDFp26 excludes product distribution, patient use and pharmaceutical end-of-life. It is not current joint/e3.12 implementation. — [Paper](/Users/a/FYR/New%20Code/FYR(Code)/Report/(Research%20Paper)Cian.pdf)
- Vanessa Qian's *Industrial Symbiosis in Optimisation of Biopharmaceutical Supply Chains*, abstract and PDFp3, is earlier two-stage precursor with SuperPro/OpenLCA and CO2 cap; do not attribute original results to present model. — [Paper](/Users/a/FYR/New%20Code/FYR(Code)/Report/QIAN%20Vanessa%20Research%20Paper%20.pdf)
- Kelley2024, *The history and potential future of monoclonal antibody therapeutics development and manufacturing in four eras*, supports commercial manufacturing context, not PB allocation evidence or MILP method. — [Local paper](/Users/a/FYR/New%20Code/FYR(Code)/mAb_SupplyChain_model/KMAB_16_2373330.pdf), [Publication](https://doi.org/10.1080/19420862.2024.2373330)

### Inferences
- A UK final-consumption budget requires explicit assumption all output serves UK final demand, or verified UK-demand subset/destination accounting. UK factory location alone does not establish this. Exports require matching destination allocation; upstream embodied imports stay in a consumption footprint.
- Fixed capacities imply infeasibility only among currently available operating/routing choices, not all possible mAb technologies.
- Do not use private production cost as surrogate for sales/final consumption expenditure/GVA for downscaling; these are different quantities.

### Gaps
- No actual UK consumer geography, UK mAb quantity, final spending, sector GVA or PB allocation dataset supplied.
- No fresh solve performed. Existing workspace has user modifications/untracked inputs; none changed by review.

## Which environmental data can be reused?

### Takeaway
Foreground quantities and background process mappings are reusable. Existing aggregated LCIA cannot simply be renamed PB metrics: apply appropriate PB factors to elementary-flow inventory with matching method, geography and units. The assessed footprint lacks important upstream ingredients and product distribution.

### Cited Findings
- Config requires ecoinvent3.12cutoff, Brightway project `bw_ecoinvent_3_12_cutoff`, background `ecoinvent-3.12-cutoff`, bespoke biosphere `ecoinvent-3.12-biosphere`; validation rejects older settings. — [Config](/Users/a/FYR/New%20Code/FYR(Code)/parameters/lca_parameters.json:11), [Validation](/Users/a/FYR/New%20Code/FYR(Code)/LCA/lca_pipeline/config.py:28)
- Core methods: IMPACTWorld+v2.1 footprint GWP100/IPCCAR6; ReCiPe2016v1.03midpoint(H) fossil fuel potential; IMPACTWorld+v2.1/AWARE2 water scarcity. Foreground known-site water has basin factors Oxford/Slough4.05,Cambridge4.37m3world-eq/m3 while background retains native geographies. ReCiPe species.yr endpoint and DALY are reporting-only. — [Config](/Users/a/FYR/New%20Code/FYR(Code)/parameters/lca_parameters.json:18), [Methods](/Users/a/FYR/New%20Code/FYR(Code)/LCA/lca_pipeline/lcia_methods.py:8)
- Installed metadata read-only: bw2data4.8,bw2calc2.5.0,bw2io0.9.17,pyomo6.10.1,highspy1.15.1. Declared ranges permit other versions, so pin environment for PB work. — [Declared dependencies](/Users/a/FYR/New%20Code/FYR(Code)/requirements.txt); installed values from importlib.metadata, not DB access.
- LCA workbook exists: route_factor_matrix34data rows/178columns, lca_stage_breakdown532data rows, input_output_table738data rows. Modules biomass/manufacturing_footprint/sut_plastics/utility_water_supply/wastewater. Manufacturing flow keys ONLY chilled_water,cooling_water,electricity,steam,wfi. Tables retain stage,activitycode,location,credit,assumption metadata. — [Workbook, inspected route_factor_matrixA1:FV35 and stage headers](/Users/a/FYR/New%20Code/FYR(Code)/LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx)
- Manufacturing physical LCA inventory is built from WFI overall component input and itemised utility costs; extracted buffer/media/salt/raw chemical inputs are not added as background demands. Extraction is not evidence those ingredients are environmentally scored. — [Builder](/Users/a/FYR/New%20Code/FYR(Code)/LCA/lca_pipeline/manufacturing_lca.py:174), [Extracted ingredients](/Users/a/FYR/New%20Code/FYR(Code)/SuperPro_Reports_Data_Extraction/data/processed/manufacturing_inputs_20261024.csv)
- WFI uses RER ultrapure-water market proxy; steam/cooling use reviewed background proxies. — [Mappings](/Users/a/FYR/New%20Code/FYR(Code)/LCA/lca_pipeline/manufacturing_lca.py:309)
- Product freight has costs but no environmental factor for distribution/cold storage. — [Disclosure](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/README.md:29)
- SUT fabrication has1.9kgCO2e/kg upper-bound proxy covering supplier transport,assembly,gamma sterilisation; GWP-only without complete elementary inventory. Validator permits only climate endpoint bridge from it. — [Config](/Users/a/FYR/New%20Code/FYR(Code)/parameters/lca_parameters.json:82), [Validator](/Users/a/FYR/New%20Code/FYR(Code)/LCA/lca_pipeline/config.py:121)
- Three SUT items without measured kg/item composition are explicit exclusions, not measured zero mass. — [README](/Users/a/FYR/New%20Code/FYR(Code)/README.md)
- Joint runner reads manufacturing cost workbook20260703 while newer20261024 files coexist: newest filename should not silently replace study input. — [Runner](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/run_joint_milp.py:22)

### Inferences
- Reuse physical quantities/activity identities, recompute elementary inventories and PB characterisation. Cannot reconstruct all PB scores from GWP/AWARE/species.yr.
- AWAREm3world-eq is neither raw freshwater abstraction nor freshwater-change PB; ReCiPe ecosystem endpoint is not biosphere integrity. Keep existing KPIs separate.
- Nutrient input phosphate is not environmental P discharge; digestate nutrient content is not automatically environmental N/P release. Require compartments/fate/removal/field emissions for nutrient PB.
- Fabrication GWP proxy needs documented PB-climate treatment/sensitivity; inventing PB coefficients or silently treating missing nonclimate impact as zero is invalid.
- EXIOBASE sector context can inform budgets, but not detailed route differentiation. Do not add full EXIOBASE footprint to ecoinvent process footprint without overlap correction.

### Gaps
- Delivered-product/cradle-to-grave footprint absent: can assess explicitly bounded manufacturing/symbiosis but cannot claim whole-chain/all-PB safety.
- ecoinvent entitlement and PB factor matching to custom biosphere3.12 need checking. No licence claim or completed PB mapping audit made.
- Route workbook does not store complete elementary-flow LCI: regenerate from Brightway.

## What changes preserve linearity and accounting?

### Takeaway
Add precomputed PB coefficient vectors and fixed scenario budgets. Preserve physical model and demand, separate cash cost from carbon appraisal, diagnose infeasible caps explicitly. Existing epsilon-constraint workflow supplies a useful pattern but presently targets IS-only cost/GWP, not joint Pyomo.

### Cited Findings
- IS variables: integerB[j]batches/y; binarybiomassroutebio_y andbio_qkg/y; polymerx[j,p,r,l]tonnes/y; integertrucknjourneys/y; EkWh/y; qDIR,qREU,u,f,dm3/y for water. — [Variables](/Users/a/FYR/New%20Code/FYR(Code)/MILP/code/run_master_MILP.py:1034)
- Physical rules conserve total861batches, tie waste/biomass/utilities to B, route all polymers eligibly, cap payloads/route intake, impose one biomass destination, and water recovery/balance/treatment capacity. — [Constraints](/Users/a/FYR/New%20Code/FYR(Code)/MILP/code/run_master_MILP.py:1094)
- GWP is linear vector plus fixed manufacturing background. Polymer tonnage multiplies kg-factor by1000; power uses perkWh; trucks use perkm/perjourney. — [Expressions](/Users/a/FYR/New%20Code/FYR(Code)/MILP/code/run_master_MILP.py:1206)
- Fixed non-electric background=WFI+steam+chilled/cooling minus fixed mains generic water supply because explicit fixed+fresh water already contains that supply. Preserve this reconciliation per PBk. — [Reconciliation](/Users/a/FYR/New%20Code/FYR(Code)/MILP/code/run_master_MILP.py:835)
- Joint GWP is NET: route coefficients include applicable avoided virgin polymer, electricity/heat, gas and fertiliser credits. Biomass selects gas supply OR external steam, not both. Recovery/substitution assumptions include0.81virgin substitution; 0.8PE/PP,0.7TPE recovery. Avoided virgin polymer excludes pharmaceutical-grade fabricated SUT proxy. — [Config](/Users/a/FYR/New%20Code/FYR(Code)/parameters/lca_parameters.json:93), [Biomass alternative](/Users/a/FYR/New%20Code/FYR(Code)/MILP/code/run_master_MILP.py:404), [Disclosure](/Users/a/FYR/New%20Code/FYR(Code)/Joint_MILP/README.md:28)
- Raw source annual quantities follow121SuperProbatches (.39kg/batchNa2HPO4→47.19kg/year); network has861batches. Scale per-batch by endogenous siteB, never annual×861. — [CSV](/Users/a/FYR/New%20Code/FYR(Code)/SuperPro_Reports_Data_Extraction/data/processed/manufacturing_inputs_20261024.csv), [Basis](/Users/a/FYR/New%20Code/FYR(Code)/mAb_SupplyChain_model/mAb_SupplyChain_v1.py:668)
- Existing epsilon analysis mincostsubjectGWPcap then minGWP among cost ties; explicitly zeroes carbon valuation; uses masterIS not jointmodel. — [Analysis](/Users/a/FYR/New%20Code/FYR(Code)/MILP/code/run_epsilon_constraint_pareto.py:12)

### Inferences
- Proposed extension: PB method registry and mapping audit in LCA, factor export perroute/stage/PBk/nativeunit, extend ModelData and attach_is with PB expressions/indexed fixed budgets. Separate ecological factors from ethical allocation shares.
- `I[k]=I0[k]+sum_v a[k,v]x[v]`, constraints`I[k]<=B[k]`, matching units/year/scope. Do not drop constant background just because total batches fixed; it may cause PB infeasibility.
- Baseline→minprivatecostunderallselectedPBcaps→ifinfeasible minmaxnormalisedexceedance (or sumpositiveexceedances) at fixedoutput and optionally costenvelope→tie-breakprivatecost. Sweep a common budget multiplier to show FYR tradeoffs. One boundary improvement must not cancel another violation.
- All coefficients/budgets fixed before solve preserve MILP. Do not make budget increase with optimised revenue/expenditure or use variable/variable ratios.
- Use one whole joint-network budget; intersite flows remain internal. Avoid allocating full chain budget independently to each factory or awarding both exchanger and recipient the same avoided burden.
- For absolute PB attribution report attributed burdens, external avoided burdens and net separately. Retain internal symbiosis benefits directly: reused water reduces actual fresh-water purchases and their upstream burdens; an internal energy exchange reduces purchased energy when that is physically modelled. These reductions are part of the primary PB footprint. Distinguish exported recovered polymer, biomethane, useful heat or fertiliser claiming avoided production outside the chain: a conservative primary case excludes such external substitution credits while reporting them as net-credit sensitivity. If external net credits are retained, explicitly justify expanded co-services boundary and matching functional-service budget, demonstrable displacement and unique credit ownership. Current net columns cannot simply be renamed gross.
- Bound substitution by physical recovered output,quality and displaced demand; keep total861batches and zero shortfall. Do not separately subtract electricity/water recovery if already reducing purchased flows. Do not duplicate background manufacturing power on top of explicitE.

### Gaps
- NumericPBcaps,allocationdenominators,PBmethodversion and elementaryflowmatching still need separate evidence.
- No code modified; no full solve/LCA run; no runtimePBcompatibility asserted.
