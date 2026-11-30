# Change log

## 29 November 2026

- Reorganised the workspace into eight numbered folders. See [Folder_map.json](Folder_map.json) for exact source and destination paths.
- Grouped the upstream and industrial symbiosis MILPs in `03_Sequential_Modelling`. Updated the master runner, integrated model imports and analyst scripts to find the same inputs under the new paths.
- Gathered PB-LCIA, thresholds and budgets in `04_Planetary_Boundaries`. Placed prior pipelines in `06_Archive/PB` and updated the default PB-LCIA workbook location and annual impact reader. Existing allocation formulas, budgets and coefficient tables were preserved.
- Kept physical electricity demand in SuperPro. Moved electricity inventories and factor generation under LCA and prospective market data and scenario configuration into Joint MILP. Existing model prices and sourcing choices remain in each model's parameter set.
- Kept both collaboration worktrees intact internally, with the later branch under Joint MILP and the original under Archive. Repaired Git worktree pointers for the move, including the pointer in the existing external linked worktree. Neither the branches nor their uncommitted working files were changed.
- Moved earlier run logs and experiment work to Archive, documentation to MD, and papers and research reports to Reports. Retained prior paths through relative symlinks. VS Code hides those aliases. The old root README is preserved in Archive.
- Verified 4,486 pre-existing regular files byte for byte immediately after moving. Then updated path wiring and documentation. Preserved the source data, saved outputs and mathematical definitions. See [Progress.md](Progress.md) for verification coverage.
