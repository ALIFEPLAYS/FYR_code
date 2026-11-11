# Thesis-to-paper scientific change log

Substantive inventory, LCIA, optimisation and prospective-scenario changes from the submitted Master's thesis are listed here. Unchanged boundaries and visual or file-organisation work are excluded.

| Change | Explanation: thesis → journal-paper model | Evidence |
|---|---|---|
| SUT-001 — Tubing mass | Tubing inventory corrected from about 2× to 1× matching assembly mass, retaining its polymer composition. | User inventory |
| SUT-002 — Consumable defects | Adds 11% CultiBag and 2% Flexel defect uplifts to the previously unadjusted consumable inventory. | User rates |
| LCA-001 — Background database | Scores the current LCA workbook with ecoinvent 3.12 cutoff in place of 3.11 cutoff. | ecoinvent |
| LCA-002 — SUT manufacturing | Adds a separate 1.9 kg CO₂e/kg plastic supplier-stage fabrication proxy alongside virgin-resin production; it is not credited as displaced manufacture. | Reiners; Ramasamy |
| LCA-003 — Human health (DALY) | Adds a reporting-only ReCiPe (H) DALY score from eight human-health midpoints × damage factors. The direct endpoint validates the bridge; transport has no DALY coefficient. | RIVM; ecoinvent |
| LCA-004 — Climate method | Replaces ReCiPe GWP100 with IMPACT World+ v2.1 carbon footprint for model GWP coefficients; MILP equations are unchanged. | IMPACT World+ |
| LCA-005 — Water scarcity | Applies AWARE 2.0 basin factors to traced foreground tap water at the three sites; other background water retains its installed Brightway geography. | AWARE; WULCA |
| LCA-006 — Ecosystem quality | Adds reporting-only ReCiPe (H) total ecosystem quality from mapped activity inventories and credits. The SUT proxy contributes climate damage only; transport has no ecosystem coefficient. | RIVM; ecoinvent |
| BIO-001 — Residual biomass | Makes AD gas-supply versus external-steam substitution an exclusive site decision. The shared AD burdens remain and the avoided-service credits cannot stack. Samples the steam-route conversion efficiency in the stochastic study. | Workbook; SEAI; UK ETL |
| ELEC-001 — Electricity futures | Re-solves independent 2026–2040 annual cases using DESNZ real-price changes and NESO grid GWP; cPPA parity is conditional. A stable-market extension covers 2041–2050. | DESNZ; NESO |
| ELEC-002 — EfW credit | Updates only the EfW avoided-electricity GWP credit with the annual grid factor; the canonical heat credit and gross process factor remain fixed. | NESO; model |
| SCEN-001 — Polymer values | Tests weak, stable and supported recovered-polymer values as deterministic 2026–2040 stresses, not forecasts or probabilities. | Scenario input |
| REC-001 — Recycling cost | Replaces £89/t mechanical-recycling input cost with £436.86/t input in nominal 2026 GBP. | Volk; indices |
| REC-002 — Virgin substitution | Changes the avoided virgin-resin credit from 1.00 to 0.81 kg/kg recovered recyclate; physical recovery and revenue are unchanged. | Volk |
| UNC-001 — Uncertainty measure and source bounds | Maps Sobol points to triangular marginals with nominal modes; replaces the SUT mass, electricity-price and grid GWP ±20% ranges with traceable source envelopes; links sampled grid GWP to the workbook EfW electricity credit. | Reiners; DESNZ; NESO; model inventory |

All changes above are implemented. Full assumptions, linked sources and verification notes appear in the detailed records below.

## Detailed change records

### UNC-001 — Uncertainty sampling and selected bounds

**Earlier analysis:** The stochastic runner mapped scrambled Sobol coordinates uniformly across the JSON bounds. SUT mass, delivered-grid price and grid GWP each used a symmetric ±20% interval.

**Journal-paper model:** Each sampled dimension now has a triangular marginal with the *live nominal model value as its mode*. The three selected bounds are source informed as follows. Reiners' 360 kg hybrid-SUT consumables at **2,000 L** become a conditional **320.175 kg/1,000 L batch** lower envelope: assume half the mass scales with vessel volume (0.75 overall factor), add their 16% packaging allowance, then apply the current model's mass-weighted defect factor 1.0222717 once. The nominal model mass is **873.168 kg/1,000 L batch**, already inclusive of embedded packaging and defects; its **10% buffer** sets the upper bound at **960.485 kg**. These are different facility designs, and the partial scaling fraction is an explicit assumption, not a measured Reiners 1,000 L inventory. The grid and cPPA prices now share one **0.898317–1.016352** multiplier around their unchanged **£182.71/MWh** 2026 modes. The bounds are the minimum (2029, £164.131/MWh) and maximum (2040, £185.698/MWh) of the DESNZ Reference delivered-price path over the primary 2026–2040 study, divided by the 2026 value. They are a temporal stress envelope in the 2026 uncertainty run, not a fitted 2026 price distribution; the previous independent cPPA −10%/+25% premium and 2026 FFP price envelope are superseded in this run. The grid-GWP factors are **1.000000–1.313776** around the canonical ecoinvent factor (**0.272552 kg CO₂e/kWh**). NESO ES1 2026 generation-mix scores determine only ratios: the Holistic Transition ratio is the nominal/lower endpoint and the Falling Behind ratio gives **0.358072 kg CO₂e/kWh** after anchoring the high-voltage component and retaining the fixed voltage increment. The one-year triangular spread is conditional on those pathway mappings; no future time trend or unsupplied future LCI is inserted into this uncertainty run.

**Sources:** [Reiners et al. (2026)](https://doi.org/10.1002/bit.70297); [DESNZ EEP 2024–2050, Annex M](https://www.gov.uk/government/publications/energy-and-emissions-projections-2024-to-2050); [NESO FES2025 ES1](https://www.neso.energy/data-portal/future-energy-scenario-electricity-supply-data-table-es1/electricity_supply_data_table_es1_2025); validated 1,000 L inventory and the existing generation-to-LCA bridge. The detailed arithmetic and remaining assumed bounds are in `IS_MILP_master/inputs/UNCERTAINTY_BOUND_AUDIT.md`.

**Verification:** The JSON is authoritative for the stochastic runner, and the resolved parameter table and run manifest state the triangular measure. Reiners-derived packaging and defect uplifts are applied only to the literature lower bound, since the model central inventory contains them. The sampler reconstructs the EfW electricity export as **0.6 kWh/kg plastic** from the workbook's named electricity-credit stage and links that GWP credit to each sampled grid factor; EfW heat and gross treatment remain fixed. The other unchanged electricity LCA ranges are not presented as NESO-derived estimates. The stochastic runner checks that both realised tariffs share the same multiplier and preserves exact 2026 nominal parity; the separate OAT analysis retains its cPPA switching test.

### SUT-001 — Tubing mass

**Thesis:** Tubing source rows were approximately **2.0 ×** matching assembly mass.

**Journal-paper model:** Tubing is reconstructed as **1.0 ×** matching assembly mass, preserving polymer composition.

**Sources:** **N/A — user-specified inventory correction.**

**Verification:** Implemented in the current LCA workbook.

### SUT-002 — Consumable defects

**Thesis:** No explicit defect uplift.

**Journal-paper model:** **11%** uplift for CultiBag bioreactors and **2%** for Flexel mixing bags.

**Sources:** **N/A — rates supplied for this model refinement; no external reference stored in the repository.**

**Verification:** Implemented in the current LCA workbook.

### LCA-001 — Background database

**Thesis:** **ecoinvent 3.11 cutoff**.

**Journal-paper model:** **ecoinvent 3.12 cutoff**.

**Sources:** **ecoinvent database v3.12, cutoff system model.**

**Verification:** Implemented and scored in the current local ecoinvent 3.12 workbook.

### LCA-002 — SUT manufacturing burden

**Thesis:** Polymer-production burden only.

**Journal-paper model:** Add **up to 1.9 kg CO2e/kg modelled SUT plastic** as a separate bundled supplier-stage fabrication proxy covering supplier transport, cleanroom assembly and gamma sterilisation. It replaces granular moulding/extrusion fabrication factors and does not replace virgin resin production.

**Sources:** [Reiners et al. (2026)](https://doi.org/10.1002/bit.70297), citing and interpreting [Ramasamy (2018)](https://discovery.ucl.ac.uk/id/eprint/10048939/).

**Verification:** Implemented at the upper-bound 1.9 value; reported separately from polymer production.

### LCA-003 — Human-health endpoint KPI

**Thesis:** No human-health endpoint KPI.

**Journal-paper model:** Report **ReCiPe 2016 Endpoint (H), Human Health** in **DALY/yr**, including BAU comparison. DALY is constructed explicitly from ReCiPe (H) midpoints and human-health damage factors; the installed direct endpoint is a validation comparator only. Reporting only; no effect on optimisation.

**Sources:** [RIVM ReCiPe 2016 report](https://www.rivm.nl/bibliotheek/rapporten/2016-0104.pdf); [ecoinvent 3.12 LCIA implementation](https://support.ecoinvent.org/hubfs/Knowledge%20Base/Database/Releases/3.12/LCIA%20Implementation%20v3.12.pdf).

**Verification:** Implemented in the current LCA workbook and reporting outputs; 2026 BAU 35.962535 and optimum 10.604703 DALY/year. See endpoint feed-through audit below.

### LCA-004 — Climate method

**Thesis:** ReCiPe 2016 midpoint (H), climate change, GWP100.

**Journal-paper model:** **IMPACT World+ v2.1 Carbon footprint / Climate change short term (GWP100), IPCC AR6**. All `gwp` coefficients and downstream results use this method; the optimisation equations are unchanged.

**Sources:** [IMPACT World+ v2.1](https://www.impactworldplus.org/version-2-1/); [official v2.1 package](https://doi.org/10.5281/zenodo.14041258).

**Verification:** Implemented in the current coefficient workbook and downstream results.

### LCA-005 — Water-scarcity regionalisation

**Thesis:** IMPACT World+ footprint AWARE factors were used without an explicit geographic audit.

**Journal-paper model:** Retain **IMPACT World+ v2.1 AWARE 2.0**. Audit found the reduced ecoinvent footprint method is world-generic. Only the traced foreground tap-water contribution is replaced with annual non-agricultural basin factors (Oxford **4.05**, Cambridge **4.37**, Slough **4.05 m³ world-eq/m³**); all other background columns retain native Brightway geography. Site-agnostic scenarios use the UK country factor **2.29**.

**Sources:** [AWARE 2.0 dataset](https://doi.org/10.5281/zenodo.15133241); [WULCA implementation guidance](https://wulca-waterlca.org/what-is-aware/download-aware-factors/).

**Verification:** Implemented in LCA decomposition, model-facing exports and site-resolved reporting.

### LCA-006 — Ecosystem-quality endpoint KPI

**Thesis:** No ecosystem endpoint KPI.

**Journal-paper model:** Report **ReCiPe 2016 Endpoint (H), total ecosystem quality** in **species·year/year** for BAU and solved cases. Brightway scores the mapped production, utility, water, wastewater, treatment and substitution activities; the manual SUT fabrication adder receives only its documented climate-damage proxy. This KPI does not enter the objective or constraints. Transport has no ecosystem inventory in the supplied model and is not assigned an invented endpoint factor.

**Sources:** [RIVM ReCiPe 2016 report](https://www.rivm.nl/bibliotheek/rapporten/2016-0104.pdf); [ecoinvent 3.12 LCIA implementation](https://support.ecoinvent.org/hubfs/Knowledge%20Base/Database/Releases/3.12/LCIA%20Implementation%20v3.12.pdf); `ECOSYSTEM_ENDPOINT_AUDIT.md`.

**Verification:** Implemented, rebuilt and reported in routing and prospective results; 2026 optimum 0.019200 versus BAU 0.088627 species·year/year. See endpoint feed-through audit below.

### BIO-001 — Residual-biomass destination

**Thesis:** Fixed AD biomethane credit for displaced fossil-gas supply.

**Journal-paper model:** Make the residual-biomass destination an **exclusive site-level MILP choice** between the original AD gas-supply credit and AD biomethane used to displace generic external steam. Common AD, upgrading and digestate burdens are retained; the two avoided-service credits cannot stack. Steam substitution uses 4.3663 m³ biomethane/batch, 36 MJ/m³ and illustrative 85% useful-steam conversion, with uncapped external offtake and zero unquantified incremental delivery cost. BAU retains the gas route.

**Sources:** Active ecoinvent-scored route-factor workbook; [SEAI biomass boiler guide](https://www.seai.ie/renewable-energy/bioenergy/biomass-heating/Biomass-Boilers-Implementation-Guide.pdf); `electricity_decarbonisation_simulation/archive/notes/BIOMASS_ROUTE_DECISION.md`.

**Verification:** Implemented and solved; the cost-plus-carbon optima select the steam route. Biomass-to-polymer was screened but **not implemented** because a residue-specific yield and process inventory are unavailable.

**Uncertainty extension:** The stochastic analysis samples the useful-steam conversion efficiency as a triangular **0.80/0.85/0.96** fraction, using the [UK Energy Technology List industrial steam-boiler range](https://assets.publishing.service.gov.uk/media/6669b1a043c77d8616f76068/TIL_Boilers_April_2020.pdf) as a transferred engineering sensitivity around the existing 85% mode. Only the workbook-scored displaced-steam term and physical useful-steam output change; the old gas-supply credit is removed from the steam route at every draw. Both routes remain selectable, and the stochastic decision signature now records each site's selected biomass route. All 2,035 feasible optima in the regenerated 2,048-point run still select external steam at all three sites; 13 draws are infeasible and none fail technically. Feedstock gas yield, offtake, route cost and the regional steam LCA activity remain fixed because no residue-specific measurements or route-specific estimates support continuous bounds for them. The range is **not** a full biomass-pathway uncertainty distribution.

### ELEC-001 — Prospective electricity and circularity scenarios

**Thesis:** Static reference-year electricity tariff and grid GWP in the thesis optimisation.

**Journal-paper model:** Solve **independent annual optima for 2026–2040** under two electricity-access cases, three recovered-polymer value cases and two objectives (90 scenario-years; 180 optima), plus 15 annual BAU comparators and a separate 2041–2050 stable-market extension. Use DESNZ wholesale-price changes in constant 2026 GBP and a fixed real delivery adder. Grid GWP starts at the canonical ecoinvent GB medium-voltage consumption-market factor in 2026 (**0.272552 kg CO₂e/kWh**); mapped NESO FES 2025 Holistic Transition domestic generation changes the *high-voltage component relative to its own 2026 value*, while the canonical high-to-medium-voltage increment stays fixed. The raw NESO 2026 proxy (**0.082774 kg CO₂e/kWh**) is retained for audit but is not substituted as an absolute consumption-market factor. cPPA access uses **annual grid-tariff parity** as a conditional comparator; the earlier 10% discount is superseded. No inter-year investment or storage state is inferred.

**Sources:** [DESNZ Energy and Emissions Projections 2024–2050](https://www.gov.uk/government/publications/energy-and-emissions-projections-2024-to-2050); [NESO FES 2025 ES1](https://www.neso.energy/data-portal/future-energy-scenario-electricity-supply-data-table-es1/electricity_supply_data_table_es1_2025); `electricity_decarbonisation_simulation/README.md`.

**Verification:** The 2026 annual input reproduces the canonical grid factor exactly; 2026 zero-override MILP identity passes. The 2026–2040 run passes the annual and roadmap validators (180 annual optima and 15 BAU comparators). The future electricity pathway updates GWP, while other endpoint factors retain the current LCI.

### ELEC-002 — Grid-linked EfW electricity credit

**Thesis:** Reference-year avoided-grid electricity factor held fixed in the route coefficient.

**Journal-paper model:** Update the **electricity** part of the EfW avoided-energy credit with each year's anchored grid GWP and re-solve the annual MILP; retain the canonical heat credit and gross EfW process factor. The 2026 EfW electricity credit therefore reproduces the canonical workbook, and later changes come from NESO's relative pathway. Export the complete yearly EfW coefficient and route comparison.

**Sources:** Active MILP route coefficients; [NESO FES 2025 ES1](https://www.neso.energy/data-portal/future-energy-scenario-electricity-supply-data-table-es1/electricity_supply_data_table_es1_2025); `electricity_decarbonisation_simulation/outputs/efw_pathway_2026_2050.csv`.

**Verification:** The exported 2026–2040 EfW coefficient and policy route margin match the annual optimiser calculations to numerical precision. The 2026 avoided-electricity credit is **0.6 × 0.272552 = 0.163531 kg CO₂e/kg plastic**; later years use the anchored grid factor. Results remain conditional on the documented waste-electricity mapping.

### SCEN-001 — Recovered-polymer value sensitivity

**Thesis:** Fixed reference recovered-polymer values.

**Journal-paper model:** Test three **deterministic, provisional** value paths: weak (1.00 to 0.50), stable (1.00), and supported demand (1.00 to 0.82) from 2026 to 2040. Re-solve each annual objective/access combination; these paths are stress tests, not price forecasts or probabilities.

**Sources:** User-defined scenario assumptions in `electricity_decarbonisation_simulation/inputs/polymer_value_scenarios.csv`; no empirical future recyclate-price series is claimed.

**Verification:** Implemented in the 180 annual optima.

### REC-001 — Mechanical-recycling cost

**Thesis:** **£89/t input**.

**Journal-paper model:** **£436.86/t input, nominal GBP 2026**, derived from €400/t (2019). The active value is not converted again downstream.

**Sources:** [Volk et al. (2021)](https://doi.org/10.1111/jiec.13145), using Plasticker (2019) price differences; [Eurostat German HICP](https://ec.europa.eu/eurostat/databrowser/view/prc_hicp_ainr/default/table?lang=en); [ECB reference exchange rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html).

**Verification:** Implemented and reconciled.

### REC-002 — Virgin-material substitution

**Thesis:** **1.00 kg virgin/kg recovered recyclate** credit.

**Journal-paper model:** **0.81 kg virgin/kg recovered recyclate**. Physical recovery and revenue remain unchanged. The credit replaces virgin-polymer production only, never SUT component manufacturing.

**Sources:** [Volk et al. (2021)](https://doi.org/10.1111/jiec.13145), recommended mechanical-recycling substitution ratio **1:0.81**, with reference to prior literature.

**Verification:** Implemented in the current LCA workbook.

## Related recycling values retained unchanged

These are not thesis-to-paper changes, but their sources are recorded here because they remain active alongside REC-001 and REC-002.

| Parameter | Active value | Source(s) |
|---|---:|---|
| Recycled LDPE/LLDPE output value | **£740/t recovered output** | [OPIS EU recycled-plastics market report](https://www.opis.com/resources/energy-market-news-from-opis/eu-recycled-plastic-market-battled-weak-demand-low-cost-virgin-prices-in-june/) and [HMRC July 2026 exchange rate](https://www.trade-tariff.service.gov.uk/exchange_rates/view/2026-7). |
| Recycled PP output value | **£835/t recovered output** | [OPIS EU recycled-plastics market report](https://www.opis.com/resources/energy-market-news-from-opis/eu-recycled-plastic-market-battled-weak-demand-low-cost-virgin-prices-in-june/) and [HMRC July 2026 exchange rate](https://www.trade-tariff.service.gov.uk/exchange_rates/view/2026-7). |
| Recycled TPE output value | **£1,200/t recovered output** | [TPE-SEBS recyclate listing](https://www.plastech.biz/en/b2b-marketplace/TPE-SEBS-transparent-soft-regrind-105935), [Sartorius single-use assembly information](https://shop.sartorius.com/gb/p/single-use-assemblies/M_Single_use_Assemblies), and [HMRC July 2026 exchange rate](https://www.trade-tariff.service.gov.uk/exchange_rates/view/2026-7). |
| Mechanical-recycling recovery yield | **80% LDPE/LLDPE/PP; 70% TPE** | **N/A — retained model assumptions; no external reference stored in the repository.** |

## DALY calculation detail

The reported endpoint is calculated as:

`human_health_daly = sum_i(ReCiPe_midpoint_i × human_health_damage_factor_i) + manual_SUT_climate_DALY`

The eight contributing ReCiPe 2016 Hierarchist midpoint pathways are **climate change, ozone depletion, ionising radiation, photochemical ozone formation (human health), fine particulate-matter formation, human carcinogenic toxicity, human non-carcinogenic toxicity, and water consumption**. The separately reported IMPACT World+ `water_scarcity` KPI does not feed this equation; ReCiPe water-consumption potential does. Fossil-resource use feeds ReCiPe resource scarcity, not human-health DALY.

For complete mapped activities, midpoint scores come from the ecoinvent 3.12 inventories used for manufacturing utilities and WFI, virgin polymer production, autoclave electricity, plastic treatment/recycling and avoided virgin/energy credits, wastewater treatment and water-supply credits, and biomass treatment/substitution. The processed SuperPro master already retains boundary outputs and vent components (including CO2, nitrogen and oxygen), so no additional report-extraction step was added. It contains no measured foreground particulate, radionuclide or toxic-release inventory; those pathways therefore come from the mapped ecoinvent supply chains and treatment processes rather than invented site emissions.

The **up-to-1.9 kg CO2e/kg SUT** manual proxy has no full LCI. It contributes only `1.9 × 9.28e-7 = 1.7632e-6 DALY/kg SUT plastic` through the climate midpoint, exactly once. The direct ecoinvent ReCiPe Endpoint (H) total is checked against the midpoint bridge and is never added to it.

## Endpoint feed-through audit (current code and workbook)

The following describes **scored model activities**, not a measured site-emission inventory. The route-factor workbook stores scores by life-cycle stage, but it does not export a per-elementary-flow contribution analysis. Thus, specific amounts of CO₂, NOₓ, SO₂, particles, metals, water, or land occupation **cannot be asserted from this workbook alone**. They contribute only where they occur in the mapped ecoinvent activity inventories and have characterisation factors in the selected ReCiPe method.

| Model input / solved quantity | Activities and stages whose inventories feed both endpoints | Endpoint treatment and boundary |
|---|---|---|
| Manufacturing utilities and purchased electricity | The scored ecoinvent activities for GB medium-voltage grid electricity or onshore wind, chemical-industry steam heat, cooling energy, and ultrapure WFI water. Annual site electricity-source quantities select the grid or wind coefficient; fixed utilities and WFI scale with batches. | All characterised elementary flows in these background supply chains enter the respective endpoint factor. The prospective NESO pathway changes **grid GWP only**; it supplies no future elementary-flow inventory, so DALY and ecosystem factors for a given electricity source remain at their current ecoinvent values. |
| Virgin polymers, SUT fabrication, autoclave and end-of-life | Ecoinvent virgin-resin production, selected landfill/EfW/mechanical-recycling treatment, route-specific autoclave electricity, and avoided virgin resin for recovered material. EfW electricity and heat displacement are negative credits. | Production and treatment inventories are scored under both endpoints, with credits retaining their signs. The separate **1.9 kg CO₂e/kg SUT** fabrication proxy has no LCI: it receives **only** a climate-to-DALY or fossil-CO₂-to-ecosystem conversion once. It is never credited as displaced SUT manufacture. |
| Mains/utility water, WFI, wastewater and reuse | Ecoinvent water supply, ultrapure water, wastewater treatment and avoided tap-water supply from reuse, multiplied by the modelled water balances. | Their ReCiPe endpoint scores are included. The separate physical freshwater-withdrawal KPI and site-corrected IMPACT World+ AWARE scarcity KPI are **not** inserted into either ReCiPe endpoint equation. |
| Residual biomass | Ecoinvent AD treatment, upgrading electricity and digestate fertiliser substitution, followed by **one** avoided service: fossil-gas supply in BAU or generic external steam for the selected alternative. | Shared burdens and negative substitution credits are scored under both endpoints. No separate cultivated-biomass production, foreground boiler stack inventory, delivery transport or ash process is added. |
| HGV transport | The MILP supplies transport cost and GWP per kilometre; no route-specific transport endpoint LCI/factor is supplied. | Transport contributes to reported GWP and cost, **not** to DALY or ecosystem quality. NOₓ, particulate, ozone-formation or acidification damages from HGV transport must not be claimed as scored in either endpoint. |

**DALY calculation.** `brightway_lca_packaged/lca_pipeline/human_health_daly.py` constructs a Brightway characterisation-factor vector equal to the sum of eight ReCiPe 2016 (H) midpoint vectors multiplied by their human-health damage factors: climate change, ozone depletion, ionising radiation, photochemical ozone formation (human health), fine particulate-matter formation, carcinogenic toxicity, non-carcinogenic toxicity, and ReCiPe water consumption. The installed direct human-health endpoint is a validation comparator; it is **not added** to the midpoint bridge. The manual SUT proxy contributes climate damage only. `IS_MILP_master/code/run_master_MILP.py` multiplies those workbook DALY factors by fixed batches and the solved biomass, electricity, polymer-route and water quantities; transport has no DALY term. The 2026 annual outputs are **35.962535 DALY/year BAU** and **10.604703 DALY/year** for the parity/stable-market cost-plus-carbon optimum.

**Ecosystem calculation.** `brightway_lca_packaged/lca_pipeline/ecosystem_quality.py` uses the installed, unmodified **ReCiPe 2016 Endpoint (H) total ecosystem-quality** method directly, in species·year. It checks that the total characterisation vector equals the sum of its **12** ecosystem submethods, which cover terrestrial/freshwater climate damage, acidification, eutrophication, terrestrial/freshwater/marine ecotoxicity, land use, photochemical oxidant formation for terrestrial ecosystems, and aquatic/terrestrial water-use damage. The model does **not** build ecosystem quality by applying a single GWP-to-species factor to the whole LCI. The one exception is the manual SUT fabrication GWP-only proxy, converted through the installed fossil-CO₂ ecosystem factor. `run_master_MILP.py` multiplies workbook factors by the same solved quantity classes as DALY, with no transport ecosystem term. The 2026 annual outputs are **0.088627 species·year/year BAU** and **0.019200 species·year/year** for the same optimum.

Both endpoints are **reporting-only**. They do not enter MILP constraints, routing objectives or the carbon-price term. For actual stage contributions and numerical reconciliation, use `electricity_decarbonisation_simulation/input_data/current_canonical_lca.xlsx` (`lca_stage_breakdown`, `route_factor_matrix`) and `ECOSYSTEM_ENDPOINT_AUDIT.md`; the table above does not invent unexported elementary-flow shares.

## Regeneration status

The current ecoinvent 3.12 route-factor workbook is `electricity_decarbonisation_simulation/input_data/current_canonical_lca.xlsx`. The routing comparison, ecosystem audit, 2026–2040 annual factorial results (180 optima and 15 BAU comparators), and separate 2041–2050 stable-market extension have been regenerated. Dated earlier outputs and notes remain historical; the active regeneration sequence and limitations are in `electricity_decarbonisation_simulation/README.md`.
