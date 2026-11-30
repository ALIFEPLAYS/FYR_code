# FYR project overview

| Folder | Contents |
|---|---|
| [01_SuperPro](../01_SuperPro/README.md) | SuperPro reports, extraction notebooks, material and utility balances, manufacturing costs |
| [02_LCA](../02_LCA/README.md) | Life cycle inventory, LCA settings and electricity supply inventory processing |
| [03_Sequential_Modelling](../03_Sequential_Modelling/README.md) | Original supply chain and industrial symbiosis MILPs, shared model parameters and analysis scripts |
| [04_Planetary_Boundaries](../04_Planetary_Boundaries/) | PB characterisation, allocation workbook, route factors and methodology |
| [05_Joint_MILP](../05_Joint_MILP/README.md) | Integrated models, BAU, cost minimisation, epsilon sweeps and peak transgression cases |
| [06_Archive](../06_Archive/) | Previous PB characterisation, earlier inventory working files and provenance |
| [07_MD](README.md) | Methodology, sources, progress and change log |
| [08_Reports](../08_Reports/) | Research documents, including the joint MILP formulation |

Physical electricity demand comes from SuperPro. LCA supplies electricity environmental factors. Tariffs and sourcing choices stay with the model parameters and scenario runners that use them. The [joint model guide](../05_Joint_MILP/README.md) covers the integrated workflows. The PB corrections are under separate review in [pull request #1](https://github.com/ALIFEPLAYS/FYR_code/pull/1). See the [PB-LCIA audit](PB_LCIA_audit.md) and [SuperPro flow gaps](SuperPro_PB_flow_gaps.md) for inventory limitations.

Update the relevant notes and the [change log](Change_log.md) when model inputs, methods or results change.

See [Progress.md](Progress.md) for the validation performed on this layout.

The [GitHub archive index](../06_Archive/README.md) links to the earlier branch snapshots.
