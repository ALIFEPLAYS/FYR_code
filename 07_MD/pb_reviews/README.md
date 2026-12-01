# PB analysis reviews

These are dated records of the joint-model PB work. Their text is kept as written. Relative links were repaired on 30 Nov 2026, but the prose still uses the folder names of the time.

| Document | Content |
|---|---|
| [PB_analysis_v2_handoff.md](PB_analysis_v2_handoff.md) | **Current reference** for the v2 analysis: model setup, GVA and SQ budgets, Methods A and B, and every saved result |
| [PB_v2_checks.md](PB_v2_checks.md) | Independent replay and checks of v2. The code is in `05_Joint_MILP/planetary_boundaries/validation/v2_review_20261129`. |
| [PB_233_method_check.md](PB_233_method_check.md) | Read-only check of report Section 2.3.3 (PB constraint method) against the v2 code, with a corrected LaTeX version |
| [PB_v2_HGV_and_SQ_investigation.md](PB_v2_HGV_and_SQ_investigation.md), [PB_v2_HGV_SQ_summary.md](PB_v2_HGV_SQ_summary.md) | Investigation of the HGV and Status Quo results |
| [PB_v3_inventory_corrections.md](PB_v3_inventory_corrections.md), [PB_v4_HGV_recycling_TPE.md](PB_v4_HGV_recycling_TPE.md) | The battery-electric HGV, recycling-residue and TPE corrections. They are **unresolved**, and their code is on the pending branch `pb-v3-hgv-recycling`. |

## Old names in the text

| Name in the documents | Current location |
|---|---|
| `11_Collaboration/`, `06_Archive/Collaboration_v2/` (branch `pb-analysis-v2`) | Tracked copy of the committed v2 state: `05_Joint_MILP/cost_only/` and `05_Joint_MILP/planetary_boundaries/`. The original checkout remains in `06_Archive/Collaboration_v2/`. |
| `11_Collaboration_pb_v3/`, `05_Joint_MILP/Collaboration/` (branch `pb-v3-hgv-recycling`) | `05_Joint_MILP/hgv_recycling_corrections_pending/` (local worktree, gitignored) |
| `4_Joint_MILP/without_LCA/` | `05_Joint_MILP/cost_only/` |
| `4_Joint_MILP/with_PB/` | `05_Joint_MILP/planetary_boundaries/` |
| `with_PB/PB Analysis/v2/` | `planetary_boundaries/pb_analysis_v2/`. `runs_v2.json` and `results_v2.xlsx` are in `results/v2/`; figures are in `figures/v2/`. |
| `with_PB/PB Analysis/` (other folders) | `planetary_boundaries/pb_analysis_v1/`. Its workbooks are in `results/v1/`. |
| `with_PB/MILP solvers/` | `planetary_boundaries/models/` |
| `2a_PB-LCIA/` | `04_Planetary_Boundaries/joint_milp_lcia/` |
| `1_SuperPro_Results/`, `2_LCA/`, `3_Sequential_Supply_Chain_MILP/` | `01_SuperPro/`, `02_LCA/`, `03_Sequential_Modelling/` |
| `07_PB/`, `04_Planetary_Boundaries/review_v2_20261129/` | `04_Planetary_Boundaries/`; the review is now in `planetary_boundaries/validation/v2_review_20261129/` |
| `06_Archive/PB_v2_HGV_SQ_investigation_work/`, `06_Archive/PB_v3_corrections_work/` | `06_Archive/05_Joint_MILP/hgv_recycling_corrections_work/` |
| `12.md/` | `07_MD/pb_reviews/` |
