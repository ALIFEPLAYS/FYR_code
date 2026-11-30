# Current progress and validation

Updated 30 November 2026, after the final-report cleanup on branch `cleanup/final-report-structure`. The pre-cleanup state is tagged `pre-cleanup-20261130` (`5c682a9`).

## Active models and scenarios

| Area | Entry point | Scenarios and analyses |
|---|---|---|
| SuperPro extraction | `01_SuperPro/notebooks/*.ipynb` | Stream, output, manufacturing-input and cost extraction |
| LCA | `02_LCA/run_lca_pipeline.py` | Route factors for manufacturing, utilities, plastics, wastewater and biomass |
| Sequential supply chain | `03_Sequential_Modelling/supply_chain/mAb_SupplyChain_v1.py` | 328/328/205 allocation |
| Sequential IS | `03_Sequential_Modelling/industrial_symbiosis/code/` | Central and BAU cases; routing comparison; ε-constraint Pareto; OAT; Sobol/QMC stochastic; policy scenarios |
| Prospective electricity | `02_LCA/electricity/code/` | 2026–2050 grid and price pathways and polymer-value stresses |
| PB downscaling | `04_Planetary_Boundaries/` | Total GVA (`results_gva`), Status Quo prototype (`results_status_quo`), standalone annual impacts |
| Joint MILP, cost only | `05_Joint_MILP/cost_only/run_cost_only.py`, `joint_PB_BAU.py` | Integrated cost benchmark and BAU |
| Joint MILP with PB | `05_Joint_MILP/planetary_boundaries/pb_analysis_v2/pb_analysis_v2.py` | GVA and SQ budgets; cost-only at p = 0–0.25; Method A ε-sweeps; Method B peak transgression |
| Joint MILP with PB, v1 (saved results) | `05_Joint_MILP/planetary_boundaries/pb_analysis_v1/` | Single-category minimisation, SOS-constrained runs and cap sweeps, minimum and peak transgression |

## Validation of the cleanup

Before-and-after comparison. The joint-model baseline was a clean export of the committed v2 state (ALIFEPLAYS/FYR_code `ced7c66`). The other baselines ran in a scratch copy of the pre-cleanup tree. Full hashes are in [Validation.json](Validation.json).

| Check | Result |
|---|---|
| Joint cost-only model, exported GAMS formulation | Byte-identical (`be95cb4e…`) |
| Joint inputs resolved from canonical modules | Hashes identical to the v2 run inputs, except `SR.xls`. Its bytes differ, but the extracted PB batch inventory is identical (`e0a166b2…`). |
| Seven GAMS/CPLEX re-solves: BAU; cost-only at p = 0 and 0.05; tightest Method A for GVA and SQ; Method B stage 1 (GVA) and stage 2 (SQ) | Exactly equal before and after, with zero difference from the saved `runs_v2.json` costs and impacts. Example: cost-only Z0 = £479,752,294.02/yr. |
| `pb_analysis_v2.py --report` | All 16 sheets equal to the saved `results_v2.xlsx` |
| BAU and cost-only command-line runs | Solution, model and all result CSVs byte-identical. Only solver timing and log files differ. |
| Sequential supply chain (HiGHS) | Output CSV byte-identical |
| Sequential IS master and routing (SciPy HiGHS) | All 19 result CSVs byte-identical |
| PB standalone annual impacts | Byte-identical, `4105bad8…`, matching the recorded hash |
| PB allocation tests | 30 of 30 pass |
| LCA `--validate-inputs` | Pass: 873.168 kg SUT polymer per batch, 3 unmapped SUT rows |
| Electricity validators | `validate_results` and `validate_roadmap` pass on the saved outputs. All rewired input paths resolve. |
| `run_all.py --dry-run` | Pass. Differs only by the renamed `supply_chain` path. |
| Static checks | 84 active Python files parse. No broken symlinks. No active code uses a removed alias. All relative Markdown links resolve except 1, in Alfie's flow-gap note, which points at a generated `results/` file. |

**Not run:**
- SuperPro notebook re-execution.
- Brightway LCA and PB-LCIA rebuilds, which need the licensed ecoinvent 3.12 project.
- The full v2 PB re-solve (several hundred solves).
- The long IS analyses: ε, OAT, Sobol and scenarios.
- The electricity transition re-solves.
- The v1 PB runners, which are blocked by a pre-existing check (see below).

## Issues requiring manual review

1. **PB source-SHA check blocks the v1 PB runner and `planetary_boundaries/models`.** The v2 factor workbook records the SHA of a differently saved route workbook. v2 bypasses the check by reconciling quantities instead. Decide whether to regenerate the workbook note or pass `verify_source_sha=False` in v1. This is pre-existing and unchanged.
2. **The v1 single-category results use the earlier hybrid budgets and the pre-transport model.** If individual-category optimisation is reported under the v2 GVA and SQ budgets, it must be re-run after item 1 is resolved.
3. **The standalone cost-only run fails post-solve validation** with a maximum violation of 9.857, both before and after the cleanup. Two different tolerance fixes exist: the pending v3 branch, and uncommitted edits in `06_Archive/Collaboration_v2`. Choose one deliberately.
4. **Uncommitted work in `06_Archive/Collaboration_v2`.** It contains edits to `testjoint.py` and `run_without_lca.py`, plus `results_cian_fixed/` and `itemised_costs_regenerated_20261123.csv`. These were left untouched. Commit them to the collaboration repository or discard them.
5. **`05_Joint_MILP/cost_only/testjoint.py`** is Alfie's original model without PB reporting, and nothing imports it. It is retained but flagged; archive it if the team agrees.
6. **Unresolved HGV and recycling-residue corrections.** They are kept apart in `05_Joint_MILP/hgv_recycling_corrections_pending/`, a worktree on `pb-v3-hgv-recycling` that is clean and at `c49b8a2`. They are under review in ALIFEPLAYS/FYR_code PR #1. Active results do not include them.
7. **Two different "Status Quo" methods.** One is the joint-model SQ, I_BAU/U_c over 9 indicators. The other is the `04` Ehrenstein prototype over 5 indicators. Name the method whenever SQ is quoted. The `04` prototype is incomplete for the other four indicators. That gap is flagged; no method was invented to fill it.
8. **Rounded GVA factors in v2.** AF·s = 1.6745e-6, against the final `04` total-GVA value of 1.6684e-6, so the v2 GVA budgets are about 0.36% looser.
9. **The standalone PB annual impacts in `04/lcia` score the archived carbon-valuation joint plan**, pinned in `lcia/milp_decisions/`, not the cost-only or PB designs. Confirm whether the report uses this assessment.
10. **Sequential-versus-joint comparison.** The only automated two-stage-versus-joint comparison (£1,700/yr saving, 861 batches) belongs to the archived carbon-valuation model. The cost-only framework has no equivalent script. Confirm which comparison the report quotes.
11. **The cost-only objective includes a £1e-4/kWh grid tie-break.** It is a solver-only term, excluded from reported costs. It is not environmental, but it does decide between wind and grid when their prices are equal (p = 0).
12. **`SR.xls` has a local modification** made before the cleanup. Its bytes differ from commit `f27b4cf`. Confirm whether it is intended.
13. **Electricity module.** It is kept active because `run_all.py` includes it. Confirm its role in the final report.
14. **Old path labels inside generated outputs.** These appear in `pb_analysis_v1/BAU/workbook.mjs` and in the strings written by `04/tools/finalise_allocation.py` and `pb_allocation.py`. They were left so that output bytes do not change.
15. **Historical documents keep old folder names in their prose.** This applies to `pb_reviews/`, `research_notes/`, `08_Reports/analysis_reports/` and `development_history/`. Their links were repaired. `pb_reviews/README.md` maps the names.
16. **Environment.** The GAMS shell-interface preflight in the IS master MILP fails on this machine with "No solver specified". The SciPy HiGHS backend, which is the `run_all.py` default, works. The optional historical file `industrial_symbiosis_optimisation_results_20260723` read by `run_transition.py` is absent, as it was before the cleanup.
17. **Housekeeping.** `01_SuperPro/data/processed/~$SP_master_dataset.xlsx` is an Excel lock file (gitignored), so the workbook may be open. The saved notebook outputs contain the original author's absolute local paths.

## Known modelling gaps (unchanged)

- PB inventory coverage: 472 of 2,800 active flows have no PBAESA factor. Provisional proxies are used: AD for the external-steam biomass route, and wind traction electricity for battery-electric HGVs.
- The LCA has three unmapped SUT rows.
- The upstream product freight has no emissions factor.
