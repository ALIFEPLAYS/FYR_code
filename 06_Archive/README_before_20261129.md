# Journal submission code

## Repository and licensed data

The GitHub copy contains source code, configuration, foreground manufacturing inputs and prospective electricity source inputs. The local Python environment, generated results and LCA-factor workbooks are excluded. Notebook outputs are cleared in the initial Git commit; local notebooks retain their saved outputs. A fresh run regenerates results.

The ecoinvent database is stored separately in the local Brightway data directory and is not distributed with this repository. Each user must confirm that their own or institutional licence permits use of ecoinvent 3.12 cut-off. An account or a successful local run does not establish licence entitlement. Confirm institutional access with the university licence administrator. Review the applicable ecoinvent agreement before distributing any database extracts or derived factor tables, including through a private repository. See https://support.ecoinvent.org/faqs-guide.

This folder contains the numerical workflows for the mAb supply-chain model, SuperPro extraction, Brightway LCA, industrial-symbiosis MILP, and prospective electricity cases. The Python scripts in `LCA/`, `MILP/`, and `electricity/` write data tables and workbooks. They do not create figures.

## Project folders

The folders are numbered in workflow order. Start with `01_SuperPro` and `02_LCA`; the modelling and assessment modules follow. Each module retains its existing code, inputs, results and README.

| Folder | Contents |
| --- | --- |
| `01_SuperPro/` | Raw SuperPro reports, extraction notebooks, processed datasets and plastic composition |
| `02_LCA/` | Brightway LCA pipeline and environmental factor outputs |
| `03_mAb_Supply_Chain/` | Manufacturing and distribution supply-chain model |
| `04_Industrial_Symbiosis_MILP/` | Industrial-symbiosis optimisation, analyses and results |
| `05_Joint_MILP/` | Combined supply-chain and industrial-symbiosis model and results |
| `06_Electricity/` | Electricity scenarios, source inputs and prospective calculations |
| `07_PB/` | Planetary-boundary assessment code, datasets, tests, results and review |
| `08_Parameters/` | Shared configuration and scenario JSON files |
| `09_Documentation/` | Research papers, analysis reports, research notes, guides and folder map |
| `10_Run_Logs/` | Workflow execution logs |
| `11_Collaboration/` | Existing Alfie collaboration checkout, kept separate from the main models |

Keep `run_all.py`, `run_all.command`, `requirements.txt` and this README at the project root for easy access. The existing Python environment remains in `.venv`.

The November PB consolidation is in [PB final assessment](09_Documentation/02_Analysis_Reports/PB%20final%20assessment.md). Run `.venv/bin/python -B 07_PB/tools/finalise_assessment.py` to reproduce its tables and chart from saved research results. This performs an arithmetic replay, without solving the MILP or rerunning the LCA. The historical 0.1% share and later economic allocations are explicitly conditional comparisons.

Within `07_PB`, keep assessment entry points and shared modules at the module root, source inputs in `data`, diagnostics in `tools`, checks in `tests`, and revision-specific outputs in `results*` and `review`. Existing spreadsheet exports are in `07_PB/exports`; the old root `outputs` path remains a compatibility link. Upstream modules retain their established input/output layouts to preserve working research paths. Move details and checks are in `09_Documentation/05_Project_Structure/cleanup_20261119.json` and `verification_20261119.json`.

**Existing paths continue to work.** Previous names such as `LCA/`, `MILP/` and `PB/` are relative compatibility links to the numbered folders. VS Code hides those links, the environment and caches to keep Explorer tidy. Existing imports, notebook references and run commands can continue using their original paths. The folder move did not change model equations or scientific data. See `09_Documentation/05_Project_Structure/folder_map.json` for the complete mapping.

The runner reads the supplied raw reports, electricity inputs, and reviewed workbooks directly. The default LCA workbook paths now resolve to the supplied SuperPro master and July manufacturing workbook in `01_SuperPro/data/processed`. Explicit command-line workbook paths still override them; PB research revisions retain their explicit October workbook selection. Scenario and LCA parameter changes made for this submission are described below; they should be reviewed as study assumptions.

## Environment

Python 3.11 or newer is recommended. Double-clicking `run_all.command` uses the existing `thesis-pyomo` environment on this Mac (or a project `.venv` if present). The electricity ODS reader uses Python’s standard library. For another machine, install `requirements.txt` in a clean environment. The full LCA additionally requires a local Brightway project named `bw_ecoinvent_3_12_cutoff` with the ecoinvent 3.12 cut-off databases and LCIA methods specified in `parameters/lca_parameters.json`. Ecoinvent is licensed and is not bundled here. The central MILP can use SciPy HiGHS (`IS_MILP_BACKEND=scipy`) or the configured GAMS/CPLEX installation.

## Run order

Double-click `run_all.command` on macOS, or run `./run_all.command` from this directory. The master runner executes the two SuperPro notebooks in order, then runs LCA input validation and full LCA in parallel with a fresh supply-chain solve. It waits for both to succeed before starting the central MILP. Routing comparison and Pareto follow; OAT decision boundaries and Sobol quasi-Monte-Carlo uncertainty assessment run near the end, then scenarios and the four figure-data exports run last. The QMC step reoptimises each draw; it does not estimate variance-based Sobol sensitivity indices. The electricity stage, including the 2050 extensions and EfW export, runs between Pareto and OAT; use `--skip-electricity` only when intentionally omitting it. Use `./run_all.command --dry-run` to see missing prerequisites without changing outputs, or `--quick` for shorter OAT and stochastic sample settings.

Notebook extraction writes a newly dated manufacturing workbook, which the master runner passes to the LCA. The `SP_master_dataset.xlsx` workbook is a curated supplied input; neither extraction notebook recreates it. The fresh supply-chain solve is compared with the supplied canonical 328/328/205 batch allocation. Once it matches, the downstream MILP reads the fresh CSV through `IS_SUPPLY_CHAIN_FILE`; a mismatch stops the run before the core MILP and is recorded in `run_logs/<timestamp>/supply_allocation_comparison.txt`. The supply-chain HiGHS solve uses a tight relative MIP gap to reproduce the upstream optimum. `--skip-extraction` uses the supplied processed manufacturing workbook, and `--skip-supply-chain` uses the supplied canonical supply-chain CSV. Each command's output is captured under `run_logs/<timestamp>/`; the runner stops on the first failed stage. It checks required input files and Python packages before starting. The upstream Pyomo supply-chain model uses GAMS/CPLEX when available and HiGHS otherwise; the downstream MILP defaults to SciPy HiGHS.

The two QMC infeasibility scripts are diagnostic replays rather than standard analysis stages. They are not part of the master run: they require generated stochastic artifacts and, for log analysis, GAMS solver logs. Run them separately when investigating failed samples.

From this directory:

```bash
python LCA/run_lca_pipeline.py --validate-inputs \
  --superpro-workbook SuperPro_Reports_Data_Extraction/data/processed/SP_master_dataset.xlsx \
  --manufacturing-workbook SuperPro_Reports_Data_Extraction/data/processed/manufacturing_footprint_inputs_and_costs_20260703.xlsx

python LCA/run_lca_pipeline.py \
  --superpro-workbook SuperPro_Reports_Data_Extraction/data/processed/SP_master_dataset.xlsx \
  --manufacturing-workbook SuperPro_Reports_Data_Extraction/data/processed/manufacturing_footprint_inputs_and_costs_20260703.xlsx

IS_MILP_BACKEND=scipy python MILP/code/run_master_MILP.py
```

The LCA writes `LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx`; the MILP reads that exact path by default. Further analysis entry points are listed in each module README. Generated outputs should be kept separate from the supplied inputs.

## Supplied inputs

The original `polymer_route_eligibility_20260722.xlsx` workbook is now in `MILP/inputs/`, copied byte-for-byte from the thesis MILP source folder. The current central and OAT configuration files are `parameters/MILP_central_params.json` and `parameters/MILP_OAT_sensitivity_analysis_parameters.json`. The prospective electricity pathway, price, polymer-value, and technology-mapping files are in `electricity/input_data/` and `electricity/inputs/`.

The supplied `parameters/MILP_stochastic_optimisation_parameters.json` includes a `visualisation` configuration section; the numerical scripts do not read it. It remains unchanged.

## Reproducibility boundary

`--validate-inputs` checks workbook structure and inventory processing without Brightway. It does not establish that a full LCA or MILP solve reproduces manuscript results. The exact Brightway databases, methods, external source files, solver, and supplied parameter versions must be available for that check. The LCA intentionally excludes three small SUT items without measured kg/item composition: 100 mL T-Flask, 14 mL Test Tube, and 2.2 L Roller Bottle. This is an explicit scope exclusion, not a zero-mass estimate; their aggregate mass share has not been measured. A full run compares every curated SuperPro master row against fresh extraction and permits only flagged reconciliation-only extras. Numerical output files are not included as replacements for a fresh run. The dependency ranges do not reproduce an exact environment.

## Journal figure data

The final runner stage writes 24 CSV tables under `MILP/results/data/figure_01` through `figure_04`, matching the manuscript's `data/figure_01` through `figure_04` layout. The files are rebuilt from this run's routing, LCA inventory, central MILP, OAT, QMC, scenario, and Pareto outputs. `MILP/results/data/figure_01/SP_master_dataset.xlsx` is deliberately absent: place the reviewed workbook there manually if the manuscript requires it. Do not treat the quick-run Figure 3 QMC tables (32 draws) as full-run results; rerun without `--quick` to replace them with the configured 2,048-draw assessment.

The STRAP route is explicitly hypothetical. Its representative one-way facility distances are explicit assumptions in `parameters/MILP_scenarios.json`, carried over from the prior thesis scenario code; they are not independently sourced measurements. Report them as assumptions, or supply documented distances in scenario/parameter JSON before making a source-backed claim. The QMC bounds are declared epistemic assumptions unless their individual source details say otherwise.

## Scientific assumption disclosures for submission

The biomass biogas yield (0.55 m³/kg) and digestate yield (0.90 kg/kg), together with the other foreground recovery and substitution values in `parameters/lca_parameters.json`, are inherited study assumptions. They are explicitly required by the LCA and are not measurements from SuperPro or ecoinvent. Cite an independent basis or describe them as assumptions and retain sensitivity results. The named disposal facilities' acceptance of inactivated pharmaceutical plastics is conditional on classification, permits and operator approval, as recorded in `parameters/MILP_central_params.json`; the model does not establish commercial acceptance.
