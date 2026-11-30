# Prospective electricity calculations

The scripts in `code/` calculate annual electricity inputs, independent MILP snapshots, route margins, 2050 extensions, and validation tables. They write CSV data to `outputs/`; no figure builders are included. The annual model has no inter-year investment or storage state.

This module reads `inputs/electricity_decarb_scenario_config.json`, `02_LCA/lca_parameters.json` and the LCA workbook generated at `02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx`. The following supplied inputs are present. Before 30 Nov 2026 the price, polymer-value and configuration files were reached through links to `05_Joint_MILP/electricity_scenarios`.

- `input_data/Annex_M_assumptions_growth_price.ods`
- `input_data/fes2025_es1_v006.csv`
- `input_data/Fossil_Fuel_Price_Assumptions_2025_publication.xlsx`
- `inputs/polymer_value_scenarios.csv`
- `inputs/electricity_decarb_scenario_config.json`
- `inputs/technology_mapping.csv`

`code/grid_lca.py` checks the supplied technology mapping against the activity codes resolved in the freshly generated canonical LCA workbook, then uses the installed Brightway database and LCA method to create `outputs/technology_lca_factors.csv` and `outputs/grid_voltage_bridge.csv`. Use `--lca-workbook` only when validating a separately generated workbook. The annual runners then use those two generated tables. 

From the repository root, run:

```bash
.venv/bin/python -B 02_LCA/electricity/code/grid_lca.py --project-root .
IS_MILP_BACKEND=scipy .venv/bin/python -B 02_LCA/electricity/code/run_transition.py
IS_MILP_BACKEND=scipy .venv/bin/python -B 02_LCA/electricity/code/run_publication_refinement.py
IS_MILP_BACKEND=scipy .venv/bin/python -B 02_LCA/electricity/code/run_transition_roadmap.py
IS_MILP_BACKEND=scipy .venv/bin/python -B 02_LCA/electricity/code/extend_central_to_2050.py --module 02_LCA/electricity --output 02_LCA/electricity/outputs --force
IS_MILP_BACKEND=scipy .venv/bin/python -B 02_LCA/electricity/code/extend_central_to_2050.py --module 02_LCA/electricity --output 02_LCA/electricity/outputs --objective cost --force
IS_MILP_BACKEND=scipy .venv/bin/python -B 02_LCA/electricity/code/export_efw_2050.py --module 02_LCA/electricity --output 02_LCA/electricity/outputs
.venv/bin/python -B 02_LCA/electricity/code/validate_results.py
.venv/bin/python -B 02_LCA/electricity/code/validate_roadmap.py
```

The master runner includes both 2050 extensions and the EfW export after the annual roadmap. The grid pathway is an anchored scenario proxy, not a measured forecast. Check model status and the validation outputs before interpreting annual comparisons.
