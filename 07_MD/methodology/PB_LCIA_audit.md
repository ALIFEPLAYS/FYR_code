# PB_LCIA process audit â€” 13 November 2026

> Copied on 30 Nov 2026 from ALIFEPLAYS/FYR_code `ced7c66` (`2a_PB-LCIA/`). The text is unchanged. Relative links were updated to this repository: `2a_PB-LCIA/` is now `04_Planetary_Boundaries/joint_milp_lcia/`, `1_SuperPro_Results/` is now `01_SuperPro/`, and `4_Joint_MILP/without_LCA/` is now `05_Joint_MILP/cost_only/`. Generated `results/` files are not kept in the repository.

Scope: the six concerns in the supplied image, assessed against `PB_LCIA.py`, `hh.py`, the upstream LCA pipeline/settings, the stored pbaesa audit, and saved workbook structures/sample rows. This is a code and existing-artifact audit, not a fresh Brightway calculation or an independent scientific validation. No model code or workbooks were changed. Python was not available on PATH and the indicated installed Python location was inaccessible in this session.

**Verdict:** the implementation contains useful numerical consistency checks and explicit exclusions, but it is not yet sufficient to support an absolute network sustainability conclusion. Some concerns belong upstream in inventory construction; network budget allocation belongs downstream of raw LCIA.

## What the process actually does

1. Reads the master route matrix and stage breakdown, checking route identities.
2. Reconstructs each mapped activity's signed demand from its GWP factor and checks it against its fossil-resource factor. It reconstructs the `Other` polymer mixture from represented masses.
3. Excludes the GWP-only SUT fabrication proxy, including its derived endpoint representations.
4. Prepares pbaesa methods in a copied Brightway project and calculates impacts from elementary-flow inventories. It does not convert GWP directly into PB impacts.
5. Checks elementary-flow summation, aggregation of activity scores, and doubling of demands; exports and rereads the result.

The saved `PB_LCIA_perkg.xlsx` contains 34 route records, nine indicators and method notes. Its quantities have mixed native units: the filename must not be interpreted as making every result per kg. Neither alternative routes nor different indicator columns should simply be summed.

## 1. Network allocation factor â€” unresolved downstream requirement

**Evidence:** `PB_LCIA.py:356` explicitly describes no normalisation, allocation or weighting. No network economic valuation, allocation factor, annual activity aggregation or allocated budget is calculated. `../4_Joint_MILP/with_PB/README.md` describes the PB formulation as future work.

**Implication:** lack of allocation does not invalidate raw route characterization, but these factors alone cannot answer whether the network operates within an allocated planetary budget.

**Action:** specify the network boundary, reporting period and allocation principle. If using economic allocation, document sector mapping and consistent valuation bases, years, currencies and price treatment for the numerator and denominator. Aggregate route quantities in their correct units over the same period as the budget. Document the indicator-specific budget definition and calculate network pressure against that budget. Keep the allocation assumption separate from raw characterization factors; assess sensitivity to it.

**Closure evidence:** a reproducible allocation calculation, sourced inputs, dimensionally consistent budget comparison, and allocation sensitivity results. No justified numerical allocation factor can be inferred from this script.

## 2. Environmental-flow mapping â€” incomplete assurance; 474 not established

**Evidence:** `hh.py:78` loads factors labelled for ecoinvent 3.10.1 and matches their identifiers to 3.12. It checks factor-code presence and finite values for the first eight categories, and records name differences. The runtime check does not itself validate every compartment and unit. The separate `audit_pbaesa.py` does compare those metadata.

The stored `../2_LCA/outputs/pbaesa_audit.json` reports 2,684 matched factor rows, zero missing factor codes, 11 metadata-review rows and 7,166 biosphere flows without a bundled factor row. These are database-level counts, not counts of active flows in the 34 routes. They do not establish the magnitude of omitted impacts.

`PB_LCIA.py` exports only impacts and notes. Unlike `hh.calculate_inventory`, it does not export per-route missing-factor coverage or the individual metadata-review records. The separate landfill workbook is not a substitute for a coverage audit of all routes. **The image's specific 474-active-flow figure was not reproduced or verified by this audit.**

**Action:** produce route-by-indicator coverage records with flow identity, quantity, unit and compartment, distinguishing explicit zero factors, absent factors and genuine semantic mismatches. Review gross burdens and credits separately so net cancellation does not hide flows. Define an activity threshold and show its sensitivity. Resolve the 11 metadata differences individually. Inspect nitrogen coverage separately because the package adds synthetic nitrogen exchanges; the bundled factor-table audit does not certify that pathway. Novel entities are explicitly unimplemented, not zero impact.

**Closure evidence:** a reproducible active-flow count for this route set and a disposition for each relevant unmatched flow. Do not combine quantities with different units into a single coverage percentage or equate count coverage with impact coverage.

## 3. Inventory completeness â€” confirmed gaps

**Evidence:** `PB_LCIA.py:208` omits the SUT manufacturing proxy because it has no elementary-flow inventory. The upstream settings describe that proxy as covering supplier transport, cleanroom assembly and gamma sterilisation. Those activities therefore have no explicit replacement inventory in these PB totals.

`sut_inventory.py:300` permits unmatched SUT items to be excluded, and the configured policy is `exclude`; the LCA README reports three unmapped rows. `manufacturing_lca.py:136` selects WFI and specified utilities, explicitly excluding other utility rows such as CaCl2 brine. Keeping costs in a cost analysis does not map those purchases into environmental inventories. The inspected pipeline does not establish comprehensive foreground coverage for media, chemicals, gases, transport and equipment.

**Action:** reconcile the complete source inventory to a register of included, excluded and unresolved inputs, with quantities and reasons. Resolve unmapped SUT items. Obtain physical supplier-stage inventories for the excluded fabrication activities. Check whether omitted foreground inputs are genuinely covered by any selected background dataset before adding them.

**Closure evidence:** every source input has an explicit treatment, and material exclusions have a quantified screening assessment. Replace or qualify â€œAll source stages representedâ€: this label means all exported stages, not a complete process inventory.

## 4. Material quantities and proxies â€” partially controlled, not validated

**Evidence:** `plastics_lca.py:297` represents TPE by flexible TDI-based polyurethane foam; line 309 represents EVOH by ethylene vinyl acetate. `PB_LCIA.py:166` carries those choices into the mass-weighted `Other` mixture. Matching GWP and fossil scores confirms reconstruction of the selected proxies, not their representativeness.

`sut_inventory.py:118` retains quantity adjustments and reconciliation fields. The configured tubing-to-assembly ratio is 1.0, bioreactor defect rate 0.11 and mixing-bag defect rate 0.02. The defect multiplier is `1 + defect_rate` (line 190). That is an uplift convention; if the input instead denotes the fraction of purchased items rejected, procurement per successful item requires `1 / (1 - defect_rate)`. The intended definition needs checking before changing it.

**Action:** reconcile source assembly mass, subcomponents, tubing adjustments and polymer composition to measured or supplier quantities. Validate the meaning of defect rates. Establish more representative TPE/EVOH inventories or bracket the proxy choices. Vary the `Other` mixture as well as total masses.

**Closure evidence:** traceable per-batch mass balances and sensitivity results showing whether material uncertainty changes route rankings or budget conclusions.

## 5. System boundaries and double counting â€” material risk, not a proven duplicate

**Evidence:** upstream plastic routes include production, treatment, cleaning and explicit avoided-material/energy credits (`plastics_lca.py:1418`). Biomass routes include gas and fertiliser credits. The PB script preserves these signed demands. Upstream code contains useful protections, including warnings against separately routing residual disposal already represented in a recycling factor and retaining embedded recycling services in the background inventory.

However, agreement with the master workbook cannot establish whether a selected treatment dataset already contains a service or credit that the foreground adds again. This audit did not inspect the actual selected activities' complete exchanges, so it does not assert that duplication has occurred.

**Action:** build a boundary ledger for each route: foreground utilities, embedded background utilities, residual treatment, recovered products and avoided-product credits. Check actual treatment exchanges and allocation conventions. Verify that site electricity does not already include separately added utilities/autoclaving. Ensure network aggregation counts fixed production once and allocates waste among alternatives rather than summing all alternatives. Check that downstream reuse or energy recovery does not claim a second credit already included in the route factor.

**Closure evidence:** one reconciled route/network example with explicit physical balances and each burden or credit counted once, supported by inspected dataset exchanges and a documented credit convention.

## 6. Scientific validation â€” numerical checks are useful but insufficient

**Evidence:** `Scores.calculate`, `recover_demands` and the main calculation perform finite-value checks, source reconciliation, activity-score aggregation and two-unit scaling. Export values are reread. These are valuable implementation checks. The fossil-resource comparison is a second indicator from the same database, not an independent measurement. The existing `test_hh.py` uses synthetic mocked inventories; it does not establish real-world representativeness of all routes.

**Action:** independently reconstruct selected routes from physical demands, covering a production route, treatment route, recycling/credit route and the mixed `Other` route. Compare against an independently implemented calculation or suitable benchmark. Assess sensitivity to allocation, material quantities/proxies, recovery/substitution rates, autoclave energy and exclusions. Then propagate justified parameter uncertainty and report ranking/budget stability rather than only point estimates.

**Closure evidence:** numerical checks plus independent benchmarks, justified parameter ranges and an uncertainty assessment. This audit did not execute new numerical tests or certify existing scores.

## Additional implementation improvements

- Export signed physical demands directly from the master pipeline and consume them here. Reconstructing demands by dividing scores is avoidable and fails for activities with zero scores in both anchor categories. Keep the existing two-indicator reconciliation as a check.
- Preserve auditable route-stage demands and stage-level PB scores in an accompanying machine-readable output, plus full mapping-review records.
- Strengthen copied-project provenance (`hh.py:106`): current checks compare package/factor provenance and database metadata, but do not hash actual exchange contents or verify stored method factors. They cannot guarantee detection of all source-data or method edits.
- Validate the pending workbook before replacing the existing output (`PB_LCIA.py:300`). Currently the replacement happens before the read-back validation, so a failed verification can leave the previous valid output overwritten.

Recommended sequence: establish route-level mapping coverage and inventory completeness; resolve material and boundary assumptions; validate physical-demand reconstruction and sensitivity; then combine the resulting factors with an explicitly justified network budget allocation. Allocation research can proceed alongside the inventory work.

