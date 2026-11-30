# Joint supply-chain and industrial-symbiosis MILP

This is the project's main research contribution. A single annual MILP decides site opening, production lines and batches, and the industrial-symbiosis (IS) choices together: electricity source, plastic-waste routing and transport mode, water reuse and biomass destination. It is solved with GAMS/CPLEX at a relative MIP gap of 1e-9.

| Folder | Framework | Start here |
|---|---|---|
| [cost_only/](cost_only/README.md) | Integrated cost-minimisation benchmark. There are no PB terms in the objective or constraints. PB impacts are calculated after solving for reporting. This folder also holds the shared model code and the BAU scenario builder. | `cost_only/run_cost_only.py` |
| [planetary_boundaries/](planetary_boundaries/README.md) | PB-integrated joint MILP. Covers the BAU and cost-only comparisons; Status Quo (SQ) and GVA budgets; individual-category, ε-constraint and peak-transgression optimisation; budget sweeps and trade-off figures. | `planetary_boundaries/pb_analysis_v2/pb_analysis_v2.py` |
| `hgv_recycling_corrections_pending/` | **Not part of the active model.** A local, gitignored Git worktree of ALIFEPLAYS/FYR_code on branch `pb-v3-hgv-recycling`. It holds the unresolved battery-electric HGV and recycling-residue corrections, which are under review in [pull request #1](https://github.com/ALIFEPLAYS/FYR_code/pull/1). | See its own README |

Both frameworks share one implementation of the model, `cost_only/testjoint_PB.py`. The PB runs import it rather than copying it.

## Inputs

All inputs are read from the module that owns them. Hashes were checked against the v2 runs on 30 November 2026.

| Input | Location |
|---|---|
| Shared optimisation parameters (prices, distances, capacities) | `03_Sequential_Modelling/parameters/MILP_central_params.json` |
| Polymer-route eligibility | `03_Sequential_Modelling/industrial_symbiosis/inputs/polymer_route_eligibility_20260722.xlsx` |
| Itemised SuperPro costs | `01_SuperPro/data/processed/itemised_costs_20261110.csv` |
| SuperPro reports for the PB batch inventory | `01_SuperPro/rawSP_reports/` |
| Physical route inventory (licensed; supplied locally) | `02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx`, or set `IS_LCA_ROUTE_FACTOR_FILE` |
| PB characterisation factors and earlier budget workbook | `04_Planetary_Boundaries/joint_milp_lcia/` |
| Status quo PB limits used by `planetary_boundaries/models` | `planetary_boundaries/inputs/Planetary_Boundary_impacts.xlsx` |

## Provenance

The model and PB analyses come from Alfie Fraulo's ALIFEPLAYS/FYR_code repository. Ahmed extended them with the v2 analysis on branch `pb-analysis-v2`, commit `ced7c66`. The cleanup on 30 November 2026 copied that committed state here, renamed `without_LCA/` to `cost_only/` and `with_PB/` to `planetary_boundaries/`, and changed only file locations. Each changed line is listed in [07_MD/Change_log.md](../07_MD/Change_log.md). The exported GAMS model and seven reference solves were byte-identical and exactly equal before and after the move. See [07_MD/Progress.md](../07_MD/Progress.md).

The earlier carbon-valuation joint model (`run_joint_milp.py`, "with LCA") and its sequential-versus-joint benchmark are archived in [06_Archive/05_Joint_MILP/with_LCA_carbon_valuation](../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/RESULTS_MANUAL.md). Its saved site and polymer decisions remain an input to the standalone PB assessment in `04_Planetary_Boundaries/lcia/milp_decisions/`.
