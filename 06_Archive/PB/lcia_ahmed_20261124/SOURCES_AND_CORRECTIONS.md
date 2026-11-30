# Scientific corrections and evidence register

Assessment revision: 11 November 2026. Development is confined to `07_PB`.
The original `results/` screening outputs and `run.py` entry point are retained.
The improved entry point is `assess.py`, writing `results_v2/`.

## Method and database compatibility

[Hartmann et al., Scientific Data 13, 970 (2026)](https://doi.org/10.1038/s41597-026-07797-w) and the [pinned PBAESA repository](https://github.com/RWTH-LTT/pbaesa/tree/d9329215521feba86005caac65bfa7d0404efb5a) remain the basis for characterisation, nitrogen accounting, global safe operating spaces and allocation. Eight flow-based methods plus the special nitrogen method produce nine indicators; these do not represent complete coverage of all nine PB domains. The package's characterisation and threshold versions are kept together.

The 3.10.1 published CF workbook is unchanged. The local LCI is ecoinvent 3.12 cut-off. This is a documented compatibility adapter, **not a validation that the two database versions are interchangeable**. Matching requires UUID and environmental metadata, or unique identical metadata; four chemical aliases additionally require a verified CAS number, same UUID, both compartment levels and unit. Eight entries qualify; six were active in the original screening.

| Modern database name | Published factor name | CAS | Identity evidence |
|---|---|---|---|
| Bromotrifluoromethane | Methane, bromotrifluoro-, Halon 1301 | 75-63-8 | [OSHA chemical data](https://www.osha.gov/chemicaldata/592) |
| Bromochlorodifluoromethane | Methane, bromochlorodifluoro-, Halon 1211 | 353-59-3 | [NIST Chemistry WebBook](https://webbook.nist.gov/cgi/cbook.cgi?ID=C353-59-3&Mask=2000) |
| Bromomethane | Methane, bromo-, Halon 1001 | 74-83-9 | [NIST Chemistry WebBook](https://webbook.nist.gov/cgi/cbook.cgi?ID=C74839&Mask=608) |
| Methyl isobutyl ketone | 4-Methyl-2-pentanone | 108-10-1 | [NIST Chemistry WebBook](https://webbook.nist.gov/cgi/cbook.cgi?ID=C108101&Mask=C&Units=SI) |

No factor is extrapolated across air/soil/water compartments. Candidate changes for isobutane, unspecified hydrocarbons and forestry-soil pesticides require characterisation-model review. The remaining same-UUID conflicts include organic-carbon stock/change and pyrethrin naming: sharing an identifier alone is insufficient evidence of equivalent meaning.

`active_unmatched_flows.csv` covers all unit demands evaluated, including alternatives and liquid-gas scenarios. Its maximum absolute amounts are **not annual network emissions**. `priority_unresolved_annual_inventory.csv` separately calculates signed annual amounts for selected priority unresolved flows through the selected routes. These diagnostic unit-mass methods are excluded from PB impact and budget calculations. Mass is not an impact ranking; a tiny ozone-depleting emission may matter more than a large weakly characterised flow. New activities may expose additional unmatched flows in future runs.

## Materials and quantities

The SuperPro `overall_component_input` records in `manufacturing_inputs_20261024.csv` provide the following pure-component amounts per batch. Stream-detail records are not added again.

| Component | kg/batch | Treatment |
|---|---:|---|
| Sodium chloride | 101.02 | Retained global powder-market proxy |
| Acetic acid | 27.02 | Added global industrial acid-market inventory |
| Sodium hydroxide | 100.30 | Added RER market; reference kg is **without water** in 50% solution |
| Phosphoric acid | 15.75 | Added global industrial-grade market; reference kg is **without water** in 85% solution |
| Nitrogen | 1372.51 | Liquid-supply sensitivity only |
| Oxygen | 416.67 | Liquid-supply sensitivity only |

Industrial-grade activities are not pharmaceutical-grade validation. NaOH and phosphoric acid demand is the pure-component amount, not divided by the solution concentration. Such a division would double count the reference-product basis. Industrial N2 is not the PB nitrogen-fixation flow: its upstream LCI is characterised using the published method.

The saved network represents 861 batches/year. Current inventory arithmetic gives 873.16823 kg polymers/batch and 751.797846 tonnes/year. Annual routing is checked separately for every site and polymer, including recovery plus residual mass closure. Source per-year SuperPro values use a different plant schedule; they are not added to network-scaled per-batch values.

The [BioPhorum June 2025 assembly-weight study](https://www.sartorius.com/download/1750490/single-use-waste-during-manufactuing-of-mabs-publication-en-sartorius-data.pdf), Appendix A, supports median assembly weights, including packaging. It does not supply the present complete resin composition or tubing quantities. Its discussion says packaging represents 30–40% of these assembly weights and cardboard is generally excluded. Hence no extra packaging uplift is applied, but packaging resin shares remain uncertain.

The [Maxicaps MR datasheet](https://www.sartorius.com/download/1413402/maxicaps-mr-datasheet-en-b-pdf-data.pdf), page 4, lists 17.6 kg as the MR6 dry weight, with a distinct packaged weight. This confirms the source number, **not that each SuperPro “Dft DEF Cartridge” is an MR6**. Its configuration, filter area and material composition require confirmation before changing 246.4 kg/batch of represented filters.

[Reiners et al. (2026)](https://doi.org/10.1002/bit.70297) supports concern about tubing and filter omissions, and reports site-specific 11% bioreactor and 2% mixing-bag defects. These are not universal measured rates for this network. The original `1 + defect_rate` convention is retained for comparability; converting a rejection probability to replacement demand would instead require `1 / (1 - rate)`, once the definition is established. The paper's omitted tubing/filter/packaging total is not a measured tubing-to-bag ratio for our plant.

Seven assembly rows do not close exactly against their polymer sums. The largest row discrepancy is about 1.125%; this is not silently rounded away. A separate mass-normalisation scenario scales each assembly's listed polymer masses to its stated assembly total, retaining composition proportions and selected route shares. It is an assumption sensitivity, not proof of actual composition. Three unmapped consumables (100 mL T-flask, 14 mL test tube, 2.2 L roller bottle) remain explicit inventory gaps.

TPE still uses flexible TDI polyurethane foam; EVOH still uses EVA. Neither is verified as an equivalent resin inventory. Replacing them with another guessed polymer would not improve accuracy. `uncertain_proxy_contributions.csv` quantifies their importance; supplier composition and appropriate background LCIs are required.

## Utilities and system boundary

The recorded electricity is 73,285.909091 kWh/batch, giving 63,099,167.727 kWh/year at 861 batches. Saved grid plus wind purchases reconcile with this exactly within the numerical tolerance. This validates arithmetic, not the adequacy of the process demand. Wind is represented by high-voltage production, whereas the grid activity is medium-voltage supply; delivery losses and procurement interpretation need review.

Steam conversion uses 2257 MJ/tonne; cooling conversion uses water mass × 4.184 kJ/(kg K) × temperature change. Unit conversions are dimensionally consistent. The existing 5 K chilled-water temperature difference and the -15 °C background refrigeration service remain engineering proxies. Explicit 3 K and 10 K scenarios show the effect of thermal-duty assumptions, not statistical confidence bounds. The utility electricity boundary must be checked against the purchased WFI and cooling LCIs before claiming all overlapping utility electricity is excluded.

Accounting rules enforced by tests:

- Full WFI supply once, plus actual fresh utility-water purchases; no second fixed-WFI mains-water burden.
- Wastewater treatment once for discharge plus reuse; reduced purchases already represent water savings, so no extra avoided-water credit.
- Virgin resin and the selected waste route once. Recycling recovery losses follow the route model. External virgin displacement is only in the separate credit sensitivity.
- Saved biomass route is external heat. No simultaneous natural-gas displacement or gas-upgrading burden; external heat and nutrient substitution are sensitivity credits. Actual heat-conversion/combustion inventory is still missing.
- No internal electricity reduction is combined with the same external energy credit in the saved cases.

These are foreground accounting checks. They are not proof that all nested background activities and every utility service boundary are complete. The [ecoinvent system-model documentation](https://support.ecoinvent.org/system-models) distinguishes cut-off from consequential substitution. The external-credit scenario is a declared system-expansion sensitivity using cut-off background LCIs, not a fully consequential ecoinvent model. `tools/audit_waste.py` inspects reference-product signs and negative energy-exchange candidates in the selected local waste activities; negative waste outputs are not mistaken for credits.

## Environmental budgets

Use the published 2022 **GB Chemicals nec** total-FCE and total-GVA factors separately. Their scope already includes the paper's population/geographical allocation; do not multiply by UK population again or add overlapping sector budgets.

The paper recommends disaggregation using attributable economic value, for example turnover:

`B_network = SOS × published_sector_factor × (pharma_value / chemicals_value) × (network_value / pharma_value)`

The two shares simplify to `network_value / chemicals_value`. All values in that share need consistent scope, currency, year and price basis. Choosing turnover for disaggregation is a declared convention compatible with the paper's example; it does not make turnover synonymous with FCE or GVA. Do not divide network turnover by sector GVA, or mix direct and total measures in one ratio.

The [ONS ABS Sections A–S workbook](https://www.ons.gov.uk/businessindustryandtrade/business/businessservices/datasets/uknonfinancialbusinesseconomyannualbusinesssurveysectionsas/current), Section C, SIC 21, reports 2022 turnover £27.335 billion and approximate GVA £9.791 billion. The downloaded workbook and its hash are retained. aGVA is contextual information, not a replacement denominator for turnover. SIC 21 is pharmaceutical manufacturing, not a perfect match for a multi-site mAb network with additional industrial-symbiosis services.

An EXIOBASE-to-ONS concordance and matching Chemicals nec economic denominator, plus the network's attributable economic value, are missing. Therefore **no numerical pharmaceutical-only or network entitlement is asserted**. `data/economic_allocation.json` records these missing inputs. The default budget and ratio are blank with `missing_matched_economic_values`, not zero, infinity, or an implied pass. Verified sector budgets and the required sector share are calculable. The original 0.1% share survives only in the explicitly labelled historical comparison, never as the new recommended quota.

## Priorities and scientific status

1. Obtain supplier-confirmed SUT weights/resin composition and reconcile utility service boundaries, especially TPE, filter configuration, electricity and cooling. These dominate uncertainty; also confirm N2/O2 supply form.
2. Resolve priority compartment-sensitive and unsupported CFs with PBAESA authors/model documentation, or run a separately licensed 3.10.1 reference project. Add missing media/buffers, SUT fabrication, transport/cold chain and incremental reuse treatment from documented inventories.
3. Establish a reviewed 2022 sector concordance and matched network economic value; then run total-FCE versus total-GVA and documented economic-value scenarios.

The implementation and arithmetic are suitable for supervisor/methodological review. The complete footprint, exact polymer proxies and absolute-sustainability conclusion are **not validated**. Strict mode deliberately refuses to certify them.


## Allocation corrections, 19 November 2026

- **Retired:** network direct-GVA share × total-GVA factor. EXIOBASE total GVA of GB Chemicals nec equals its gross output ((vL)_j = 0.99999995), so the matched key is the output share; the GVA key overstated the budget 2.1–2.3×.
- **Retired as an allocation:** the illustrative 0.1% share. It implies $10.89/g, below the SuperPro unit cost of $92.10/g.
- **Relabelled:** $200/g is an unsourced assumption (scenario), not a verified input.
- **Added:** SuperPro unit production cost as the verified, conservative value basis; UK consumption-share sensitivity; price break-even and sector sensitivity.
- Inputs: `data/allocation_inputs_20261119.json`, `data/exiobase_reference_2022.json`. Code: `tools/allocation_review.py`. Report: `09_Documentation/02_Analysis_Reports/PB allocation methodology review.md`.

- **Published total-GVA factor error (later 19 Nov):** PBAESA `np.divide(V, total_output_array)` broadcasts (n,)/(n,1) to n×n and uses V_0/x_i. This reproduces all published total-GVA factors (max rel. error 3e-12); Hartmann Eq. 7 does not. GB Chemicals nec: Eq. 7 1.973e-4 vs published 4.161e-4. The total-FCE code weights row j by FR_j despite its comment (FR_i); the alternative reading is a lower-confidence companion. Details: `tools/alternative_allocations.py`, `data/exiobase_alternatives_2022.json`.
