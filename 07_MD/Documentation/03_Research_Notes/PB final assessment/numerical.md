# Numerical PB results and lineage

## Which saved results should be compared?

### Takeaway
Use the 16 November reconstructed partial reference inventory, while retaining the preceding subtotals as provenance. Neither saved network is an unoptimised baseline; both are optimisation outputs. No measured full baseline PB footprint was found.

### Cited Findings
- Recommended primary selector: `results` array in `07_PB/review/exploratory_readiness_20261116/impact_comparison.json`; filter `case_id=two_stage`, `accounting=attributed`, `material_scenario=legacy_foam`, `electricity_scenario=batch_scaled`; use `new_subtotal`. Its 324 records span two saved networks, two accounting cases, three material assumptions, three electricity modes and nine indicators. [Source](../../../07_PB/review/exploratory_readiness_20261116/impact_comparison.json)
- The saved two-stage network allocates 328/328/205 annual batches; joint allocates 320/320/221. Both total 861 batches, buy wind electricity, reuse eligible water and select the external-heat biomass route. All 162 like-for-like PB comparisons differ by at most 4.17e-16 relative, independently checked on 19 November. [Site decisions](../../../../05_Joint_MILP/results/site_decisions.csv), [latest results](../../../07_PB/review/exploratory_readiness_20261116/impact_comparison.json)
- Their older joint-model GWP results differ (4629.931 vs 4628.666 tonnes CO2e/year) and include differing journeys; these are another accounting/inventory system, and must not be relabelled as native PB climate scores. [Comparison](../../../../05_Joint_MILP/results/comparison.csv), [coefficient limitations](../../../07_PB/review/exploratory_readiness_20261116/README.md)
- Lineage: original screening -> `results_v2` restored aliases/chemicals -> 14 November flow mapping -> 15 November five additional mappings and Na2HPO4 -> Na3PO4 and conditional fabrication -> 16 November coefficient reconstruction and separate TPE/electricity assumptions. Generic fabrication covers 615.25908 of 873.16823 kg finished polymer/batch (70.4628%); it is not validated supplier manufacture. [Completion assessment](../../../07_PB/review/inventory_completion_20261115/assessment_summary.json), [fabrication ledger](../../../07_PB/review/inventory_completion_20261115/fabrication_inventory.json), [latest preparation](../../../07_PB/review/exploratory_readiness_20261116/prepare_coefficients.py)
- The recorded latest audit reproduced decision-coefficient annual scores within 5.44e-10 relative, and preceding subtotals within 1.05e-6 relative. These are arithmetic checks, not completeness findings. [Validation](../../../07_PB/review/exploratory_readiness_20261116/validation.json)

### Inferences
- The current inventory reference on the two-stage network is useful for a pre-integration screen. Comparison against an unoptimised operating baseline remains unavailable; equal partial scores do not establish equal full life-cycle impacts.
- The root `outputs/pb_comparison_20261116` package repeats these same latest results; its `prepare_data.py` explicitly selects two-stage and independently reconstructs annual biosphere inventory. It supplies another presentation, not another validated scientific model. [Extraction](../../../../06_Archive/PB/lcia_ahmed_20261124/exports/pb_comparison_20261116/prepare_data.py)

### Gaps
- No unoptimised baseline with matching physical quantities and complete nine-indicator characterisation is present. A constructed grid-only/no-symbiosis scenario would be an assumption, not observed baseline data.
- TPE-as-foam, EVOH-as-EVA, actual supplier fabrication, purchased electricity scope, cold chain, vehicle journeys, media/buffers, reuse polishing and biomass heat conversion remain unresolved. Missing terms have no established finite upper bound. [Remaining-data register](../../../07_PB/review/inventory_refinement_20261115/findings_and_remaining_data.json), [latest README](../../../07_PB/review/exploratory_readiness_20261116/README.md)

## Does climate exceed 100 percent?

### Takeaway
The apparent conflict is mainly denominator selection. Latest climate is 126.891% of the old illustrative 0.1%-of-sector total-FCE budget, but 6.910% under the conditional model-derived turnover share and total FCE. Neither is a verified entitlement or complete-footprint compliance finding.

### Cited Findings
- Published GB Chemicals nec sector factors are direct FCE 0.0001600290608500635; total FCE 0.000853319862693829; direct GVA 0.0000502383680092526; total GVA 0.0004161413565987638. Conditional turnover share is 0.018364299571605774; GVA shares are 0.038621079572805514–0.042901423465617664. No further pharmaceutical or population multiplier is required in these direct network/sector shares. [Allocation review](../../../07_PB/review/preconstraint_audit_20261114/allocation_review.json), [sector budgets](../../../07_PB/results_v2/sector_budgets.csv)
- Climate numerator evolved from original 9.6732465681e-7 to `results_v2` 1.0050317958e-6, then chemical-complete partial subtotal 1.0055676465e-6, conditional fabrication 1.0827869229e-6 and reconstructed latest 1.0827868785e-6 W/m². At the same illustrative total-FCE budget 8.5331986269e-7 W/m² these give approximately 113.360%, 117.779%, 117.842%, 126.891% and 126.891%. [Original summary](../../../07_PB/review/nine_indicator_summary.csv), [v2 results](../../../07_PB/results_v2/network_results.csv), [completion](../../../07_PB/review/inventory_completion_20261115/impact_comparison.json), [latest](../../../07_PB/review/exploratory_readiness_20261116/impact_comparison.json)
- Latest climate conditional turnover/total-FCE budget is 1.5670621589e-5 W/m²; turnover/total-GVA budget 7.6421445367e-6 W/m²; GVA/total-GVA budgets 1.6071828447e-5–1.7853056561e-5 W/m². Utilisations are 6.909661%, 14.168626%, and 6.737173–6.064994%, respectively. [Conditional budgets](../../../07_PB/review/preconstraint_audit_20261114/conditional_network_budgets.json), [latest numerator](../../../07_PB/review/exploratory_readiness_20261116/impact_comparison.json)
- Full independent calculation on 19 November used `budget=sector_budget*network_sector_share`, `ratio=impact/budget`, `used_pct=100*ratio`, `signed_deviation_pct=100*(ratio-1)`. Native units are retained below; all impacts relate to one annual network activity. [Sector budgets](../../../07_PB/results_v2/sector_budgets.csv), [conditional shares](../../../07_PB/review/preconstraint_audit_20261114/allocation_review.json), [latest impacts](../../../07_PB/review/exploratory_readiness_20261116/impact_comparison.json)

| Indicator | Latest annual activity subtotal | Turnover / total FCE % | Turnover / total GVA % | GVA / total GVA % low–high share | Old illustrative 0.1% / total FCE % |
|---|---:|---:|---:|---:|---:|
| Aerosol loading, AOD | 3.0228917514e-8 | 1.753653 | 3.595958 | 1.709876–1.539279 | 32.204611 |
| Biosphere integrity, BII percentage points | 1.3012011164e-6 | 0.830344 | 1.702665 | 0.809616–0.728839 | 15.248691 |
| Climate, W/m² | 1.0827868785e-6 | 6.909661 | 14.168626 | 6.737173–6.064994 | 126.891090 |
| Bluewater, km³/year | 1.3806410619e-4 | 0.220259 | 0.451654 | 0.214761–0.193334 | 4.044911 |
| Land occupation, million km² | 1.5186414825e-7 | 0.011388 | 0.023351 | 0.011104–0.009996 | 0.209129 |
| Nitrogen, Tg N/year | 1.2197301289e-7 | 0.012554 | 0.025743 | 0.012241–0.011019 | 0.230547 |
| Ocean acidification, aragonite saturation decrement | 2.3734205232e-7 | 2.201405 | 4.514098 | 2.146451–1.932296 | 40.427269 |
| Phosphorus, Tg P/year | 1.8502290219e-6 | 1.180699 | 2.421086 | 1.151225–1.036365 | 21.682714 |
| Ozone depletion, DU decrement | 4.5842960575e-8 | 0.020175 | 0.041370 | 0.019672–0.017709 | 0.370504 |

- For completeness, applying turnover disaggregation to direct FCE gives percentages in table order 9.350971, 4.427629, 36.844253, 1.174485, 0.060723, 0.066942, 11.738512, 6.295819, 0.107580. Applying it to direct GVA gives 29.786537, 14.103748, **117.363510**, 3.741200, 0.193426, 0.213237, 37.391799, 20.054674, 0.342685. Direct factors with a whole-chain inventory are scope diagnostics and cannot be interpreted as matched full-chain compliance tests. Matching GVA disaggregation/direct-GVA gives climate 55.806277–50.238395%. [Inputs and assumptions](../../../07_PB/review/preconstraint_audit_20261114/allocation_review.json), [numerator](../../../07_PB/review/exploratory_readiness_20261116/impact_comparison.json)

### Inferences
- Under the legacy illustrative budget, latest partial climate exceeds its assumed limit by 26.891090%, ratio 1.268910904. Under the stated conditional total-allocation cases all nine calculated subtotals are below their assumed limits; climate remains the largest utilisation.
- The more realistic economic shares are conditional on inherited turnover/GVA values, price conversion and sector representativeness. `data/economic_allocation.json` deliberately has missing verified inputs, so a final exporter should retain separate null verified-entitlement fields. [Input declaration](../../../07_PB/data/economic_allocation.json)

### Gaps
- Network turnover and GVA retain assumed USD2019-equivalent basis; no independent sales-price-year evidence was found in the existing allocation review. GDP deflation is a general UK price proxy. Both the economic definition and normative allocation principle need report-level declaration, not silent promotion to verified facts. [Allocation assumptions](../../../07_PB/review/preconstraint_audit_20261114/allocation_review.json)
- Annual state-change scores such as W/m² and DU must not be relabelled W/m²/year or DU/year without changing the characterisation convention. Likewise raw CO2e cannot be divided by a W/m² budget. [Native units](../../../07_PB/review/exploratory_readiness_20261116/decision_coefficients.json)

## What drives the partial footprint and sensitivity?

### Takeaway
Climate, ocean acidification and aerosol loading have the greatest allocated-budget utilisation under either total economic perspective. Their largest represented contributors include uncertain polymer supply proxies, non-electric manufacturing services and wind supply.

### Cited Findings
- I independently replayed latest `decision_coefficients.json` against saved annual site and route quantities. Grouping the `x` records by polymer, `B` as fixed manufacture/chemicals/partial fabrication, and `E` by power source reproduces each selected latest score within 4.3e-10 relative. For climate: TPE resin and selected waste route 30.94044%; fixed non-electric manufacture, chemicals and partial fabrication 21.07475%; PP resin/route 18.48715%; wind supply 18.43941%; LLDPE resin/route 9.70438%. [Coefficients](../../../07_PB/review/exploratory_readiness_20261116/decision_coefficients.json), [sites](../../../../05_Joint_MILP/results/site_decisions.csv), [routing](../../../../05_Joint_MILP/results/polymer_routing.csv)
- Other broad contributor shares: TPE is 68.47338% of represented ozone and 47.66186% of nitrogen; wind is 53.77195% of land; fixed non-electric manufacture/chemicals/partial fabrication is 53.08081% of freshwater. These are model-contribution shares, not measured physical hotspot certainties. [Same coefficient source](../../../07_PB/review/exploratory_readiness_20261116/decision_coefficients.json)
- Electricity alternatives are 63.099168, 27.086780 and 52.086780 GWh/year. Neither replacement allocation nor the original batch extrapolation is physically verified. The site-shared case alone lowers climate 10.5239%; tested TPE solution-SBR and emulsion-SBR choices alter climate approximately +0.5731% and -4.0184% respectively. TPE chemistry/grade remains unverified; neither rubber is hydrogenated SEBS. [Latest README](../../../07_PB/review/exploratory_readiness_20261116/README.md), [electricity finding](../../../07_PB/review/exploratory_readiness_20261116/electricity_findings.json), [TPE finding](../../../07_PB/review/exploratory_readiness_20261116/TPE_findings.json)
- Nine crossed material/electricity scenarios span climate 9.2532560497e-7–1.0889928043e-6 W/m² for the selected annual network. This is a tested set, not statistical bounds. [Summary](../../../07_PB/review/exploratory_readiness_20261116/assessment_summary.json)

### Inferences
- Since one budget is a common denominator within an indicator/scenario, an impact contributor's percentage equals its share of that indicator's partial utilisation. Across unlike indicators compare dimensionless utilisation, never raw native score magnitude.
- The old `review/hotspot_contributions.csv` and `results_v2/network_components.csv` use earlier footprints; their percentages should not be silently paired with latest annual totals. Latest broad decision replay is the clean reproducible alternative.

### Gaps
- Uncharacterised elementary flows, omitted foreground services and novel entities mean a below-limit subtotal cannot establish absolute sustainability. Current CF materiality diagnostics do not provide an upper bound on total omitted impacts. [Materiality limitations](../../../07_PB/review/materiality_20261114/assessment_summary.json)
