# Change log

## 30 November 2026: Section 2.3.3 method check

Documentation only. [pb_reviews/PB_233_method_check.md](pb_reviews/PB_233_method_check.md) checks each claim in report Section 2.3.3 against the v2 code on `pb-analysis-v2` and the saved `runs_v2.json`, and gives a corrected LaTeX version. Nothing was changed or re-solved. Known gaps it records: the report's Eqs. 1, 3–5 and 7 are not in the workspace, and the GAMS, CPLEX and Pyomo versions used for v2 were not recorded.

## 30 November 2026: final-report cleanup

Branch `cleanup/final-report-structure`. The pre-cleanup workspace, including all previously uncommitted work, is preserved in commit `5c682a9` (tag `pre-cleanup-20261130`). [Folder_map.json](Folder_map.json) lists every move, and [06_Archive/archive_index.csv](../06_Archive/archive_index.csv) lists every archived item. No scientific assumption, coefficient, equation or solver setting was changed. See [Progress.md](Progress.md) for validation.

**05_Joint_MILP**
- Alfie's model was brought into the tracked repository from ALIFEPLAYS/FYR_code `ced7c66`, the committed `pb-analysis-v2` state. `without_LCA/` became `cost_only/` and `with_PB/` became `planetary_boundaries/`.
- Inside `planetary_boundaries/`:
  - `MILP solvers/` became `models/`.
  - `PB Analysis/` became `pb_analysis_v1/`, and its `v2/` scripts became `pb_analysis_v2/`.
  - Saved workbooks moved to `results/v1` and `results/v2`, figures to `figures/v2`, and the task briefs to `documentation/`.
  - The status quo limit workbook moved to `inputs/`.
  - The v1 per-category folder names were kept, because they are the workbook sheet keys.
- `run_without_lca.py` was renamed `run_cost_only.py`.
- The carbon-valuation joint model (`run_joint_milp.py`, `check_allocations.py`, `RESULTS_MANUAL.md`, `results/`) was archived. Duplicate, empty and outdated files from Alfie's folders were also archived.
- The HGV and recycling-residue correction worktree moved with `git worktree move` from `Collaboration/` to `hgv_recycling_corrections_pending/`, unchanged on `pb-v3-hgv-recycling` at `c49b8a2`. `04_Planetary_Boundaries/review_v2_20261129/` moved to `planetary_boundaries/validation/v2_review_20261129/`.
- Changed code lines, all path wiring:
  - `testjoint_PB.py` and `testjoint.py`: the input path constants now point to `01_SuperPro`, `02_LCA`, `03_Sequential_Modelling/{parameters,industrial_symbiosis/inputs}` and `04_Planetary_Boundaries/joint_milp_lcia`.
  - `pb_analysis_v2.py`: the model import path and the `RUNS_FILE`, `RESULTS_XLSX` and `FIG_DIR` paths.
  - `pb_analysis_v1`: `BAU/run_analysis.py` (output folder), `BAU/verify_workbook.py`, `PB reduction to zero/{reduction,verify_reduction}.py` (results paths) and `Cost minimisation/scenario.py` (model import path).
  - `models/jointMILP_PBconstrained.py`: the model import path, which previously pointed at a folder that did not exist, and the workbook path.
  - `replay_v2.py`: the repository root depth, and the source path now points at `06_Archive/Collaboration_v2`.
  - `run_cost_only.py`: docstring only.

**Inputs added to their owning modules**
- `01_SuperPro/data/processed/*_20261110.*`, from ALIFEPLAYS/FYR_code. These are the joint model's explicit selection.
- `04_Planetary_Boundaries/joint_milp_lcia/`: the v2 `PB_LCIA_perkg.xlsx` and `FYR_Economic_Allocation.xlsx`, the diesel variant, `PB_LCIA.py` (default source path updated), `hh.py`, `test_hh.py` and `LLDPEtest.xlsx`.
- `07_MD/methodology/`: `PB_LCIA_audit.md` and `SuperPro_PB_flow_gaps.md`.
- `08_Reports/formulations/joint_milp_mathematical_formulation.pdf`.
- `04_Planetary_Boundaries/lcia/milp_decisions/`: the archived joint plan's site and polymer decisions, which `annual_impacts.py` reads. Previously they sat in the gitignored `05_Joint_MILP/results`.

**Other sections**
- 01: the 21 and 22 Oct extraction vintages and the 23 Nov regeneration check were archived.
- 02: `Electricity/` became `electricity/`. The price, polymer-value and configuration inputs moved from `05_Joint_MILP/electricity_scenarios` into `electricity/input_data` and `electricity/inputs`, replacing the symlinks. Code changes:
  - `run_transition.py`: configuration path.
  - `export_efw_2050.py` and `extend_central_to_2050.py`: these read `lca_parameters.json` through the root `parameters` alias and now read `02_LCA/lca_parameters.json` directly.
- 03: `Supply_Chain/` became `supply_chain/` and `Industrial_Symbiosis/` became `industrial_symbiosis/`. One path line changed in each of `run_master_MILP.py` and `routing_comparison.py`. The compatibility links were removed from `parameters/`.
- 04: `results_allocation_final/` became `results_gva/`. Two lines changed in each of `tools/finalise_allocation.py` and `tests/test_pb_allocation.py`. The `archive` link was removed, and the archived-impacts path in `lcia/annual_impacts.py` was updated.
- 06: archives were regrouped by section: `PB/` became `04_Planetary_Boundaries/`, the PB v2/v3 work moved to `05_Joint_MILP/hgv_recycling_corrections_work/`, and `Run_Logs/` became `run_logs/`. `archive_index.csv` was added.
- 07: `Documentation/` was split into `guides/`, `research_notes/` (snake_case subfolders) and `development_history/`. `PB_Reviews/` became `pb_reviews/`. The empty note folders and the link-only symlinks were removed. 335 relative links in active documents were repaired.
- 08: `Analysis_Reports/` became `analysis_reports/` and `Research_Papers/` became `research_papers/`. `formulations/` was added, and the pre-consolidation draft was archived.
- Root: the 26 compatibility symlinks were removed and recorded in the archive index. `.gitignore`, `.vscode/settings.json`, `run_all.py` paths, the README and `GitHub_layout.md` were updated.


## 29 November 2026

- Reorganised the workspace into eight numbered folders. See [Folder_map.json](development_history/folder_map_20261129.json) for exact source and destination paths.
- Grouped the upstream and industrial symbiosis MILPs in `03_Sequential_Modelling`. Updated the master runner, integrated model imports and analyst scripts to find the same inputs under the new paths.
- Gathered PB-LCIA, thresholds and budgets in `04_Planetary_Boundaries`. Placed prior pipelines in `06_Archive/PB` and updated the default PB-LCIA workbook location and annual impact reader. Existing allocation formulas, budgets and coefficient tables were preserved.
- Kept physical electricity demand in SuperPro. Moved electricity inventories and factor generation under LCA and prospective market data and scenario configuration into Joint MILP. Existing model prices and sourcing choices remain in each model's parameter set.
- Kept both collaboration worktrees intact internally, with the later branch under Joint MILP and the original under Archive. Repaired Git worktree pointers for the move, including the pointer in the existing external linked worktree. Neither the branches nor their uncommitted working files were changed.
- Moved earlier run logs and experiment work to Archive, documentation to MD, and papers and research reports to Reports. Retained prior paths through relative symlinks. VS Code hides those aliases. The old root README is preserved in Archive.
- Verified 4,486 pre-existing regular files byte for byte immediately after moving. Then updated path wiring and documentation. Preserved the source data, saved outputs and mathematical definitions. See [Progress.md](Progress.md) for verification coverage.
