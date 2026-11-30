# SuperPro flows missing or partly represented in the planetary-boundary inventory

> Copied on 30 Nov 2026 from ALIFEPLAYS/FYR_code `ced7c66` (`2a_PB-LCIA/`). The text is unchanged. Relative links were updated to this repository: `2a_PB-LCIA/` is now `04_Planetary_Boundaries/joint_milp_lcia/`, `1_SuperPro_Results/` is now `01_SuperPro/`, and `4_Joint_MILP/without_LCA/` is now `05_Joint_MILP/cost_only/`. Generated `results/` files are not kept in the repository.

The original SuperPro baseline uses 121 batches/year. Annual figures below use 861 batches/year from the [saved joint solution](../4_Joint_MILP/without_LCA/results/joint_supply_chain_results.csv). Quantities printed to two decimals in SuperPro retain that precision. The comparison uses the [PB route factors](../../04_Planetary_Boundaries/joint_milp_lcia/PB_LCIA_perkg.xlsx), the [underlying physical inventory](../../02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx) and the [reporting calculation](../../05_Joint_MILP/cost_only/testjoint_PB.py). Quantities in different tables often describe the same physical material. Each table states how to use it.

## Where to find each flow

All cell addresses below are Excel addresses. Each original XLS workbook has one worksheet, **Table p. 1**. The report sections are headings within that worksheet. The original file folder is [1_SuperPro_Results/rawSP_reports](../../01_SuperPro/rawSP_reports).

| Code | File in the original reports folder | Report title |
| --- | --- | --- |
| SR | [mab_fedbatch_1000_sut_SR.xls](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_SR.xls) | Materials & Streams Report |
| ICR | [mab_fedbatch_1000_sut_ICR.xls](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_ICR.xls) | Itemized Cost Report |
| EIR | [mab_fedbatch_1000_sut_EIR.xls](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EIR.xls) | Environmental Impact Report |
| IDR | [mab_fedbatch_1000_sut_IDR.xls](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_IDR.xls) | Input Data Report |
| EMS | [mab_fedbatch_1000_sut_EMS.xls](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EMS.xls) | Emissions Report |
| EQR | [mab_fedbatch_1000_sut_EQR.xls](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EQR.xls) | Equipment Report |
| BS | [mab_fedbatch_1000_sut_BS.doc](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_BS.doc) | Word batch sheet. Search for “2h CIP-1” to find the centrifuge cleaning entry. |

The processed cross-checks are in [1_SuperPro_Results/data/processed](../../01_SuperPro/data/processed). In [manufacturing_footprint_inputs_and_costs_20261110.xlsx](../../01_SuperPro/data/processed/manufacturing_footprint_inputs_and_costs_20261110.xlsx), the **manufacturing_inputs** sheet gives process area and section in G:H, destination procedure in L and component in O. The **itemised_costs** sheet gives section in E, material in F and equipment or procedure in G. The [SP_master_dataset.xlsx](../../01_SuperPro/data/processed/SP_master_dataset.xlsx) sheet **Superpro_SR_ICR_processed** contains extracted outlets and consumables. Its **SUT_plastic_comp_matrix** sheet contains the polymer mappings.

Process areas below identify where SuperPro places a charge, outlet or equipment item. The SR overall balance gives process-wide totals. The input-area entries trace identifiable contributors and retain any unassigned rounding residual in the overall total.

## 1. Missing centrifuge cleaning discharge

The environmental report lists the P-11 / 2h CIP-1 discharge under “Other (Non-Stream) Locations”. The [wastewater extractor](../../02_LCA/lca_pipeline/wastewater_lca.py) reads SR stream-detail records only. It includes ten named aqueous outlets totalling 6.75089 m³/batch. The batch sheet independently records three 1,200 L rinses and two 300 L cleaning solutions. Their combined charge is 4.20 m³/batch, or 3,616.2 m³/year at the solved throughput. The EIR gives the actual waste mass below. The inlet WFI is already represented in manufacturing.

| P-11 discharge | kg/batch | t/network year | EIR row | SuperPro process area and equipment or procedure |
| --- | --- | --- | --- | --- |
| Phosphoric Acid | 15.75 | 13.56 | 1282 | Primary Recovery (P-11, DS-101 centrifuge, CIP-2 skid) |
| Sodium Hydroxid | 6.00 | 5.17 | 1283 | Primary Recovery (P-11, DS-101 centrifuge, CIP-2 skid) |
| WFI | 4,180.48 | 3,599.39 | 1284 | Primary Recovery (P-11, DS-101 centrifuge, CIP-2 skid) |
| TOTAL | 4,202.24 | 3,618.13 | 1285 | Primary Recovery (P-11, DS-101 centrifuge, CIP-2 skid) |

The waste mass cells are **EIR J1282:J1285** in section 10, “At Other (Non-Stream) Locations”. The cleaning operation appears in **IDR rows 4352–4389** and in the Word batch sheet under **P-11 / 2h CIP-1**.

P-11 accounts for 38.1% of the EIR’s 11,039.62 kg/batch of aqueous waste. To reconcile the two scopes, the nine EIR named streams weigh 6,837.40 kg/batch when summed at displayed precision. The PB set also includes S-143, 99.47 kg/batch of WFI (100 L), which the EIR excludes from its waste list. Confirm its outlet classification and the destination, neutralisation and reuse eligibility of the CIP discharge before changing the reuse credit. Sources include [EIR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EIR.xls) rows 1203–1285, [IDR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_IDR.xls) rows 4352–4389, [BS](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_BS.doc) P-11.

## 2. Missing upstream material supplies

The quantities below come from **SR section 4, G1101:G1119**, the overall component input column. The corresponding purchased-material names in the next table are in **SR section 2.2, L35:L49**. For a constituent-based inventory, these are the quantities to map. Input biomass is seed material. The 12.83 kg of residual biomass already routed to digestion is a separate output. Confirm supplier composition and dry or solution basis for proprietary media. Sources include [SR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_SR.xls) rows 1098–1122 and [IDR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_IDR.xls) rows 8–31 and 436–496.

| Input | kg/batch | t/network year | SR row | SuperPro process area and equipment or procedure |
| --- | --- | --- | --- | --- |
| Acetic acid | 27.02 | 23.26 | 1101 | Buffer Prep and Hold (P-18Da) |
| Biomass inoculum | 0.01 | 0.01 | 1102 | Inoculum Prep (P-01) |
| HEPES | 9.88 | 8.51 | 1104 | Buffer Prep and Hold (P-20a, P-21Ba) |
| Media | 75.12 | 64.68 | 1109 | Cell Culture (P-06) / Inoculum Prep (P-02, P-03, P-04, P-05) |
| Na2HPO4 | 0.81 | 0.70 | 1110 | Buffer Prep and Hold (P-12Aa, P-23a) |
| Phosphoric Acid | 15.75 | 13.56 | 1113 | Primary Recovery (P-11 CIP) |
| Polysorbate 80 | 0.92 | 0.79 | 1114 | Buffer Prep and Hold (P-18Ea) / Viral Inactivation (P-24) |
| Sodium Chloride | 101.02 | 86.98 | 1115 | Buffer Prep and Hold (P-18Ba, P-18Ca, P-20a, P-21Ba, P-23a) |
| Sodium hydroxide | 100.30 | 86.36 | 1116 | Buffer Prep and Hold (P-18Fa, P-20a, P-21Aa, P-21Ba) / Primary Recovery (P-11 CIP) |
| Sodium phosphate (Na₃PO₄) | 0.08 | 0.07 | 1117 | Buffer Prep and Hold (P-12Aa) |
| TRIS Base | 7.41 | 6.38 | 1118 | Buffer Prep and Hold (P-18Aa, P-18Ba, P-18Ca, P-18Ea) |
| TRIS HCl | 13.32 | 11.47 | 1119 | Buffer Prep and Hold (P-18Ba) |

Sterile air is a further service to check. SuperPro reports 1,785.44 kg/batch of air. The physical PB inventory has no separate compression or sterile filtration row. Establish the portion of power and filters already present before adding any burden. The overall balance also gives 1,372.51 kg nitrogen and 416.67 kg oxygen entering per batch from all origins. These overlap with the sterile air. Ordinary molecular nitrogen in air does not represent nitrogen fixation. KCl and KH₂PO₄ appear in PBS at 0.00 kg/batch at report precision. Glass, sodium acetate and ordinary water are registered with zero reported waste/input in the component fate table. None supplies evidence for a positive missing quantity.

### Purchased mixtures and process material names

This is an alternative view of the inputs above. It gives the labels to find in SuperPro or send to a procurement team. The PB calculation already includes 11,005.18 kg/batch of WFI across all origins, including water carried by mixtures. For whole-solution supplier factors, reconcile their water content against the existing WFI inventory. Polysorbate 80 appears as 0.27 kg/batch on its own and 0.92 kg/batch across all inputs.

| SuperPro material | kg/batch as reported | SR row | SuperPro process area and equipment or procedure |
| --- | --- | --- | --- |
| Air | 1,785.44 | 35 | Cell Culture (P-09) |
| Biomass | 0.01 | 36 | Inoculum Prep (P-01) |
| C-1 EL Buffer | 540.39 | 37 | Buffer Prep and Hold (P-18Da) |
| C-1 EQ Buffer | 555.21 | 38 | Buffer Prep and Hold (P-18Ba) |
| C-1 RinseBuffer | 336.69 | 39 | Buffer Prep and Hold (P-18Ca) |
| C-1 StoreBuffer | 162.26 | 40 | Buffer Prep and Hold (P-18Aa) |
| C-1 Wash Buffer | 649.04 | 41 | Buffer Prep and Hold (P-18Ea) |
| C-2 EQ Buffer | 1,646.02 | 42 | Buffer Prep and Hold (P-20a, P-21Ba) |
| C-2 Regen Buffe | 696.03 | 43 | Buffer Prep and Hold (P-21Aa) |
| C-3 EQ Buffer | 54.15 | 44 | Buffer Prep and Hold (P-12Aa) |
| H3PO4 (5% w/w) | 315.00 | 45 | Primary Recovery (P-11) |
| Media | 75.12 | 46 | Inoculum Prep (P-02, P-03, P-04, P-05) / Cell Culture (P-06) |
| NaOH (0.5 M) | 636.23 | 47 | Buffer Prep and Hold (P-18Fa) / Primary Recovery (P-11) |
| PBS | 384.47 | 48 | Buffer Prep and Hold (P-23a) |
| Polysorbate 80 | 0.27 | 49 | Viral Inactivation (P-24) |

## 3. Missing process consumables and cooling service

The amounts below are in **ICR column O**, sections 7.3 and 9.3. Equipment IDs can be checked in ICR section 7.4 at rows 891, 899, 907, 1107 and 1115, in section 9.4 at row 1668, and in EQR section 3 at rows 1120–1146.

The three labware items enter the SuperPro master inventory but lack mapped polymer composition. The resins and area-based membrane fall outside its item-based plastics rows. Effective consumption is the original ICR annual total divided by 121 batches. The model needs supplier material, mass per unit and end-of-life treatment for each. Sources include [ICR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_ICR.xls) rows 774–882 and 1567–1570, [EQR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EQR.xls) rows 1120–1146 and the [SuperPro master workbook](../../01_SuperPro/data/processed/SP_master_dataset.xlsx).

| Flow | Unit | Per batch | Per network year | ICR row | SuperPro process area and equipment or procedure |
| --- | --- | --- | --- | --- | --- |
| 100 mL T-flask | item | 12 | 10,332 | 777 | Inoculum Prep (TFR-101) |
| 14 mL test tube | item | 1 | 861 | 782 | Inoculum Prep (TTR-101) |
| 2.2 L roller bottle | item | 2 | 1,722 | 787 | Inoculum Prep (RBR-101) |
| Dft Membrane (diafiltration) | m² | 0.095455 | 82.186 | 801 | Protein A (DF-102) / Membrane Adsorption (DF-103) |
| Protein A chromatography resin | L | 1.3551 | 1,166.8 | 877 | Protein A (C-101) |
| HIC chromatography resin | L | 1.702 | 1,465.4 | 882 | Membrane Adsorption (C-102), as labelled in ICR |
| CaCl₂ brine cooling service | metric tonnes of circulating agent | 0.22314 | 192.12 | 1569 | Filling (P-27) |

Protein A provides a concrete extraction error. The original ICR row 1107 labels C-101 usage under Protein A at 163.97 L/year. The [processed cost CSV](../../01_SuperPro/data/processed/itemised_costs_20261110.csv) assigns that litre quantity to CultiBag RM 100. In the processed manufacturing workbook this appears at **itemised_costs!F85** alongside **C-101 in G85**. The separate one-bag-per-batch row for BBS-101 is row 84. HIC is the separate C-102 resin. The area-based Dft Membrane is distinct from the mapped Dft DEF and MA cartridges. For brine, obtain cooling duty and make-up losses. Charging the entire circulating quantity as virgin CaCl₂ would overstate the chemical demand.

## 4. Wastewater constituents and reported pollution loads

The PB route uses a generic average treatment inventory per m³. Its upstream and treatment emissions are represented generically. SuperPro’s individual contaminant loads do not drive this factor. The table is the full EIR aqueous waste composition before treatment. It includes the P-11 constituents from section 1. The WFI row is the water carrier. Biomass is already routed to digestion, so establish solids separation before assigning it to wastewater as well. Reported zeros are rounded. The quantity cells are **EIR G10:G26**, section 1A. For outlet-by-outlet detail, see section 10, rows 1208–1285. Source [EIR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EIR.xls) rows 8–27.

| Aqueous constituent | kg/batch | EIR row | SuperPro process area and equipment or procedure |
| --- | --- | --- | --- |
| Acetic-Acid | 27.02 | 10 | Protein A, Membrane Adsorption |
| Biomass | 12.83 | 11 | Primary Recovery |
| HEPES | 9.87 | 12 | Protein A, Membrane Adsorption |
| Impurities | 1.08 | 13 | Primary Recovery, Protein A, Membrane Adsorption |
| KCl | 0.00 | 14 | Rounds to zero in the EIR section totals |
| KH2PO4 | 0.00 | 15 | Rounds to zero in the EIR section totals |
| mAb | 0.76 | 16 | Primary Recovery, Protein A, Membrane Adsorption |
| Media | 1.23 | 17 | Primary Recovery, Protein A |
| Na2HPO4 | 0.73 | 18 | HIC Chrom, Membrane Adsorption |
| Phosphoric Acid | 15.75 | 19 | Primary Recovery |
| Polysorbate 80 | 0.92 | 20 | Protein A, Membrane Adsorption |
| Sodium Chloride | 100.38 | 21 | Protein A, Membrane Adsorption |
| Sodium Hydroxid | 100.30 | 22 | Primary Recovery, Protein A, Membrane Adsorption |
| Sodium Phosphat | 0.08 | 23 | HIC Chrom |
| TRIS Base | 7.41 | 24 | Protein A |
| TRIS HCl | 13.32 | 25 | Protein A |
| WFI | 10,747.92 | 26 | Primary Recovery, Protein A, HIC Chrom, Membrane Adsorption |

The following property values are **plant-wide aqueous waste totals**. EIR section 5, cells G1053:G1069, gives one value per property. Section 3, starting at row 370, gives concentrations for named streams. Section 2.2, D345:D353, identifies Primary Recovery, Protein A, HIC Chrom and Membrane Adsorption as the sections reporting aqueous mass. The constituent area column above uses the original EIR section 2.1 annual figures and retains the report’s section labels. They overlap with one another and with the constituents above. Use them to calibrate treatment, sludge removal and the residual receiving-water discharge.

| Wastewater property | Reported kg/batch on its own measurement basis | EIR row |
| --- | --- | --- |
| TOC | 17.43 | 1053 |
| COD | 53.54 | 1054 |
| ThOD | 53.54 | 1055 |
| BODu | 47.10 | 1056 |
| BOD5 | 15.48 | 1057 |
| TKN | 1.55 | 1058 |
| NH3 | 1.55 | 1059 |
| NO3_NO2 | 0.00 | 1060 |
| TP | 0.27 | 1061 |
| TS | 209.00 | 1062 |
| TSS | 13.60 | 1063 |
| VSS | 12.24 | 1064 |
| DVSS | 12.24 | 1065 |
| TDS | 195.40 | 1066 |
| VDS | 0.00 | 1067 |
| DVDS | 0.00 | 1068 |
| CaCO3 | 0.00 | 1069 |

In **IDR section 6**, column O is total phosphorus in g P/g. Cells **O353, O356 and O361** give the values for Na₂HPO₄, phosphoric acid and sodium phosphate respectively. Compare those inputs with **EIR G1061** for plant-wide aqueous phosphorus and **EIR J1282** for phosphoric acid in Primary Recovery. The input report assigns zero total-P content to phosphoric acid and to the phosphate salts in its environmental-property table. The EIR therefore reports just 0.27 kg P/batch in aqueous waste even though the 15.75 kg of H₃PO₄ in the CIP discharge alone contains about 4.98 kg elemental P/batch. Rebuild phosphorus from the component balance, then apply treatment and discharge fate. The 4.98 kg is one constituent load entering treatment. Its PB score depends on the amount reaching a characterised compartment. Sources include [IDR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_IDR.xls) rows 342–365 and [EIR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EIR.xls) rows 1052–1062 and 1281–1285.

## 5. Direct air releases

| Released gas | kg/batch | t/network year | PB treatment to check | SuperPro process area and equipment or procedure |
| --- | --- | --- | --- | --- |
| Carb. Dioxide | 51.59 | 44.42 | Verify fossil or biogenic carbon origin and corresponding air exchange. | Inoculum Prep, Cell Culture |
| Nitrogen | 1,377.43 | 1,185.97 | Molecular N₂. Record in the physical balance and distinguish it from reactive nitrogen. | Inoculum Prep, Cell Culture, Buffer Prep and Hold, Primary Recovery, Protein A, Viral Inactivation, HIC Chrom, Membrane Adsorption |
| Oxygen | 357.47 | 307.78 | Molecular O₂. Record in the physical balance and check method applicability. | Inoculum Prep, Cell Culture, Buffer Prep and Hold, Primary Recovery, Protein A, Viral Inactivation, HIC Chrom, Membrane Adsorption |

The gas quantity cells are **EIR G39:G41** in section 1D. **EMS D434** gives the CO₂ batch total. Its operation breakdown is at rows 401–429 for P-04 and P-05 in Inoculum Prep and P-09 in Cell Culture. The PB routes contain no explicit site vent releases. The emissions report independently gives 51.59 kg CO₂/batch in its batch total. The two inoculum vents and the production bioreactor account for it. EIR totals include five named vents and additional gas-only outlets. The underlying stream inventory lists S-125, S-133, S-139, S-154, S-156, S-158, S-163, S-164, S-165, S-166, S-168, S-172, S-176, S-177, S-180 and Vent-1, Vent-2, Vent-3, Vent-5, Vent-6. Use the gas totals once. Sources include [EIR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EIR.xls) rows 37–42, [EMS](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_EMS.xls) rows 399–435 and [SR](../../01_SuperPro/rawSP_reports/mab_fedbatch_1000_sut_SR.xls) section 3.

## 6. Other scope decisions

For fabrication, the supplier stages are outside the plant. The [PB factor workbook](../../04_Planetary_Boundaries/joint_milp_lcia/PB_LCIA_perkg.xlsx) in **2a_PB-LCIA** records the exclusion on **Method notes** and against each plastic route in **PB impacts**, column Q. For capital equipment, the original **EQR section 1, rows 10–64**, identifies the installed units across the process, and **EQR B1274** identifies the auxiliary CIP skid used in Primary Recovery. For network freight, **4_Joint_MILP/without_LCA/results/joint_waste_transport.csv** identifies journeys by site, route and mode across the network.

The mapped bags and cartridges already carry polymer production and end-of-life routes. Supplier fabrication, cleanroom assembly, gamma sterilisation and supplier transport in the conventional single-use fabrication proxy have no elementary-flow inventory in PB. Obtain process inventories for those stages and check embedded transport before adding them. The equipment report lists installed equipment including bioreactor and bag skids, the centrifuge, chromatography columns, a freeze–thaw module and the auxiliary CIP skid. Their manufacture is a capital-goods scope decision. The report supplies equipment counts and capacities but lacks a complete physical bill of materials and life over which to allocate it. Electricity, steam, chilled water, cooling water, WFI, mapped plastics, named aqueous streams and residual biomass already have PB routes. Network freight is another documented exclusion downstream of SuperPro.

## Sources and coverage

Reviewed all six original XLS reports and the Word batch sheet. The proprietary SPF is the simulation project behind those reports and was not rerun. The interim and processed exports, including the dated CSV versions, were checked against the report names and quantities. Templates describe possible routes. Their labels alone do not establish physical flows. The residual product and final equipment contents are separate mass-balance entries. The assessment uses the current inventory boundary and does not estimate changes in PB scores.

## ecoinvent 3.12 mapping for the missing flows

These are candidates from the installed cut-off catalogue. Market geography is a modelling choice. The table gives one available European or global provider per product, with the existing project provider retained for wastewater. Confirm purchase form, grade and supplier coverage before adopting it. The areas and SuperPro source cells are given above.

| SuperPro flow | ecoinvent activity | Geography | Reference unit | Brightway activity code |
| --- | --- | --- | --- | --- |
| Centrifuge cleaning effluent | treatment of wastewater, average, wastewater treatment | Europe without Switzerland | cubic meter | 853722e89539c9b5fa11ddb5a151683e |
| NaOH, active mass | market for sodium hydroxide, without water, in 50% solution state | RER | kilogram | 7525bc2877b280a42663999cd025cf0c |
| H₃PO₄, active mass | market for phosphoric acid, industrial grade, without water, in 85% solution state | GLO | kilogram | f84cfa144416d3c33a7229be84b15702 |
| Acetic acid | market for acetic acid | GLO | kilogram | 89ddfe4d99001c74fe5fdba00443ef30 |
| Dry sodium chloride | market for sodium chloride, powder | GLO | kilogram | 8e9e8b96777e25cc19aa7c310f7f3104 |
| Na₂HPO₄ | market for disodium phosphate | GLO | kilogram | 00a4b7a531491d2211a784cea7ae2651 |
| Na₃PO₄ | market for trisodium phosphate | GLO | kilogram | ba595ef81d4278e5b9fb6d55ea0db436 |
| Brine chemical make-up | market for calcium chloride | RER | kilogram | eb63804716531cd4717ffeaad09894ba |
| Brine cooling duty, temperature proxy to review | market for cooling energy, at -25 °C | GLO | megajoule | 852575286dfeaacb8e1a226cc5389fbc |
| Sterile air, compression only if pressure fits | market for compressed air, 600 kPa gauge | RER | cubic meter | 551efd52b08e7d48266202f80b3fb284 |
| Labware, only if polypropylene is confirmed | market for polypropylene, granulate | RER | kilogram | b0abb5042456d17f58a95600bd9eebd7 |
| Labware, only if polystyrene is confirmed | market for polystyrene, general purpose | RER | kilogram | efa6057bb5875d23a36a903eb65e23a8 |

For HEPES, TRIS base, TRIS HCl, polysorbate 80, media, inoculum, Protein A resin, HIC resin and diafiltration membranes, obtain a supplier inventory or construct a composition-based proxy. Use litres of replacement resin and square metres of replacement membrane, then convert using supplier-specific quantities. For finished labware add forming, sterilisation and disposal to the confirmed material inventory. Model purchased buffer mixtures once on a consistent WFI basis.

### Direct exchanges after treatment or at the vent

The following codes select the exact receiving compartment. Water entries assume discharge to surface water. Use the amount after treatment and reconcile with emissions already embedded in the generic treatment dataset.

| Elementary flow | Compartment | Unit | Biosphere code |
| --- | --- | --- | --- |
| Phosphorus | water / surface water | kilogram | b2631209-8374-431e-b7d5-56c96c6b6d79 |
| Phosphate | water / surface water | kilogram | 1727b41d-377e-43cd-bc01-9eaba946eccb |
| Ammonium | water / surface water | kilogram | 13331e67-6006-48c4-bdb4-340c12010036 |
| Nitrate | water / surface water | kilogram | 7ce56135-2ca5-4fba-ad52-d62a34bfeb35 |
| COD, Chemical Oxygen Demand | water / surface water | kilogram | fc0b5c85-3b49-42c2-a3fd-db7e57b696e3 |
| BOD5, Biological Oxygen Demand | water / surface water | kilogram | 70d467b6-115e-43c5-add2-441de9411348 |
| Carbon dioxide, fossil | air | kilogram | 349b29d1-3e58-4c66-98b9-9d1a076efd2e |
| Carbon dioxide, non-fossil | air | kilogram | eba59fd6-f37e-41dc-9ca3-c7ea22d602c7 |

In the installed pbaesa method, the surface-water phosphorus-cycle factors are 8.60681 × 10⁻¹⁰ per kg of Phosphorus and 2.80667 × 10⁻¹⁰ per kg of Phosphate, in Tg P/year per kg exchanged. Select one mass basis for each release. For unspecified air, fossil CO₂ has a climate factor of 2.35 × 10⁻¹³ W/m² per kg and non-fossil CO₂ has a zero climate factor. Confirm carbon origin and account for the upstream carbon consistently. Molecular nitrogen and oxygen vents are physical balance entries. The nitrogen-cycle indicator uses the method’s separate fixation inventory.
