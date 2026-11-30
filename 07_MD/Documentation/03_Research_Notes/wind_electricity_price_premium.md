# Wind (cPPA) electricity price: replacing grid parity with a sourced premium

Date: 2026-11-27. Status: proposal only. No model parameters have been changed.

## 1. What the two papers currently do

| Paper | Grid electricity | Wind electricity | Basis |
|---|---|---|---|
| Linehan (Cian), MSc 2026, §2.3 and Table 13 | £0.18271/kWh (DESNZ QEP manufacturing price of 17.47 p/kWh plus CCL of 0.801 p/kWh) | **£0.18271/kWh, the same as grid.** The paper calls this "grid-price parity". | The paper says public evidence "does not support a single generalisable premium or discount" for industrial off-site renewable supply, and that the rising renewable share of the grid "weakens the basis for assuming a persistent renewable price premium". |
| Qian (Vanessa) | 0.25 USD/kWh (DoE data, ref. 14) | No wind option | Single electricity price only |

Cian tests the parity assumption only in sensitivity runs:
- **Scenario `ELECTRICITY_RENEWABLE_CPPA`:** wind = 1.05 × grid = £0.19185/kWh. The paper calls this "illustrative" and cites no source for the 5%.
- **OAT range:** a premium of −10% to +25%. The Sobol range is −10% to +25%.
- **Decision boundary:** wind stops being chosen only at about **£0.272/kWh (+48.7%)**. This is the Figure 4 tornado plot.

In the code, the value lives in `08_Parameters/MILP_central_params.json` → `industrial_renewable_electricity_cost`. Its `central_value`, `low_value` and `high_value` are all 0.18271. `run_master_MILP.py:791` reads `central_value`.

## 2. What the evidence says

The evidence does not support a *large* wind premium. It does support a *modest, sourced* one.

- **Wind energy is not dearer than grid energy.** The AR7a CfD round cleared onshore wind at £72.24/MWh (2024 prices). Veyt puts a 10-year UK onshore pay-as-forecast PPA at about £70/MWh, and up to £76/MWh for western England sites. UK baseload forwards in mid-2026 were about £88–100/MWh. On the energy component alone, wind is the same price or cheaper.
- **The premium comes from contracting and delivery.** A manufacturer buying through a sleeved cPPA or a green tariff still pays the same network, policy and levy charges as on grid supply. On top of that it pays:

| Cost element | Range | Source |
|---|---|---|
| Supplier sleeving fee | £1–5/MWh | Clearsight Energy, sleeved PPA glossary |
| Balancing / imbalance responsibility | £2–3/MWh | Veyt UK PPA analysis |
| REGO certificates (proof of renewable supply) | about £1–2/MWh in 2026 (peak £5–15/MWh in 2022–24) | Clearsight Energy; supplier and broker pages |
| **Bottom-up total** | **about £4–10/MWh, or 0.4–1.0 p/kWh** | |
| Retail check: premium on a sleeved or matched PPA tariff | 0.5–1.5 p/kWh | Connection Technologies 2026 |
| Retail check: premium on a technology-specific green tariff | 0.5–2.0 p/kWh | Clearsight Energy |

These sources are mostly commercial or consultancy pages, not peer-reviewed. Cite them as indicative ranges, not market quotes. The AR7a figure should also be checked against the gov.uk AR7 results publication.

## 3. Proposed wind price

Wind price = grid delivered price + green-supply premium.

| Case | Premium | Wind price (£/kWh) | vs grid | Justification |
|---|---|---|---|---|
| Low | +0.5 p/kWh | **0.18771** | +2.7% | Bottom of the retail sleeved range; middle of the bottom-up range |
| **Central** | **+1.0 p/kWh** | **0.19271** | **+5.5%** | Top of the bottom-up range (sleeving + balancing + REGO); middle of the retail sleeved/matched range |
| High | +2.0 p/kWh | **0.20271** | +10.9% | Top of the technology-specific green tariff range; also covers a return of REGO prices to their 2022–24 levels |

The central case is very close to Cian's illustrative 1.05× multiplier (£0.19185/kWh), but each part of the premium now has a source.

## 4. Expected effect, before re-running

Central wind demand is 63.10 GWh/yr: 24.04 GWh each at Oxford and Cambridge, 15.02 GWh at Slough. Wind already supplies 100% of the electricity in the central optimum.

| Premium | Extra annual electricity cost |
|---|---|
| +0.5 p/kWh | £0.32m/yr |
| +1.0 p/kWh | £0.63m/yr |
| +2.0 p/kWh | £1.26m/yr |

- **The electricity decision should not change.** Wind stays optimal up to about +48.7%, because the carbon value in the objective outweighs the premium. GWP, fossil and water-scarcity results should stay the same.
- **The cost headline will change a lot.** Cian reports an annual cost saving of about 6.5% against BAU, which is about £0.77m/yr on £11.89m. A +1.0 p/kWh premium removes about £0.63m of that, leaving a saving of about £0.14m/yr (about 1%). At +2.0 p/kWh the IS network costs more than BAU in cash terms, although the carbon-valued objective still favours it. Report this trade-off explicitly: the environmental gain comes with a cash cost once wind is priced realistically.

## 5. Implementation example

Replace the `industrial_renewable_electricity_cost` block in `08_Parameters/MILP_central_params.json`:

```json
"industrial_renewable_electricity_cost": {
  "central_value": 0.19271,
  "low_value": 0.18771,
  "high_value": 0.20271,
  "unit": "GBP_per_kWh",
  "central_premium_gbp_per_kwh": 0.010,
  "low_premium_gbp_per_kwh": 0.005,
  "high_premium_gbp_per_kwh": 0.020,
  "central_premium_fraction": 0.05473,
  "premium_components_gbp_per_mwh": {
    "sleeving_fee": [1.0, 5.0],
    "balancing_imbalance": [2.0, 3.0],
    "rego_certificates": [1.0, 2.0]
  },
  "calculation_rule": {
    "central": "industrial_grid_electricity_cost.total_cost_gbp_per_kwh + 0.010",
    "low": "industrial_grid_electricity_cost.total_cost_gbp_per_kwh + 0.005",
    "high": "industrial_grid_electricity_cost.total_cost_gbp_per_kwh + 0.020"
  },
  "description": "Delivered price of onshore wind electricity bought through a sleeved corporate PPA or green tariff. The energy component of onshore wind (AR7a CfD £72.24/MWh in 2024 prices; UK onshore PPA fair value about £70/MWh) is not above current wholesale baseload. The premium therefore represents contracting and delivery costs that grid supply does not carry: a supplier sleeving fee (£1–5/MWh), balancing and imbalance responsibility (£2–3/MWh) and REGO certificates (about £1–2/MWh in 2026), giving about £4–10/MWh bottom-up. The 2026 retail premium for sleeved or matched renewable tariffs is 0.5–1.5 p/kWh, and up to 2.0 p/kWh for technology-specific tariffs. The central case adds 1.0 p/kWh to the grid delivered price; low and high add 0.5 and 2.0 p/kWh. Network, policy and CCL charges are assumed equal to grid supply.",
  "source": "Grid price plus sourced green-supply premium (see research_notes/wind_electricity_price_premium.md).",
  "reference": [
    "https://www.gov.uk/government/statistics/quarterly-energy-prices-june-2026",
    "https://www.gov.uk/guidance/climate-change-levy-rates",
    "https://www.gov.uk/government/publications/contracts-for-difference-cfd-allocation-round-7-results",
    "https://veyt.com/press-releases/uk-ppa-press-release/",
    "https://www.clearsightenergy.com/glossary/sleeved-ppa/",
    "https://www.clearsightenergy.com/glossary/regos/",
    "https://connection-technologies.co.uk/business-energy/renewable-business-energy-green-tariffs-uk-2026"
  ]
}
```

`run_master_MILP.py` reads only `central_value`, so this block works as written. The extra fields are for documentation.

### Knock-on changes to check before re-running

1. **`08_Parameters/MILP_scenarios.json` → `ELECTRICITY_RENEWABLE_CPPA`.** Keep the scenario, but rebase it from "1.05 × grid" to the sourced high case: `cost_rule = {"type": "absolute_gbp_per_kwh", "value": 0.20271}`. Otherwise it duplicates the new central case.
2. **OAT and Sobol premium ranges** (`MILP_OAT_sensitivity_analysis_parameters.json`, `MILP_stochastic_optimisation_parameters.json`). These are fractions relative to grid, centred on 0. Re-centre them on 0.0547, or keep them and state that they are measured from parity.
3. **`06_Electricity` enforces parity.** `run_transition.py:118` raises an error unless `cppa_tariff_rule == "annual_grid_price_parity"`, and `validate_roadmap.py:60–66` checks parity numerically. The decarbonisation roadmap needs a new rule, for example `"annual_grid_price_plus_premium"` with `premium_gbp_per_kwh: 0.010`, before it can use a wind premium.
4. **Paper text.** Update Table 13 and §2.3 so wind is no longer described as "Study assumption: grid-price parity". Also update the abstract and §3.1 cost figures ("annual network cost fell by 6.5%").

## Sources

- Linehan, C. P. et al. (2026), MSc Research Paper, §2.3, Table 13, Table 18 and Figure 4. `09_Documentation/01_Research_Papers/(Research Paper)Cian.pdf`
- Qian, V., Research Paper, §2.5.1. `09_Documentation/01_Research_Papers/QIAN Vanessa Research Paper .pdf`
- [DESNZ — CfD Allocation Round 7 results](https://www.gov.uk/government/publications/contracts-for-difference-cfd-allocation-round-7-results/contracts-for-difference-allocation-round-7-results-accessible-webpage)
- [Energy UK — AR7 onshore results explainer (Feb 2026)](https://www.energy-uk.org.uk/wp-content/uploads/2026/02/Energy-UK-explains-AR7-onshore-results-11-February-2026.pdf)
- [POST — Contracts for Difference and the economics of renewable deployment](https://post.parliament.uk/contracts-for-difference-and-the-economics-of-renewable-energy-deployment/)
- [Veyt — UK PPA market and onshore wind PPA prices](https://veyt.com/press-releases/uk-ppa-press-release/)
- [Clearsight Energy — Sleeved PPA](https://www.clearsightenergy.com/glossary/sleeved-ppa/)
- [Clearsight Energy — REGOs](https://www.clearsightenergy.com/glossary/regos/)
- [Clearsight Energy — Green tariff](https://www.clearsightenergy.com/glossary/green-tariff/)
- [Connection Technologies — Renewable business energy 2026](https://connection-technologies.co.uk/business-energy/renewable-business-energy-green-tariffs-uk-2026)
- [Smarter Business — UK energy market report, 1 July 2026](https://smarterbusiness.co.uk/market-reports/uk-energy-market-report-01-july-2026/)
- [Team Energy / Cornwall Insight — UK wholesale prices, 22 June 2026](https://www.teamenergy.com/discover/uk-wholesale-electricity-prices-category/uk-wholesale-energy-prices-22-june-2026/)
