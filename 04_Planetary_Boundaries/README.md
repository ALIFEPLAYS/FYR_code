# mAb planetary-boundary assessment

Reorganised 24 Nov 2026. Two things are current: characterisation with Alfie's code, and allocation by total GVA.
Everything else is archived.

| Folder | Contents | Status |
|---|---|---|
| [`lcia/`](lcia/README.md) | PBAESA characterisation of the master LCA routes (Alfie, ALIFEPLAYS/FYR_code `8ee8be5`). `lcia/results/annual_impacts.csv` holds the network impacts. | **Current** |
| `pb_allocation.py`, `tools/`, `tests/`, `data/`, `results_allocation_final/` | Safe-operating-space allocation: **total GVA** (Hartmann et al. 2026 Eq. 7) | **Current** |
| `results_status_quo/` | Status Quo prototype output (`tools/status_quo_allocation.py`) | Prototype |
| `vendor/pbaesa/` | Pinned PBAESA (commit d932921, v0.1.1); also installed in `.venv` | Shared |
| [`archive/lcia_ahmed_20261124/`](../06_Archive/PB/lcia_ahmed_20261124/README.md) | Old `assess.py`/`run.py` characterisation pipeline and its outputs (`results/`, `results_v2/`, `results_final/`, `review/`, `exports/`) | Archived |
| [`archive/allocation_multimethod_20261124/`](../06_Archive/PB/allocation_multimethod_20261124/README.md) | Ability to pay, total FCE variants, 19 Nov review tools, Astra's `audit/` | Archived |

## Current results (saved two-stage network, 2022)

Annual impacts come from Alfie's characterisation. Embedded plastic-recycling, biomass and water-reuse credits are included, and the totals are an incomplete subtotal: 472 of the 2,800 active flows have no PBAESA factor.

| Indicator | Total GVA utilisation |
|---|---:|
| Climate change | 39.53% |
| Ocean acidification | 12.63% |
| Aerosol loading | 11.30% |
| Phosphorus cycle | 7.82% |
| Biosphere integrity | 4.80% |
| Freshwater use | 1.46% |
| Ozone, land-system, nitrogen | < 0.11% |

Climate ranges from 28.2% to 65.5% across the combined valuation, input-origin and population scenarios.

The Status Quo prototype (Ehrenstein et al. 2020) covers 5 indicators. Its climate result is 26.76%.

## Run (from the repository root)

```sh
.venv/bin/python 04_Planetary_Boundaries/lcia/PB_LCIA.py --source 02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx
.venv/bin/python -B 04_Planetary_Boundaries/lcia/annual_impacts.py
.venv/bin/python -B 04_Planetary_Boundaries/tools/finalise_allocation.py
.venv/bin/python -B -m unittest discover -s 04_Planetary_Boundaries/tests -v
```

- Get the budgets from `pb_allocation.budget_vector()` or `results_allocation_final/milp_budgets.json`. They do not depend on the impacts.
- The method is described in [METHODOLOGY.md](METHODOLOGY.md). Its worked numbers use the archived impacts; see the note at its top.
