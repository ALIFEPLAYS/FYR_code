# Sequential modelling (Cian's original research)

The sequential workflow solves the upstream supply chain first and then the industrial symbiosis (IS) routing for the resulting site allocation. The formulations and the scenario and sensitivity analyses are Cian's research, from his Master's thesis and the September paper. Everything in this section is retained, whether or not it appears in the final report.

| Folder | Contents |
|---|---|
| [supply_chain/](supply_chain/README.md) | Upstream mAb supply-chain MILP (`mAb_SupplyChain_v1.py`) and its reviewed 328/328/205 allocation (`mab_supply_chain_superpro_v2_results.csv`) |
| [industrial_symbiosis/](industrial_symbiosis/README.md) | IS MILP (`code/run_master_MILP.py`), with routing comparison, ε-constraint Pareto, OAT decision boundaries, Sobol/QMC stochastic optimisation and scenario runners. Also its route-eligibility input and local results. |
| `parameters/` | Shared optimisation parameters: central values, scenarios, OAT and stochastic settings, and biomass route assumptions. `05_Joint_MILP` reads `MILP_central_params.json` from here. |

Run from the repository root with `.venv/bin/python -B run_all.py`, or use the commands in each sub-README. Generated results are written to `supply_chain/results/` and `industrial_symbiosis/results/`. Both are gitignored local folders. The dated runs already there (July–October 2026) are preserved as found. Their authorship is not recorded in Git.

## Authorship and later modifications

- **Original research (Cian):** the model formulations, parameter sets, eligibility workbook and analysis scripts. This repository's Git history starts at `fe10d08` (25 Oct 2026), so the files cannot be attributed line by line from Git.
- **Scientific changes between the thesis and the paper:** inventory, LCIA method, recycling and uncertainty changes. Each one is listed with its evidence in [07_MD/development_history/THESIS_CHANGE_RECORD.md](../07_MD/development_history/THESIS_CHANGE_RECORD.md).
- **Our later edits in this repository:** file-location wiring only. On 29 Nov 2026, `run_master_MILP.py`, `routing_comparison.py`, `export_figure_data.py` and `run_oat_decision_boundaries.py` were changed for the eight-folder layout. On 30 Nov 2026, the supply-chain path in `run_master_MILP.py` and `routing_comparison.py` became `supply_chain/`. No equations, coefficients or solver settings were changed. The changed lines are listed in [07_MD/Change_log.md](../07_MD/Change_log.md).

Before the 30 Nov 2026 cleanup, `parameters/` also showed compatibility links to `02_LCA/lca_parameters.json` and the electricity scenario configuration. Those files live in `02_LCA/`. The links were removed so that this folder contains only the sequential model's own parameters.
