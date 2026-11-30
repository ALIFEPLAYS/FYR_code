# FYR project overview

Updated 30 November 2026. The project models UK monoclonal antibody (mAb) manufacturing and distribution, industrial symbiosis (IS), and planetary-boundary (PB) impacts:
- SuperPro supplies the physical foreground inventory and manufacturing costs.
- The LCA pipeline characterises that inventory.
- The sequential models (Cian) solve the supply chain and then the IS routing.
- The joint MILP solves both together, first for cost alone and then under PB budgets downscaled by the GVA and Status Quo methods.

| Folder | Use |
|---|---|
| [01_SuperPro](../01_SuperPro/README.md) | Raw SuperPro reports, extraction notebooks, processed inventories and manufacturing costs |
| [02_LCA](../02_LCA/README.md) | LCA pipeline, its parameters and the prospective-electricity module. The licensed route-factor workbook is supplied locally in `02_LCA/outputs`. |
| [03_Sequential_Modelling](../03_Sequential_Modelling/README.md) | Cian's supply-chain and IS MILPs, the shared parameters, and scenario and sensitivity analyses |
| [04_Planetary_Boundaries](../04_Planetary_Boundaries/README.md) | PB characterisation (standalone and joint-model factors), global SOS, GVA and Status Quo downscaling, allocation tests |
| [05_Joint_MILP](../05_Joint_MILP/README.md) | **Main contribution.** `cost_only/` is the integrated cost benchmark and the shared model. `planetary_boundaries/` covers PB integration, budgets, sweeps and trade-offs. |
| [06_Archive](../06_Archive/README.md) | Superseded models, data vintages and working files, with [archive_index.csv](../06_Archive/archive_index.csv) |
| [07_MD](README.md) | This overview, methods, progress, validation and change history |
| [08_Reports](../08_Reports/README.md) | Report material: mathematical formulation, analysis reports, reference papers |

## Documentation in this folder

| Path | Purpose |
|---|---|
| [Progress.md](Progress.md) | Current status, validation coverage, known gaps and issues for manual review |
| [Change_log.md](Change_log.md) | Dated record of layout, input and model-wiring changes |
| [Validation.json](Validation.json) | Machine-readable hashes and reference solves from the latest validation |
| [Folder_map.json](Folder_map.json) | Old → new paths for the 30 Nov 2026 cleanup. The earlier migration's map is in `development_history/`. |
| [GitHub_layout.md](GitHub_layout.md) | Repository layout and how it relates to the collaboration repository |
| [guides/](guides/mAb_Supply_Chain_MILP_Guide.md) | Equation-by-equation guide to the sequential supply-chain and IS formulations |
| [methodology/](methodology/) | Alfie's PB-LCIA process audit and the SuperPro flow-gap analysis for the joint-model PB inventory |
| [pb_reviews/](pb_reviews/README.md) | PB analysis records: the v2 handoff (methods, budgets, results), the v2 checks, the HGV/SQ investigation and the v3/v4 corrections |
| [research_notes/](research_notes/) | Literature, PB accounting, downscaling and method assessments, and wind price premium notes |
| [development_history/](development_history/) | Thesis-to-paper change record, earlier structure verifications and the 29 Nov folder map |

## Formulations and assumptions

- **Sequential models:** [guides/mAb_Supply_Chain_MILP_Guide.md](guides/mAb_Supply_Chain_MILP_Guide.md), with [development_history/THESIS_CHANGE_RECORD.md](development_history/THESIS_CHANGE_RECORD.md) for the scientific changes from thesis to paper.
- **Joint MILP:** [08_Reports/formulations/joint_milp_mathematical_formulation.pdf](../08_Reports/formulations/joint_milp_mathematical_formulation.pdf). The [cost-only README](../05_Joint_MILP/cost_only/README.md) gives the verified objective. It is cost-only, with a solver tie-break and no PB terms.
- **PB integration:** the [PB v2 handoff](pb_reviews/PB_analysis_v2_handoff.md) covers the GVA and SQ budgets, BAU and cost-only runs, Method A (ε-constraint) and Method B (peak transgression), and every saved result. The [planetary_boundaries README](../05_Joint_MILP/planetary_boundaries/README.md) maps those results to files.
- **Downscaling:** [04_Planetary_Boundaries/METHODOLOGY.md](../04_Planetary_Boundaries/METHODOLOGY.md) describes the total-GVA method. The [PB README](../04_Planetary_Boundaries/README.md#two-downscaling-methods-kept-separate) explains how the module's GVA and Status Quo calculations differ from the joint model's.
- **Corrections under review:** the [PB v4 review](pb_reviews/PB_v4_HGV_recycling_TPE.md) covers the battery-electric HGV and recycling-residue findings. Its code is on the pending branch in `05_Joint_MILP/hgv_recycling_corrections_pending/`, which is not part of the active model.

## Sources and data ownership

- `01_SuperPro` owns the physical electricity, water and waste demand and the manufacturing costs. Each model names the dated vintage it uses.
- `02_LCA/lca_parameters.json` and the local licensed ecoinvent 3.12 cut-off Brightway project drive the LCA. Its route-factor workbook in `02_LCA/outputs` is a generated, licensed dependency and is never committed. Electricity inventories, technology mappings and the prospective price scenarios live in `02_LCA/electricity`.
- `03_Sequential_Modelling/parameters` owns the shared optimisation parameters, including the central electricity tariffs. Both the sequential models and the joint MILP read them.
- `04_Planetary_Boundaries` owns the PB factors (`joint_milp_lcia/` for the joint model, `lcia/` for the standalone assessment), the SOS and allocation data, and the GVA and Status Quo results.
- Dated workbooks and branch snapshots can differ. Keep each result with its input version, and never substitute a file because its name is newer.

## Working with this project

Read [Progress.md](Progress.md) first, then the module README for commands. After any change, update the affected Markdown here: the overview, assumptions, sources, validation, [Change_log.md](Change_log.md) and [Progress.md](Progress.md). Record changed inputs, units, model scope, validation and open questions.
