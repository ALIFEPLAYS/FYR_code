# PB-LCIA inputs for the joint MILP

These are the planetary-boundary characterisation files read by `05_Joint_MILP/cost_only/testjoint_PB.py`. They were copied unchanged from ALIFEPLAYS/FYR_code, branch `pb-analysis-v2`, commit `ced7c66`, folder `2a_PB-LCIA/`. That vintage produced the v2 joint PB results.

| File | Role |
|---|---|
| `PB_LCIA_perkg.xlsx` | Nine PB factors per optimisation unit for every master LCA route, plus supplemental SuperPro activities and the diesel HGV per vehicle-km. Sheets: `PB impacts`, `Method notes`, `Fixed choice impacts`. Read as `PB_FACTOR_FILE`. |
| `FYR_Economic_Allocation.xlsx` | Earlier economic-allocation budgets on the `PB budgets` sheet. Read as `PB_BUDGET_FILE`: the joint model reports fractions of these four fixed scenarios, and v1 used its "GVA share high" column. The v2 GVA and SQ budgets are defined in `pb_analysis_v2.py`. |
| `PB_LCIA_perkg_with_diesel.xlsx` | The diesel-transport variant of the factor workbook, kept for provenance |
| `PB_LCIA.py` | Generator for `PB_LCIA_perkg.xlsx`. It needs the licensed ecoinvent 3.12 Brightway project and pbaesa 0.1.1. The only local change is the default `--source` path, which now points to `02_LCA/outputs/`. |
| `hh.py`, `test_hh.py`, `LLDPEtest.xlsx` | PB method setup (`prepare_pb_project`), its unit tests and the 1 kg LLDPE example output |

This pipeline differs from the standalone [`../lcia/`](../lcia/README.md) pipeline, which is the `8ee8be5` version run on 24 Nov 2026. This version adds verified ecoinvent mappings for the SuperPro supplemental flows, such as cleaning effluent, NaOH, H₃PO₄ and buffer salts. The two factor workbooks are separate files and are not interchangeable.

The documentation that accompanies these files is in [07_MD/methodology](../../07_MD/methodology/): [PB_LCIA_audit.md](../../07_MD/methodology/PB_LCIA_audit.md) and [SuperPro_PB_flow_gaps.md](../../07_MD/methodology/SuperPro_PB_flow_gaps.md). The joint MILP formulation PDF is in [08_Reports/formulations](../../08_Reports/formulations/).

Known issue: the `Source SHA256` recorded in `Method notes` refers to a differently saved copy of the route workbook. See `05_Joint_MILP/cost_only/README.md`. The corrected factors, with BEV component inventory and recycling residues, are on the pending branch `pb-v3-hgv-recycling` and are not used here.
