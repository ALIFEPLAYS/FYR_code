# Current progress and validation

Updated 29 November 2026. The workspace has eight canonical project folders. The earlier path names remain compatibility symlinks. The root launchers and environment remain available.

| Check | Result |
|---|---|
| Mainline supply chain, sequential industrial symbiosis and joint MILP | Ran the existing joint benchmark with HiGHS before and after the migration, using separate temporary output directories. All six numerical CSVs were byte identical. The validation JSON changed only in input path labels and the hash of the path-edited industrial symbiosis script. |
| Mainline LCA entry point | Default SuperPro workbook validation passed. It reproduced 873.168 kg of represented polymers per batch, with three unmapped SUT entries. |
| Mainline runner | Dry run passed with the canonical paths and the original stage order. |
| PB-LCIA and budgets | Replayed annual impacts from the saved factors and decisions. The annual impacts CSV matched byte for byte. The 30 allocation tests passed. |
| Electricity | Saved electricity-result and roadmap validators passed. The prospective electricity runner loaded the relocated model, price and polymer scenario inputs. |
| Collaboration PB runs | The checkout's existing verifier ran eight GAMS/CPLEX solves on the original and corrected scenarios. Four additional solves checked one Status Quo parity Method A point and one Method B stage 2 point per scenario. All 12 runs matched the saved cost and impact or peak checks within the stated tolerances. |
| File preservation | Verified 4,486 files immediately after moving and confirmed all inventory paths remained present. Both collaboration checkouts' scientific files and outputs retain their original hashes. |

The mainline joint solve retained 861 batches, 4,003.65 kg delivered and site batches of 320, 320 and 221. Its annual private cost was £479,755,596.88 and its modelled GWP was 4,628.665637 t CO₂e. The PB collaboration results use a separate formulation and inventory scope. See the [PB review index](README.md#formulations-and-assumptions).

The [validation record](Validation.json) captures the numerical output hashes and selected reference solves.

## Open items

- Fresh SuperPro notebook execution and a full licensed Brightway LCA/LCIA rebuild were not run. The model checks used the supplied processed input and coefficient workbooks.
- Full PB epsilon sweeps, the remaining Method B settings and long stochastic/Pareto workflows were not rerun. Saved results were preserved. Archived scripts and historical provenance were not all executed. Some retain local data dependencies and original paths.
- Existing inventory coverage gaps, provisional proxy choices and the different BAU/Status Quo and GVA budget conventions remain documented in the PB methods and reviews. The layouts retain vintage-specific inputs to support reproducing earlier results.
- Collaboration's nested documentation includes an older README that describes PB implementation as planned. Use the current handoff and correction review linked from [05_Joint_MILP](../05_Joint_MILP/README.md).
