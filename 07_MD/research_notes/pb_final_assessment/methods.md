# PB methods and allocation audit

Reviewed 19 November 2026. This is an evidence review; no model, database, source workbook or characterisation factor was changed.

## Which indicators and units are supported?

### Takeaway

The retained Hartmann/PBAESA method provides nine indicators across eight PB domains, because nitrogen and phosphorus are separate indicators of biogeochemical flows. Novel entities are unavailable, and several other domain control variables and regional assessments remain outside this method.

### Cited Findings

- Hartmann et al. (2026), published 4 July 2026, describes population plus economic allocation, characterisation of 2,684 elementary flows for standard/prospective ecoinvent 3.10.1, and a special agricultural nitrogen-supply extension. Climate and biosphere each use one control variable; regional burdens are excluded. Its land method characterises occupation, avoiding aggregation of annual transformation impacts over an arbitrary operating lifetime. — [Paper](https://doi.org/10.1038/s41597-026-07797-w), local PDF `/Users/a/Downloads/Allocation and characterisation factors for absolute environmental sustainability assessment(2026).pdf`, pp. 1–5.
- I independently read the retained CF workbook's `Characterization Factors` unit row and `Safe Operating Space` sheet. It has 2,684 flow records, eight ordinary indicator columns, and these matching native units and SOS values. Nitrogen is separate in the pinned implementation. — [Local workbook](../../../04_Planetary_Boundaries/vendor/pbaesa/pbaesa/data/Characterization%20factors_for_eco3101.xlsx), [pinned method](https://github.com/RWTH-LTT/pbaesa/tree/d9329215521feba86005caac65bfa7d0404efb5a).

| Indicator | Native unit | Global SOS retained |
|---|---|---:|
| Climate change | W/m², energy imbalance | 1 |
| Biosphere integrity | BII percentage points of loss | 10 |
| Ocean acidification | change in Ωarag | 0.688 |
| Stratospheric ozone depletion | DU depletion | 14.5 |
| Phosphorus cycle | Tg P/year into oceans from freshwater | 10 |
| Nitrogen cycle | Tg N/year agricultural supply | 62 |
| Freshwater use | km³/year consumptive bluewater | 4,000 |
| Atmospheric aerosol loading | AOD, dimensionless | 0.11 |
| Land-system change | million km² anthropogenic occupation | 85.1 |

- Nitrogen uses a 1e-9 kg-to-Tg factor on the added `N_supply` elementary flow at nitrogen nutrient-supply activities. Industrial nitrogen gas is not directly counted as agricultural fixation. Land occupation uses 1e-12 m²-to-million-km², with explicit exclusions such as existing forest and natural grassland. — [Paper](https://doi.org/10.1038/s41597-026-07797-w), p. 5; [local implementation](../../../04_Planetary_Boundaries/vendor/pbaesa/pbaesa/lcia.py).
- The local compatibility adapter requires UUID plus environmental metadata or unique identical metadata. Four chemical synonyms additionally require matching CAS, UUID, compartment, subcompartment and unit. Later category-specific overlays distinguish missing factors from explicit published zeros. — [Adapter](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/improvements.py), [mapping follow-up](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/flow_mapping_followup_20261114/mapping_corrections.json).
- The CF workbook SHA256 is `0a6449ae874acc2976bc922728da85815f22ce6b0e48c9c7d7e2980d30f60c9d`; allocation workbook SHA256 is `006a9e543ca6738f3d33bca5383020b75f0bcefc3c6e8e787ffb133d3f893443`. Original records identify allocation as Zenodo **17457702**, and characterisation as **20523866**. The current upstream README has those two dataset links reversed; follow record titles/paper references and pinned hashes. — [Allocation record](../../../04_Planetary_Boundaries/data/allocation_record.json), [vendor manifest](../../../04_Planetary_Boundaries/data/vendor_manifest.json), [upstream README](https://github.com/RWTH-LTT/pbaesa).

### Inferences

- Report scores as **characterised contributions of one annual network inventory in native PB units**. Do not append `/year` to all native units, relabel W/m² as kg CO₂e, or compare conventional GWP/water withdrawal/eutrophication factors with these budgets.
- Budgets are the SOS shares assigned to the hypothetical annual network using the retained method and annual economic reference. They are not independently renewed physical atmospheric stock allowances. No dynamic climate trajectory or cumulative carbon budget has been evaluated.
- The BII budget is 10 percentage points of allowed loss, not 10% of the numerical value one. Ωarag and ozone scores represent adverse changes, not the actual ocean saturation state or measured ozone concentration.

### Gaps

- Compatibility with ecoinvent 3.12 cut-off remains partial. The 14 November follow-up reports 470 not-fully-resolved active identities, including two partly mapped flows. Counts are neither impact-weighted coverage nor a completeness percentage; later inventories may add flows. — [Flow audit](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/flow_mapping_followup_20261114/remaining_flow_audit.json).
- Novel entities, green-water change, regional water/aerosol impacts, and the unrepresented climate/biosphere control variables have no complete result here. They must be unavailable, not zero.

## Which economic allocations can be reproduced?

### Takeaway

The later 14 November audit supplies concordance and matched EXIOBASE denominators absent from the older `economic_allocation.json`. Four numerical **conditional allocation scenarios** are therefore reproducible, while the network sales-price year, turnover/output equivalence and GVA remain assumptions rather than verified entitlement.

### Cited Findings

- NACE 21.1 and 21.2 map to EXIOBASE product `p24.d` Chemicals nec, then industry `i24.d`. I verified both public concordance entries online. — [NACE concordance](https://raw.githubusercontent.com/EXIOBASE/00-concordances-public/main/concordances/international/nace2_exiobase3p.csv), [industry concordance](https://raw.githubusercontent.com/EXIOBASE/00-concordances-public/main/concordances/exiobase/exiobase3p_exiobase3i.csv).
- I independently read `07_PB/data/Allocation Factors_2022.xlsx`, row 2620 for GB Chemicals nec: direct FCE `0.0001600290608500635`, total FCE `0.000853319862693829`, direct GVA `0.00005023836800925260`, total GVA `0.0004161413565987638`. — [Published local factors](../../../04_Planetary_Boundaries/data/Allocation%20Factors_2022.xlsx), [paper](https://doi.org/10.1038/s41597-026-07797-w).
- I independently read the retained EXIOBASE 3.9.6 2022 industry-by-industry `x.txt` and `factor_inputs/F.txt`: GB Chemicals nec output **44,744.2686398 million EUR2022/year**; direct GVA **16,233.03905808301 million EUR2022/year**. The six-component GVA is 7.54254898301 production taxes plus 16,225.4965091 consumption of fixed capital, with the other four selected components zero. This unusual source decomposition is retained transparently rather than reinterpreted as a measured wage/profit breakdown. The audit also checks output minus intermediate inputs, residual about 1.48e-7 million EUR. — [Extraction and scope](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/allocation_review.json); raw files under `/Users/a/Downloads/IOT_2022_ixi/`.
- Raw-file SHA256 values independently rechecked against provenance: `x.txt` `569fbfef627b42c504d586d9bb7f24319b5b38bac4c3028af31081ec93ea01c8`; `factor_inputs/F.txt` `069800d421c4c4c70c61e9e58e678e274be40a8c86a77c04682c2fbf1fca62e3`; `metadata.json` `d4b5faffa6d9c8ea9a7c46f0fd61fe75606a8869c1508d382e5f0f496fc073cd`. — [Provenance](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/provenance.json).
- The same-vintage ONS YBGB index is **81.1 in 2019**, **90.6 in 2022**, released 30 October 2026. These values match the saved conversion. — [ONS series](https://www.ons.gov.uk/economy/grossdomesticproductgdp/timeseries/ybgb).
- Retained hypothetical production is 861 × 4.65 = **4,003.65 kg/year**. At the inherited **$200/g** selling-price assumption this gives **$800.73 million/year**. Retained network GVA inputs are **$610.94–678.65 million/year**. Both inherit a USD2019-equivalent basis. These source inputs and the formulas are also present in `/Users/a/Downloads/FYR_Economic_Allocation.xlsx`; they are not independent measurements. — [Allocation audit](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/allocation_review.json), [saved delivered production](../../../06_Archive/05_Joint_MILP/with_LCA_carbon_valuation/results/comparison.csv).
- Formula: `EUR2022 = USD2019 / 1.2766 × (90.6 / 81.1) / 0.85276`. Multiplier `1.0261850479108974` gives network turnover **821.6971534136928 million EUR2022/year**, network GVA **626.9374931706838–696.4204827647305 million EUR2022/year**. — [Audit inputs, exchange-rate references and assumptions](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/allocation_review.json).
- Independent ONS workbook inspection confirms SIC21 2022 turnover **£27,335 million** and approximate GVA **£9,791 million**. These are contextual statistics, not denominators to mix with EXIOBASE turnover/output or FCE. — [ONS source](https://www.ons.gov.uk/businessindustryandtrade/business/businessservices/datasets/uknonfinancialbusinesseconomyannualbusinesssurveysectionsas/current), [retained workbook](../../../04_Planetary_Boundaries/data/ons/abssectionsas.xlsx), `Section C` 2022 SIC21 row.

| Conditional scenario | Network/sector disaggregation share | Global SOS fraction after sector factor |
|---|---:|---:|
| Turnover × total FCE | 0.018364299571605774 | 0.000015670621588910983 |
| Turnover × total GVA | 0.018364299571605774 | 0.000007642144536714124 |
| Low network GVA × total GVA | 0.038621079572805514 | 0.00001607182844673609 |
| High network GVA × total GVA | 0.042901423465617664 | 0.000017853056561000173 |

For indicator `c`, `budget[c] = SOS[c] × sector_factor × share`. All four columns reproduce the [saved conditional budgets](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/conditional_network_budgets.json).

### Inferences

- Use total FCE with turnover disaggregation as the retained central **conditional** comparison, and total GVA as a separate allocation perspective. Turnover is a within-sector output proxy; it is not FCE. GVA-based disaggregation is an alternative to turnover, not another multiplier.
- The pharma intermediate share cancels algebraically: `(pharma/chemicals) × (network/pharma) = network/chemicals` if every quantity shares one basis. The later direct concordance removes the need to invent a pharma-only economic quota.
- The factors already include population allocation and embodied upstream/downstream value. Do not multiply by UK population again, sum overlapping budgets, or combine total and direct factors.

### Gaps

- Network sales-price-year evidence, price realism, GVA derivation/scope, turnover as basic-price output, and pharmaceutical-specific deflation are unresolved. The general UK GDP deflator is a declared proxy. The GVA endpoints are not statistical bounds on all uncertainty.
- `data/economic_allocation.json`, `README.md` and `SOURCES_AND_CORRECTIONS.md` reflect the earlier missing-evidence state. Preserve that history but point current interpretation to the conditional 14 November evidence. Do not set the old config to `verified_inputs` merely to force numerical results.

## What does this establish before MILP integration?

### Takeaway

Arithmetic and method/source identity can be checked now. Environmental completeness and an unconditional PB entitlement cannot; every ratio must retain the selected inventory, accounting and economic assumptions.

### Cited Findings

- The original archived 0.1% Chemicals nec share is explicitly illustrative. Later conditional turnover share is 1.836429957%, **18.3643 times larger**, making utilisation 18.3643 times smaller at unchanged impacts. This is a denominator change, not a supply-chain improvement. — [Original summary](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/nine_indicator_summary.csv), [conditional audit](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/preconstraint_audit_20261114/allocation_review.json).
- Inventory and electrical-demand assumptions remain unresolved; the latest review retains 63.099168 GWh batch extrapolation as comparator and separately assesses 27.086780 and 52.086780 GWh engineering cases. Neither is verified as physical demand. TPE foam and SBR alternatives do not establish medical SEBS compound production. — [Latest audit](../../../06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/review/exploratory_readiness_20261116/README.md).

### Inferences

- Any climate crossing of 100% must be reconciled using **both** the same impact revision and the same allocation share. At the illustrative share, climate can exceed 100%; with the later conditional economic budgets, the same partial subtotal can be well below 100%. Both are arithmetically consistent, but neither establishes absolute sustainability.
- Keep original attributed inventories as the main accounting comparison. External substitution credits require a separately labelled sensitivity and cannot establish missing physical life-cycle coverage.

### Gaps

- Complete foreground inventory, pharmaceutical-grade background suitability, transport/cold chain, heat/gas conversion, supplier assembly/fabrication/sterilisation, missing consumables/media/buffers and unmatched elementary flows still prevent a complete AESA. The methods review did not calculate missing values or modify the MILP.
