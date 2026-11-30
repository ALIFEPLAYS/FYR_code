# PB characterisation (Alfie's code — current)

PBAESA characterisation of every route in the master LCA workbook, per optimisation unit.
This replaces the archived pipeline in [`06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/`](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/README.md).

## Source

Adapted with a local default input path from [ALIFEPLAYS/FYR_code](https://github.com/ALIFEPLAYS/FYR_code), `origin/main` at
`8ee8be5` (17 Nov 2026, folder `2a_PB-LCA /`). Every PB branch carries the same versions of these files.
Keep local changes limited to path wiring. The source blobs below identify the upstream versions.

| File | Git blob | Role |
|---|---|---|
| `PB_LCIA.py` | 6689ffa | Main script: per-unit PB factors for all master routes |
| `LLDPE-example.py` | c14e7f9 | Upstream `hh.py`: PB method setup (`prepare_pb_project`) + 1 kg LLDPE landfill example |
| `upstream_outputs/PB_LCIA_perkg.xlsx` | e367c07 | Alfie's own run, from a different master workbook (SHA b8af1d…). Reference only. |
| `upstream_outputs/LLDPEtest.xlsx` | 77db420 | Alfie's LLDPE example output |
| `hh.py` | local | Shim only. Upstream renamed `hh.py` but `PB_LCIA.py` still imports `hh`. |
| `PB_LCIA_perkg.xlsx` | local | **Current factors**: `PB_LCIA.py` run on 24 Nov 2026 against our master workbook (SHA 7700c3…). Log: `run_20261124.log` |
| `annual_impacts.py` | local | Factors × saved MILP decisions → `results/annual_impacts.csv`, using the accounting of Alfie's `jointmodel_MILP` PB reporting |
| `milp_decisions/` | pinned | `site_decisions.csv`, `polymer_routing.csv` and `comparison.csv` from the carbon-valuation joint benchmark (`06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/results`). Copied 30 Nov 2026 so that this active pipeline does not read the archive. SHA-256 hashes match `results/provenance.json`. |

## Method

- Factors: pbaesa 0.1.1, `Characterization factors_for_eco3101.xlsx` (SHA256 0a6449ae…). This is the same file as `../vendor/pbaesa` (commit d932921).
- Matching: `pbaesa.create_pbaesa_methods`, which matches by **flow UUID only**. Every factor code must exist in the ecoinvent 3.12 biosphere. Name differences are only listed for review (11 in Alfie's run). Compartment and unit are not checked.
- Nitrogen: pbaesa `N_supply` additions, made in a copied project only.
- Methods are registered in a **copy** of the source Brightway project, named `<project>__lldpe_pb`. The source project is not modified.
- Activity demands are recovered from the master workbook's GWP stage factors and cross-checked against fossil-resource factors. The GWP-only SUT fabrication adder is excluded.

## Run (from the repository root)

```sh
.venv/bin/python 04_Planetary_Boundaries/lcia/PB_LCIA.py \
  --source 02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx
```

The default source is the master workbook under `02_LCA/outputs`. Use `--source` for an explicit override.

Then build the annual network impacts:

```sh
.venv/bin/python -B 04_Planetary_Boundaries/lcia/annual_impacts.py
```

Prerequisites, installed in `.venv` on 24 Nov 2026:
- pbaesa 0.1.1 from `04_Planetary_Boundaries/vendor/pbaesa`, as a regular, non-editable install. The script finds the factor file through package metadata.
- `pymrio`, which `import pbaesa` needs.

The first run creates the Brightway project `bw_ecoinvent_3_12_cutoff__lldpe_pb` (about 1.9 GB), a copy of the source project.

## Results (`results/`)

`annual_impacts.csv` uses the same schema as the archived `results_final/annual_impacts.csv`. It also writes `annual_contributions.csv`,
`comparison_vs_archived.csv` and `provenance.json`.

The new impacts are 46–75% of the archived values (climate 0.61×). The characterisation itself agrees: shared routes such as
electricity, WFI and steam match the archived numbers to about 1e-16. The gap comes from accounting and scope:
- **Plastic recycling credits are kept inside the routes,** as in Alfie's MILP. The archived "attributed" total excluded them. For two-stage climate: 3.52e-7 versus 6.54e-7 W/m².
- **Not included here:** NaCl, acetic acid, NaOH and phosphoric acid, which the archived pipeline added (4.3e-8 W/m²), and the archived conditional partial-fabrication addition (about 7.8e-8 W/m²).

## Unmatched flows

`unmatched_flows.py` lists the active biosphere flows without a PB factor and writes `results/unmatched_flows.csv`.
"Active" means flows in the supply chains of the 28 ecoinvent activities behind the 34 routes.
- **Totals:** 2,800 active flows; 2,328 have a factor (an explicit zero counts); **472 have none.** The archived pipeline left 474 unmatched; it also included the four added chemicals.
- **Largest by mass:** silicon dioxide (resource), isobutane (air), tert-butanol (air), N (soil), ethyl benzene (water), styrene (water).
- **Nitrogen** is characterised only through pbaesa's single `N_supply` flow, so every other flow is outside that method by design.

## Used by the allocation

`../pb_allocation.py` reads `results/annual_impacts.csv` (SHA256 4105bad8…), as do the status-quo prototype and `../tools/audit_from_raw.py`. The archived pipeline's impacts are in `../archive/lcia_ahmed_20261124/results_final/`.
