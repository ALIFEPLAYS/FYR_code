# Which PB allocation should go into the MILP?

> **Superseded, 19 November 2026 (later the same day):** the FYR now uses total GVA (primary) and ability to pay (alternative); status quo is no longer pursued. Ability to pay was recalculated at country level: climate is **153.5%**, not 148%. See [PB allocation methods final](PB%20allocation%20methods%20final.md).

Independent review, 19 November 2026. This checks the earlier PB allocation work in this folder and adds the one method it had not done properly: the Ehrenstein et al. (2020) status quo. Impacts, the LCA and the MILP are unchanged. The impacts are the saved two-stage network (861 batches, 4,003.65 kg/yr). They are an **incomplete characterised subtotal**, so every "within budget" result is conditional.

## Short answer

1. **Primary budget: total GVA (corrected to Hartmann Eq. 7) × output share at SuperPro cost.** Climate uses **64.9%**. Report total FCE beside it as a range, **15.0–21.5%**, because the 21.5% value depends on a second, unconfirmed code correction.
2. **Main contrast: Ehrenstein status quo**, in two forms. *Sector* status quo gives 43.9% climate, close to the economic methods. *Functional* status quo, compared against a conventional mAb process, gives about **9.5× the budget on climate** for any design that emits like today's incumbent. That is the most informative case for the MILP. It needs a baseline design that the project does not yet have.
3. **Normative stress test: ability to pay.** It gives 148% climate with total GVA but only 29.2% with total FCE. Present it as "exceeded under one fairness view", not as a robust exceedance.
4. **Retire:** the 0.1% share (260.2%), and any key built on network direct GVA, including a literal copy of Ehrenstein's Eq. 1 (136–632%).
5. **For the MILP, the key fact is this:** every economic method (GVA, FCE, ability to pay, 0.1%) multiplies all nine budgets by **the same factor**. So they cannot change the optimal design in minimax or ε-constraint runs. Only status quo changes the *relative* budgets. Allocation matters most for Ehrenstein transgression minimisation, which is switched off (objective = 0) whenever utilisation is below 100%.

The largest uncertainty is still the inventory, not the allocation. Climate would exceed the primary budget if the full footprint is ≥1.54× the current subtotal.

## 1. Checking the earlier figures

| Earlier figure | Re-checked? | Verdict |
|---|---|---|
| Total GVA, published factor: 30.8% | Reproduced | **Wrong factor.** See §2. |
| Total GVA, recalculated (Eq. 7): 64.9% | Reproduced (`alternative_allocations.py`, 58/58 tests pass) | **Use as primary.** |
| Total FCE: 21.5% | Reproduced | It is the *corrected* reading. The published FCE factor gives **15.0%**. Quote both. |
| Ability to pay: 148% | Reproduced | Holds only with total GVA. With total FCE it is **29.2%**. |
| Status quo (Ehrenstein) | **Not done before.** The repo's "grandfathering 59.5%" is a different method: it swaps the UK population weight for the UK share of world GHG. | Calculated here (§3). |
| Illustrative 0.1%: 260.2% | Reproduced | No basis. It implies $10.89/g, below the network's own production cost of $92.10/g. Retire it. |

## 2. The PBAESA error is real

I read `calculate_total_GVA_per_sector` in the vendored PBAESA code (`07_PB/vendor/pbaesa/pbaesa/allocation.py`, lines 683–741):

- `V` (sector GVA) is a 1-D array of length *n*. `total_output_array` is an *n*×1 column. `np.divide(V, x)` therefore broadcasts to an *n*×*n* matrix, and `.iloc[:, 0]` keeps only the first column, **V₀/xᵢ**. That is the GVA of the first sector in the table, divided by every sector's output.
- So the code's "multiplier" is Σᵢ L_ij · x_j/xᵢ. Hartmann's Eq. 7 says it should be the type-I GVA multiplier, Σᵢ vᵢ L_ij / v_j, where v = GVA/output.
- The earlier reproduction test (all 6,100 non-zero factors matched to 3×10⁻¹²) confirms that the published workbook was produced by this buggy line.

For GB Chemicals nec, the published factor is 4.161×10⁻⁴ and Eq. 7 gives 1.973×10⁻⁴. The budget shrinks by 2.11×, so climate utilisation rises from 30.8% to 64.9%.

**What the corrected factor means.** With Eq. 7, a sector's total GVA equals its gross output, because in a global input–output table every euro of output traces back to one euro of value added. So the corrected budget is roughly:

> UK share of world population × (network output value ÷ GVA of the regions that supply it) × global SOS

74% of the input value comes from GB. In plain terms, every euro of output gets the same slice of the SOS. This is easy to explain and hard to manipulate.

**Total FCE probably has a similar bug, but I am less sure.** In `calculate_total_FCE_allocation_factor`, `S_marginal * FR_vector` weights each upstream sector by its *own* final demand. The code comment says it should use the final demand of the product it supplies. As a result, 146 business-to-business sectors with real output get zero budget, which defeats the purpose of the Oosterhoff method. Without the Oosterhoff equations I cannot prove it, so report FCE as 15.0–21.5%.

## 3. Status quo (Ehrenstein et al. 2020): calculated here

Ehrenstein Eq. 2: **budget_b = SOS_b × (current impact of the incumbent system) ÷ (current world impact)**. Unlike the economic methods, the share differs for each boundary. In Ehrenstein's hydrogen case this moved the binding boundaries from climate to N, P and ozone.

This can be rewritten as:

> utilisation = (network impact ÷ incumbent impact) × T, where **T = world impact ÷ SOS** is how far the world is over that boundary.

T and the incumbent impacts were calculated from EXIOBASE 2022 using the PBAESA characterisation factors. Tool: `07_PB/tools/status_quo_allocation.py`; output: `07_PB/results_allocation_review/status_quo/status_quo.json`.

| Boundary | World over boundary, T | Network ÷ sector average, same € output | **Sector SQ utilisation** | Eq. 7 utilisation | **Functional SQ, design = incumbent** |
|---|---:|---:|---:|---:|---:|
| Climate | 9.48 | 0.046 | **43.9%** | 64.9% | **948%†** |
| Ocean acidification | 2.95 | 0.046 | 13.6% | 20.7% | **295%†** |
| Freshwater | 0.48 | 0.039 | 1.9% | 2.1% | 48% |
| Phosphorus (proxy) | – | – | 12.6% | 11.1% | not computed |
| Nitrogen (proxy) | – | – | 0.09% | 0.12% | not computed |

† exceeded. The P and N rows use EXIOBASE nutrient losses to water, which are not the PBAESA control variables, so they are indicative only. Ozone, aerosols, land and biosphere integrity cannot be calculated locally.

What this shows:
- **Sector status quo.** Here the incumbent is an average UK chemicals producer with the same turnover. This gives budgets 0.9–1.5× the Eq. 7 budgets, so the conclusions barely change. The reason is that the mAb network emits only **about 4.6% as much CO₂e per euro** as the Chemicals nec average. High-value products look good under any rule that is keyed to euros.
- **Functional status quo** (Ehrenstein's real intent) compares against the system that delivers *the same service today*, which here is conventional mAb manufacture. Any design that matches the incumbent uses **948% of its climate budget and 295% of its ocean-acidification budget**. To be within budget, it must cut climate impact about 90% and ocean acidification about 66% relative to that baseline. This is the only method that asks "has the design improved on today's practice by enough?"
- **Weakness.** Status quo rewards whoever already pollutes the most. Hjalsted et al. (2021) and Ryberg et al. (2020) both call it ethically weak. Use it as a contrast, not as the primary budget.

## 4. Full comparison

Climate utilisation; the other boundaries follow below.

| Method | Fairness idea | Data | Fits cradle-to-gate LCA? | Climate | Exceeded? | Verdict |
|---|---|---|---|---:|---|---|
| **Total GVA, Eq. 7** × output share (cost) | Equal per person, then by economic value incl. upstream | Have it | Yes (Hartmann's recommendation) | **64.9%** | No | **Primary** |
| Total FCE × output share | Same, consumption view | Have it | Yes | 15.0–21.5% | No | **Companion** (always shown with GVA) |
| Total GVA, published factor | as above | Have it | Yes | 30.8% | No | Footnote only (wrong factor) |
| **Status quo, functional** (Ehrenstein Eq. 2) | Current impacts (grandfathering) | **Needs a conventional baseline design** | Yes | 948% × (design ÷ baseline) | Yes, unless climate is cut ~90% | **Main contrast; build the baseline** |
| Status quo, sector | as above | Have it | Yes | 43.9% | No | Supporting result |
| **Ability to pay** (Hjalsted Eq. 5) | Poorer people get more | Have it | Yes | 148% (GVA) / 29.2% (FCE) | GVA only | **Normative stress test** |
| UK consumption share | Equal per person, share of UK spending | Have it | Partly (budget is whole-life) | 77.0% | No | Sensitivity |
| Regional grandfathering (repo's "GF") | UK share of world GHG | Have it | Climate only | 59.5% | No | Rename; minor |
| Ehrenstein Eq. 1, network direct GVA | Same as direct-GVA factor | Network GVA unknown (€55–257 M) | **No**: gate-to-gate budget vs whole-chain impact | 136–632% | Yes | Explain, do not use |
| Illustrative 0.1% | none | – | – | 260.2% | Yes | **Retire** |
| Need/benefit (e.g. per QALY) | Value of the medicine | No PB method exists | – | – | – | Future work |

Utilisation (%) for all boundaries under the four methods worth carrying forward:

| Boundary | Total GVA Eq. 7 | Total FCE (pub.–corr.) | Ability to pay (GVA) | Sector SQ |
|---|---:|---:|---:|---:|
| Climate | **64.9** | 15.0–21.5 | **148†** | 43.9 |
| Ocean acidification | 20.7 | 4.8–6.9 | 47.2 | 13.6 |
| Aerosol loading | 16.5 | 3.8–5.5 | 37.6 | – |
| Phosphorus | 11.1 | 2.6–3.7 | 25.3 | 12.6 (proxy) |
| Biosphere integrity | 7.8 | 1.8–2.6 | 17.8 | – |
| Freshwater | 2.1 | 0.48–0.69 | 4.7 | 1.9 |
| Ozone | 0.19 | 0.04–0.06 | 0.43 | – |
| Nitrogen | 0.12 | 0.03–0.04 | 0.27 | 0.09 (proxy) |
| Land-system change | 0.11 | 0.02–0.04 | 0.24 | – |

**Climate is the limiting boundary under every method.** Ocean acidification comes second, at about one third of climate. Only climate is ever exceeded.

## 5. What this means for the three MILP approaches

Write each budget as B_c = f × SOS_c × k_c. For every economic method, k_c = 1 and only f changes. For status quo, k_c differs between boundaries.

| MILP approach | Economic methods (GVA, FCE, ability to pay) | Status quo |
|---|---|---|
| **ε-constraint** (min cost, I_c ≤ ε·B_c) | Changing the method only **relabels ε**: ε under ability to pay = 0.438 × ε under Eq. 7. One sweep covers every method. Draw each method's "100%" as a line on a single cost–utilisation curve. | Changes which boundary binds first, so it needs its own runs. |
| **Minimax utilisation** (min max I_c/B_c) | The optimal design is **identical** for all economic methods; only z* changes (e.g. 0.649 vs 1.48). In effect it minimises the worst share of the *global* SOS. | The only case where the design can change. Weights become T_c/I_c,baseline, so climate counts about 3× more than ocean acidification. |
| **Ehrenstein transgression min.** (min Σ max(0, I_c/B_c − 1)) | **Off (objective = 0)** under Eq. 7, FCE and sector SQ, because nothing exceeds 100%. Under ability to pay with GVA, only climate is active, and it stops at 100%. | Under functional SQ both climate and ocean acidification are heavily exceeded, so this objective is active and meaningful. This was Ehrenstein's own setting. |

The useful research question is therefore not "which economic method?", since they give the same designs. It is: **how much cost does it take to move from the economic view (already within budget) to the functional status-quo view (about 90% climate reduction needed)?** That is the ε-sweep between z* and 1 under functional SQ.

## 6. Recommendation

1. **Primary:** total GVA, Eq. 7-corrected, × output share at SuperPro cost (64.9%). Report total FCE as 15.0–21.5%. Use the stricter result (GVA) for conclusions, as Hartmann et al. recommend.
2. **Contrast:** Ehrenstein functional status quo. Build a conventional-process baseline (e.g. stainless-steel or grid-only, no symbiosis) and fix its impacts as parameters, never as decision variables. Report sector SQ (43.9%) as supporting evidence.
3. **Stress test:** ability to pay, total GVA (148%). This is the one economic case where transgression minimisation does something.
4. **In the MILP:** run ε-constraint and minimax once, on SOS-normalised impacts (I_c/SOS_c). Show the economic methods as threshold lines. Run transgression minimisation only under functional SQ and ability to pay.
5. **Do not use:** 0.1%, direct-GVA keys, or Ehrenstein Eq. 1 with network GVA. Hartmann's usage notes say direct factors apply to gate-to-gate burdens only.

## 7. Next steps

1. **Report both PBAESA issues to the authors** (GitHub issue on RWTH-LTT/pbaesa). Give the line numbers and the 6,100-factor reproduction. Until they reply, write "recomputed from Eq. 7 of Hartmann et al. (2026)".
2. **Build a conventional baseline design.** Functional SQ needs it, and so does any claim that optimisation helped; the repo has no unoptimised baseline.
3. **Complete the inventory**: media and buffers, cold chain and freight, fabrication and sterilisation. A 1.54× larger footprint would make climate exceed the primary budget.
4. Optional: get N/P/ozone/land satellites for a full functional-SQ profile. Ehrenstein found that SQ moves pressure onto these boundaries.
5. Optional: find a sourced drug-substance price. A market price enlarges every economic budget, so the cost basis is the conservative choice.

## Reproduce

```bash
.venv/bin/python -B 07_PB/tools/alternative_allocations.py
```

```bash
.venv/bin/python -B 07_PB/tools/status_quo_allocation.py --exiobase /Users/a/Downloads/IOT_2022_ixi
```

## References

- Hartmann, J.M. et al. (2026). *Sci. Data* 13, 970. Eqs. 1–9 and usage notes. Code: PBAESA d932921.
- Ehrenstein, M. et al. (2020). Optimising fuel supply chains within planetary boundaries. *Appl. Energy* 276, 115486. Eqs. 1–2 (GVA and status-quo downscaling). [Open-access copy](https://www.research-collection.ethz.ch/entities/publication/dff43ae1-2a4a-4530-9c9f-0a81d0d2b736)
- Hjalsted, A.W. et al. (2021). *J. Ind. Ecol.* 25, 6–19. Eq. 5 (ability to pay).
- Ryberg, M.W. et al. (2020). *J. Clean. Prod.* 276, 123287.
- Oosterhoff, H.C. et al. (2023). *J. Clean. Prod.* 399, 136574.
- Stadler, K. et al. (2018). EXIOBASE 3; data version 3.9.6, 2022 ixi.
