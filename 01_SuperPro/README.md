# SuperPro process model and extracted inventory

This folder holds the physical foreground inventory and manufacturing costs for one 1,000 L single-use fed-batch mAb process.

| Folder | Purpose |
|---|---|
| `rawSP_reports/` | **Raw reports.** The original SuperPro project (`.spf`) and its exported reports: SR, ICR, EIR, EMS, EQR, IDR and BS. The notebooks locate this folder by name (`PROJECT_ROOT / 'rawSP_reports'`), so it keeps its original name. |
| `notebooks/` | **Extraction code.** `SR_ICR_final.ipynb` extracts the stream and output inventory. `extract_manufacturing_footprint_and_costs.ipynb` extracts the manufacturing inputs and itemised costs. Each run writes dated outputs to `data/processed/`. |
| `data/interim/` | Intermediate section indexes and per-batch tables produced by the notebooks |
| `data/processed/` | **Processed data** read by the models (see below) |
| `data/templates/` | Parameter-map and optimisation-set templates |
| `plastic_composition/` | Single-use technology polymer-composition workbooks that support the SUT inventory |

## Processed inputs and their users

| File | Used by |
|---|---|
| `SP_master_dataset.xlsx` | Curated inventory used by the LCA pipeline and the sequential IS MILP. Neither notebook builds it. `run_all.py` checks it against a fresh extraction. |
| `manufacturing_footprint_inputs_and_costs_20260703.xlsx` (with matching `manufacturing_inputs_` and `itemised_costs_` CSVs) | LCA pipeline (`02_LCA/lca_parameters.json`) |
| `itemised_costs_20261110.csv` (with `manufacturing_*_20261110`) | Joint MILP (`05_Joint_MILP/cost_only/testjoint_PB.py`). The `itemised_costs` and `manufacturing_inputs` CSVs are byte-identical to their `20261024` versions. The `.xlsx` workbook's bytes differ. |
| `*_20261024.*`, `superpro_output_inventory_master_20261024.*` | Latest full extraction run, kept as the reference vintage |
| `industrial_symbiosis_candidate_inventory.csv`, `industrial_symbiosis_final_outputs_20260625.xlsx` | IS output-inventory tables. No active code reads them; kept for provenance. |

On 30 Nov 2026 the superseded `20261021` and `20261022` extraction runs, and a regeneration check identical to `20261024`, were moved to [`06_Archive/01_SuperPro/superseded_extraction_vintages`](../06_Archive/01_SuperPro/superseded_extraction_vintages/). No code referenced them. Dated vintages may differ, so keep the explicit file names used by each entry point. Do not substitute a newer file.

`rawSP_reports/mab_fedbatch_1000_sut_SR.xls` had an uncommitted local modification before the cleanup, so its bytes differ from the copy used by the joint-model v2 runs (Git commit `f27b4cf`). The PB batch inventory extracted from either copy is identical. See `07_MD/Progress.md`.
