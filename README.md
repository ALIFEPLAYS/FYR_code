# FYR: integrated mAb supply-chain, industrial-symbiosis and planetary-boundary optimisation

This repository models UK monoclonal antibody manufacturing and distribution together with the industrial-symbiosis (IS) treatment of its wastes and utilities. It evaluates the network against planetary boundaries (PBs).

## Research contributions and where to find them

| Contribution | Location |
|---|---|
| Sequential supply chain, then IS optimisation (Cian's original models) | [03_Sequential_Modelling](03_Sequential_Modelling/README.md) |
| Integrated supply-chain and IS MILP, and the cost-only benchmark | [05_Joint_MILP/cost_only](05_Joint_MILP/cost_only/README.md) |
| PB integration into the joint MILP; cost versus transgression trade-offs; individual-category, ε-constraint and peak-transgression runs | [05_Joint_MILP/planetary_boundaries](05_Joint_MILP/planetary_boundaries/README.md) |
| Status Quo and GVA downscaling of the safe operating space | [04_Planetary_Boundaries](04_Planetary_Boundaries/README.md) and `planetary_boundaries/pb_analysis_v2` |
| Scenario and sensitivity analyses | Sequential: OAT, Sobol, Pareto and scenarios in `03_Sequential_Modelling/industrial_symbiosis`. Joint: wind premium p and budget sweeps in `05_Joint_MILP/planetary_boundaries`. Electricity pathways: `02_LCA/electricity`. |

## Workflow folders

| Folder | Contents |
|---|---|
| [01_SuperPro](01_SuperPro/README.md) | SuperPro reports, extraction notebooks, physical inventories and manufacturing costs |
| [02_LCA](02_LCA/README.md) | LCA pipeline and parameters; prospective electricity module |
| [03_Sequential_Modelling](03_Sequential_Modelling/README.md) | Supply-chain and IS MILPs, shared parameters, sensitivity and scenario runners |
| [04_Planetary_Boundaries](04_Planetary_Boundaries/README.md) | PB characterisation factors, safe operating space, GVA and Status Quo budgets |
| [05_Joint_MILP](05_Joint_MILP/README.md) | `cost_only/` and `planetary_boundaries/` frameworks |
| [06_Archive](06_Archive/README.md) | Superseded work with an [archive index](06_Archive/archive_index.csv) |
| [07_MD](07_MD/README.md) | Overview, methods, [progress and validation](07_MD/Progress.md), [change log](07_MD/Change_log.md) |
| [08_Reports](08_Reports/README.md) | Mathematical formulation, analysis reports, reference papers |

## Getting started

```sh
python -m venv .venv && .venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -B run_all.py --dry-run          # sequential workflow preflight
.venv/bin/python -B 05_Joint_MILP/planetary_boundaries/pb_analysis_v2/pb_analysis_v2.py --report
```

Requirements:
- **Joint MILP:** GAMS with CPLEX.
- **Sequential models:** SciPy HiGHS by default.
- **Full LCA and PB-LCIA rebuilds:** a local licensed ecoinvent 3.12 cut-off Brightway project. The ecoinvent-derived route-factor workbook goes in `02_LCA/outputs/` and is never committed.

Start with [07_MD/README.md](07_MD/README.md) for the project overview, data ownership and methods. Update the relevant Markdown in `07_MD` with every change (see [AGENTS.md](AGENTS.md)).
