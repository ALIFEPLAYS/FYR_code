# Joint MILP without LCA â€” Alfie

`testjoint_PB.py` is Alfie's economic-only model with input and output paths updated for this project layout. Run it directly or use `run_without_lca.py`, which launches the same model. No equations or solver choices are changed.

The model decides sites, batches and IS choices jointly. Environmental impact factors and carbon valuation do not enter its objective. It still reads physical inventory quantities and recovery yields from the route workbook in section 2.

From the repository root:

```sh
# Options work without loading input data:
.venv/bin/python -B 4_Joint_MILP/without_LCA/run_without_lca.py --help

# Build and export the model without invoking GAMS:
.venv/bin/python -B 4_Joint_MILP/without_LCA/run_without_lca.py --export-only

# Export, solve and report:
.venv/bin/python -B 4_Joint_MILP/without_LCA/run_without_lca.py
```

Building or solving uses the supplied `1_SuperPro_Results/data/processed/itemised_costs_20261110.csv` and the section-2 route workbook. Set `IS_LCA_ROUTE_FACTOR_FILE` to use a different physical route workbook with matching PB coefficients.

Solving uses GAMS with CPLEX by default. Set `IS_GAMS_SOLVER` or pass `--gams-executable` as needed. Local results default to `4_Joint_MILP/without_LCA/results/`. Use `--output-dir` to select another directory.

## Planetary-boundary calculation

After solving, the model multiplies annual site batches by per-batch quantities extracted from the original SuperPro SR, EIR, ICR, IDR and EMS reports in `1_SuperPro_Results/rawSP_reports/`. It combines these with the solved route quantities and the nine unit factors per pathway from `2a_PB-LCIA/PB_LCIA_perkg.xlsx`. Install the dependencies in this directory’s `requirements.txt` for legacy Excel support.

- `joint_planetary_boundary_batch_inventory.csv` gives each supplemental factor key, source cell, source quantity, scored quantity, unit and assumption. Blank scored quantities require additional data. Different rows can refer to the same source measurement.
- `joint_planetary_boundary_contributions.csv` gives annual quantities and nine impacts by site and pathway. The impacts CSV contains their network totals and allocated-budget fractions.
- The default case counts active chemical ingredients once, estimates P-11 cleaning effluent volume at 1,000 kg/m³, uses average treatment without reuse credit, and estimates P-27 cooling from the enthalpy drop and efficiency. It treats incubation and fermentation vent CO₂ as non-fossil.

Use `--pb-quantity-inputs path/to/inputs.json` to supply measured quantities for unresolved components. Use the component key from the batch inventory and the corresponding factor unit **per batch**. For example, `{"fossil_co2_fraction": 0.25}` assigns one quarter of the reported vent CO₂ to the fossil factor. Use a separate output directory for sensitivity runs. For surface-water flows, supply only the additional post-treatment discharge beyond releases already included in the treatment factor. Use one phosphorus mass basis. Material and utility proxies require matching specifications and a check for overlap with the existing inventory.
