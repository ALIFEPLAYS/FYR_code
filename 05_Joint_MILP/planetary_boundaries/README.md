# Joint MILP with planetary-boundary integration

This folder was `with_PB/` in ALIFEPLAYS/FYR_code. Every script here imports the shared model `../cost_only/testjoint_PB.py`, adds PB constraints or objectives, and solves with GAMS/CPLEX.

```text
planetary_boundaries/
  models/              PB-constrained solver variants (were "MILP solvers/")
  inputs/              Status Quo limit workbook used by models/
  pb_analysis_v2/      Current analysis: SQ and GVA budgets, ε-constraint (Method A), peak transgression (Method B)
  pb_analysis_v1/      Earlier analysis: BAU vs cost, single-category minimisation, SOS caps and sweeps (was "PB Analysis/")
  results/v1/, v2/     Saved workbooks, decision CSVs and run records
  figures/v2/          Report figures (PDF and PNG)
  documentation/       Original task briefs for the v1 runs
  validation/          Independent replay of the v2 runs (29 Nov 2026 review)
```

## Current analysis (v2): use for the report

`pb_analysis_v2/pb_analysis_v2.py` defines the budgets, runs every case and writes `results/v2/runs_v2.json`, `results/v2/results_v2.xlsx` and `figures/v2/`. The method, budgets and every number are documented in the [v2 handoff](../../07_MD/pb_reviews/PB_analysis_v2_handoff.md).

| Downscaling | Definition (in `pb_analysis_v2.py`) | Where to find results |
|---|---|---|
| **GVA** | B_c = SOS_c × AF × s, with AF = 1.97e-4 and s = 0.0085 | Sheets `A_GVA_p*`; rows with `method = GVA` in `B_two_stage` and `cost_only_T` |
| **Status Quo (SQ)** | B_c = I_c(BAU, p = 0) / U_c, where U_c is the current global transgression level | Sheets `A_SQ_p*`; rows with `method = SQ` in `B_two_stage` and `cost_only_T` |

Other sheets: `budgets` holds both budget vectors; `BAU_and_cost_only` the reference runs; `cost_breakdown` the annual cost terms; `checks` the automated checks.

The v2 cases cover:
- BAU and cost-only (Z0) at wind premiums p = 0 and p = 0.05;
- cost-only sweeps at p = 0–0.25;
- Method A, ε-constraint: one α for all nine categories, giving cost versus transgression trade-offs;
- Method B, two-stage peak transgression: stage 1 finds the minimum peak P*, and stage 2 finds the minimum cost at that peak;
- wind share and binding category along each sweep, which shows environmental burden shifting.

```sh
.venv/bin/python -B 05_Joint_MILP/planetary_boundaries/pb_analysis_v2/pb_analysis_v2.py --report  # rebuild workbook and figures from runs_v2.json (no solves)
.venv/bin/python -B 05_Joint_MILP/planetary_boundaries/pb_analysis_v2/pb_analysis_v2.py           # full re-solve (several hundred GAMS/CPLEX solves); overwrites results/v2
.venv/bin/python -B 05_Joint_MILP/planetary_boundaries/pb_analysis_v2/resolve_point.py           # re-solve time-limited Method A points
```

## Earlier analysis (v1): single-category and SOS-cap runs

`pb_analysis_v1/BAU/run_analysis.py` builds the 15-sheet workbook `results/v1/BAU_vs_Cost_Minimisation.xlsx` and `results/v1/SOS_cap_sweep_decisions.csv`. With `--bau-wind` it builds the forced-wind variant `PBanalysis_BAUchoosewind*`. The workbook covers BAU, cost minimisation, SOS-constrained runs, SOS cap sweeps, individual minimisation of each of the nine categories, minimum transgression and peak SOS utilisation. `PB reduction to zero/reduction.py` adds the reduction sheet in `BAU_vs_Cost_Minimisation_with_reduction.xlsx`.

- Each per-category runner calls `run_sheet(<folder name>)`, so the folder names, such as `Climate Change` and `SOS cap sweep`, are the workbook sheet keys. **They cannot be renamed** without changing the runner's behaviour.
- The v1 methods are labelled `GVA`, `GVA/SQ` and `SQ`. They use the earlier "GVA share high" budgets from `FYR_Economic_Allocation.xlsx`. Their GVA budgets are 10.7 times looser than the v2 GVA budgets, and v2 drops the hybrid `GVA/SQ` method.
- The saved v1 workbooks were produced by the v1 model (`180d9c2`), before v2 added the waste-transport PB term and the wind-price parameter. They are kept as results of record for the single-category analysis. They cannot be regenerated with the current shared model (see Known issues).

## Models

`models/jointMILP_PBconstrained.py` minimises cost subject to the nine Status Quo limits in `inputs/Planetary_Boundary_impacts.xlsx` (cells D23:D31). `models/JM_PB_Overmin.py` imports it.

## Validation

- **Reorganisation check (30 Nov 2026):** before and after the move, the exported GAMS model was byte-identical, and seven re-solves matched the saved `runs_v2.json` exactly. These were BAU, cost-only at p = 0 and 0.05, the tightest Method A points for GVA and SQ, Method B stage 1 for GVA and Method B stage 2 for SQ. The `--report` rebuild reproduced all 16 sheets of `results_v2.xlsx`.
- **`validation/v2_review_20261129/`** is the earlier independent replay. `experiments/replay_v2.py` imports the original v2 checkout in `06_Archive/Collaboration_v2` read-only and checks it against `protected_sources.json`. The findings are in [PB_v2_checks.md](../../07_MD/pb_reviews/PB_v2_checks.md).

## Known issues (pre-existing)

- **v1 runner cannot be rerun.** `pb_analysis_v1` scripts and `models/` call the PB reporting with its source-SHA check enabled, and the v2 factor workbook fails that check. The `Climate Change` sheet stopped with the same `PB coefficients do not match the physical route workbook` error before and after the cleanup.
- **`models/` was never runnable from its original location.** Its import path pointed to `with_PB/without_LCA`, which did not exist. The cleanup changed that path to `../cost_only`. The script now imports and stops at the SHA check above. It has no saved results to compare against.
- **Old labels in v1 workbooks.** `pb_analysis_v1/BAU/workbook.mjs` writes provenance text naming `4_Joint_MILP/without_LCA` and `2a_PB-LCIA`. These are labels inside generated workbooks and were left unchanged.
- **Two "status quo" definitions.** v2's SQ budgets come from the joint BAU impacts and U_c. The SQ prototype in `04_Planetary_Boundaries/results_status_quo` (Ehrenstein et al. 2020, incumbent-sector share) is a different method covering five indicators. Name the method whenever SQ results are quoted.
- **Rounded GVA factors.** v2's GVA factors are rounded (AF·s = 1.6745e-6). The final total-GVA allocation in `04_Planetary_Boundaries/results_gva/milp_budgets.json` gives 1.6684e-6, so the v2 GVA budgets are about 0.36% looser.
- **Uncorrected transport and recycling inventory.** Battery-electric HGVs are scored with a traction-electricity proxy, and recycling residues are untreated. The corrections are in `../hgv_recycling_corrections_pending/` (branch `pb-v3-hgv-recycling`) and are not applied here.
