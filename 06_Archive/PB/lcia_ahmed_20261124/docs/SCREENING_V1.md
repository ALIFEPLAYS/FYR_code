# Planetary-boundary assessment of the mAb network

This is a standalone **screening** assessment, not a MILP modification or an absolute-sustainability certification. It reuses the existing LCA functions and saved joint/two-stage operating decisions. Every output ratio remains conditional on incomplete flow coverage, foreground coverage and economic allocation.

## Reproduce

From the repository root, using the existing Python environment:

```sh
.venv/bin/python PB/prepare.py
.venv/bin/python PB/run.py --allow-incomplete
.venv/bin/python -m unittest discover -s PB/tests -v
.venv/bin/python PB/example.py
```

The preparation command copies the existing Brightway project into `PB/.runtime/brightway` (about 2 GB), then takes SQLite backups. Close concurrent Brightway edits during preparation. Subsequent commands use `BRIGHTWAY2_DIR` to direct all Brightway writes to that snapshot. The original MILP, environment packages and LCA source files are not edited. Nitrogen setup is executed only in the snapshot. Original database hashes are checked after a completed run.

Omit `--allow-incomplete` for strict mode: it exits unsuccessfully while unresolved inventory/CF gaps remain. Numerical screening outputs are labelled `INCOMPLETE_SCREENING`; they do not silently turn missing factors into validated zero impacts. `--reuse-factors` reuses cached coefficients when recorded inputs match. Delete only the module's `.runtime` directory to prepare a fresh snapshot after intentionally changing the original database.

## Method and provenance

Hartmann et al. (2026), *Allocation and characterisation factors for absolute environmental sustainability assessment*, https://doi.org/10.1038/s41597-026-07797-w . Upstream repository: https://github.com/RWTH-LTT/pbaesa . Vendored, unchanged source commit: `d9329215521feba86005caac65bfa7d0404efb5a` (0.1.1); license included. `data/vendor_manifest.json` records hashes. No network download is needed to run after obtaining the included published workbook and licensed local ecoinvent database.

Actual dataset contents resolve swapped links in the repository README:
- Allocation factors: https://zenodo.org/records/17457702 (2022 factors).
- Characterisation factors: https://zenodo.org/records/20523866 (ecoinvent 3.10.1).

The published CF workbook is used unchanged. The upstream nitrogen method is executed in the snapshot. The exact upstream SOS function is loaded without its optional plotting import. Eight ordinary methods are registered through an audited 3.12 flow adapter, not the upstream blind code-only registration. The allocation workbook header contains a newline absent from the upstream lookup routine; our reader normalises header whitespace and selects its published row directly. It does not recompute or replace the published allocation formula.

Each PB impact is the sum of activity amounts times characterised unit inventories. Annual throughput follows PBAESA's sustained annual-pressure convention. Climate W/m² is not GWP100 and is not an actual one-year forcing forecast. SOS values are the package's anthropogenic allowances, not boundary-minus-current-transgression. No mixing of modern boundary thresholds with old CFs is attempted.

## Database compatibility

`flow_mapping_audit.csv` audits **all** 3.12 biosphere flows by code, name, compartment, subcompartment and unit. Literal unit spellings and unspecified subcompartments are normalised. Different codes can be linked only through unique identical metadata. Name/compartment conflicts remain unresolved. `active_unmatched_flows.csv` identifies unresolved flows actually reached by the calculated activity inventories. Its absolute quantities are diagnostics across heterogeneous flow units, not an environmental coverage percentage.

Many additional 3.12 flows lack published factors. They are excluded from the numerical *screening* sum but are never presented as harmless or validated zero factors. Consequently this implementation does not claim numerical equivalence between 3.10.1 and 3.12 or a complete PB footprint. Completing that validation needs author-supported crosswalks/new CFs, or a separately licensed 3.10.1 comparison project. Explicit zeros in matched published CF rows are distinct from missing rows.

## Foreground and accounting

The original LCA pipeline is imported and extended with PB methods **in memory**. Its existing ecoinvent mappings, treatment demands, recovery efficiencies and stage accounting are reused. Matrix factorisation is reused for speed. Full intermediate coefficients remain local in ignored `results/private/` because of ecoinvent licensing.

Saved `Joint_MILP/results` decisions supply actual annual batches, grid/wind purchases, freshwater purchases, wastewater volumes and polymer routing. These are post-processing inputs: no optimisation is run. The 20261024 physical inventories are used; network/source vintages are recorded and should be checked against the final thesis case.

- WFI: retain the full WFI proxy; add fresh **utility** water only. Do not add fixed WFI mains withdrawals again.
- Reuse: count wastewater treatment once and reduced freshwater purchases. Do not also subtract the avoided-water credit from the route table.
- Plastics: count virgin production, selected treatment/residual routing and autoclaving once. External virgin-displacement credits appear only in the labelled external-credit sensitivity.
- Biomass: current saved route is external heat. AD burdens remain; natural-gas displacement and gas upgrading are excluded from this heat-route assessment. Nutrient and exported-heat credits appear only in the external-credit sensitivity. Exported heat uses the existing steam-supply activity as a displacement proxy, not an unverified new heat inventory. This differs from the existing MILP's retained upgrading burden; no MILP code is changed.
- The GWP-only SUT assembly/sterilisation proxy cannot supply PB impacts and is recorded as missing inventory.
- Sodium chloride is added from the SuperPro overall-component mass through the existing ecoinvent global powder market. Industrial-grade salt is a transparent proxy: pharmaceutical purity/finishing is not represented. Detail/overall inventory rows are not added together.

Remaining gaps are exported to `inventory_gaps.csv`, including media/buffer composition and concentration, distribution/cold storage, waste transport, SUT fabrication, reuse polishing, and heat-system details. Modelled water is not a basin-safety test. Nitrogen uses the published nutrient-supply accounting and is not wastewater total nitrogen. Nitrogen/oxygen industrial-gas supply form is not guessed from their component names.

## Budgets and uncertainty

The published table provides **GB Chemicals nec**, not a pharmaceutical-only sector. `sector_budgets.csv` reports its budget for each PB and all four published principles. Total FCE and total GVA are the paper's preferred lifecycle scenarios. Direct FCE/GVA are diagnostic comparisons with gate-to-gate interpretation. Total allocation factors overlap across sectors; do not sum them or multiply by UK population again.

Use the paper's economic-value disaggregation:

`network_budget[k] = global_SOS[k] * GB_sector_factor * network_value / sector_value`

A pharmaceutical reporting step can be inserted as `pharma_value/sector_value * network_value/pharma_value`; it cancels algebraically. All values must use consistent production scope, year, currency and price basis. The hypothetical network currently lacks matching turnover/economic-value evidence. Therefore the default 0.01%, 0.1% and 1% shares are **illustrative sensitivity values**, not estimated or justified entitlements. The justified procedure is fixed attributable economic value; its actual numeric input remains required. Published sector values are real; pharmaceutical/network quotas are conditional. Budget increases with share, ratio decreases inversely. No numerical UK pharmaceutical-only entitlement is fabricated.

`network_results.csv` includes impacts, conditional budgets, ratios and the minimum sector share a design would require. A required share is not an ethical entitlement. `attributed` retains internal resource savings; `external_credit_sensitivity` additionally applies scoped substitution credits. Credit assumptions and allocation principles are distinct uncertainty axes. This is scenario analysis, not probabilistic confidence intervals.

## Results and validation

See `results/validation.json`, `results/network_results.csv`, `results/network_components.csv`, `results/sector_budgets.csv` and `results/inventory_gaps.csv`. Ratios below one describe only the included inventory under the stated allocation scenario. They do not establish overall PB compliance. Nine package indicators do not cover all nine planetary boundaries; novel entities and regionalised metrics are absent.

The teaching example uses the actual published UK total-FCE factor with an invented impact and disaggregation share. Tests check allocation arithmetic, invalid data rejection, missing-factor visibility, metadata matching and accounting invariants. Numerical validation is reported separately from scientific completeness.

The environment used is pinned in `requirements.lock.txt`. It can be installed into a new virtual environment if desired; the implementation itself was tested using the existing environment without installing or upgrading packages.

The adapter's independent numerical check compares a fresh sodium-chloride LCA solve against the shared-factorisation calculation in all nine categories. Acceptance is relative tolerance 1e-6 (0.0001%), with a tiny absolute tolerance for zero-scale arithmetic. This checks numerical implementation only; it does not validate the foreground proxies or missing CFs.
