# PB v3: inventory corrections (HGVs, TPE tubing, chilled water) and their effect on the joint MILP

Date: 2026-11-29. This follows on from [PB_v2_checks.md](PB_v2_checks.md), [PB_v2_HGV_and_SQ_investigation.md](PB_v2_HGV_and_SQ_investigation.md) and [PB_v2_HGV_SQ_summary.md](PB_v2_HGV_SQ_summary.md).

**Status.** Nothing in the main model, coefficient workbooks, budgets or saved results has been changed. All tests ran on an isolated copy of the model, `scratchpad/v3/repo`. That copy carries a 30-line patch, switched by environment variables, which is saved as `PB_v3_corrections_work/testjoint_PB_v3_patch.diff`. With every switch off, the copy reproduces the saved v2 runs exactly:

- BAU: GBP 480,066,835.29
- cost-only: GBP 479,752,294.02
- SQ stage 2: GBP 479,756,018.94
- SQ P* = 1.06271924
- GVA ε endpoints: GBP 479,759,015.62 and GBP 480,335,457.87

Of the 148 MILP solves, all 148 reached a relative gap of 1e-9 or less. LCIA used the existing Brightway project `bw_ecoinvent_3_12_cutoff__lldpe_pb` (ecoinvent 3.12 cut-off with the pbaesa methods), read-only.

**Labels:** **[V]** verified against code, data or a full re-optimisation; **[A]** depends on a stated assumption; **[≈]** approximate linear calculation, not re-optimised; **[P]** proposed change.

**Constraints respected:** the only electricity technologies are UK grid and onshore wind; the GVA and SQ downscaling methods are unchanged; SQ budgets are recomputed from BAU whenever BAU changes; GVA budgets are the v2 constants.

---

## Summary of recommendations

| # | Correction | Implement before final report? | Why |
|---|---|---|---|
| 1 | Replace the battery-electric HGV wind-kWh proxy with the component-based per-vkm factor, charged on **GB grid (medium voltage)** | **Yes** | Gives both modes the same system boundary. The change is decisive for the SQ HGV decision. Charging assumption follows attributional practice and the model's own grid dataset. |
| 1a | Keep the equal 20 t payload, and report BEV 18 t as a sensitivity | Yes (keep it) | 20 t is below both vehicles' legal maximum payload, so it does not favour either mode. |
| 2 | Replace the PU-foam TPE proxy with a component-based SEBS-compound inventory (central), and keep PU ±25/50% as a sensitivity | **Yes, labelled as a proxy** | The project's own evidence identifies SEBS-based tubing. PU foam is the wrong polymer family and the wrong processing route. The change *worsens* SQ LSC compliance; it is recommended on representativeness, not on outcome. |
| 3 | Treat chilled water as made on site by an electric chiller (COP 4.5) whose electricity is part of the site grid/wind decision; remove the purchased chilled-water cost | **Yes** | The current dataset is a −15 °C refrigeration service on GLO grid electricity. Chiller power is not in SuperPro's Std Power. |
| 4 | Add residue treatment to the recycling routes (30% for TPE, 20% for polyolefins) | Yes (outside this brief; found while checking TPE credits) | The residue currently has no end-of-life burden. Adding it raises CC by about 14% on the cost-only design, with negligible change to LSC and N. |
| 5 | Report the SQ ε-front alongside the Method B stage-2 cost | Yes | The stage-2 cost sits on a cost cliff: GBP 15M vs GBP 62M for a 2e-5 change in P*. |

Effect of all three corrections together, all from full re-optimisation [V]:

| Measure | Original | Combined (ALL) |
|---|---|---|
| SQ peak P* (LSC-bound) | 1.0627 | 1.1030 |
| SQ nitrogen at stage 2 | 1.017 | **0.950 (compliant)** |
| GVA peak P* (CC-bound) | 0.4204 | 0.3447 |
| Cost-only Z0 | GBP 479,752,294 | GBP 479,726,356 |
| Electric HGVs in SQ stage 2 | 41 | 0 |
| GVA α = 1 cost at p = 0.05 | GBP 435,750/yr | GBP 418,470/yr |

---

## 1. Electric and diesel HGVs

### 1.1 Validation of the revised BEV inventory [V]

The inventory was rebuilt from ecoinvent 3.12 datasets; ecoinvent 3.12 has no BEV lorry dataset. All quantities are per vehicle-km. Code: `PB_v2_HGV_SQ_investigation_work/hgv_pb.py`.

| Component | Dataset (ecoinvent 3.12 cut-off) | Loc. | Unit | Code | Quantity per vkm |
|---|---|---|---|---|---|
| Vehicle, with end-of-life | market for lorry, 40 metric ton (lorry production includes `market for used lorry, 40 metric ton`) | RER | unit | 6ef32683… | 1.540e-6 (= 1/649,292 vkm, the life implied by the diesel dataset) |
| Maintenance | market for maintenance, lorry 40 metric ton | GLO | unit | c703a856… | 1.540e-6 |
| Battery | market for battery, Li-ion, NMC811, rechargeable | GLO | kg | 48a7e74a… | 4,027 kg / 649,292 vkm (600 kWh at 0.149 kWh/kg, the dataset's pack basis) |
| Battery end-of-life | market for used Li-ion battery | GLO | kg | 809a4e00… | equal to battery mass (waste sign −1) |
| E-motor, inverter | market for electric motor, vehicle; market for inverter, for electric passenger car | GLO | kg | 80b0985a…; b5f440e4… | 250 kg; 40 kg per vehicle |
| Road and road maintenance, tyre/brake/road wear | as in the diesel dataset | GLO/RER | – | – | equal to diesel per vkm |
| Traction energy | **market for electricity, medium voltage** (central) | GB | kWh | ac973608… | 1.8 kWh (at the socket, including charging losses; project parameter) |

Checks:

- **Diesel factor.** `transport, freight, lorry, >32 metric ton, diesel, EURO 6` (RER, `14ef57aa…`, 1 tkm × 15.96 t). Recomputing it reproduces the workbook row to within 4e-7. Its exchanges cover fuel, exhaust, vehicle with end-of-life, maintenance, road and wear, so it is a full life cycle.
- **Common boundary.** Both factors now cover vehicle manufacture and end-of-life, maintenance, road infrastructure, wear and energy supply (well-to-tank, or electricity generation and grid). The BEV adds battery production and end-of-life, plus the drivetrain.
- **Common functional unit.** Both are per vehicle-km, applied to 2 × distance × journeys at the same payload.
- **Deliberately conservative choices:**
  - The 40 t lorry dataset still contains a diesel engine. No glider dataset exists, and vehicle manufacture is only about 1% of BEV LSC.
  - No battery replacement is assumed. NMC811 at 0.149 kWh/kg sits at the low end of current truck-pack energy density, which makes the battery heavier.
- **Robustness.** Across seven variants (battery 400–800 kWh, LFP chemistry, one replacement, road wear scaled by gross weight, no vehicle at all), BEV LSC is 1.02–1.26 × diesel and N 1.13–1.97 × diesel. The conclusion holds because road infrastructure is about 93% of LSC in both modes.
- **Battery size [A].** 600 kWh is representative of current 40 t battery-electric tractor units (manufacturer specifications of roughly 500–620 kWh). This is an assumption, not a measured fleet value.

### 1.2 Charging electricity [A, justified]

The recommended central case is **GB grid, `market for electricity, medium voltage` (GB)**, the same dataset as the model's grid option. The reasons:

- **The decision does not sit with the site.** BEV electricity is bought by the haulier; the GBP 2.86/vkm rate already includes it. It is not part of the site's grid/wind decision, and no PPA or REGO contract exists in the model.
- **Attributional practice.** An attributional LCA uses the physical supply mix. DESNZ location-based conversion factors give the same answer; the project parameters already quote a grid-based 0.236 kgCO2e/vkm.
- **Voltage level.** Depot and en-route HGV chargers (150 kW and above) are normally connected at 11 kV, which is medium voltage. Charging losses are already inside the 1.8 kWh/vkm.

Onshore wind charging (`electricity production, wind, 1-3MW turbine, onshore`, GB) should be reported only as a sensitivity for a contracted renewable supply.

The choice affects CC (BEV/diesel = 0.67 on grid, 0.35 on wind) but hardly affects LSC or N (1.04 vs 1.03 and 1.45 vs 1.36). In the MILP it changes nothing material (Table 4.2).

### 1.3 Payload [V for the model, A for the vehicle masses]

- **In the model:** both modes use `maximum_payload_tonnes` = 20 t (`MILP_central_params.json`), and no source is given for the value.
- **Vehicle limits:** a UK 44 t artic with a tare of about 15–16 t can carry about 28 t. A battery-electric tractor is about 3–4 t heavier. Under the Road Vehicles (Authorised Weight) (Amendment) Regulations 2023, zero-emission HGVs get a +2 t allowance for 40 t configurations, but nothing above 44 t. That leaves a BEV maximum of roughly 24–26 t.
- **Implication:** 20 t is below both maxima, so an equal 20 t payload does not favour either mode. It is plausible if loads of plastic waste are limited by volume. It would understate BEV journeys only if real loads approach 24 t or more.
- **Sensitivity:** with a BEV payload of 18 t (H1p), SQ results do not change and the GVA ε endpoint costs GBP 1,800/yr more (Table 4.2).

### 1.4 Original vs revised per-vkm coefficients [V]

| Factor per vkm | CC | OA | BII | P | N | AAL | FW | O3 | LSC |
|---|---|---|---|---|---|---|---|---|---|
| Diesel (unchanged) | 3.557e-13 | 8.037e-14 | 4.516e-13 | 1.027e-13 | 2.984e-14 | 8.030e-15 | 4.128e-12 | 9.359e-15 | 1.503e-13 |
| BEV, current proxy (1.8 kWh wind) | 5.696e-15 | 1.281e-15 | 7.261e-15 | 1.104e-14 | 1.055e-15 | 2.626e-16 | 3.479e-13 | 9.636e-17 | 2.329e-15 |
| **BEV revised, GB grid MV (recommended)** | 2.369e-13 | 5.157e-14 | 3.739e-13 | 2.201e-13 | 4.338e-14 | 1.122e-14 | 1.200e-11 | 6.002e-15 | 1.563e-13 |
| BEV revised, wind (sensitivity) | 1.249e-13 | 2.749e-14 | 2.346e-13 | 1.863e-13 | 4.062e-14 | 8.757e-15 | 9.481e-12 | 2.765e-15 | 1.550e-13 |

References:

- ecoinvent transport documentation (dataset comment: Spielmann et al. 2007, HBEFA 3.1).
- Road Vehicles (Authorised Weight) (Amendment) Regulations 2023 and Explanatory Memorandum ([legislation.gov.uk](https://www.legislation.gov.uk/uksi/2023/760/pdfs/uksiem_20230760_en_001.pdf)).
- ICCT (2023), *A comparison of the life-cycle greenhouse gas emissions of European heavy-duty vehicles and fuels* ([ICCT](https://theicct.org/battery-electric-trucks-emit-63-less-ghg-emissions-than-diesel/)). It finds the higher production burden of battery-electric trucks is outweighed by lower use-phase emissions for climate. Its battery assumptions could not be retrieved (HTTP 403) and are not used numerically.
- ICCT (2021), *Battery electric tractor-trailers in the European Union* ([ICCT](https://theicct.org/publications/eu-tractor-trailers-analysis-aug21)).
- DESNZ 2026 GHG conversion factors (project parameters).

---

## 2. TPE tubing inventory

### 2.1 Evidence on composition [V]

- **Project parameters** (`recycled_tpe_output_value`, cited in the archive `source_register.json`) assume natural/translucent Sartorius tubing and "TPE-SEBS / C-Flex 374".
- **Sartorius Tuflux® TPE datasheet** (made by Raumedic): "Material: Synthetic thermoplastic elastomer", translucent, 60 ± 5 Shore A, autoclavable at up to 123 °C, USP Class VI. It does not disclose the polymer.
- **Saint-Gobain C-Flex® SDS (31/10/2007):** "Polymeric compound based on hydrogenated styrene-ethylene/butylene-styrene or SEBS block copolymer". Section 3 lists "No hazardous ingredient", so no recipe.
- **US 4,386,179** (Sterling, Medical Research Associates; the origin of the SEBS/polysiloxane medical elastomers later sold as C-Flex):
  - SEBS with mineral oil 25–50 wt% (claim 13), polypropylene 5–10% (claim 16) or 2–20% (claim 15), polysiloxane 1–7% (claim 12), and styrene blocks at 20–35% of the copolymer (claim 6).
  - The described material is "about 50 percent by weight mineral oil, 5 percent polypropylene … polysiloxane … about three percent".
- **ecoinvent:** 3.12 has **no SEBS or TPE dataset**. The ecoinvent 3.12 release Q&A confirms there is no SEBS dataset and no timeline for one.

**Conclusion [V]:** the tubing is very likely an SEBS-based compound (SEBS + paraffinic white oil + PP + PDMS). Flexible TDI polyurethane foam differs in chemistry (isocyanate/polyol), in processing (foaming) and in its supply chain.

### 2.2 Candidate inventories (all ecoinvent 3.12 cut-off, RER, kg) [V for scores, A for the recipe]

**Recommended central: "SEBS compound, claim mid-points".** Per kg: SEBS 0.510 + oil 0.375 + PP 0.075 + PDMS 0.040.

- **SEBS proxy:** `styrene butadiene rubber production, solution polymerization` (25de786f…). It uses the same anionic solution polymerisation and the same monomers. Hydrogen is added stoichiometrically for full hydrogenation of the butadiene units: 0.72 × 2.016/54.09 = **0.0268 kg H2 per kg SEBS** (`hydrogen production, steam methane reforming`, 0518790e…). Hydrogenation process energy has no data and is excluded.
- **Oil:** `lubricating oil production` (8e1fdcfc…) as the closest refined paraffinic base oil to medical white oil.
- **PP:** `polypropylene production, granulate` (36eb3087…).
- **PDMS:** `polydimethylsiloxane production` (79184823…).

| Material per kg | CC | OA | BII | P | N | AAL | FW | O3 | LSC | GWP (kg CO2e) |
|---|---|---|---|---|---|---|---|---|---|---|
| PU foam, TDI, low density (current, c894ccba…) | 1.047e-12 | 2.258e-13 | 1.194e-12 | 1.335e-12 | 2.100e-13 | 1.622e-14 | 8.010e-11 | 1.126e-13 | 1.116e-13 | 4.83 |
| **SEBS compound, central** | 7.922e-13 | 1.772e-13 | 8.629e-13 | 5.803e-13 | 8.284e-14 | 1.113e-14 | 2.145e-11 | **5.373e-13** | 2.964e-14 | 3.78 |
| SEBS compound, patent-described (oil 50/PP 5/PDMS 3) | 7.05e-13 | 1.57e-13 | 7.72e-13 | 5.27e-13 | 9.78e-14 | 1.03e-14 | 1.94e-11 | 4.04e-13 | 2.77e-14 | 3.36 |
| SEBS compound, oil-lean (oil 25/PP 20/PDMS 3) | 8.07e-13 | 1.81e-13 | 8.72e-13 | 5.74e-13 | 6.50e-14 | 1.08e-14 | 2.34e-11 | 4.05e-13 | 2.89e-14 | 3.84 |
| SEBS central with paraffin as the oil | 7.28e-13 | 1.64e-13 | 7.78e-13 | 5.10e-13 | 2.77e-14 | 9.36e-15 | 1.80e-11 | 5.36e-13 | 2.39e-14 | 3.45 |
| S-SBR alone (screen) | 1.07e-12 | 2.41e-13 | 1.12e-12 | 7.37e-13 | 3.89e-14 | 1.22e-14 | 2.23e-11 | 9.4e-15 | 3.29e-14 | 4.99 |
| E-SBR alone (screen) | 8.87e-13 | 1.99e-13 | 1.00e-12 | 6.16e-13 | 8.00e-14 | 1.11e-14 | 2.92e-11 | 1.25e-14 | 1.15e-13 | 4.17 |

Relative to PU, the central SEBS compound changes CC −24%, P −57%, N −61%, FW −73% and LSC −73%. **O3 is +377%**, driven by PDMS (chlorosilane chemistry). The two recipe variants bracket the change at N −53 to −69% and LSC −74 to −75%. The result is robust to the recipe but depends on S-SBR standing in for SEBS.

### 2.3 Route coefficients, credits and waste treatment [V for arithmetic]

The material swap affects two things:

- **The TPE routes:** virgin production (1.000 kg per kg) and the recycling route's avoided-virgin credit (−0.567 kg per kg = 0.7 recovery × 0.81 quality).
- **The "Other" polymer mix:** TPE is 36.0% of its mass-weighted virgin-production mix.

New route factor = old factor + (stage amount) × (new material − PU).

| Route (per kg routed) | CC orig → rev | N orig → rev | LSC orig → rev | O3 orig → rev |
|---|---|---|---|---|
| TPE landfill | 1.109e-12 → 8.543e-13 | 2.118e-13 → 8.462e-14 | 1.171e-13 → 3.508e-14 | 1.141e-13 → 5.389e-13 |
| TPE EfW | 1.561e-12 → 1.306e-12 | 2.092e-13 → 8.199e-14 | 1.111e-13 → 2.912e-14 | 1.244e-13 → 5.491e-13 |
| TPE incineration (no recovery) | 1.604e-12 → 1.349e-12 | 2.105e-13 → 8.329e-14 | 1.124e-13 → 3.036e-14 | 1.255e-13 → 5.503e-13 |
| TPE recycling | 6.522e-13 → 5.419e-13 | 9.717e-14 → 4.210e-14 | 5.480e-14 → 1.929e-14 | 5.295e-14 → 2.369e-13 |
| Other landfill / EfW / incineration / recycling | −7% to −12% CC; −50% to −52% N; −50% to −55% LSC | | | |

Full nine-category rows are in `coefficients_v3.json` (`tpe_route_factors`).

- **Credits [A].** Keeping the 0.567 kg avoided-virgin credit assumes recycled TPE displaces virgin TPE compound. The credit therefore shrinks in absolute terms with the cleaner material, and recycling's net advantage over EfW narrows from 9.1e-13 to 7.6e-13 (CC per kg). The quality factor (0.81) and recovery (0.70) are unchanged and unverified.
- **Waste-treatment datasets.** `treatment of waste plastic, mixture, municipal incineration`/`sanitary landfill` (RoW) and `treatment of waste plastic, mixed, recycling` (RER) are kept. A hydrocarbon SEBS/oil/PP compound has no nitrogen, unlike PU, and a carbon content near polyolefins. A PP/PE-specific incineration dataset would be closer, but it would change only the EfW and incineration routes, which TPE does not use at the optimum.
- **Waste-treatment gap found [V, ≈].** The recycling routes demand only the recovered fraction (0.7 kg TPE, 0.8 kg polyolefins). **There is no treatment stage for the residue**, despite the pathway name `…_main_residual_incineration`. Valuing the residue at the EfW factor net of production:
  - TPE: +1.54e-13 W/m² CC per kg routed.
  - PP: +1.14e-13; LLDPE/LDPE: +1.37e-13.
  - Network total on the cost-only design: about **+9.8e-8 W/m² (+14% of CC)**.
  - LSC and N change by less than −0.1%.

  This applies to the original and corrected inventories alike, and it was not added to the MILP runs below.

### 2.4 Is retaining PU defensible? Sensitivity [V, full re-optimisation]

PU flexible foam is not defensible as the central identity, given the evidence above. If it were kept for comparability, the ±25/50% runs show that:

- **SQ LSC:** under SQ, a lower TPE factor tightens the LSC budget more than it lowers the design's LSC. P* moves from 1.037 (×1.5) to 1.093 (×0.5), and the SEBS compound gives 1.109.
- **SQ nitrogen:** SQ N compliance flips at roughly PU × 0.5 (stage-2 T_N 0.994).
- **GVA:** GVA P* scales almost linearly, from 0.457 (×1.5) to 0.383 (×0.5).

| TPE material | BAU LSC | BAU N | SQ P* (LSC) | SQ stage-2 T_N | GVA P* (CC) |
|---|---|---|---|---|---|
| PU × 1.5 | 2.036e-7 | 2.392e-7 | 1.0369 | 1.034 | 0.4572 |
| PU × 1.25 | 1.961e-7 | 2.249e-7 | 1.0493 | 1.026 | 0.4389 |
| **PU (current)** | 1.885e-7 | 2.107e-7 | 1.0627 | 1.017 | 0.4204 |
| PU × 0.75 | 1.809e-7 | 1.965e-7 | 1.0772 | 1.007 | 0.4017 |
| PU × 0.5 | 1.734e-7 | 1.823e-7 | 1.0930 | 0.994 | 0.3834 |
| **SEBS compound central** | 1.663e-7 | 1.763e-7 | **1.1091** | **0.989** | **0.4025** |
| SEBS patent-described | 1.658e-7 | 1.803e-7 | 1.1103 | 0.993 | 0.3960 |
| SEBS oil-lean | 1.661e-7 | 1.715e-7 | 1.1096 | 0.984 | 0.4035 |
| SEBS with paraffin oil | 1.647e-7 | 1.613e-7 | 1.1128 | 0.972 | 0.3977 |

---

## 3. Chilled-water inventory

### 3.1 Findings [V]

| Question | Finding |
|---|---|
| Generated on site or purchased? | SuperPro treats "Chilled Water" as a purchased heat-transfer agent: 173.97 t/batch at USD 0.40/t (USD 69.59/batch) in the ICR utilities breakdown, used by the production bioreactor, harvest hold/cooling and centrifugation/CIP. The USD 0.40/t (chilled water), 0.05/t (cooling water) and 0.25/t (brine) prices match SuperPro's default heat-transfer agents. Physically, a UK biologics site makes chilled water on site with electric chillers. |
| Is the dataset representative? | No. `market for cooling energy, at -15 °C` (GLO, c7c7d3d2…) → `cooling energy production, at -15 °C, R-134a compression refrigeration system 1 MW` (GLO) is a −15 °C process-refrigeration service. It uses 0.1972 kWh/MJ of **`market group for electricity, medium voltage` (GLO)**, which is COP 1.41. The project uses 5 → 10 °C chilled water (ΔT 5 K, `manufacturing_lca.py`). |
| Is chiller power already in SuperPro Std Power? | No evidence that it is. Std Power (73,285.9 kWh/batch) is direct equipment power (about 1%), the "Extra Electricity" allowance (7,000,000 kWh/yr in the reference year, 79%), General Load (15%) and Unlisted Equipment (5%). SuperPro does not convert heat-transfer-agent use into power. Whether the user-entered Extra Electricity allowance was meant to include utility plant is **not documented** (archive `electricity_decomposition.json`). |
| Double counting or omission? | **Omission/misallocation, not double counting** (assuming Extra Electricity excludes chillers). The chiller electricity is real but is scored on the GLO grid at COP 1.41. It is not in the site energy balance, so it ignores the site's grid/wind decision and the electricity price. The chilled-water cost is a purchased-utility price. |
| Should it follow the grid/wind decision? | Yes. On-site chiller electricity is site electricity. |

### 3.2 Correction [A for COP, V for arithmetic]

- **Duty:** 3,639.39 MJ/batch (173.97 t × 4.184 kJ/kg·K × 5 K, unchanged).
- **Chiller electricity:** duty ÷ (3.6 × COP).
  - **Central COP = 4.5 → 224.65 kWh/batch** (+0.31% of site demand).
  - Basis: the EU Ecodesign Regulation (EU) 2016/2281 (retained in UK law) sets minimum seasonal efficiency (SEPR) for high-temperature process chillers (12/7 °C). These are air-cooled 4.5 (2018) / 5.0 (2021) below 400 kW, and water-cooled 6.5–8.5. The figures come from a secondary transcription of the Annex ([legislation.gov.uk](https://www.legislation.gov.uk/eur/2016/2281/contents/2020-01-31)) and should be confirmed against the Official Journal. 4.5 is a deliberately conservative system COP, with an allowance for pumps and fans.
  - Sensitivities: COP 2.28 (the ecoinvent dataset's own second-law efficiency, 0.327, Carnot-scaled to a 5 °C evaporator with a 45 °C condenser) → 444.1 kWh; COP 1.41 (the dataset unchanged) → 717.8 kWh; COP 6.0 → 168.5 kWh.
- **Revised chilled-water factor:** the dataset's non-electric part only (R-134a leakage, cooling-tower water), per MJ.

  | Factor per MJ | CC | OA | BII | P | N | AAL | FW | O3 | LSC |
  |---|---|---|---|---|---|---|---|---|---|
  | Original | 3.208e-14 | 6.900e-15 | 4.592e-14 | 5.419e-14 | 1.671e-15 | 1.858e-15 | 1.498e-11 | 8.471e-16 | 2.335e-15 |
  | Revised, non-electric | 1.210e-16 | 1.882e-17 | 1.467e-14 | 6.946e-17 | 5.594e-18 | 2.458e-18 | 1.398e-11 | 2.459e-16 | 3.909e-18 |

  Electricity is more than 99.6% of the original factor in every category except FW (7%) and BII (68%).
- **MILP and cost changes** (as tested; patch in `testjoint_PB_v3_patch.diff`):
  1. `data.electricity` per batch = Std Power + chiller kWh. This enters the site demand constraint ΣE[j,e] = electricity × batches.
  2. The purchased chilled-water cost (USD 69.59/batch) is added to the embedded-cost deduction, so it is replaced by the optimised electricity purchase.
  3. The chilled-water PB row becomes the non-electric factor.
  4. In the permanent version, the consistency check `power_kwh == electricity` in `load_joint_inputs` must compare Std Power alone, and `manufacturing_lca.py` / the master workbook should carry the chiller electricity as an explicit flow.

  Net cost effect: Z0 changes by −GBP 25,938/yr (chilled water purchase −GBP 61.3k; electricity +GBP 35.3k).

---

## 4. Effect on optimisation results

All rows come from full re-optimisation (GAMS/CPLEX, gap ≤ 1e-9) except where marked [≈]. Each scenario recomputes its own BAU and SQ budgets; GVA budgets are fixed. Corrections were tested one at a time (H1, T1, C1), then together (ALL). Full tables (all nine categories, every run) are in `PB_v3_corrections_work/tables_v3.md`.

### 4.1 BAU impacts and SQ budgets

| Scenario | BAU CC | BAU N | BAU LSC | BAU O3 | Δ SQ budget (CC / N / LSC / O3) |
|---|---|---|---|---|---|
| S0 original | 4.837e-6 | 2.107e-7 | 1.885e-7 | 1.553e-7 | – |
| H1 BEV (grid) | unchanged | unchanged | unchanged | unchanged | 0 (BAU has no BEV) |
| T1 TPE SEBS | 4.768e-6 | 1.763e-7 | 1.663e-7 | 2.703e-7 | −1.4% / −16.3% / −11.8% / +74% |
| C1 chilled water | 4.750e-6 | 2.059e-7 | 1.816e-7 | 1.537e-7 | −1.8% / −2.3% / −3.6% / −1.0% |
| **ALL** | 4.681e-6 | 1.715e-7 | 1.594e-7 | 2.687e-7 | −3.2% / −18.6% / −15.4% / +73% |

### 4.2 Utilisation, minimum transgression, binding categories and costs

| Scenario | Cost-only T_SQ LSC / N | Cost-only max T_GVA (p=0) | **P*_SQ** (binds) | Stage-2 T_N (SQ) | SQ stage-2 ΔZ (p=0) | BEV journeys (SQ stage 2) | **P*_GVA** (binds) | GVA α=1 ΔZ (p=0.05) | GVA ε-min ΔZ (p=0) |
|---|---|---|---|---|---|---|---|---|---|
| S0 original | 1.0805 / 1.0223 | 0.4281 | 1.0627 (LSC) | 1.017 | 3,725 | 41 | 0.4204 (CC) | 435,750 | 6,722 |
| H1 BEV grid | 1.0805 / 1.0223 | 0.4281 | 1.0781 (LSC) | 1.029 | 14,938,798 | 0 | 0.4221 (CC) | 435,750 | 6,912 |
| H1s BEV wind | 1.0805 / 1.0223 | 0.4281 | 1.0781 (LSC) | 1.029 | 14,938,798 | 0 | 0.4212 (CC) | 435,750 | 6,873 |
| H1p BEV grid, 18 t | 1.0805 / 1.0223 | 0.4281 | 1.0781 (LSC) | 1.029 | 14,938,798 | 0 | 0.4224 (CC) | 435,750 | 8,715 |
| T1 TPE SEBS | 1.1292 / **0.9946** | 0.4101 | 1.1091 (LSC) | **0.989** | 3,708 | 39 | 0.4025 (CC) | 431,324 | 6,646 |
| C1 chilled water | 1.0581 / **0.9802** | 0.3687 | **1.0396** (LSC) | **0.975** | 3,725 | 41 | 0.3607 (CC) | 422,896 | 6,983 |
| **ALL** | 1.1058 / **0.9433** | **0.3506** | **1.1030** (LSC) | **0.950** | 61,951,852* | 0 | **0.3447** (CC) | 418,470 | 6,768 |
| ALL, BEV 18 t | 1.1058 / 0.9433 | 0.3506 | 1.1030 (LSC) | 0.952 | 14,938,777* | 0 | 0.3450 (CC) | 418,470 | 7,896 |

\*Method B stage 2 sits on a cost cliff; see 4.4.

Observations [V]:

- **HGV correction.** It removes the SQ electric-HGV switch; all 41 journeys stay diesel. P* rises 1.0627 → 1.0781. GVA is barely affected (+GBP 151–190/yr at the ε endpoint), and the BEV is still chosen there for CC (36–38 of 41 journeys). Grid vs wind charging and the 18 t payload do not change any SQ decision.
- **TPE correction.** It cuts BAU N and LSC by 16% and 12%. Because SQ budgets scale with BAU, the SQ budgets tighten:
  - LSC P* worsens to 1.109.
  - **N becomes compliant** (0.989).
  - GVA improves (P* 0.4204 → 0.4025).
- **Chilled-water correction.** The site's wind supply now also covers chiller power:
  - Cost-only CC −14%.
  - SQ P* improves to 1.040, and **N becomes compliant** (0.975).
  - GVA P* improves to 0.361.
  - Costs fall by GBP 25,938/yr.
- **All three together.** SQ stays infeasible, bound only by **LSC (P* = 1.103)**; N is compliant (0.950). GVA remains comfortably met at p = 0 (P* 0.345, CC binding). The GVA α = 1 cost of a 5% wind premium falls by GBP 17,280/yr.
- **Categories that never bind:** OA, BII, P, AAL, FW and O3, in every scenario. With SEBS, O3 rises to T_SQ ≈ 0.12, still far below 1.

### 4.3 Decisions [V]

- **Cost-only design:** unchanged by any correction. Sites and batches 321/320/220, 100% wind at p = 0 (100% grid at p > 0), polyolefins and TPE recycled, EVOH and Other to EfW, all HGVs diesel, water reuse 5,813 m³/yr.
- **Electricity demand:** rises by 193,426 kWh/yr with the chilled-water correction.
- **SQ stage 2:**
  - Original, T1 and C1 keep the cost-only design and switch HGVs to BEV (39–41 journeys).
  - With the HGV correction (H1, ALL), the model instead moves PP from recycling to EfW (244–285 t/yr) and reallocates batches (363/178/320, or 378/106/377 in ALL). In ALL this adds GBP 28.5M of annualised capital and GBP 33.4M of operating cost.
- **GVA ε endpoint:** EVOH and Other go to landfill and TPE is fully recycled; 28–39 BEV journeys.

### 4.4 Method B stage-2 cost is ill-conditioned [V]

For ALL (SQ, p = 0, 15 points), the ε-sweep shows the shape of the cost curve:

| α | 1.1058 | 1.1050 | 1.1041 | 1.1035 | 1.1033 | 1.1031 | P*(1+1e-5) |
|---|---|---|---|---|---|---|---|
| ΔZ (GBP/yr) | 0 | 8,443 | 22,977 | 50,579 | **14,923,098** | **61,951,852** | 61,959,709 |

The front is cheap (under GBP 51k/yr) down to α ≈ 1.1035, using PP→EfW and small batch shifts. Below that it jumps by about GBP 15M and then about GBP 62M through site reallocation and added lines, for a further LSC reduction of only 0.0004.

- **Stage-2 sensitivity:** the stage-2 cost depends on the 5th decimal of P*. ALL (P* = 1.10296) costs GBP 62.0M; ALL with an 18 t payload (P* = 1.10298) costs GBP 14.9M.
- **Reporting rule:** report the ε-front, and treat stage-2 cost only as an indicative maximum.

---

## 5. Assumptions, limitations and future work

- **BEV:** component model, not an ecoinvent dataset. Battery size, battery life, motor and inverter masses are assumptions; charging infrastructure is excluded. Energy use of 1.8 kWh/vkm is the project parameter, and real-world 40 t BEVs often use less, so it is conservative. Both modes' factors are average-load (diesel dataset: 15.96 t) and are applied to the loaded and empty legs alike.
- **TPE:** no SEBS dataset exists. S-SBR plus stoichiometric H2 omits the hydrogenation process energy and catalyst. Lubricating base oil stands in for medical white oil (paraffin is shown as a sensitivity). The recipe comes from patent ranges, not a supplier bill of materials; Raumedic/Sartorius composition should be requested. PDMS drives an O3 increase that should be checked against a supplier-specific silicone inventory. Compounding and extrusion stay inside the excluded GWP-only fabrication proxy.
- **Chilled water:** COP is an engineering assumption. Its effect is small: P* moves only between 1.03960 and 1.03969 across COP 6.0–1.41, because the main effect is moving the electricity onto the site wind supply. That the Extra Electricity allowance excludes chillers is unverified; if it includes them, the correction would double count about 0.3–1.0% of site electricity and the chiller kWh should be dropped (the electricity relinking alone remains valid). Refrigerant leakage is kept per MJ from the −15 °C dataset.
- **Recycling residue:** the missing residue treatment is quantified only approximately; it was not in the MILP runs. It mainly affects CC and GVA results.
- **Unchanged inventories:** EVA-for-EVOH, filter composition, unresolved SuperPro inputs (media, resins, buffers, membranes) and the excluded GWP-only SUT fabrication proxy are all unchanged.
- **Future work:** alternative electricity technologies (e.g. offshore wind PPAs) are excluded by instruction, but they are the main remaining lever for SQ LSC.

## 6. Recommended model changes (not yet applied; awaiting approval)

1. **`2a_PB-LCIA/PB_LCIA.py`:** add a `bev_transport_row()` building the §1.1 component factor (grid MV charging) next to `diesel_transport_row()`. Regenerate `PB_LCIA_perkg.xlsx`.
   - **`testjoint_PB.py:1511-1516`:** score `battery_electric_articulated_hgv` with that row instead of `bev_kwh × wind`.
   - **Parameters:** add a separate BEV payload parameter (default 20 t, documented).
2. **`2_LCA` plastics module and master route workbook:** map TPE virgin production (and its avoided-virgin credit) to the SEBS-compound inventory, which also changes the Other mix. Regenerate the master workbook and the PB factors. Keep PU ×0.5–1.5 as a sensitivity.
   - This also changes the GWP-based route factors used elsewhere in the project, so re-run those analyses.
   - Add the recycling-residue treatment stage (item 4 of the summary).
3. **`02_LCA/lca_pipeline/manufacturing_lca.py` and `testjoint_PB.py:load_joint_inputs`:** convert chilled water to chiller electricity at COP 4.5 and add it to `manufacturing__electricity`. Keep the non-electric chilled-water factor, deduct the SuperPro chilled-water cost, and adjust the Std Power consistency check.
4. **`pb_analysis_v2.py`:** recompute SQ budgets from the corrected BAU (already done automatically there). Report the ε-front together with Method B stage 2.

**Before finalising the research report:** implement 1, 2 (with the SEBS proxy clearly labelled as a proxy) and 3, and fix the recycling residue. Re-run the v2 analysis pipeline. The combined scratch results (ALL) show what to expect:

- SQ remains infeasible only through LSC (P* ≈ 1.103).
- SQ nitrogen becomes compliant.
- The GVA budgets are met at p = 0 with a lower peak (≈ 0.345).
- The HGV decision returns to diesel under SQ but stays mostly electric under GVA.

## Files

`PB_v3_corrections_work/`:

- `coefficients.py`, `coefficients_v3.json`: all coefficients and dataset identifiers.
- `run_v3.py`, `runs_v3.jsonl`, `v3_log.txt`: 148 MILP solves.
- `summarise.py`, `tables_v3.md`: full nine-category tables.
- `sweep_all.py`, `sweep_ALL_sq.json`: the ε-sweep.
- `residual.py`, `residual_gap.json`: the recycling-residue estimate.
- `factors_*.json`: per-scenario factor overrides.
- `testjoint_PB_v3_patch.diff`: the patch to the isolated model copy.
