# Alternative PB allocation principles

Reviewed 19 November 2026. This follows the [PB allocation methodology review](PB%20allocation%20methodology%20review.md). The question: do independently justified allocation methods give the mAb network a **smaller** budget than the cost-based method (30.8% climate utilisation)? No assumption was tuned toward the old 0.1% result (260.2%). Impacts, the LCA and the joint MILP are unchanged. Outputs are in [`07_PB/results_allocation_review/alternatives/`](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/alternatives).

## Bottom line

1. **One correction is clearly justified and halves the budget.** The published Hartmann total-GVA factors were not computed with the paper's own Eq. 7. A NumPy broadcasting error in PBAESA reproduces **all 6,100 non-zero published factors to 3×10⁻¹²**, while Eq. 7 does not. For GB Chemicals nec, the Eq. 7 factor is **1.973×10⁻⁴ instead of 4.161×10⁻⁴** (×0.474). With the cost-based output share, climate utilisation rises from **30.8% to 64.9%**. This is an error correction, not a new normative choice. It should be confirmed with the authors before publication.
2. **Estimating the network's "actual GVA" does not justify a smaller budget.** The network's whole-value-chain GVA equals the value of its output (input–output identity), so the corrected primary is unchanged. Network *direct* GVA can only be paired with a gate-to-gate budget. Combining it with a whole-chain footprint or a total factor is invalid.
3. **Physical production or capacity allocation cannot be calculated defensibly.** No comparable sector-level physical data exist. Mixing a mass key with value-based sector factors is inconsistent. Done consistently within a homogeneous mAb sub-sector, it reduces to the turnover method at the average market price, which gives a **larger** budget than the cost floor.
4. **Among established normative principles, ability to pay is the only one that gives a materially smaller budget.** Hjalsted et al. (2021) Eq. 5 reweights regions inversely to GDP per capita. Climate rises to **148%** (total-GVA perspective) but falls to 29.2% (total-FCE perspective). Grandfathering gives 59.5% (climate only). Historical responsibility would leave the UK little or no climate entitlement, but it cannot be combined consistently with this annual AESA framework.
5. **ε-constraints are the better tool for restrictive optimisation.** Every retained method scales all nine budgets by one common factor. A uniform ε-cap on utilisation is therefore mathematically identical to a stricter allocation, while keeping the scientific budget fixed and the normative stringency explicit.

## 1. A demonstrated error in the published total-GVA factors

Hartmann et al. Eq. 7 defines total GVA with the type-I GVA multiplier m_j = (Σᵢ vᵢ L_ij) / v_j, where v = GVA/output. In PBAESA `calculate_total_GVA_per_sector`, the code computes `np.divide(V, total_output_array)`. Here `V` has shape (n,) and `x` has shape (n, 1), so NumPy broadcasts the result to an n×n matrix. The code then takes `.iloc[:, 0]`, which uses V₀/xᵢ for every *i*. The multiplier actually computed is x_j Σᵢ (L_ij / xᵢ), which is not a GVA multiplier.

| Test (EXIOBASE 3.9.6, 2022) | Result |
|---|---|
| Implemented formula vs published workbook, all 6,100 non-zero sectors | max relative error **3.3×10⁻¹²** |
| Eq. 7 vs published | differs; median Eq. 7/published = 1.76; GB Chemicals nec 0.474 |
| Direct FCE and direct GVA factors | reproduced exactly (same data) |
| Sum of Eq. 7 factors across sectors | 1.968 ≈ world output/GVA 2.007, as expected when total GVA = output |
| Sum of published total-GVA factors | 8.86 (no economic meaning) |

The published **total-FCE** code has a second, lower-confidence issue. Its comment says the share is "based on the overall final demand for sector *i*", but the code multiplies row *j* by sector *j*'s own final-demand share. As a result, 146 sectors with output but no direct final demand (e.g. crude-oil extraction) get **zero** total-FCE value, which contradicts the downstream (B2B) logic the paper describes. Using sector *i*'s demand as the comment states gives GB Chemicals nec 5.953×10⁻⁴ instead of 8.533×10⁻⁴. Without the Oosterhoff equations this cannot be confirmed, so it is reported as a companion, not a correction.

## 2. Methods investigated

Value basis: SuperPro cost floor (€378.4 M₂₀₂₂/yr, 0.8457% of sector output) unless stated. Utilisation = annual impact ÷ allocated budget.

| Method | Scientific justification | Data needed | Compatible with our cradle-to-gate LCA? | Climate utilisation | Verdict |
|---|---|---|---|---:|---|
| Published total GVA × output share | Hartmann dataset as published | as before | Yes | 30.8% | Superseded: factor computed incorrectly |
| **Total GVA (Eq. 7) × output share** | Paper's own definition; total GVA = output, so the output share is the exact key | EXIOBASE A, x, F | **Yes** | **64.9%** | **Recommended primary** |
| Total FCE (corrected reading) × output share | Downstream consumption value (Oosterhoff 2023) | + Y | Yes | 21.5% | Companion, lower confidence (published FCE: 15.0%) |
| Network value-chain GVA (bottom-up) | Production perspective for the network itself | SuperPro costs | Yes | 64.9% | Identical to primary: (vL)=1, so value-chain GVA = output |
| Network direct GVA × total GVA factor | none | SuperPro labour/facility | **No**: key/factor mismatch | 34.6–160.9% | **Invalid**; network direct GVA €55–257 M (bounds, not a range of valid results) |
| Network direct GVA × direct GVA factor | Gate-to-gate production value | + on-site-only inventory | Only for gate-to-gate impacts, which are not modelled | not computable | Not applicable to a supply-chain footprint |
| Physical production / capacity | Mass or capacity share | Sector kg or litres | No comparable data; mixes mass with value factors | not computable | Not justified (see §3) |
| **Ability to pay** (Hjalsted et al. 2021, Eq. 5) | Prioritarian: poorer regions get more | EXIOBASE GVA by region; population | Yes (applies to all indicators) | **148.0%** (tGVA) / 29.2% (tFCE) | Valid **normative sensitivity** |
| Grandfathering (current GHG shares) | Acquired rights / status quo | EXIOBASE air emissions | Climate only | 59.5% | Normative sensitivity; ethically weak (rewards incumbents) |
| Historical responsibility (Hickel 2020) | Equal per-capita share of the cumulative CO₂ budget | Cumulative national emissions | No: a cumulative stock budget, not an annual flow | likely no entitlement | Qualitative stress test only |
| UK consumption share (previous method D) | Equal per capita → share of UK final consumption | UK FCE | Partly (whole-life budget vs cradle-to-gate inventory) | 77.0% | Unchanged by the factor error |

## 3. Detailed findings

**Network GVA.** The network's direct GVA comes from SuperPro (one plant × 7.116 plant-equivalents, no profit at cost valuation). The low bound is labour plus QC (€55.4 M/yr). The high bound adds all facility-dependent costs (€257.4 M/yr), which overstates GVA because maintenance and insurance are purchased inputs. Direct GVA belongs with the direct-GVA factor and **on-site** impacts only. Our inventory is cradle-to-gate, and on-site emissions are small: SuperPro lists only cell-culture CO₂ and N₂/O₂ off-gas. For the total-GVA factor, the matched quantity is the network's direct + upstream GVA, which equals the value of its output. Estimating "actual GVA" therefore cannot produce a smaller defensible budget. Valuing output at a market price would make the budget larger.

**Physical production or capacity.** Neither EXIOBASE (monetary) nor the project holds UK Chemicals nec or UK biologics output in kilograms or litres. A mass key across Chemicals nec would weigh 1 kg of mAb the same as 1 kg of detergent. That contradicts the economic-value basis of the sector factor, which Hartmann et al. require to be consistent with the assessed system. A defensible physical key would first allocate to a homogeneous mAb sub-sector by value, then split it by kilograms. The price then cancels to the sector-average mAb price: budget = SOS × AF × (p̄ × kg_net)/x. Market prices exceed production cost, so this gives a budget **at least as large** as the cost-floor primary. The evidence therefore does not support a smaller physical allocation.

**Ability to pay.** Hjalsted et al. (2021, Eq. 5) give each individual SOS/Pop_world × (GDPpc_world/GDPpc_local) × α, with α normalising the total. Applied to the 49 EXIOBASE regions, the UK weight falls from 0.85% to 0.074% (α = 0.333; Hjalsted report 0.243 at country level for 2017). The total-GVA factor shrinks ×0.44, giving **148% climate (exceeded)**, 47% ocean acidification and 38% aerosol loading. The total-FCE factor shrinks only ×0.74 (29.2%), because UK chemicals are consumed partly in poorer regions, which this principle favours. Aggregating countries into 49 EXIOBASE regions understates income dispersion, so a country-level calculation would be somewhat stricter. This is a legitimate, published prioritarian principle. It reflects a value judgement, not a correction, so it belongs in the sensitivity analysis.

**Grandfathering.** Production-based GHG emissions (AR5 GWP100, industries + households, biogenic CO₂ excluded) give the UK 0.92% of world emissions, compared with 0.85% of world population. The climate budget therefore grows slightly (59.5%). It is climate-only, because other PB satellites would need separate mapping. The AESA reviews cited below treat it as ethically weak, because it rewards past high emitters.

**Historical responsibility.** Hickel (2020) assigns each country an equal per-capita share of a 350 ppm-consistent cumulative CO₂ budget. Annex I countries account for 90% of the emissions in excess of that budget. Hjalsted et al. excluded this principle because historical data are missing for most PBs. Applied to the UK, it would leave little or no remaining climate entitlement, so every design option would fail. That gives no basis for comparing supply-chain designs. The approach is also a cumulative-stock budget, which cannot be combined consistently with PBAESA's annual comparison. Report it qualitatively only. I could not access the UK-specific figure in the paper's supplementary tables, so none is quoted.

## 4. Results for all nine indicators

Utilisation, %. † = budget exceeded. GF = grandfathering (climate only).

| PB indicator | Published tGVA | **tGVA Eq. 7 (primary)** | Eq. 7, $200/g | tFCE corrected | Ability to pay, tGVA | Ability to pay, tFCE | GF |
|---|---:|---:|---:|---:|---:|---:|---:|
| Climate change | 30.8 | **64.9** | 29.9 | 21.5 | 148.0† | 29.2 | 59.5 |
| Ocean acidification | 9.80 | **20.7** | 9.52 | 6.85 | 47.2 | 9.30 | – |
| Aerosol loading | 7.81 | **16.5** | 7.58 | 5.46 | 37.6 | 7.41 | – |
| Phosphorus cycle | 5.26 | **11.1** | 5.11 | 3.68 | 25.3 | 4.99 | – |
| Biosphere integrity | 3.70 | **7.80** | 3.59 | 2.58 | 17.8 | 3.51 | – |
| Freshwater use | 0.981 | **2.07** | 0.953 | 0.686 | 4.72 | 0.930 | – |
| Ozone depletion | 0.0898 | **0.189** | 0.0873 | 0.0628 | 0.432 | 0.0852 | – |
| Nitrogen cycle | 0.0559 | **0.118** | 0.0543 | 0.0391 | 0.269 | 0.0530 | – |
| Land-system change | 0.0507 | **0.107** | 0.0493 | 0.0354 | 0.244 | 0.0481 | – |

Corrected primary climate budget: 1.668×10⁻⁶ W/m² against an impact of 1.083×10⁻⁶ W/m². The inventory is still a partial subtotal. Climate would exceed the corrected primary budget if the complete footprint were ≥1.54× the characterised value. Under the published factor that threshold was 3.25×.

![Climate utilisation under alternative allocation methods](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/alternatives/alternative_climate.svg)

## 5. Should stricter ε-constraint scenarios be used instead?

**Yes, for exploring restrictive optimisation.** Every retained method except grandfathering gives budget_c = SOS_c × f, with one fraction *f* shared by all nine indicators. For any two methods, utilisation therefore scales as r_c(f′) = r_c(f) × f/f′. An ε-cap on corrected-primary utilisation, r_c ≤ ε, is **exactly** a stricter allocation with f′ = ε·f. Equivalent ε values relative to the corrected primary are in [`epsilon_equivalents.csv`](../../06_Archive/04_Planetary_Boundaries/allocation_multimethod_20261124/results_allocation_review/alternatives/epsilon_equivalents.csv):

| Allocation | ε equivalent |
|---|---:|
| Ability to pay, total GVA | 0.438 |
| Old 0.1% × published total GVA | 0.249 |
| Grandfathering (climate) | 1.09 |
| Published total GVA | 2.11 |

Recommended design for later MILP work (the MILP is not modified here):

1. Keep the corrected scientific budgets fixed. Treat ε as an explicit **normative stringency or safety-margin parameter**, never as a new allocation.
2. Solve the minimax-utilisation problem first. Its optimum z* is the strictest uniform ε that is physically achievable, so sweep ε from z* to 1. Climate is the only indicator near binding. A climate-only ε-sweep, with the other indicators capped at 1, gives the clearest cost–climate trade-off curve.
3. Mark the ε values that correspond to recognised principles (e.g. 0.438 for ability to pay) as interpretive reference points on the front. Do not mark 0.249 as a target: the 0.1% share has no basis.
4. Keep fixed (non-decision) impact terms inside each cap. Report ε < 1 results as "precautionary headroom", not compliance. An ε of about 1/k can loosely represent headroom for uncharacterised inventory if the footprint is k times larger, but this is a coarse proxy.

This keeps the defensible budget separate from the policy choice of how much headroom to require. It also produces cost–environment trade-offs rather than one pass/fail ratio, and avoids reverse-engineering an allocation to make the optimisation bind.

## 6. Recommendations

- **Adopt** total GVA (Eq. 7) × output share at the SuperPro cost floor as the primary (climate 64.9%). Report total FCE as the companion: published 15.0%, corrected reading 21.5%. Footnote the published factor (30.8%) and the code evidence.
- **Contact the PBAESA authors** (GitHub issue or email) with the reproduction test, and ask them to confirm both total-factor implementations. Until they reply, describe the correction as "recomputed from Eq. 7 of Hartmann et al. (2026)".
- **Sensitivities:** ability to pay (148% / 29.2%), grandfathering (59.5%, climate), $200/g (29.9%), UK consumption share (77.0%), and the inventory-completeness threshold (1.54×).
- **Do not use:** network direct-GVA keys with total factors or whole-chain impacts; mass or capacity keys; the 0.1% share.
- **Optimisation:** use ε-sweeps around fixed corrected budgets (§5).

## 7. Files and checks

| File | Purpose |
|---|---|
| `07_PB/tools/alternative_allocations.py` | `extract` (EXIOBASE, all-sector reproduction of the published factors) and the calculation step |
| `07_PB/data/exiobase_alternatives_2022.json` | Committed regional terms, weights, checks and source hashes |
| `07_PB/results_allocation_review/alternatives/` | Methods, utilisation, ε equivalents, factor corrections, chart, validation, provenance |
| `07_PB/tests/test_alternative_allocations.py` | 12 tests: Hjalsted Eq. 5 equivalence, GHG weighting, 2.109 error magnitude, value-chain = output key, labels, uniform scaling, tamper detection, determinism |

Eight built-in checks pass: published total GVA reproduced by the implemented code; Eq. 7 differs; published total FCE reproduced; regional reconstruction matches the workbook; Eq. 7 total GVA = output; the sum of Eq. 7 factors ≈ world output/GVA; input shares sum to 1; population weights sum to 1. **All 58 PB tests pass.**

```bash
.venv/bin/python -B 07_PB/tools/alternative_allocations.py
```

## References

- Hartmann, J.M. et al. (2026). *Sci. Data* 13, 970 — Eqs. 5–9 and usage notes. Code: PBAESA commit d932921 (`allocation.py`, `calculate_total_GVA_per_sector`, `calculate_total_FCE_allocation_factor`).
- Hjalsted, A.W. et al. (2021). Sharing the safe operating space. *J. Ind. Ecol.* 25, 6–19 — Eq. 5 and §2.4.3 (ability to pay); historical responsibility excluded for lack of data. [DTU author copy](https://backend.orbit.dtu.dk/ws/files/234548766/Hjalsted_2020_.pdf)
- Ryberg, M.W. et al. (2020). Downscaling the planetary boundaries in AESA – a review. *J. Clean. Prod.* 276, 123287.
- Oosterhoff, H.C. et al. (2023). *J. Clean. Prod.* 399, 136574.
- Hickel, J. (2020). Quantifying national responsibility for climate breakdown. *Lancet Planet. Health* 4, e399–e404. [doi:10.1016/S2542-5196(20)30196-0](https://doi.org/10.1016/S2542-5196(20)30196-0)
- Höhne, N., den Elzen, M. & Escalante, D. (2014). Regional GHG reduction targets based on effort sharing. *Climate Policy* 14, 122–147.
- Mavrotas, G. (2009). Effective implementation of the ε-constraint method. *Appl. Math. Comput.* 213, 455–465.
- Ehrenstein, M. et al. (2020). *Appl. Energy* 276, 115486.
