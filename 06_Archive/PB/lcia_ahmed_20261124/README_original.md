# mAb planetary-boundary assessment

**Final allocation methods (consolidated with Astra's audit), 19 November 2026:** read [METHODOLOGY.md](METHODOLOGY.md) (also in `09_Documentation/02_Analysis_Reports/PB allocation methods final.md`). Primary: total GVA, climate 64.90% (crossed scenarios 39.5–108.2%), ready as a fixed MILP budget. Alternative: ability to pay, climate 153.46% (70.4–1,773%), a producer-region ethical scenario. Supporting: total FCE (Oosterhoff equations) 29.42%. Budgets: `pb_allocation.budget_vector("total_gva" | "ability_to_pay")` or `results_allocation_final/milp_budgets.json`. Run `.venv/bin/python -B 07_PB/tools/finalise_allocation.py`. Shared as `2b_PB_Allocation/` on [`feature/final-pb-allocation`](https://github.com/ALIFEPLAYS/FYR_code/tree/feature/final-pb-allocation).

**Factor correction, 19 November 2026:** the published Hartmann total-GVA factors contain a PBAESA broadcasting error. Read [PB alternative allocation principles](../09_Documentation/02_Analysis_Reports/PB%20alternative%20allocation%20principles.md). Corrected primary (Eq. 7 total GVA × output share at cost): climate 64.9%. Run `.venv/bin/python -B 07_PB/tools/alternative_allocations.py`.

**Allocation review, 19 November 2026:** read [PB allocation methodology review](../09_Documentation/02_Analysis_Reports/PB%20allocation%20methodology%20review.md). It retires the illustrative 0.1% share and the network-GVA-share scenarios, adopts total GVA × output share valued at the SuperPro unit cost as the primary method (reported with total FCE), and keeps $200/g as an unsourced price scenario. Run `.venv/bin/python -B 07_PB/tools/allocation_review.py`; results are in `results_allocation_review/`. `results_final/` is unchanged.

**Consolidated review, 19 November 2026:** read [PB final assessment](../09_Documentation/02_Analysis_Reports/PB%20final%20assessment.md). Run `.venv/bin/python -B 07_PB/tools/finalise_assessment.py` from the repository root to regenerate `results_final/` from the saved 16 November research revision. It compares all four published allocation principles, the historical illustrative 0.1% share, and later conditional economic allocations. Verified network entitlement remains unavailable. Neither saved optimised case is an unoptimised physical baseline.

The sections below describe the earlier 11 November assessment. Its economic input file still intentionally has blanks; the later conditional scenarios are separate evidence and do not make those inputs verified. `results_final` replays saved arithmetic, not a fresh LCA. The folder cleanup changed the two default workbook path strings in shared LCA settings and moved two diagnostic helpers; old source fingerprints and factor caches therefore require review or regeneration before reuse. Historical provenance files are preserved.

**Current entry point: `assess.py`.** This is a standalone, evidence-constrained
assessment of the saved mAb network, not a MILP modification. Original screening
outputs remain in `results/`; improved outputs are written to `results_v2/`.
The legacy `run.py` and its [documentation](docs/SCREENING_V1.md) are retained.

Read [sources, corrections and remaining limitations](SOURCES_AND_CORRECTIONS.md)
before interpreting an impact-to-budget ratio. Unresolved factors and inventories
mean all current footprints remain **incomplete screening estimates**.

## Reproduce from the repository root

```sh
.venv/bin/python 07_PB/prepare.py
.venv/bin/python 07_PB/assess.py --allow-incomplete
.venv/bin/python -m unittest discover -s 07_PB/tests -v
.venv/bin/python 07_PB/tools/audit_waste.py
.venv/bin/python 07_PB/tools/summarise.py
```

Preparation makes a private Brightway snapshot under `07_PB/.runtime/`; it needs
the existing licensed ecoinvent 3.12 project. It never imports the live database.
The assessment writes only to this snapshot and `07_PB`. No MILP is solved or
edited. Hashes of the original database files are checked after calculation.
Close other Brightway writers while preparing or checking the snapshot.

Requirements: the existing project virtual environment, processed SuperPro
workbooks and CSVs in `01_SuperPro`, LCA source in `02_LCA`, and the saved site and
polymer decisions in `05_Joint_MILP/results`. The local source databases and
licensed LCA exports are **not** included in Git. The pinned environment is in
`requirements.lock.txt`. No packages are installed or upgraded by this module.
The published CF/allocation workbooks and downloaded ONS workbook must be present.
`validation.json` records hashes of the calculation inputs and source code.

`--reuse-factors` reuses unit coefficients only when the recorded fingerprint
matches. A stale cache fails visibly. Omit `--allow-incomplete` to run strict
mode: it intentionally exits unsuccessfully while scientific gaps remain. That
failure is a completeness safeguard, not a successful sustainability assessment.

The ordinary test suite includes 18 tests using synthetic/unlicensed fixtures and
five local integration tests. Integration tests explicitly skip when the existing
licensed LCA output workbook is absent. A full run additionally compares six
material activities × nine indicators against fresh independent LCA solves, with
relative tolerance 1e-6 and absolute tolerance 1e-25. This verifies arithmetic,
not foreground representativeness or complete CF coverage.

## What changed

- Eight chemical-name aliases are checked against CAS, UUID, compartments and
  units, restoring published factors without editing them or guessing new ones.
- Acetic acid, sodium hydroxide and phosphoric acid are added from the existing
  overall component inventory. Sodium chloride remains included. Supply-grade
  limitations are explicit. Liquid nitrogen/oxygen supply is a separate scenario.
- Annual site/polymer/electricity scaling is checked. Source mass discrepancies,
  three unmapped consumables, and TPE/EVOH proxy contributions are exposed.
- Diagnostic methods track selected unresolved elementary flows through annual
  selected routes. They are never used as PB factors or mixed into PB totals.
- Accounting checks reject missing indicator coverage, nonfinite factors,
  invalid physical quantities, duplicate sites and polymer mass imbalances.
- ONS 2022 UK pharmaceutical turnover and aGVA are extracted reproducibly.
  Unsupported default network allocation shares have been removed.
- Separate scenarios cover external credits, liquid industrial gases, cooling
  temperature difference and assembly mass normalisation.

## Main output files in `results_v2/`

| File | Meaning |
|---|---|
| `RESULTS_REVIEW.md` | Readable nine-indicator comparison and limitations |
| `network_results.csv` | Impacts, sector budgets, conditional network budgets/ratios and required shares |
| `sector_budgets.csv` | Published GB Chemicals nec budgets under four allocation principles |
| `comparison_original.csv` | Changes from the archived screening; old 0.1% ratio is comparison only |
| `inventory_sensitivities.csv` | Explicit physical scenarios, not confidence intervals |
| `mapping_correction_impacts.csv` | Contribution restored by verified chemical aliases |
| `priority_unresolved_annual_inventory.csv` | Selected unresolved annual elementary-flow amounts; not impact scores |
| `active_unmatched_flows.csv`, `unresolved_triage.csv` | Unresolved-flow scope and next mapping work |
| `annual_scaling_validation.csv`, `foreground_validation.json` | Passed arithmetic checks and failed/uncertain source assumptions |
| `inventory_gaps.csv` | Remaining missing inventory and model scope |
| `validation.json`, `numerical_validation.json` | Provenance, source database checks and independent numerical results |
| `private/` | Local licensed-data derivatives; never commit |

## Budget inputs and interpretation

`data/economic_allocation.json` deliberately contains missing values. The verified
ONS pharmaceutical turnover does not establish the EXIOBASE Chemicals nec
concordance or network turnover. Until those are sourced consistently, network
budgets, ratios and exceedance flags are **blank, not zero**. Published sector
budgets and the required sector share are still reported.

For reviewed, matching inputs, set `status` to `verified_inputs`, provide all three
economic values, their sources, scope/year/currency/basis and a concordance source.
This flag records a human-reviewed input declaration; it is not an automatic
verification of the underlying evidence. The model validates positive nested
values and computes the two economic shares. Total FCE and total GVA remain
separate allocation scenarios. A ratio below one, even after filling these
inputs, does not establish sustainability while inventory/CF gaps remain.

## Small arithmetic example

`example.py` retains the explicitly hypothetical teaching example. If a global
allowance is 100 units/year, a published sector factor is 0.02 and a **verified**
economic network share is 0.10, its budget is 0.2 units/year. An impact of 0.3 gives
a ratio of 1.5. These numbers demonstrate arithmetic only and are not mAb data.

The implemented formula, matching rules and evidence are documented in
[SOURCES_AND_CORRECTIONS.md](SOURCES_AND_CORRECTIONS.md). Nine PBAESA indicators
are supported; this is not complete coverage of all nine planetary-boundary domains.
