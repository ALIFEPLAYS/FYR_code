# FYR quantifies conditional planetary boundary utilisation

> **Update, 19 November 2026 (allocation review):** the allocation interpretation below is superseded by the [PB allocation methodology review](PB%20allocation%20methodology%20review.md). The 0.1% share and the GVA-share scenarios are retired. The recommended primary budget is total GVA × output share at the SuperPro cost floor (climate 30.8%), reported with total FCE (15.0%). The 6.91% value used the unsourced $200/g price and only the FCE perspective. Impacts below are unchanged.

Reviewed 19 November 2026. **The latest partial climate score uses 6.91% of the conditional turnover/total-FCE budget, but 126.89% of the historical illustrative 0.1%-of-sector budget.** These results use different allocation shares and are arithmetically consistent. Neither establishes a verified environmental entitlement or absolute sustainability. Nine indicators can be calculated from the saved research inventory; important life-cycle terms and other PB control variables remain unavailable. The folder cleanup preserves the research workflow and existing paths. No PB constraint, objective or other MILP formulation was implemented.

## The workflow remains simple and existing paths work

| Location | Purpose |
|---|---|
| `01_SuperPro` → `02_LCA` | Raw reports, extraction, processed inputs and LCA factors |
| `03_mAb_Supply_Chain` → `04_Industrial_Symbiosis_MILP` → `05_Joint_MILP` | Supply-chain, symbiosis and joint models |
| `06_Electricity`; `07_PB` | Supporting electricity scenarios; subsequent PB assessment |
| `08_Parameters`; `09_Documentation` | Shared settings; papers, reports, notes and guides |
| `10_Run_Logs`; `11_Collaboration` | Execution records; separate collaboration checkout |

The existing numbered structure already follows the requested research sequence. The cleanup moves prior spreadsheet exports from root `outputs` into `07_PB/exports`, and two inspection helpers into `07_PB/tools`. Relative compatibility links retain all three old locations. The 34 moved files were hash-checked before and immediately after moving; five helper scripts then received path/import fixes. Other moved artifacts retain their hashes. Nine regenerable cache entries were removed; research files and previous results were retained. Two stale default LCA workbook paths now point to the supplied SuperPro files. Scientific parameter values and the three principal model sources remain unchanged. See the [move manifest](../../07_MD/development_history/project_structure_20261119/cleanup_20261119.json) and [verification record](../../07_MD/development_history/project_structure_20261119/verification_20261119.json).

The checks passed the master runner dry run, default LCA input validation, 31 PB tests, eight module imports, 72 Python syntax checks and 18 compatibility links. These checks do **not** mean every script or a fresh full LCA/MILP was executed. Historical provenance remains intact; changed path strings and helper locations require review or regeneration before old factor caches are reused.

## Published methods are checked; allocation remains conditional

The retained Hartmann/PBAESA method supplies **nine indicators across eight PB domains**: nitrogen and phosphorus both belong to biogeochemical flows. Original workbook factors, units and safe-operating-space values were checked against the pinned implementation. The retained global allowances are climate 1 W/m²; BII loss 10 percentage points; ocean acidification 0.688 Ωarag decrement; ozone depletion 14.5 DU; phosphorus 10 Tg/year; nitrogen 62 Tg/year; bluewater 4,000 km³/year; aerosol loading 0.11 AOD; and anthropogenic land occupation 85.1 million km². These retain the package's method version, rather than mixing newer boundary thresholds with older factors. ([Hartmann et al.](https://doi.org/10.1038/s41597-026-07797-w), [pinned implementation](https://github.com/RWTH-LTT/pbaesa/tree/d9329215521feba86005caac65bfa7d0404efb5a))

All scores below characterise **one annual network inventory in native indicator units**. W/m² is not kg CO₂e; BII is percentage-point loss; ozone and aragonite scores describe adverse changes, not measured environmental concentrations. Do not append `/year` to every native unit or treat atmospheric stock allowances as an independently renewed annual carbon budget. Land occupation follows the published annual-activity convention. Missing factors remain missing, distinct from explicit published zeros. The ecoinvent 3.10.1 factors have a documented partial compatibility adapter for the local 3.12 cut-off inventory; they are not fully validated as interchangeable versions. ([Method and units audit](../../07_MD/research_notes/pb_final_assessment/methods.md))

The published GB Chemicals nec factors are direct FCE 0.0001600291, total FCE 0.0008533199, direct GVA 0.00005023837 and total GVA 0.0004161414. Pharmaceuticals map into this broader sector through the public concordance; the sector is not pharma-only. Population allocation is already included. Total allocations are the appropriate retained comparison for the represented whole-chain footprint; direct allocations are also exported as scope diagnostics. ([NACE concordance](https://raw.githubusercontent.com/EXIOBASE/00-concordances-public/main/concordances/international/nace2_exiobase3p.csv), [allocation workbook](../../04_Planetary_Boundaries/data/Allocation%20Factors_2022.xlsx))

The later economic review gives a conditional network turnover/sector-output share of **1.83643%**, or alternative network/sector GVA shares of **3.86211–4.29014%**. The turnover calculation uses 861 batches × 4.65 kg/batch = 4,003.65 kg/year and the inherited $200/g price assumption, giving $800.73 million/year. Its assumed USD2019-equivalent value becomes €821.697 million2022, divided by €44,744.269 million2022 Chemicals nec output. Alternative GVA values are divided by €16,233.039 million2022 sector GVA. The currency/price conversion is `USD2019 / 1.2766 × (90.6/81.1) / 0.85276`. Price year, price realism, network GVA scope, turnover/output equivalence and general GDP deflation remain assumptions. ONS pharma turnover and aGVA are verified contextual statistics, not additional multipliers. ([Economic review](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/allocation_review.json), [ONS deflator series](https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ybgb))

For category `c`, `budget[c] = global_SOS[c] × sector_factor × network_sector_share`; `ratio = impact/budget`; `% used = 100×ratio`; `% above/below = 100×(ratio−1)`. GVA disaggregation replaces turnover disaggregation; it is not multiplied by it. The pharma intermediate cancels if economic bases match. No further UK-population factor is applied. Verified entitlement fields therefore remain blank in the [status table](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/verified_entitlement_status.csv).

## Annual subtotals remain below the conditional total-FCE comparison

This reference uses the saved 16 November `two_stage`, `attributed`, `legacy_foam`, `batch_scaled` case. It retains conditional partial fabrication, the uncertain legacy TPE inventory and 63.099 GWh/year electricity extrapolation. The budget column uses turnover disaggregation with total FCE. **Every “within” status is conditional and applies only to the incomplete characterised subtotal.** ([Annual impacts](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/annual_impacts.csv), [full comparison](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/reference_budget_comparison.csv))

| PB indicator | Annual impact | Allocated budget | Common native unit | Ratio | Used % | Above/below % | Conditional status |
|---|---:|---:|---|---:|---:|---:|---|
| Climate change | 1.08279e−6 | 1.56706e−5 | W/m² | 0.069097 | 6.910 | −93.090 | Within |
| Ocean acidification | 2.37342e−7 | 1.07814e−5 | Ωarag decrement | 0.022014 | 2.201 | −97.799 | Within |
| Aerosol loading | 3.02289e−8 | 1.72377e−6 | AOD | 0.017537 | 1.754 | −98.246 | Within |
| Phosphorus cycle | 1.85023e−6 | 1.56706e−4 | Tg P/year | 0.011807 | 1.181 | −98.819 | Within |
| Biosphere integrity | 1.30120e−6 | 1.56706e−4 | BII percentage points lost | 0.008303 | 0.830 | −99.170 | Within |
| Bluewater use | 1.38064e−4 | 0.0626825 | km³/year | 0.002203 | 0.220 | −99.780 | Within |
| Ozone depletion | 4.58430e−8 | 2.27224e−4 | DU decrement | 0.000202 | 0.0202 | −99.980 | Within |
| Nitrogen cycle | 1.21973e−7 | 9.71579e−4 | Tg N/year | 0.000126 | 0.0126 | −99.987 | Within |
| Land-system change | 1.51864e−7 | 0.00133357 | million km² | 0.000114 | 0.0114 | −99.989 | Within |

Negative deviation means below the selected budget. The [utilisation chart](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/pb_utilisation.svg) marks **100% as the allocated limit** and distinguishes allocation scenarios.

![Conditional PB utilisation; 100% marks the allocated limit](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/pb_utilisation.svg)

| Indicator | Turnover / total FCE % | Turnover / total GVA % | GVA / total GVA, low–high share % | Old illustrative 0.1% / total FCE % |
|---|---:|---:|---:|---:|
| Climate | 6.910 | 14.169 | 6.737–6.065 | **126.891** |
| Ocean acidification | 2.201 | 4.514 | 2.146–1.932 | 40.427 |
| Aerosols | 1.754 | 3.596 | 1.710–1.539 | 32.205 |
| Phosphorus | 1.181 | 2.421 | 1.151–1.036 | 21.683 |
| Biosphere | 0.830 | 1.703 | 0.810–0.729 | 15.249 |
| Bluewater | 0.220 | 0.452 | 0.215–0.193 | 4.045 |
| Ozone | 0.0202 | 0.0414 | 0.0197–0.0177 | 0.371 |
| Nitrogen | 0.0126 | 0.0257 | 0.0122–0.0110 | 0.231 |
| Land | 0.0114 | 0.0234 | 0.0111–0.0100 | 0.209 |

Climate exceeds the historical illustrative total-FCE limit by **26.891%**, ratio 1.26891. Earlier results of 113.36% and 117.78% used older numerators; later mapping, inventory and partial fabrication changes explain the rise. The conditional turnover share enlarges the same sector budget 18.3643-fold, explaining the decrease to 6.91%; it is not an environmental improvement. Turnover with direct GVA also produces 117.36%, but compares a whole-chain inventory with a direct-sector allowance. It is a scope diagnostic. ([Climate reconciliation](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/climate_reconciliation.csv))

## Missing inventory prevents a complete sustainability finding

Both saved networks are already optimised: two-stage assigns 328/328/205 batches, joint 320/320/221. Their latest like-for-like PB subtotals agree numerically because differing transport journeys remain outside the characterised inventory. **A comparable unoptimised physical baseline is unavailable.** Older joint-model CO₂e totals differ, but use another scope and cannot replace native PB climate scores. ([Numerical audit](../../07_MD/research_notes/pb_final_assessment/numerical.md))

Climate, ocean acidification and aerosols have the largest utilisation. Current climate contributions are TPE resin/routes 30.94%, fixed manufacturing/chemicals/partial fabrication 21.07%, PP resin/routes 18.49%, wind 18.44% and LLDPE resin/routes 9.70%. These are model hotspots; the TPE proxy is particularly uncertain. TPE contributes 68.47% of represented ozone depletion, while wind contributes 53.77% of land occupation. ([Replayed contributions](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/reference_hotspots.csv))

Novel entities, green water, genetic diversity, soil phosphorus, additional climate/biosphere control variables and regional water/aerosol assessments remain unavailable. Other gaps include unmatched elementary-flow factors; medical TPE/EVOH inventories; full supplier fabrication, assembly and sterilisation; three small consumables; media/buffers; freight/cold chain; reuse polishing; and biomass heat/gas conversion. Neither 63.10, 27.09 nor 52.09 GWh is verified physical electricity demand. SBR alternatives and electricity cases are assumption sensitivities, not observed improvements or statistical bounds. External substitution credits remain separate. Complete these data and review economic assumptions before interpreting hard PB compliance. ([Coverage table](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/indicator_coverage.csv), [latest inventory review](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/README.md))

Reproduce from the repository root with `.venv/bin/python -B 07_PB/tools/finalise_assessment.py`; run checks with `.venv/bin/python -B -m unittest discover -s 07_PB/tests -v` and `.venv/bin/python -B 09_Documentation/05_Project_Structure/verify_structure.py`. An independent invocation from `/tmp` reproduced eight artifacts and provenance byte for byte; the SVG also passed XML parsing. The exporter hashes its inputs and code in [provenance.json](../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/provenance.json), and replays saved results without rerunning the LCA or modifying the MILP. An incomplete below-limit subtotal cannot establish absolute sustainability.
