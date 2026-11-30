# FYR project overview

Updated 29 November 2026. The project models UK monoclonal antibody manufacturing and distribution, industrial symbiosis, and planetary boundary impacts. SuperPro supplies the physical foreground inventory and manufacturing costs. The LCA pipeline characterises that inventory. The sequential and integrated models use the resulting inputs within their existing formulations.

| Folder | Use |
|---|---|
| [01_SuperPro](../01_SuperPro/README.md) | Raw SuperPro reports and model, extraction notebooks, material and utility balances, manufacturing costs |
| [02_LCA](../02_LCA/README.md) | Inventory processing, ecoinvent mappings and route factors, electricity inventories and technology mappings |
| [03_Sequential_Modelling](../03_Sequential_Modelling/README.md) | Original supply chain and industrial symbiosis MILPs, shared mainline parameters, sequential results |
| [04_Planetary_Boundaries](../04_Planetary_Boundaries/README.md) | PB-LCIA scripts and factors, safe operating spaces, allocation methods, budget exports |
| [05_Joint_MILP](../05_Joint_MILP/README.md) | Mainline joint model, collaboration PB cases, electricity scenario inputs and results |
| [06_Archive](../06_Archive/README.md) | Prior worktrees, PB revisions, scratch analyses and run logs |
| [07_MD](README.md) | Project overview, methods, formulations, progress and changes |
| [08_Reports](../08_Reports/README.md) | Papers, literature reviews and report artifacts |

## Formulations and assumptions

The [supply chain and industrial symbiosis guide](Documentation/04_Guides/mAb_Supply_Chain_MILP_Guide.md) describes the sequential formulations. The [joint results manual](../05_Joint_MILP/RESULTS_MANUAL.md) explains the mainline integrated cost-and-carbon case and its sequential benchmark. The [PB methodology](../04_Planetary_Boundaries/METHODOLOGY.md) describes characterisation and downscaling. The [PB v2 handoff](PB_Reviews/PB_analysis_v2_handoff.md) records the BAU reference, cost-only baseline, Method A epsilon sweep, and Method B peak-transgression optimisation. For later transport, recycling and TPE findings, see the [PB v4 review](PB_Reviews/PB_v4_HGV_recycling_TPE.md).

The mainline and collaboration worktrees contain different formulations, coefficient versions, budget conventions and saved scenarios. Keep each result with its own input version. The mainline joint case uses a carbon valuation and fixed upstream site and line assignments. The collaboration PB runs use their own joint formulation, bounds and scenario definitions. This reorganisation leaves each version's inputs and mathematics in place.

## Sources and data ownership

- Physical electricity demand, water, waste and manufacturing costs originate in the extraction files and raw reports under `01_SuperPro`.
- The mainline LCA uses `02_LCA/lca_parameters.json` and the local licensed ecoinvent 3.12 cut-off database. Its route-factor workbook in `02_LCA/outputs` is a generated dependency. Electricity supply inventories and technology mappings live in `02_LCA/Electricity`.
- `03_Sequential_Modelling/parameters` owns the shared mainline optimisation parameters, including central electricity tariffs. Both mainline models read those shared inputs. The prospective price and polymer value inputs live in `05_Joint_MILP/electricity_scenarios`. Compatibility paths point to those same files.
- `04_Planetary_Boundaries/data` and `vendor/pbaesa` hold the PB inputs and method. The mainline total GVA budget export is in `results_allocation_final`. The Status Quo prototype is versioned separately. Collaboration scenario budgets and experimental inputs stay with their original worktrees for reproducibility.
- Dated input workbooks and branch-specific snapshots may differ. Preserve the explicit selections in the active entry points and never substitute a snapshot just because its filename is newer.

## Working with this project

Start with [progress and validation](Progress.md), then use the module README for commands. [Change log](Change_log.md) and [folder map](Folder_map.json) describe the layout migration. Keep these files and the affected methodology or source notes current after each change. Record the changed inputs, units, model scope, validation and outstanding questions. This makes `07_MD` usable as an overview when uploaded independently. Module links refer to supporting files in the workspace.
