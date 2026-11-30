# PB allocation methodology review

Reviewed 19 November 2026. Scope: how the global safe operating space (SOS) is shared down to the hypothetical UK mAb network. Characterised impacts, the LCA and the joint MILP are **unchanged**. Earlier outputs in `07_PB/results_final/` are preserved. New results: [`07_PB/results_allocation_review/`](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review).

> **Correction, 19 November 2026 (later the same day).** The published Hartmann *total-GVA* factors were not computed with the paper's Eq. 7. A broadcasting error in PBAESA reproduces all 6,100 published values. The Eq. 7 factor for GB Chemicals nec is 1.973e-4, not 4.161e-4. Statements below that the published total GVA equals gross output hold for **Eq. 7 only**. With the corrected factor, the primary climate utilisation is **64.9%** (not 30.8%). The output-share key, the retirement of the 0.1% and GVA-share scenarios, and the cost-floor valuation are unaffected. The sector sensitivity in §3.3 used the published factors. See [PB alternative allocation principles](PB%20alternative%20allocation%20principles.md).

## Bottom line

- **There is no arithmetic error in the 6.91%–260.20% climate range.** It is the product of two choices: the network's share of the sector (0.1% vs 1.836%, ×18.36) and the sector factor (total FCE vs total GVA, ×2.05). 18.36 × 2.05 = 37.66 = 260.20 / 6.91.
- **Two parts of the method were wrong and are retired.** (1) The illustrative 0.1% share has no economic basis. It implies a mAb value of $10.89/g, below the network's own production cost of $92.10/g. (2) The "network GVA share × total GVA" scenarios (3.86–4.29%) are internally inconsistent. Under Hartmann's Eq. 7, a sector's *total GVA* equals its gross output in EXIOBASE, so the matched key is the output (turnover) share.
- **The $200/g price is unsourced and controls the result.** Utilisation is inversely proportional to the assumed price. SuperPro's verified unit production cost, $92.10/g, gives the lowest defensible economic value.
- **Recommended primary method:** Hartmann total-GVA factor × network/sector output share, valuing output at the SuperPro cost floor. Report the total-FCE result alongside it, as Hartmann et al. recommend. Climate utilisation is **30.8%** (total GVA) and **15.0%** (total FCE). The previous central value was 6.91%.
- All characterised subtotals are below their budgets under every retained method. **This does not establish absolute sustainability.** The inventory is incomplete. The climate subtotal would exceed the primary budget if the complete footprint were ≥3.25 times the current characterised value.

## 1. Methodology assessment

| Element of the original approach | Verdict | Evidence |
|---|---|---|
| Hartmann 2022 factors for GB Chemicals nec (direct FCE 1.600e-4, total FCE 8.533e-4, direct GVA 5.024e-5, total GVA 4.161e-4) | **Correct** | Re-read from `Allocation Factors_2022.xlsx`. They already include equal-per-capita allocation to the UK (GB weight 0.8525%), so no further population factor is applied. |
| Sector = GB Chemicals nec | **Correct, with caveat** | This is the only EXIOBASE sector that NACE 21 (pharmaceuticals) maps to (NACE 21 → p24.d → i24.d). It is broader than pharma. ONS SIC 21 turnover (£27.3 bn) is roughly 70% of the sector's €44.7 bn output, but the two statistics are not on one basis. |
| Total (not direct) factors for a whole-chain footprint | **Correct** | Checked: the direct factors sum to 1.000 across all sectors (a gate-to-gate partition of the SOS). The total factors sum to 4.6 (FCE) and 8.9 (GVA), so they overlap along supply chains. Hartmann's usage notes say to use total factors for life-cycle burdens and direct factors only for gate-to-gate burdens. |
| Production 861 × 4.65 kg = 4,003.65 kg/yr | **Correct** | Matches `delivered_kg` in the MILP comparison and the impact basis. |
| Turnover $800.73 M → €821.697 M2022 → 1.83643% of sector output | **Arithmetic correct** | Reproduced to 1e-12. Rates are sourced: BoE USD/GBP 2019 1.2766; ONS YBGB deflator 81.1 → 90.6; ECB GBP/EUR 2022 0.85276. The direction of each step is correct. The general GDP deflator stands in for a pharma price index (minor). |
| $200/g selling price | **Questionable** | No source in the project. It is 2.17× the SuperPro unit cost (54% gross margin). The price of bulk drug substance (the network's product) is not the same as a finished-drug list price. |
| Headline = turnover × total FCE (6.91%) | **Questionable** | Hartmann et al. recommend comparing against **both** total FCE and total GVA. Reporting the FCE result alone shows a utilisation 2.05× lower than the GVA perspective. |
| Network direct-GVA share × total-GVA factor (3.86–4.29%) | **Incorrect** | See §3.2. It implies a network value-chain GVA of €1.73–1.92 bn, more than the network's €0.82 bn output, which is impossible. It overstates the budget by 2.1–2.3×. The GVA inputs ($611–679 M) also have no recorded derivation. |
| Illustrative 0.1% of the sector | **Incorrect as an allocation** | No derivation. It implies an output value of €44.7 M, i.e. $10.89/g, which is below the network's own production cost. Keep it only as a historical comparison. |
| Direct-factor scenarios (e.g. 117.36%) | **Correctly labelled diagnostics** | They compare a whole-chain inventory with a gate-to-gate budget. Removed from the comparison tables. |

## 2. Why climate ranges from 6.91% to 260.20%

| Result | Network share of sector | Sector factor | Climate use |
|---|---:|---|---:|
| Previous central case | 1.836% ($200/g) | total FCE | 6.91% |
| Same share, other Hartmann perspective | 1.836% | total GVA | 14.17% |
| Historical illustrative | 0.1% | total FCE | 126.89% |
| Historical illustrative | 0.1% | total GVA | 260.20% |

Both factors are legitimate **allocation choices** (FCE = consumption perspective, GVA = production perspective). The 18.36× share factor is a **questionable economic assumption**. It compares a share with no basis (0.1%) against a share driven by an unsourced price ($200/g). No calculation error was found. A test now asserts this decomposition exactly.

## 3. Allocation methods

### 3.1 The general structure (Hartmann et al. 2026)

For PB indicator *c* with global SOS *SOS_c* (native units):

```
budget_c  = SOS_c × AF_sector × s_net            AF_sector = Hartmann factor (already population-weighted)
s_net     = V_net / x_sector                     output (turnover) share, Hartmann's recommended disaggregation
V_net     = m × p × k_FX                         m = 4,003.65 kg/yr, p = ex-works value (USD2019/g)
k_FX      = (1/1.2766) × (90.6/81.1) / 0.85276 = 1.02619 EUR2022 per USD2019
x_sector  = €44,744.27 M (EXIOBASE 3.9.6, GB Chemicals nec, 2022, basic prices)
utilisation_c = 100 × impact_c / budget_c
```

Hartmann's usage notes state three points: use the total factors for life-cycle burdens; compare against both the consumption-based and the production-based total factors; and disaggregate a sector "based on the share of the sector's economic value attributable to the assessed anthropogenic system, for example using turnover data".

### 3.2 Why the output share is the matched key for total GVA

Hartmann et al. Eq. 7 defines a sector's total GVA as *m_j × GVA_j*, where the type-I multiplier is *m_j = (vL)_j / v_j*. Because *v_j = GVA_j / x_j*, total GVA = *(vL)_j × x_j*. I solved the EXIOBASE Leontief system for GB Chemicals nec and obtained **(vL)_j = 0.99999995**. Total GVA is therefore €44,744.27 M, identical to gross output (`07_PB/data/exiobase_reference_2022.json`). *(Correction: the published workbook value was computed with a broadcasting error, not with this formula; see the correction note at the top.)*

This means the economic value behind the total-GVA factor is gross output. The network's matched share is its output share. Dividing the network's *direct* GVA by the sector's *direct* GVA instead assumes the network has the sector's multiplier (2.756). For the network, that implies 2.756 × €627–696 M = €1.73–1.92 bn of value-chain GVA, more than its own output. That scenario is retired.

For total FCE, the sub-sector key is less clearly defined. Hartmann scales direct FCE by an Oosterhoff downstream factor, and the network-specific factor is unknown. The output share is therefore retained as Hartmann's recommended proxy. It assumes that the network's downstream structure matches the sector average.

### 3.3 Methods considered

| Method | Principle | Formula | Data | Strengths | Limitations | Fit for this FYR |
|---|---|---|---|---|---|---|
| **A. Total GVA × output share** | Equal per capita → production-based value incl. upstream (Hartmann; Oosterhoff 2023) | SOS·AF_tGVA·V_net/x_sector | Hartmann AF, EXIOBASE x, network value | Exactly matched key (§3.2); scope = cradle-to-gate | Sector-average input structure; value basis needed | **Primary** |
| **B. Total FCE × output share** | Equal per capita → consumption-based value incl. downstream | SOS·AF_tFCE·V_net/x_sector | as A | Hartmann's recommended companion perspective | Sub-sector key is a proxy; 2.05× larger budget than A | **Primary companion** (always report with A) |
| C. Direct FCE / direct GVA × share | Same principles, own value only | SOS·AF_direct·s | as A | Partition with no double counting | Gate-to-gate only; our inventory is whole-chain | **Not compatible** (diagnostic) |
| **D. UK consumption share of the product** | Equal per capita → share of national final consumption (Ryberg et al. 2018; Bjørn et al. 2020; Hjalsted et al. 2021) | SOS·(POP_UK/POP_world)·V_net/FCE_UK | UK FCE €2.294 trn (EXIOBASE), population weight | No sector concordance; non-overlapping; suits a final product (medicine) | Budget is for a cradle-to-grave footprint (ours is cradle-to-gate); assumes all output consumed in UK | **Sensitivity** |
| E. Illustrative fixed share (0.1%) | none | SOS·AF·0.001 | none | Simple teaching value | Arbitrary; contradicts cost data | **Remove** (history only) |
| F. Grandfathering (current-emission shares) | Status quo | SOS·(own impact/global impact) | Sector PB footprints | Easy to explain | Rewards past polluters; criticised by Ryberg et al. 2020 and Hjalsted et al. 2021; not in Hartmann's dataset | Not recommended |
| G. Need- or health-based (e.g. per DALY avoided) | Utilitarian / needs | none operationalised for PBs | Clinical value data | Morally attractive for medicines | No peer-reviewed PB operationalisation | Future work only |

**Sector choice.** Under an output-share key, the budget depends only on the sector's *allocation intensity*, AF / x_sector (SOS fraction per € of output), not on the sector's size. The pharma share of the sector cancels out. `sector_sensitivity.csv` shows the alternatives. Other GB sectors would change the budget by 0.07–1.7×. Chemicals nec in other countries (DE, FR, IE, US) would change it by 0.12–2.3×. Part of that spread comes from EXIOBASE value-added anomalies. For example, DE Chemicals nec GVA is 1.6% of output and GB Chemicals nec shows zero employee compensation. None of these alternatives is concordance-consistent for UK pharma production, so GB Chemicals nec is retained.

## 4. Updated PB results

Inventory: saved two-stage optimised network (the joint network is identical), 861 batches/yr. The impacts are an **incomplete characterised subtotal**. Budgets use the primary method with the SuperPro cost floor (€378.4 M2022/yr; share 0.8457% of sector output).

| PB indicator | Unit | Annual impact | Budget, cost × total GVA | Used % | Budget, cost × total FCE | Used % | Exceeded? |
|---|---|---:|---:|---:|---:|---:|---|
| Climate change | W/m² | 1.083e-06 | 3.519e-06 | **30.8** | 7.216e-06 | 15.0 | No |
| Ocean acidification | Ωarag | 2.373e-07 | 2.421e-06 | **9.80** | 4.965e-06 | 4.78 | No |
| Aerosol loading | AOD | 3.023e-08 | 3.871e-07 | **7.81** | 7.938e-07 | 3.81 | No |
| Phosphorus cycle | Tg P/yr | 1.850e-06 | 3.519e-05 | **5.26** | 7.216e-05 | 2.56 | No |
| Biosphere integrity | BII %-pt | 1.301e-06 | 3.519e-05 | **3.70** | 7.216e-05 | 1.80 | No |
| Freshwater use | km³/yr | 1.381e-04 | 1.408e-02 | **0.981** | 2.886e-02 | 0.478 | No |
| Ozone depletion | DU | 4.584e-08 | 5.103e-05 | **0.0898** | 1.046e-04 | 0.0438 | No |
| Nitrogen cycle | Tg N/yr | 1.220e-07 | 2.182e-04 | **0.0559** | 4.474e-04 | 0.0273 | No |
| Land-system change | Mkm² | 1.519e-07 | 2.995e-04 | **0.0507** | 6.141e-04 | 0.0247 | No |

Utilisation (%) under every method. † = exceeds the allocated budget.

| PB indicator | **A: cost × tGVA** | B: cost × tFCE | A: $200/g × tGVA | B: $200/g × tFCE (old central) | D: UK consumption, cost | D: UK consumption, $200/g | E: 0.1% × tFCE | E: 0.1% × tGVA |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Status | Verified model value | Verified model value | Conditional | Conditional | Sensitivity | Sensitivity | Illustrative | Illustrative |
| Climate change | **30.8** | 15.0 | 14.2 | 6.91 | 77.0 | 35.5 | 126.9† | 260.2† |
| Ocean acidification | **9.80** | 4.78 | 4.51 | 2.20 | 24.5 | 11.3 | 40.4 | 82.9 |
| Aerosol loading | **7.81** | 3.81 | 3.60 | 1.75 | 19.5 | 9.00 | 32.2 | 66.0 |
| Phosphorus cycle | **5.26** | 2.56 | 2.42 | 1.18 | 13.2 | 6.06 | 21.7 | 44.5 |
| Biosphere integrity | **3.70** | 1.80 | 1.70 | 0.830 | 9.25 | 4.26 | 15.2 | 31.3 |
| Freshwater use | **0.981** | 0.478 | 0.452 | 0.220 | 2.45 | 1.13 | 4.04 | 8.29 |
| Ozone depletion | **0.0898** | 0.0438 | 0.0414 | 0.0202 | 0.225 | 0.104 | 0.371 | 0.760 |
| Nitrogen cycle | **0.0559** | 0.0273 | 0.0257 | 0.0126 | 0.140 | 0.0644 | 0.231 | 0.473 |
| Land-system change | **0.0507** | 0.0247 | 0.0234 | 0.0114 | 0.127 | 0.0584 | 0.209 | 0.429 |

"Verified model value" means the economic input is read from the project's own SuperPro output. It does not mean the network's real-world entitlement is verified. Full budgets are in [`utilisation_table.csv`](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/utilisation_table.csv); the long format with statuses is in [`budget_comparison_long.csv`](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/budget_comparison_long.csv).

![PB utilisation by allocation method](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/utilisation_comparison.svg)

## 5. Sensitivity analysis

| Assumption | Effect on climate utilisation (primary method A unless stated) |
|---|---|
| **Unit value of mAb** | Utilisation ∝ 1/price: 30.8% at $92.10/g, 14.2% at $200/g, 2.8% at $1,000/g. The climate break-even value is **$28.34/g** (A) or $13.82/g (B), both below the cost floor. For every indicator, the break-even value is below the cost floor ([`breakeven_unit_value.csv`](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/breakeven_unit_value.csv)). |
| **FCE vs GVA perspective** | A/B = 2.05 for every indicator (ratio of the two Hartmann factors). |
| **Allocation principle** | The UK consumption share (D) is the most restrictive retained alternative: 77.0% at the cost floor. |
| **Sector / country of sector** | 0.07–2.3× budget change (§3.3); retained sector is the only concordance-consistent one. |
| **Currency / deflator path** | Small: a different deflator or conversion order changes the value by a few percent, far less than the price uncertainty. |
| **Inventory completeness** | The impact is a partial subtotal. Climate reaches 100% of budget A if the complete footprint is ≥3.25× the current subtotal (≥6.7× for B; ≥1.30× for D). |
| **Retired GVA-share key** | Would have shown 6.06–6.74%. That understates utilisation by 2.1–2.3× because the key is inconsistent. |

![Climate utilisation versus assumed mAb value](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/climate_price_sensitivity.svg)

## 6. Recommendation

1. **Primary approach.** Use Hartmann total GVA × network/sector output share, valuing output at the SuperPro unit production cost ($92.10/g, USD2019). Report total FCE alongside it, and base conclusions on the more restrictive result (total GVA). Two reasons support the cost basis. (a) It is the only verified economic value in the project. (b) It counts only the value created by the processes inside the inventory. A drug's market price mostly pays for R&D, IP and fill-finish/distribution, none of which is in the LCA scope. It is also conservative: sector output includes profit margins, so a zero-profit valuation slightly *understates* the network's share.
2. **Sensitivity cases.** (i) The output share at a *sourced* ex-works drug-substance price. Keep $200/g only as a labelled assumption until it is sourced. (ii) The UK consumption share (method D). Also report the inventory-completeness multiplier needed to reach 100%.
3. **Change, retain or remove.**
   - Retain: the Hartmann total factors, the GB Chemicals nec sector, the currency path and the production basis.
   - Change: the headline from turnover/total FCE to cost/total GVA (+ FCE); relabel $200/g as an unsourced assumption.
   - Remove: the 0.1% share (keep it as history only), the network-GVA-share scenarios, the direct factors in result tables, and the unsourced network GVA inputs.
4. **Data still needed.** A sourced ex-works price for bulk mAb drug substance, with its price year (e.g. CDMO/transfer-price literature or company filings). A decision on product form (drug substance or drug product) and intended market (UK or export). A pharmaceutical producer price index for deflation. Completion of the missing inventory, which matters more than any allocation choice. If a GVA key is ever needed, a documented purchased-input cost breakdown.
5. **Suggested wording for the paper.** "Following Hartmann et al. (2026), the global SOS was allocated to UK Chemicals nec (NACE 21 → EXIOBASE i24.d) using the total gross-value-added and total final-consumption-expenditure factors, which are consistent with cradle-to-gate burdens. The sector budget was disaggregated by the network's share of sector gross output, as Hartmann et al. recommend. For the total-GVA factor this key is exact, because EXIOBASE total GVA of the sector equals its gross output. Network output was valued at the modelled unit production cost to avoid attributing R&D and market rents outside the system boundary. Results under an assumed market price and a consumption-share principle are reported as sensitivities."

## 7. Outstanding limitations

- The impact inventory is incomplete. Missing logistics and cold chain, media/buffers, fabrication, sterilisation and unmatched elementary flows mean every "within budget" result applies only to the characterised subtotal.
- No sourced market or transfer price exists. The SuperPro cost is a model output for one design case (2019 prices), linearly replicated across 861 batches.
- The FCE sub-sector key is a proxy, and the network's downstream multiplier is unknown.
- The 2022 EXIOBASE nowcast has value-added anomalies for some sectors. The total factors embed sector-average input origins.
- Method D assumes UK consumption and compares a cradle-to-gate footprint with a whole-life budget.
- The PB control variables are those of the PBAESA method (one each for climate and biosphere). Novel entities and regional indicators are absent.

## 8. Changes made

| File | Change |
|---|---|
| `07_PB/tools/allocation_review.py` (new) | Recalculates all methods; validates inputs; writes the results and charts. |
| `07_PB/tools/extract_exiobase_reference.py` (new) | Reproducible EXIOBASE extraction; computes (vL)_j; hashes source files (hashes match the 14 Nov provenance). |
| `07_PB/data/allocation_inputs_20261119.json` (new) | Every economic input with evidence status (verified source / model output / assumption / illustrative). |
| `07_PB/data/exiobase_reference_2022.json` (new) | Committed EXIOBASE extract so the review runs without the 1.3 GB files. |
| `07_PB/results_allocation_review/` (new) | Method register, comparison tables, price/sector sensitivity, break-even values, two SVG charts, `validation.json` and `provenance.json`. |
| `07_PB/tests/test_allocation_review.py` (new) | 15 tests: unit and currency arithmetic, input rejection, reproduction of 6.91/126.89/260.20%, the ×18.36×2.05 decomposition, cost floor vs SuperPro total, inverse-price scaling, flagged retired key, no direct factor, tamper detection, deterministic export. |
| `07_PB/README.md`, `SOURCES_AND_CORRECTIONS.md`, `PB final assessment.md` | Dated pointers to this review; earlier text preserved. |

**13 built-in validation checks pass.** They cover: factor values; direct factors summing to 1 and total factors not summing to 1; SOS values against the CF workbook; annual mass against the MILP; the currency multiplier; the 1.83643% share; total GVA = output; rejection of the GVA key; the 0.1% share below the cost floor; cost below the assumed price; all 18 saved `results_final` budgets reproduced to 1e-12; and impact and budget units matching. **All 46 PB tests pass** (31 existing + 15 new).

Reproduce from the repository root:

```bash
.venv/bin/python -B 07_PB/tools/allocation_review.py
```

```bash
.venv/bin/python -B -m unittest discover -s 07_PB/tests -v
```

The EXIOBASE extract can be regenerated with `.venv/bin/python -B 07_PB/tools/extract_exiobase_reference.py --exiobase <IOT_2022_ixi folder>`.

## References

- Hartmann, J.M., Shu, D.Y., Bardow, A. & von der Assen, N. (2026). Allocation and characterisation factors for absolute environmental sustainability assessment. *Scientific Data* 13, 970. [doi:10.1038/s41597-026-07797-w](https://doi.org/10.1038/s41597-026-07797-w). Local PDF read for the usage notes and Eqs. 1–9.
- Oosterhoff, H.C., Golsteijn, L., Laurent, A. & Ryberg, M.W. (2023). A new consistent framework for assignment of safe operating space to B2C and B2B industries. *J. Clean. Prod.* 399, 136574. [doi:10.1016/j.jclepro.2023.136574](https://doi.org/10.1016/j.jclepro.2023.136574)
- Ryberg, M.W., Andersen, M.M., Owsianiak, M. & Hauschild, M.Z. (2020). Downscaling the planetary boundaries in absolute environmental sustainability assessments – a review. *J. Clean. Prod.* 276, 123287.
- Hjalsted, A.W. et al. (2021). Sharing the safe operating space: exploring ethical allocation principles. *J. Ind. Ecol.* 25, 6–19.
- Bjørn, A. et al. (2020). Review of life-cycle based methods for absolute environmental sustainability assessment and their applications. *Environ. Res. Lett.* 15, 083001. [doi:10.1088/1748-9326/ab89d7](https://doi.org/10.1088/1748-9326/ab89d7)
- Ryberg, M.W. et al. (2018). How to bring absolute sustainability into decision-making: an industry case study using a Planetary Boundary-based methodology. *Sci. Total Environ.* 634, 1406–1416.
- Sala, S., Crenna, E., Secchi, M. & Sanyé-Mengual, E. (2020). Environmental sustainability of European production and consumption assessed against planetary boundaries. *J. Environ. Manage.* 269, 110686. [doi:10.1016/j.jenvman.2020.110686](https://doi.org/10.1016/j.jenvman.2020.110686)
- Ehrenstein, M. et al. (2020). Optimising fuel supply chains within planetary boundaries. *Appl. Energy* 276, 115486.
- Stadler, K. et al. (2018). EXIOBASE 3. *J. Ind. Ecol.* 22, 502–515; data version 3.9.6, 2022 ixi.
