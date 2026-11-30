# FYR repository layout

Updated 30 November 2026, after the final-report cleanup on branch `cleanup/final-report-structure`. The repository has eight numbered folders that follow the research workflow, from SuperPro inputs through optimisation, followed by the archive, documentation and reports. Internal folders use snake_case. Two kinds of name were kept as they were, because code locates them by name:
- `rawSP_reports/` is located by the SuperPro notebooks;
- the v1 per-category folders in `pb_analysis_v1/` are the workbook sheet keys.

```text
01_SuperPro/                 SuperPro process model and extracted inventory
  rawSP_reports/             original .spf project and exported reports (raw)
  notebooks/                 extraction notebooks (code)
  data/{interim,processed,templates}/   extracted and curated inventories, costs (processed)
  plastic_composition/       SUT polymer composition support data
02_LCA/                      LCA pipeline
  run_lca_pipeline.py, lca_pipeline/, lca_parameters.json
  electricity/{code,input_data,inputs}/   prospective electricity and price scenarios
  outputs/                   licensed route-factor workbook (local only, gitignored)
03_Sequential_Modelling/     Cian's original research
  supply_chain/              upstream supply-chain MILP and reviewed allocation
  industrial_symbiosis/{code,inputs}/   IS MILP, Pareto, OAT, Sobol/QMC, scenarios
  parameters/                shared optimisation parameters (also read by 05)
04_Planetary_Boundaries/     PB characterisation and downscaling
  joint_milp_lcia/           PB factors and generator used by the joint MILP
  lcia/                      standalone PBAESA characterisation, annual impacts
  pb_allocation.py, tools/, tests/, data/
  results_gva/               GVA downscaling (total GVA, Hartmann Eq. 7)
  results_status_quo/        Status Quo downscaling prototype (Ehrenstein)
  vendor/pbaesa/             pinned PBAESA
05_Joint_MILP/               integrated supply-chain + IS MILP (main contribution)
  cost_only/                 cost-minimisation benchmark and shared model (was without_LCA/)
  planetary_boundaries/      PB-integrated joint MILP (was with_PB/)
    models/  inputs/  pb_analysis_v2/  pb_analysis_v1/
    results/{v1,v2}/  figures/v2/  documentation/  validation/
  hgv_recycling_corrections_pending/   local worktree, pending PR (gitignored)
06_Archive/                  superseded work by section, with archive_index.csv
  01_SuperPro/  04_Planetary_Boundaries/  05_Joint_MILP/  07_MD/  08_Reports/
  Collaboration_v2/          original collaboration checkout (gitignored)
  run_logs/                  run_all.py logs (gitignored)
07_MD/                       overview, progress, validation, change log
  guides/  methodology/  pb_reviews/  research_notes/  development_history/
08_Reports/                  formulations/, analysis_reports/, research_papers/
```

The root holds `README.md`, `AGENTS.md`, `requirements.txt`, the master runner `run_all.py` (with `run_all.command`), `.gitignore` and the VS Code settings. The compatibility links for older paths were removed on 30 Nov 2026. [Folder_map.json](Folder_map.json) maps every old path, and [06_Archive/archive_index.csv](../06_Archive/archive_index.csv) records the removed links.

## Relation to the collaboration repository

The joint model began in Alfie's [ALIFEPLAYS/FYR_code](https://github.com/ALIFEPLAYS/FYR_code). Its `main` branch (`e42de43`) uses the same eight numbered folders, but still names the joint folders `05_Joint_MILP/without_LCA/` and `with_PB/`. It also holds the v1 PB analysis only. This repository contains:
- the v2 analysis from branch `pb-analysis-v2` (`ced7c66`), with SQ and GVA budgets, Method A and Method B, under the new names `cost_only/` and `planetary_boundaries/`;
- the PB-LCIA files under `04_Planetary_Boundaries/joint_milp_lcia/` instead of `04_Planetary_Boundaries/` directly;
- the archived carbon-valuation joint model under `06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/`, which corresponds to `06_Archive/Joint_MILP_with_LCA/` on Alfie's `main`.

The HGV and recycling-residue corrections are under separate review in [pull request #1](https://github.com/ALIFEPLAYS/FYR_code/pull/1), on branch `pb-v3-hgv-recycling`. They are not merged here.

Not committed:
- licensed ecoinvent-derived workbooks (`02_LCA/outputs/`, `02_LCA/electricity/input_data/current_canonical_lca*.xlsx`);
- Brightway projects;
- generated model results;
- copyrighted reference papers;
- the two local collaboration checkouts.
