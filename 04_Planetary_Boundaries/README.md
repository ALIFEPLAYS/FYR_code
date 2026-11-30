# mAb planetary-boundary assessment

This module characterises PB impacts and downscales the global safe operating space (SOS) into budgets for the UK mAb network. The joint MILP in `05_Joint_MILP/planetary_boundaries` uses these results.

| Folder or file | Contents | Status |
|---|---|---|
| [`joint_milp_lcia/`](joint_milp_lcia/README.md) | Alfie's PB-LCIA used by the joint MILP: `PB_LCIA.py` and the per-unit factor workbook `PB_LCIA_perkg.xlsx`, plus a diesel variant. Also holds the earlier budget workbook `FYR_Economic_Allocation.xlsx`. Vintage: ALIFEPLAYS/FYR_code `ced7c66`. | **Current, joint MILP input** |
| [`lcia/`](lcia/README.md) | Standalone PBAESA characterisation of the master LCA routes, from ALIFEPLAYS/FYR_code `8ee8be5` and run on 24 Nov 2026. `lcia/results/annual_impacts.csv` scores the saved decisions in `lcia/milp_decisions/`. | Current, standalone assessment |
| `pb_allocation.py`, `tools/`, `tests/`, `data/` | Code, source data (ONS, World Bank, EXIOBASE terms, allocation factors) and tests for downscaling the SOS | Current |
| `results_gva/` | **GVA downscaling**: total GVA, Hartmann et al. 2026 Eq. 7. Was `results_allocation_final/`. MILP budget vector: `results_gva/milp_budgets.json`. | Current |
| `results_status_quo/` | **Status Quo downscaling prototype**: Ehrenstein et al. 2020 Eq. 2, with the incumbent as the GB "Chemicals nec" sector, five indicators. Produced by `tools/status_quo_allocation.py`. | Prototype |
| `vendor/pbaesa/` | Pinned PBAESA, commit d932921, v0.1.1. It is also installed in `.venv`. | Shared dependency |
| `METHODOLOGY.md` | The allocation method and its worked numbers | Current |

Archived pipelines are in [`06_Archive/04_Planetary_Boundaries`](../06_Archive/04_Planetary_Boundaries/): the earlier `assess.py` characterisation (`lcia_ahmed_20261124`) and the ability-to-pay and total-FCE allocations (`allocation_multimethod_20261124`). The independent v2 replay that used to be in `review_v2_20261129/` is now in `05_Joint_MILP/planetary_boundaries/validation/`.

## Two downscaling methods, kept separate

| Method | This module | Joint MILP v2 (`pb_analysis_v2.py`) |
|---|---|---|
| **GVA** | `results_gva/`: budget = SOS × AF × V_net / x_GB,Chemicals nec, giving AF = 1.97293e-4 and a network share of 0.0084566 (SOS fraction 1.66843e-6) | AF = 1.97e-4 and s = 0.0085, rounded (SOS fraction 1.6745e-6) |
| **Status Quo** | `results_status_quo/`: Ehrenstein incumbent-share prototype, five indicators | B_c = I_c(BAU) / U_c, using the joint model's BAU impacts and the current global transgression levels U_c (nine indicators) |

The two "Status Quo" calculations are **different methods**, so name the method whenever SQ results are quoted. The joint MILP does not read `results_gva/milp_budgets.json`. Its GVA constants are hard-coded in `pb_analysis_v2.py` and give budgets about 0.36% looser. This difference is flagged in `07_MD/Progress.md` and has not been changed.

## Current results: saved two-stage network, 2022 (standalone assessment)

Annual impacts come from the standalone characterisation in `lcia/`. Embedded plastic-recycling, biomass and water-reuse credits are included. The totals are an incomplete subtotal, because 472 of the 2,800 active flows have no PBAESA factor.

| Indicator | Total GVA utilisation |
|---|---:|
| Climate change | 39.53% |
| Ocean acidification | 12.63% |
| Aerosol loading | 11.30% |
| Phosphorus cycle | 7.82% |
| Biosphere integrity | 4.80% |
| Freshwater use | 1.46% |
| Ozone, land-system, nitrogen | < 0.11% |

Climate utilisation ranges from 28.2% to 65.5% across the combined valuation, input-origin and population scenarios. The Status Quo prototype gives a climate result of 26.76%.

## Run (from the repository root)

```sh
.venv/bin/python 04_Planetary_Boundaries/lcia/PB_LCIA.py --source 02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx
.venv/bin/python -B 04_Planetary_Boundaries/lcia/annual_impacts.py
.venv/bin/python -B 04_Planetary_Boundaries/tools/finalise_allocation.py      # writes results_gva/
.venv/bin/python -B 04_Planetary_Boundaries/tools/status_quo_allocation.py    # writes results_status_quo/
.venv/bin/python -B -m unittest discover -s 04_Planetary_Boundaries/tests -v
```

- Get the GVA budgets from `pb_allocation.budget_vector()` or `results_gva/milp_budgets.json`. They do not depend on the impacts.
- [METHODOLOGY.md](METHODOLOGY.md) describes the method. Its worked numbers use the archived impacts; see the note at its top.
- The two `PB_LCIA.py` runs need the licensed ecoinvent 3.12 Brightway project and were not rerun during the 30 Nov 2026 cleanup.
