# Reproducible PB result export

## Which calculation was performed?

### Takeaway
`07_PB/tools/finalise_assessment.py` exports saved 16 November 2026 PB subtotals and multiplies reviewed sector budgets by one explicitly labelled network economic share. It imports neither Brightway nor the MILP and does not recalculate life-cycle inventories, implement PB optimisation or alter source results.

### Cited findings
- The reference selector is `accounting=attributed`, `material_scenario=legacy_foam`, `electricity_scenario=batch_scaled` in [latest saved impacts](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/impact_comparison.json). Both `joint` and `two_stage` are retained as saved optimised networks; neither is an unoptimised physical baseline.
- `budget = sector_budget × network_sector_share`; `ratio = impact / budget`; `percent_used = 100 × ratio`; signed deviation `= percent_used − 100`. The global SOS, sector factors and sector budgets are checked for arithmetic consistency in [sector budgets](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_v2/sector_budgets.csv).
- Network economic shares come from [allocation review](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/allocation_review.json). Turnover is used once. GVA disaggregation is an alternative share restricted to GVA allocation perspectives. No additional pharmaceutical share or population factor is multiplied in.
- The existing 0.001 sector share is labelled `ILLUSTRATIVE_LEGACY_SHARE`, never a verified entitlement. Direct allocation perspectives are labelled `DIAGNOSTIC_SCOPE_MISMATCH` against the whole-chain inventory.
- Current conditional totals are reproducibly exported to [results_final](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final). Actual verified network budget, ratio and classification remain empty/unavailable in `verified_entitlement_status.csv`.

### Inferences
- The old >100% climate finding and newer <100% conditional findings describe different denominators. They are compatible arithmetic results rather than evidence that missing physical impacts disappeared.

### Gaps
- No verified network entitlement or complete unoptimised physical baseline is established by this exporter.

## How are outputs checked and reproduced?

### Takeaway
Run `.venv/bin/python 07_PB/tools/finalise_assessment.py` from the project root, followed by `.venv/bin/python -m unittest discover -s 07_PB/tests -p test_finalise_assessment.py -v`.

### Cited findings
- Eight regression tests cover null budgets, percent/ratio distinctions, nonfinite inputs, the 126.89109% climate legacy finding, conditional share nesting, GVA perspective restrictions, missing categories/unit mismatch and latest hotspot closure in [tests](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/tests/test_finalise_assessment.py).
- The exporter validates all nine indicators in every saved scenario, exact unit matching, four published allocation methods, no duplicate result rows and positive finite budgets.
- `reference_hotspots.csv` independently multiplies exported coefficients by the saved site and polymer decisions. Totals must reproduce the current reference within relative tolerance `1e-7`. This is an arithmetic replay of saved coefficients, not a new LCA or optimisation.
- `provenance.json` records SHA-256 hashes of source result/evidence files, saved decisions, exporter code and output artifacts. The SVG chart is standalone and labels the 100% assumed limit, incomplete inventory and conditional allocation status.

### Inferences
- Matching coefficient replay confirms internal numerical agreement; it does not validate physical input assumptions or completeness of the environmental method.

### Gaps
- Python plotting packages are absent from the existing project and system environments; the simple grouped bar chart is exported directly as dependency-free SVG. It includes no externally loaded scripts or resources.
