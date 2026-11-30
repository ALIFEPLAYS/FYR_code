# Cost-only joint MILP (integrated economic benchmark)

This folder was `without_LCA/` in ALIFEPLAYS/FYR_code. It holds the integrated supply-chain and IS cost-minimisation model. Every PB run imports this model, so it is the shared implementation.

| File | Role | Status |
|---|---|---|
| `testjoint_PB.py` | Joint model: inputs, Pyomo formulation, GAMS export and solve, and the post-solve PB impact calculation | Active (shared model) |
| `run_cost_only.py` | Launches `testjoint_PB.main()`. Renamed from `run_without_lca.py`. | Active |
| `joint_PB_BAU.py` | BAU scenario: the same model, with all plastic sent to landfill by diesel HGV, grid electricity, no water reuse and biomass sent to AD gas supply | Active (imported by the PB analyses) |
| `superpro_pb_inventory.py` | Extracts per-batch PB quantities from the SuperPro reports | Active |
| `requirements.txt` | Extra packages, including legacy Excel support | Active |
| `results_BAU/` | Saved BAU outputs from the v1 model (ALIFEPLAYS/FYR_code `180d9c2`). The v1 PB runner compares against them by folder name, so the name is kept. | Saved results |
| `testjoint.py` | Alfie's original model without PB reporting. No active script imports it. | **Review** (see below) |

## Objective and PB scope (verified 30 November 2026)

The objective is to minimise:

`total_cost_gbp + shortage_penalty_gbp + tiebreak_penalty_gbp`

- `total_cost_gbp` is the supply-chain cost (2019 USD converted to 2026 GBP) minus the embedded manufacturing electricity charge, plus the IS operating and investment cost.
- `shortage_penalty_gbp` is 1e12 × the unmet-demand slack. The PB analyses fix the slack at zero.
- `tiebreak_penalty_gbp` is £1e-4 per kWh of grid electricity, a solver-only term. It selects wind when wind and grid have the same price, and is excluded from every reported cost. It is neither an environmental objective nor a PB term.

The cost-only model has no PB objective terms or PB constraints. `calculate_planetary_boundary_impacts` runs after the solve and only writes reporting files. PB constraints are added only by the scripts in `../planetary_boundaries`. The reporting note states which case applies: `Reporting only: no PB objective terms…` or `Status quo PB limits applied…`.

## Run

Run from the repository root with the project environment. GAMS with CPLEX is required. Set `IS_GAMS_SOLVER` or `--gams-executable` if needed.

```sh
.venv/bin/python -B 05_Joint_MILP/cost_only/run_cost_only.py --help
.venv/bin/python -B 05_Joint_MILP/cost_only/run_cost_only.py --export-only --output-dir /tmp/cost_only   # build and export only
.venv/bin/python -B 05_Joint_MILP/cost_only/run_cost_only.py --output-dir /tmp/cost_only                 # solve and report
.venv/bin/python -B 05_Joint_MILP/cost_only/joint_PB_BAU.py --output-dir /tmp/bau                        # BAU scenario
```

Results default to `cost_only/results/`, which is gitignored. Use `--output-dir` for sensitivity runs. Input locations are listed in the [joint MILP README](../README.md#inputs).

The cost-only benchmark used in the report is the v2 cost-only run: Z0 = £479,752,294.02/yr at every wind premium p, saved in `../planetary_boundaries/results/v2/`. It is solved through `pb_analysis_v2.py`, which fixes unmet-demand slack at zero and adds the same valid line-capacity strengthening as the BAU model.

## Planetary-boundary calculation (reporting)

After solving, the model multiplies annual site batches by per-batch quantities taken from the SuperPro SR, EIR, ICR, IDR and EMS reports in `01_SuperPro/rawSP_reports/`. It combines these with the solved route quantities and the nine per-unit factors in `04_Planetary_Boundaries/joint_milp_lcia/PB_LCIA_perkg.xlsx`.

- `joint_planetary_boundary_batch_inventory.csv` lists each supplemental factor key, its source cell, the scored quantity, the unit and the assumption.
- `joint_planetary_boundary_contributions.csv` gives annual impacts by site and pathway. `joint_planetary_boundary_impacts.csv` gives network totals and fractions of the workbook budgets.
- Default assumptions:
  - active ingredients are counted once;
  - P-11 cleaning effluent is taken at 1,000 kg/m³;
  - wastewater receives average treatment with no reuse credit;
  - P-27 cooling is estimated from the enthalpy drop;
  - vent CO₂ is non-fossil;
  - plastic-waste transport is counted as round trips. Diesel HGVs use the per-vehicle-km factor. Battery-electric HGVs use a proxy of 1.8 kWh per vehicle-km of onshore-wind electricity.
- `--pb-quantity-inputs file.json` supplies measured per-batch quantities for unresolved components.

## Known issues (pre-existing, not changed by the cleanup)

- **Post-solve validation in the standalone run.** In the committed v2 state, the standalone `run_cost_only.py` solve stops in `validate_solution` with a maximum violation of 9.857. This is solver noise on large cost coefficients. The same error occurred before and after the cleanup. The v2 analyses use their own solve wrapper and are unaffected. The pending v3 branch and the uncommitted edits in the archived v2 worktree each contain a different tolerance fix. Choose one deliberately; do not apply one silently.
- **PB reporting source-SHA check.** The "Source SHA256" recorded in `PB_LCIA_perkg.xlsx` refers to a differently saved copy of the route workbook. Callers that keep `verify_source_sha=True` therefore stop at the PB reporting step. These are the v1 PB runner and `planetary_boundaries/models`. The v2 analysis instead reconciles the per-batch quantities against the workbook's "Fixed choice impacts" sheet and passes `verify_source_sha=False`.
- **`testjoint.py`** is the committed original from `ced7c66`. It has no PB reporting and no wind-premium parameter. The archived v2 worktree (`06_Archive/Collaboration_v2`) holds further **uncommitted** edits to this file and to `run_without_lca.py`: a grid tie-break, line counting through `M_*`, relative-tolerance validation and a `results_cian_fixed/` run. They were not copied here. Review them with their author before adopting them.
