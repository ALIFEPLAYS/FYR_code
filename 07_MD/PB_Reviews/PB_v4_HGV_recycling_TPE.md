# PB v4: electric HGV correction, recycling residue and TPE inventory

Date: 2026-11-29. This follows [PB_v2_HGV_and_SQ_investigation.md](PB_v2_HGV_and_SQ_investigation.md), [PB_v2_HGV_SQ_summary.md](PB_v2_HGV_SQ_summary.md) and [PB_v3_inventory_corrections.md](PB_v3_inventory_corrections.md).

Labels: **[V]** verified against code, data or full re-optimisation; **[A]** assumption; **[P]** proposal not yet in the model.

## Executive summary

1. **Electric HGVs: implemented** on a separate branch, `pb-v3-hgv-recycling` in worktree `FYR(Code)/11_Collaboration_pb_v3`, commit `6cbfd80`.
   - The wind-kWh proxy is replaced by a life-cycle factor per vehicle-km, built inside the PB-LCIA pipeline. Diesel is unchanged.
   - The two modes now share a system boundary and functional unit. Central charging is GB medium-voltage grid; wind charging and an 18 t payload are sensitivities.
   - Effect: under Status Quo (SQ), all 41 waste journeys stay diesel, because the electric HGV is no better than diesel on land-system change (LSC) or nitrogen (N). The minimum SQ peak rises from 1.0627 to 1.0781.
   - Under GVA the electric HGV is still chosen for climate change (CC) at the tightest point, and the GVA results barely move.
2. **Recycling residue: a real but small gap, now corrected.**
   - Cian's statement that process losses are inside the recycling datasets is correct for the dataset's own losses. However, the datasets are defined **per kg of recycled output**, and the model demands only R kg of output per kg of waste (R = 0.8 or 0.7). That covers R × r_in of each kg of waste, where r_in is the dataset's waste input per kg output.
   - Untreated share: TPE 20.15%, PP 3.55%, LDPE/LLDPE 5.52%. It is now sent to the residue pathway the datasets themselves use.
   - Effect on the cost-only design: **CC +3.85%** (re-optimised). The earlier ~14% estimate assumed the full 20–30% was untreated and **overstated the effect about 3.6×**. LSC +0.12%, N +0.04%.
   - No cost, transport or credit changes are needed (§2.5).
3. **TPE: a component-based SEBS-compound inventory is confirmed as the more defensible proxy, tested in isolation only, and not adopted** (awaiting your review).
   - Refinements since v3: an additive-free base-oil proxy (the v3 oil carried 6% synthetic rubber, which dominated its N score), the correct styrene/butadiene split, and a compounding step.
   - Versus PU foam: N −85%, LSC −71%, CC −22%, O₃ +378%.
   - Because SQ budgets scale with BAU, it **raises** the minimum SQ peak (1.0627 → 1.1073) but brings N under the SQ budget (0.97).
4. **Correction recommended for the final model: HGV + residue.**
   - Minimum SQ peak (P*) = 1.0793 (LSC); SQ N = 1.029; GVA P* = 0.4386 (CC).
   - Cost-only network cost is unchanged at GBP 479,752,294/yr. Meeting GVA at a 5% wind premium costs GBP 439,805/yr.
   - Include the TPE inventory once its composition is confirmed; with it, SQ P* = 1.1260.

---

## 1. Electric and diesel HGVs (implemented)

### 1.1 Datasets and quantities per vehicle-km [V]

| Component | ecoinvent 3.12 cut-off dataset | Loc. | Unit | Code | Diesel | Electric |
|---|---|---|---|---|---|---|
| Transport service | transport, freight, lorry, >32 metric ton, diesel, EURO 6 | RER | tkm | 14ef57aa… | 15.96 tkm (fuel, exhaust and all items below) | – |
| Vehicle with end-of-life | market for lorry, 40 metric ton | RER | unit | 6ef32683… | 1.540e-6 (inside diesel dataset) | 1.540e-6 (taken from the diesel exchange × 15.96) |
| Maintenance | market for maintenance, lorry 40 metric ton | GLO | unit | c703a856… | 1.540e-6 | 1.540e-6 |
| Road, road maintenance, tyre/brake/road wear | market for road; road maintenance; wear emissions, lorry | GLO/RER | – | – | as dataset | identical per vkm |
| Battery | market for battery, Li-ion, NMC811, rechargeable | GLO | kg | 48a7e74a… | – | 4,027 kg ÷ 649,292 vkm |
| Battery end-of-life | market for used Li-ion battery | GLO | kg | 809a4e00… | – | same mass, waste sign |
| Electric motor; inverter | market for electric motor, vehicle; market for inverter, for electric passenger car | GLO | kg | 80b0985a…; b5f440e4… | – | 250 kg; 40 kg per vehicle |
| Charging electricity, central | market for electricity, medium voltage | GB | kWh | ac973608… | – | 1.8 |
| Charging electricity, sensitivity | electricity production, wind, 1-3MW turbine, onshore | GB | kWh | da3a498d… | – | 1.8 |

- **Functional unit:** both modes are scored per vehicle-km, applied to 2 × distance × journeys.
- **Vehicle life:** 649,292 vkm, implied by the diesel dataset.
- **Charging assumption:** GB medium-voltage grid. The haulier buys this electricity, the model has no renewable supply contract for it, and medium voltage is consistent with the model's grid option and with depot-charger connections.
- **Payload:** 20 t for both modes. This is below the legal maxima (diesel about 28 t; electric about 24–26 t after the UK 2023 +2 t zero-emission allowance), so the equal payload is reasonable.
- **Assumptions [A]:** the 600 kWh battery and the motor and inverter masses. The 40 t lorry dataset still includes a diesel engine (no glider dataset exists), and charging infrastructure is excluded.
- **References:**
  - ecoinvent transport documentation (HBEFA 3.1; Spielmann et al. 2007).
  - Road Vehicles (Authorised Weight) (Amendment) Regulations 2023 ([memo](https://www.legislation.gov.uk/uksi/2023/760/pdfs/uksiem_20230760_en_001.pdf)).
  - ICCT 2023 European heavy-duty-vehicle life-cycle study ([summary](https://theicct.org/battery-electric-trucks-emit-63-less-ghg-emissions-than-diesel/)) and ICCT 2021 tractor-trailer analysis ([link](https://theicct.org/publications/eu-tractor-trailers-analysis-aug21)).

### 1.2 Coefficients per vehicle-km [V] (regenerated `PB_LCIA_perkg.xlsx`, rows 56–58)

| Factor | CC | OA | BII | P | N | AAL | FW | O3 | LSC |
|---|---|---|---|---|---|---|---|---|---|
| Diesel (unchanged) | 3.557e-13 | 8.037e-14 | 4.516e-13 | 1.027e-13 | 2.984e-14 | 8.030e-15 | 4.128e-12 | 9.359e-15 | 1.503e-13 |
| Electric, v2 proxy (1.8 kWh wind) | 5.696e-15 | 1.281e-15 | 7.261e-15 | 1.104e-14 | 1.055e-15 | 2.626e-16 | 3.479e-13 | 9.636e-17 | 2.329e-15 |
| **Electric, GB grid MV (central)** | 2.369e-13 | 5.157e-14 | 3.739e-13 | 2.201e-13 | 4.338e-14 | 1.122e-14 | 1.200e-11 | 6.002e-15 | 1.563e-13 |
| Electric, onshore wind (sensitivity) | 1.249e-13 | 2.749e-14 | 2.346e-13 | 1.863e-13 | 4.062e-14 | 8.757e-15 | 9.481e-12 | 2.765e-15 | 1.550e-13 |

### 1.3 Implementation [V]

**`2a_PB-LCIA/PB_LCIA.py`**

- New `bev_transport_rows()`. It reads the parameters, takes the shared stages from the diesel dataset's own exchanges, and validates the exchange set and two-unit scaling.
- Writes one row per charging option: `battery_electric_articulated_hgv`, pathway `component LCI per vehicle-km, charging: <option>`, unit vehicle-km.
- Regeneration now keeps the hand-built `Comparison` and `Fixed choice impacts` sheets, and repoints the latter's electric HGV line to row 57 (vehicle-km). Formula results update when the file is next opened in Excel.

**`MILP_central_params.json`**

- New `battery_electric_articulated_hgv.pb_life_cycle_inventory` block: battery size and energy density, replacements, motor and inverter masses, charging options and their central value, an 18 t sensitivity payload, and references.

**`testjoint_PB.py`**

- `load_joint_inputs(wind_premium, bev_charging=None, bev_payload_t=None)`.
- Transport impact term:

  I_c ⊇ Σ_{j,r} 2·d_jr·( n_jr,diesel·f_c,diesel + n_jr,BEV·f_c,BEV(charging) ), with f in PB units per vehicle-km.

  This replaces n_jr,BEV·1.8·f_c,wind-kWh.
- `legacy_wind_kwh_proxy` is kept only to reproduce v2.
- New `IS_PB_FACTOR_FILE` override.
- The post-solve tolerance for negative solver noise is widened from −1e-7 to −1e-5. One v3 run failed on −7e-7 kg.

**Checks:**

- **Electric HGV rows:** match the v3 scratch values exactly.
- **Original-route factors:** reproduce v2 to within 3e-6 (relative).
- **Original scenario:** re-optimised costs reproduce v2 to the penny, including SQ stage 2 at GBP 479,756,018.94.

---

## 2. Plastic recycling residue

### 2.1 Cian's method [V]

The paper says: "the processing impact and avoided virgin production credit were scaled by the recovery fraction rather than the full input mass. Process losses are included in the background recycling activity, so no separate treatment impact was added." The recycling charge is GBP 89/t of route input.

In code (`plastics_lca.py`, `get_eol_activity_demand_amount`), the recycling activity is demanded as R kg of recycled output per kg of incoming waste, with R = 0.8 for LDPE, LLDPE and PP and 0.7 for TPE.

### 2.2 The ecoinvent datasets [V]

| Polymer | Dataset (RER) | Code | Reference product (+1 kg) | Waste input per kg output (r_in) | Dataset yield 1/r_in | Losses treated inside the dataset |
|---|---|---|---|---|---|---|
| LDPE, LLDPE | treatment of waste polyethylene, low density, packaging, recycling | – (see `residue_v4.json`) | polyethylene, low density, pellets, recycled | 1.1810 kg `waste polyethylene, low density, packaging, for recycling, unsorted` | 0.847 | 0.118 kg waste plastic mixture, 0.037 kg sorting residues, 0.024 kg hazardous waste |
| PP | treatment of waste polypropylene, recycling | 444df76f… | polypropylene, pellets, recycled | 1.2056 kg `waste polypropylene, for recycling, unsorted` | 0.829 | 0.253 kg waste plastic mixture, 0.006 kg sorting cake, … |
| TPE (proxy) | treatment of waste plastic, mixed, recycling | 6960ecbe… | plastic, mixed, recycled | 1.1408 kg `waste plastic, mixed, for recycling, unsorted` | 0.877 | 0.256 kg waste plastic mixture, 0.083 kg sorting cake |

- The datasets are **per kg of recycled output**, not per kg of waste.
- Each one consumes r_in kg of waste and treats its own losses. Scaling by R therefore treats R × r_in kg of each incoming kg.

### 2.3 Is residue treatment missing? [V]

| Polymer | R | Waste covered by the dataset (R × r_in) | **Untreated residue (1 − R × r_in)** |
|---|---|---|---|
| LDPE, LLDPE | 0.80 | 0.9448 kg | **0.0552 kg/kg** |
| PP | 0.80 | 0.9645 kg | **0.0355 kg/kg** |
| TPE | 0.70 | 0.7985 kg | **0.2015 kg/kg** |

Cian's statement holds only when R equals the dataset yield. Because R is below it, part of each kilogram is never treated. The pathway is named `…_main_residual_incineration`, but before this correction it had no residue stage.

### 2.4 Correction and pathway [V for arithmetic, A for the pathway]

- **Pathway:** the untreated residue goes to **`market group for waste plastic, mixture` (RER, `6260d213…`)**. This is the pathway the recycling datasets use for their own losses, so the residue is treated consistently and nothing is counted twice. It is a European mix of incineration (about 27% directly) and landfill markets, and it includes onward transport.
- **Sensitivity:** UK EfW (the model's mixed-plastic incineration net of GB credits) would give +5.3% instead of +3.85% on CC [≈].
- **Per kg of residue:** CC 3.738e-13, OA 8.607e-14, BII 3.325e-13, P 4.841e-15, AAL 1.358e-15, FW 2.848e-12, O3 8.688e-15, LSC 2.131e-15, N 4.289e-16.
- **Route factor:**

  f_route = f_production + f_autoclave + R·f_recycling − R·s·f_virgin + **(1 − R·r_in)·f_residue**,

  with s = 0.81. r_in is read from the dataset's exchanges at run time.
- **Implementation:** a `recycling_residue_treatment` stage in `2_LCA/lca_pipeline/plastics_lca.py`, controlled by `plastics.recycling_residue_treatment` in `lca_parameters.json`. The code default is off; the branch turns it on.

  The master workbook was regenerated:
  - Unchanged, the pipeline reproduces the saved master exactly (maximum relative difference 0.0).
  - With the correction, only the four recycling routes change.

  PB_LCIA was then regenerated:

  | Recycling route | CC | LSC | N |
  |---|---|---|---|
  | TPE | 6.522e-13 → 7.275e-13 (+11.5%) | +0.8% | +0.09% |
  | PP | 3.585e-13 → 3.718e-13 (+3.7%) | – | – |
  | LDPE/LLDPE | +5.9% | – | – |

### 2.5 Costs, transport and double counting [V / A]

- **Cost:** none added. The GBP 89/t recycling charge is per tonne of route input, so it already covers disposal of residue arising at the recycler [A].
- **Transport:** none added on our side. The residue arises at the recycler, and the market group includes onward transport.
- **Credits:** unchanged at R × s × virgin.
- **Double counting:** none. The dataset's own internal losses are not counted again, because only 1 − R × r_in is added.

### 2.6 Worked example: 100 kg sent to recycling [V]

Units: native PB units for this 100 kg.

| Stage | TPE (R = 0.7) CC | TPE LSC | TPE N | PP (R = 0.8) CC | PP LSC | PP N |
|---|---|---|---|---|---|---|
| Autoclave, 80 kWh GB MV | 5.229e-12 | 1.606e-13 | 1.695e-13 | 5.229e-12 | 1.606e-13 | 1.695e-13 |
| Recycling activity: 70 / 80 kg output, consuming 79.85 / 96.45 kg waste and treating its own losses | 1.466e-11 | 4.853e-13 | 4.532e-13 | 1.419e-11 | 9.447e-13 | 5.651e-13 |
| **Residue added: 20.15 / 3.55 kg** | **7.529e-12** | 4.293e-14 | 8.639e-15 | **1.328e-12** | 7.570e-15 | 1.523e-15 |
| Avoided virgin: 56.7 kg PU / 64.8 kg PP | −5.936e-11 | −6.330e-12 | −1.191e-11 | −3.026e-11 | −1.246e-12 | −1.064e-12 |
| **End-of-life net, v2 → corrected** | −3.947e-11 → −3.194e-11 | −5.684e-12 → −5.641e-12 | −1.129e-11 → −1.128e-11 | −1.085e-11 → −9.518e-12 | −1.405e-13 → −1.329e-13 | −3.299e-13 → −3.284e-13 |

Mass check for 100 kg of TPE: 79.85 kg processed and treated inside the dataset, plus 20.15 kg residue treated, equals 100 kg. Of the output, 70 kg is credited at 0.81 quality.

### 2.7 Checking the earlier ~14% estimate [V]

- **v3 estimate:** treated the whole 30% (TPE) or 20% (polyolefins) as untreated, giving +9.8e-8 W/m², about +13.7% on CC.
- **Corrected, re-optimised cost-only design:** CC 7.1685e-7 → **7.4444e-7 W/m² (+3.85%)**; OA +4.0%, BII +2.8%, O3 +2.5%, LSC +0.12%, N +0.04%.
- **Conclusion:** the 14% estimate overstated the effect about 3.6×.

---

## 3. TPE tubing inventory (tested in isolation, not adopted)

### 3.1 Composition evidence and reliability [V / A]

- **Identity [V]:** the project specifies Sartorius TPE (SEBS / C-Flex 374 type). The Tuflux® TPE datasheet (made by Raumedic) gives "synthetic thermoplastic elastomer, 60 ± 5 Shore A". The C-Flex® SDS (2007) gives "compound based on hydrogenated SEBS block copolymer".
- **Recipe [A]:** composition ranges come from US 4,386,179 (the SEBS/polysiloxane medical elastomer): mineral oil 25–50%, PP 5–10% (2–20%), polysiloxane 1–7%, styrene 20–35% of the copolymer. The central recipe (SEBS 51%, oil 37.5%, PP 7.5%, PDMS 4%) is the mid-point of those claims.
- **Reliability:**
  - The material family is well supported.
  - The exact proportions are not; no supplier bill of materials exists.
  - The SDS lists no hazardous ingredients and no percentages.
  - The two recipe variants bracket the result (§3.4).

### 3.2 Datasets per kg of TPE compound (central) [V for identity, A for each proxy]

| Component | ecoinvent 3.12 cut-off dataset | Loc. | Code | Quantity per kg TPE | Why chosen |
|---|---|---|---|---|---|
| SEBS precursor | styrene butadiene rubber production, solution polymerization | RER | 25de786f… | 0.510 × 0.97285 = **0.4962 kg** | Same anionic solution process and monomers as SBS, the precursor of SEBS. Its inputs (0.7631 kg butadiene, 0.2559 kg styrene per kg) give 74.9% butadiene, within SEBS ranges. E-SBR uses a different (emulsion) process. |
| Hydrogen for hydrogenation | hydrogen production, steam methane reforming | RER | 0518790e… | 0.510 × 0.02715 = **0.01385 kg** | Stoichiometric full saturation of the butadiene C=C (C₄H₆ + H₂ → C₄H₈): 0.749 × 2.016/54.09 kg H₂ per kg SBR. SMR supplies more than 90% of European H₂. |
| Mineral (white) oil | lubricating oil production, **with its additive inputs removed** and rescaled to 1 kg | RER | 8e1fdcfc… | **0.375 kg** | No white-oil or base-oil dataset exists. The lubricating-oil dataset is refinery base oil plus 0.204 kg/kg additives (n-olefins, 6.1% synthetic rubber, sulphonates, ZnO, …). Medical white oil has none, so the additives are removed. Paraffin (wax) is a sensitivity. |
| Polypropylene | polypropylene production, granulate | RER | 36eb3087… | **0.075 kg** | Same dataset as the model's PP. |
| Silicone oil | polydimethylsiloxane production | RER | 79184823… | **0.040 kg** | The polysiloxane in the patent is PDMS (dimethylpolysiloxane). |
| Compounding | extrusion, plastic pipes | RER | 674894c6… | **1.0 kg processed** | A compound must be melt-compounded before pellets exist, whereas PP granulate is already pelletised. No compounding dataset exists; single-screw extrusion is the closest. |

**Coefficient per kg of TPE:**

f_TPE = 0.510·[0.97285·f_SSBR + 0.02715·f_H2] + 0.375·(f_lube − Σ_additives a_i·f_i)/(1 − 0.20408) + 0.075·f_PP + 0.040·f_PDMS + 1.0·f_extrusion

**What is included and excluded:**

- **Hydrogenation process energy and catalyst:** no data, so excluded centrally. A sensitivity adds the S-SBR process inputs (solvent, steam, power) once more.
- **Tube extrusion and assembly:** excluded, as for every polymer. They sit in the GWP-only SUT fabrication proxy, which is excluded from PB.

### 3.3 Proposed vs current, all nine categories (per kg virgin TPE) [V]

| Material | CC | OA | BII | P | N | AAL | FW | O3 | LSC | GWP (kg CO₂e) |
|---|---|---|---|---|---|---|---|---|---|---|
| PU foam proxy (c894ccba…, RER) | 1.047e-12 | 2.258e-13 | 1.194e-12 | 1.335e-12 | 2.100e-13 | 1.622e-14 | 8.010e-11 | 1.126e-13 | 1.116e-13 | 4.83 |
| **SEBS compound, central** | 8.180e-13 | 1.823e-13 | 9.472e-13 | 7.206e-13 | 3.234e-14 | 1.187e-14 | 3.009e-11 | 5.383e-13 | 3.244e-14 | 3.88 |
| Change | −22% | −19% | −21% | −46% | **−85%** | −27% | −62% | **+378%** | **−71%** | −20% |

**Contributions to the central compound (CC / N / LSC / O₃):**

| Component | CC | N | LSC | O₃ |
|---|---|---|---|---|
| S-SBR | 65% | 60% | 50% | 1% |
| H₂ | 4% | <1% | <1% | <1% |
| White oil | 12% | 16% | 18% | <1% |
| PP | 4% | 4% | 4% | <1% |
| PDMS | 7% | 8% | 11% | **98%** |
| Compounding | 8% | 11% | 15% | <1% |

**Sensitivities:**

| Variant | CC | N | LSC |
|---|---|---|---|
| No compounding | 7.56e-13 | 2.88e-14 | 2.76e-14 |
| + hydrogenation energy | 1.04e-12 (+27%) | 4.10e-14 | 3.79e-14 |
| Oil = lubricating oil with additives (v3) | – | 8.59e-14 | – |
| Oil = paraffin | 7.76e-13 | 3.07e-14 | 2.83e-14 |
| Recipe oil-rich | 7.26e-13 | 2.96e-14 | 3.01e-14 |
| Recipe oil-lean | 8.40e-13 | 3.23e-14 | 3.23e-14 |

### 3.4 Effects on virgin production, credits, waste treatment and Other [V]

- **Virgin production:** 1 kg per kg on every TPE route.
- **Recycling credit:** −0.567 kg virgin TPE per kg (0.7 × 0.81), now valued with the SEBS compound. The credit therefore shrinks along with the burden.
- **Waste treatment:** the mixed-plastic incineration, landfill and recycling datasets are unchanged. SEBS/oil/PP is a nitrogen-free hydrocarbon, unlike PU; a PE/PP-specific incineration dataset would be closer, but that affects only routes TPE does not use at the optimum.
- **Other:** TPE is 36.0% of the mass-weighted virgin mix for "Other", so all four Other routes change.

| Route (per kg) | CC | N | LSC | O3 |
|---|---|---|---|---|
| TPE recycling (incl. residue) | 7.275e-13 → 6.284e-13 | 9.726e-14 → 2.032e-14 | 5.523e-14 → 2.094e-14 | 5.470e-14 → 2.390e-13 |
| TPE EfW | 1.561e-12 → 1.332e-12 | 2.092e-13 → 3.150e-14 | 1.111e-13 → 3.193e-14 | – |
| TPE landfill | 1.109e-12 → 8.800e-13 | 2.118e-13 → 3.412e-14 | 1.171e-13 → 3.789e-14 | – |
| Other EfW | 1.196e-12 → 1.113e-12 | 8.644e-14 → 2.246e-14 | 5.264e-14 → 2.413e-14 | – |

- **How it was tested:** only through git-ignored test copies of the PB workbook (`local_inputs/*TPE_SEBS_test.xlsx`, labelled TEST ONLY).

---

## 4. Optimisation results (full re-optimisation, GAMS/CPLEX, 266 solves, all gaps ≤ 1e-9) [V]

**Notes on method:**

- Each scenario recomputes BAU and its SQ budgets; GVA budgets are the v2 constants.
- HGV and residue changes do not touch BAU (BAU is all-landfill and all-diesel), so their **SQ budgets equal the original**.
- The TPE test lowers BAU and so tightens the SQ budgets: LSC −11%, N −23%.
- Full tables, design detail and ε-fronts: `PB Analysis/v3_corrections/tables.md` in the branch.

| Scenario | Cost-only CC (W/m²) | Cost-only T_SQ LSC / N | Cost-only max T_GVA | **P*_SQ** (binds) | SQ stage-2 ΔZ (p=0) | Stage-2 T_N (SQ) | Electric journeys at SQ stage 2 | **P*_GVA** (binds) | GVA ΔZ at α=1, p=0.05 | GVA ε-min ΔZ / electric journeys |
|---|---|---|---|---|---|---|---|---|---|---|
| S0 original (replication) | 7.169e-7 | 1.0805 / 1.0223 | 0.4281 | 1.0627 (LSC) | 3,725 | 1.017 | 41 | 0.4204 (CC) | 435,750 | 6,649 / 36 |
| H electric HGV, grid | 7.169e-7 | 1.0805 / 1.0223 | 0.4281 | 1.0781 (LSC) | 14,938,746 | 1.029 | 0 | 0.4222 (CC) | 435,750 | 6,634 / 32 |
| H, wind charging | same | same | same | 1.0781 | 14,938,798 | 1.029 | 0 | 0.4213 | – | 6,779 / 37 |
| H, 18 t payload | same | same | same | 1.0781 | 14,938,798 | 1.029 | 0 | 0.4224 | – | 8,923 / 37 |
| R residue | 7.444e-7 | 1.0819 / 1.0227 | 0.4446 | 1.0641 (LSC) | 3,725 | 1.018 | 41 | 0.4369 (CC) | 439,805 | 6,647 / 33 |
| **HR electric HGV + residue (recommended)** | **7.444e-7** | **1.0819 / 1.0227** | **0.4446** | **1.0793 (LSC)** | 14,938,747 | 1.029 | 0 | **0.4386 (CC)** | **439,805** | 6,878 / 37 |
| HR, wind charging | same | same | same | 1.0792 | 14,938,798 | 1.029 | 0 | 0.4376 | – | 6,980 / 39 |
| HR, 18 t payload | same | same | same | 1.0792 | 14,938,798 | 1.029 | 0 | 0.4388 | – | 9,158 / 40 |
| T TPE test alone | 6.897e-7 | 1.1273 / **0.9803** | 0.4119 | 1.1073 (LSC) | 3,708 | **0.974** | 39 | 0.4043 (CC) | 431,772 | 6,651 / 35 |
| HRT all three (TPE test) | 7.173e-7 | 1.1289 / **0.9809** | 0.4284 | 1.1260 (LSC) | 47,071,745 | **0.990** | 0 | 0.4224 (CC) | 435,826 | 6,914 / 38 |

**Costs [V].**

- The cost-only annual cost is GBP 479,752,294.02 in every scenario.
- In the HR scenario, SQ stage 2 costs GBP 494,691,040.59. That is +GBP 6.85M annualised capital and +GBP 8.03M operating, from reallocating batches (363/178/320) and moving PP to EfW.
- The SQ stage-2 cost sits on a cost cliff. The HR ε-front costs only GBP 1.4k–56.5k/yr down to α = 1.0797, then GBP 14.9M from α = 1.0796. In HRT the jump comes at α = 1.1263 (GBP 14.9M → 47.1M). Report the front, not the single stage-2 number.

**Electricity sourcing [V].** Unchanged in every scenario: 100% wind at p = 0 and 100% grid at p > 0 when unconstrained. The share at GVA α = 1 is 75.6% (S0, H) and 76.3% (R, HR).

**Plastic routing [V].**

- Cost-only: unchanged (polyolefins and TPE recycled, EVOH and Other to EfW).
- SQ stage 2 with the electric-HGV correction: PP shifts from recycling to EfW (about 284 t/yr).
- GVA ε-min: EVOH and Other go to landfill and TPE is fully recycled, in all scenarios.

**HGVs [V].**

- Cost-only: all diesel.
- SQ: electric only under the v2 proxy (and the TPE test, which keeps the proxy).
- GVA ε-min: 32–40 of about 41 journeys electric in every scenario, because CC binds.
- The 18 t payload makes the GVA endpoint about GBP 2,300/yr dearer.

**Numerical note [V].** Repeated GVA stage-1 solves differ by about 1.3e-4 relative in P* (0.42039 in v2 vs 0.42044 here) for factor perturbations of about 3e-6. CPLEX reports a zero gap at both. Treat GVA P* as ±1.5e-4. The cross-scenario differences above are larger.

---

## 5. Implementation summary

| File (branch `pb-v3-hgv-recycling`, commit `6cbfd80`) | Change |
|---|---|
| `2a_PB-LCIA/PB_LCIA.py` | `bev_transport_rows()`; workbook regeneration keeps the hand-built sheets and repoints the electric HGV line in Fixed choice impacts |
| `2a_PB-LCIA/PB_LCIA_perkg.xlsx` | Regenerated from the residue-corrected master: 57 rows (2 new electric HGV rows); 4 recycling routes changed |
| `3_Sequential_Supply_Chain_MILP/parameters/MILP_central_params.json` | Electric HGV `pb_life_cycle_inventory` block |
| `4_Joint_MILP/without_LCA/testjoint_PB.py` | Electric HGV scored per vkm with the selected charging; payload sensitivity; legacy option; `IS_PB_FACTOR_FILE`; noise tolerance |
| `2_LCA/lca_pipeline/plastics_lca.py`, `2_LCA/parameters/lca_parameters.json` | `recycling_residue_treatment` stage (enabled) |
| `4_Joint_MILP/with_PB/PB Analysis/v3_corrections/` | `pb_corrections.py` driver, `runs_*.json`, `tables.md`, `analysis/` (residue, worked example, TPE scripts and JSON) |
| `local_inputs/` (git-ignored) | Original master copy, original-route PB workbook with electric HGV rows, TPE TEST workbooks |

The original repository (`11_Collaboration`, branch `pb-analysis-v2`), its coefficient files and `runs_v2.json` are untouched. The regenerated master workbook is git-ignored, so it exists only in the worktree at `2_LCA/outputs/`.

**Side effect to be aware of:** regenerating the master on this branch also changes the GWP-based recycling-route factors used by the sequential and industrial-symbiosis MILPs (TPE recycling +0.327 kg CO₂e/kg, PP +0.058, LDPE/LLDPE +0.090). That is a consistent correction, but those models' saved results predate it.

## 6. Remaining assumptions and limitations

- **Electric HGV:** battery size, life and motor/inverter masses are assumed; there is no glider dataset and no charging infrastructure; 1.8 kWh/vkm is a project parameter.
- **Residue:** the pathway (European market mix) and the claim that the recycler's gate fee covers residue disposal are assumptions. R values (0.7, 0.8) are project parameters, not measured; if R reached the dataset yield, the residue term would be zero.
- **TPE:** the recipe comes from patent ranges, not a supplier. The SEBS proxy omits hydrogenation energy and catalyst (sensitivity +27% CC). There is no white-oil dataset, so the base-oil proxy is derived. PDMS drives an O₃ increase, though O₃ never comes close to binding (T ≤ 0.12). The recycling credit assumes recycled material displaces the same compound.
- **Chilled water:** not changed, per instruction. The v3 findings stand.
- **Method B stage 2:** ill-conditioned near P* (cost cliff). GVA stage-1 P* is reproducible to about 1.5e-4.

## 7. Recommendations for the final model

1. **Adopt now:** the electric HGV correction (grid MV central; report wind and 18 t as sensitivities) and the recycling-residue correction. Merge branch `pb-v3-hgv-recycling` after review, and regenerate the master and PB factors on the main line. Re-run the v2 analysis pipeline (Method A and B) with the HR configuration.
2. **TPE:** adopt the SEBS-compound inventory once you are satisfied with the composition. Ideally first request a Raumedic/Sartorius composition statement. Report PU foam and the recipe and hydrogenation variants as sensitivities. Do not keep PU foam as the central case: it is the wrong polymer family and the wrong process.
3. **Reporting:** present SQ results as ε-fronts with the stage-2 cliff marked; state GVA P* precision; note that HGV and residue corrections do not change the SQ budgets, whereas TPE does.
4. **Later:** chilled-water linkage (v3); UK-specific residue fate; measured recovery fractions; supplier-specific PDMS and white-oil inventories.
