# PB v2: electric HGV and Status Quo infeasibility — summary

The main answer: the result where all 41 journeys switch to electric HGVs for £3,724.92/yr comes from the proxy and goes away with a proper inventory. The full report, with tables, code references and recommendations, is in [PB_v2_HGV_and_SQ_investigation.md](PB_v2_HGV_and_SQ_investigation.md).

Nothing in the model, budgets, factors or saved results was changed. All runs used a scratch copy of the model. It reproduces the saved v2 results to the penny before any change, and the factors come from the existing ecoinvent 3.12 / pbaesa Brightway project.

## 1. Electric HGVs

- **Diesel:** the factor is ecoinvent's `transport, freight, lorry, >32 metric ton, diesel, EURO 6` (RER), converted to per vehicle-km at the dataset's 15.96 t average load. It covers the full life cycle: fuel production, exhaust, building and scrapping the lorry, maintenance, road infrastructure and tyre/brake wear. Recomputed, it matches the saved factor.
- **Electric proxy:** it counts only 1.8 kWh of onshore wind generation per vehicle-km. There is no vehicle, battery, road, maintenance or wear, so the two modes are compared on different system boundaries.
- **100% wind is not justified.** The code uses wind for electric HGVs regardless of the site's grid/wind choice or the wind premium, and the haulier's £2.86/vkm rate already pays for that electricity.
- **No electric lorry dataset exists in ecoinvent 3.12.** A replacement was built from ecoinvent parts: a 40 t lorry, a 600 kWh battery with end-of-life, an electric motor, and the same maintenance, road and wear as diesel. The battery size, lifetime and motor mass are assumptions, and seven variants were tested.
- **Revised electric factor against diesel:** 0.35× for climate change, but 1.03× for land-system change (LSC) and 1.36× for nitrogen (N). Road infrastructure is 93–96% of LSC for both modes, which is why the proxy understates electric LSC 67-fold.
- **Status Quo decision changes.** Every revised variant keeps all 41 journeys on diesel. Diesel's factor is unchanged, so the BAU budgets are unchanged too, which makes the "revised budgets" and "original budgets" tests the same.
  - The minimum transgression rises from 1.063 to 1.078, still set by LSC.
  - Reaching it costs about £14.9M/yr, because the only remaining levers are moving batches between sites and adding lines. A re-run sweep shows the cost stays under £45k/yr until α ≈ 1.0786, then jumps to £14.9M.
  - The GVA results are essentially unchanged.

## 2. Status Quo infeasibility

| Share of impact at the Status Quo optimum | LSC | N |
|---|---|---|
| Electricity (onshore wind) | 66.7% | 45.9% |
| Plastics (TPE alone) | 19.1% (12.0%) | 41.7% (32.5%) |
| Fixed SuperPro chemicals and utilities | 14.1% | 12.3% |
| Transport, water, biomass | <0.1% | <0.1% |

- **Main cause: the electricity options.** Onshore wind is only 35.5% lower than grid on LSC, but Status Quo needs a 38.9% cut against BAU. Wind's LSC is mostly land used by turbine access roads (56%) and grid connection (16%). Its N is fertiliser nitrogen reached through the turbine supply chain.
- **TPE drives N.** TPE is modelled with a polyurethane foam dataset, which has the highest N and LSC per kg of the polymers checked.
- **With budgets held fixed,** compliance needs any one of: electricity per batch −8.9%, all plastic mass about −31%, or the TPE route impact −49%.
- **The budget method matters.** Each budget is BAU impact ÷ global transgression, so compliance is really a test of the design's impact relative to BAU. If a plant change such as using less electricity is also applied to BAU and the budgets are recomputed, compliance gets worse, not better.
- **Compliance needs new options, not cuts.**
  - Offshore wind alone fixes LSC (0.57) but worsens N (1.15).
  - Offshore wind plus a lower-impact tubing material (silicone, tested illustratively) meets both, at 0.50 and 0.89.
  - Nuclear electricity, shown only as an illustration, also meets both.

  So the infeasibility is specific to this plant, its two electricity options and the TPE proxy. It is not general to mAb manufacturing.

## 3. Recommendations

The full report gives eight; the main ones are:

- Replace the electric HGV proxy with the component-based factor.
- Tie the charging electricity to the grid or to the site's own choice.
- Add a battery payload penalty to electric HGV journeys.
- Add offshore wind to the electricity options.
- Revisit the TPE dataset.
- Supply chilled water from the site's own electricity rather than a global dataset.
- Report the Status Quo cost cliff alongside the Method B result.

## Limitations

- The electric HGV inventory was built from ecoinvent parts; it is not an ecoinvent dataset.
- The lever and electricity-technology scenarios are linear rescalings, not re-optimised runs. The electric HGV runs and the sweep were full re-solves.
- The silicone substitution is illustrative.

The scripts, the patch to the scratch model copy, and the raw results (CSV/JSON) are in `PB_v2_HGV_SQ_investigation_work/`.
