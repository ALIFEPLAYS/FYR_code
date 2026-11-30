# Archived: Ahmed's PB characterisation / assessment pipeline (to 24 Nov 2026)

Superseded by Alfie's characterisation code in [`../../lcia/`](../../lcia/README.md). This archive is kept
for traceability only. The original module README is [`README_original.md`](README_original.md).

## Contents

- Code: `assess.py` (v2 entry point), `run.py` (v1 screening), `core.py`, `network.py`, `improvements.py`, `prepare.py`, the helpers, `tools/` (`audit_waste`, `summarise`, `finalise_assessment`, `inspect_*`) and their `tests/`.
- Outputs: `results/` (v1), `results_v2/`, `review/` and `data/economic_allocation.json`.
- Docs: `SOURCES_AND_CORRECTIONS.md`, `docs/SCREENING_V1.md`.
- `.runtime/` (git-ignored): a private Brightway snapshot, if one is present locally.

## How it differed from Alfie's code

- Matching used flow UUID **plus** name, compartment, sub-compartment and unit, with 8 CAS-verified synonyms (`core.audit_mapping`, `improvements.improved_mapping`).
- Results: 2,681 of 2,684 factors mapped. The 3 conflicts all have zero factors. 474 active flows were left uncharacterised (`results_v2/active_unmatched_flows.csv`).
- It aggregated saved MILP decisions into annual network impacts.

## Retired 24 Nov 2026

`results_final/` (including `annual_impacts.csv`), `exports/` and `data/climate_inventory_scenarios.json` were moved here once the allocation switched to `../../lcia/results/annual_impacts.csv`. On the two-stage case, the old impacts are 1.3–1.9× Alfie's, mainly because they exclude the plastic recycling credits. See `../../lcia/results/comparison_vs_archived.csv`.

## Running

Not runnable in place. Paths assume the old `07_PB/` root and the legacy top-level folders.
