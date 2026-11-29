# PB corrections: battery-electric HGV life-cycle factor and recycling-residue treatment

This folder documents two corrections to the planetary-boundary (PB) LCIA used by the joint mAb supply-chain and industrial-symbiosis MILP. It also holds the re-optimisation that compares them with the PB v2 results.

1. **Battery-electric HGV (BEV) factor.** The v2 approximation, 1.8 kWh of onshore-wind electricity per vehicle-km, is replaced by a component life-cycle inventory per vehicle-km. It uses the same boundary and functional unit as the unchanged diesel HGV factor. GB medium-voltage grid charging is central; onshore-wind charging and an 18 t payload are sensitivities.
2. **Recycling residue.** Part of each kilogram of TPE, PP, LDPE and LLDPE sent to mechanical recycling was previously untreated. It now goes to the residue pathway the ecoinvent recycling datasets use for their own losses. Recycling credits, recovery fractions, costs and transport are unchanged.

**Everything else is unchanged:**

- The modelling assumptions, including the TPE inventory (still the PU-foam proxy), chilled water, and the manufacturing electricity options (UK grid and onshore wind only).
- The PB downscaling methods and the GVA budgets.
- The PB v2 Method A and Method B formulations.

A proposed TPE material-composition inventory was investigated separately. It is **not** part of this change.

Contents: [1. Electric HGV](#1-battery-electric-hgv) · [2. Recycling residue](#2-recycling-residue) · [3. Results](#3-results) · [4. Reproducing the analysis](#4-reproducing-the-analysis) · [5. Files](#5-files) · [6. Limitations](#6-assumptions-and-limitations)

Labels used below:

- **[V]** verified against code, data or full re-optimisation.
- **[A]** modelling assumption.

---

## 1. Battery-electric HGV

### 1.1 Problem with the v2 approximation [V]

In v2, an electric journey was scored as 1.8 kWh of onshore-wind electricity per vehicle-km. The diesel journey used the full ecoinvent transport dataset `transport, freight, lorry, >32 metric ton, diesel, EURO 6` (RER). That dataset includes:

- the vehicle and its end of life;
- maintenance;
- road construction and maintenance;
- tyre, brake and road wear.

The v2 electric factor had none of these, nor a battery. It therefore understated electric-HGV land-system change (LSC) about 67× and nitrogen (N) about 38× relative to a like-for-like inventory. Under Status Quo budgets this made electric journeys look almost impact-free.

### 1.2 Inventory per vehicle-km [V for datasets, A where marked]

All datasets are ecoinvent 3.12 cut-off. The table below gives the electric HGV inventory; the diesel HGV keeps its existing ecoinvent dataset (first row).

| Component | Dataset | Loc. | Unit | Code | Quantity per vehicle-km |
|---|---|---|---|---|---|
| Diesel HGV (unchanged) | transport, freight, lorry, >32 metric ton, diesel, EURO 6 | RER | tkm | `14ef57aa246952105aa2e6c5c5e32f36` | 15.96 tkm (20 t payload × the dataset's load-factor basis) |
| Electric vehicle, maintenance, road, wear | the diesel dataset's own exchanges for `market for lorry, 40 metric ton`, `market for maintenance, lorry 40 metric ton`, road, road maintenance and wear emissions | as in dataset | – | – | diesel exchange amounts × 15.96 (identical per vehicle-km) |
| Traction battery | market for battery, Li-ion, NMC811, rechargeable | GLO | kg | `48a7e74a49c740b445d3e09a6223df16` | 600 kWh ÷ 0.149 kWh/kg = 4,027 kg per vehicle, over 649,292 vkm |
| Battery end of life | market for used Li-ion battery | GLO | kg | `809a4e0018b2e9537c1e60908266285d` | same mass, waste sign |
| Electric motor | market for electric motor, vehicle | GLO | kg | `80b0985ab6c8cad29172920deb894635` | 250 kg per vehicle [A] |
| Inverter | market for inverter, for electric passenger car | GLO | kg | `b5f440e4d6e75de33193659581e620e9` | 40 kg per vehicle [A] |
| Charging, **central** | market for electricity, medium voltage | GB | kWh | `ac973608f4fd662588ba3e6dc46f6efe` | 1.8 kWh (existing project parameter) |
| Charging, sensitivity | electricity production, wind, 1-3MW turbine, onshore | GB | kWh | `da3a498dbb48d99f9c8051ae0d8a6f5f` | 1.8 kWh |

The diesel fuel supply chain (`market group for diesel`) and exhaust emissions are excluded from the electric inventory. The vehicle life of 649,292 vkm is implied by the diesel dataset's lorry exchange.

**Parameters.** These are in `3_Sequential_Supply_Chain_MILP/parameters/MILP_central_params.json`, under `road_transport_modes.battery_electric_articulated_hgv.pb_life_cycle_inventory`:

- battery capacity 600 kWh [A];
- pack specific energy 0.149 kWh/kg, the basis of the ecoinvent NMC811 dataset;
- no battery replacements [A];
- motor and inverter masses [A];
- charging options and the central charging choice;
- the 18 t sensitivity payload.

**Payload.** Both modes use 20 t, the existing parameter. The legal maxima are about 28 t for diesel and about 24–26 t for electric, after the UK 2023 +2 t zero-emission allowance. A 20 t payload is therefore not limited by battery weight, and the 18 t case tests that assumption.

**Why grid charging is central.** The haulier buys charging electricity at depot chargers, and the model has no renewable supply contract for the haulier. Medium-voltage GB grid is the same dataset as the model's grid option. Wind charging is reported as a sensitivity. This does not add electricity technologies to manufacturing.

### 1.3 Resulting factors per vehicle-km [V]

These are rows in `2a_PB-LCIA/PB_LCIA_perkg.xlsx`, sheet `PB impacts`, with flow `battery_electric_articulated_hgv` and pathway `component LCI per vehicle-km, charging: <option>`.

| Factor | CC | OA | BII | P | N | AAL | FW | O3 | LSC |
|---|---|---|---|---|---|---|---|---|---|
| Diesel (unchanged) | 3.557e-13 | 8.037e-14 | 4.516e-13 | 1.027e-13 | 2.984e-14 | 8.030e-15 | 4.128e-12 | 9.359e-15 | 1.503e-13 |
| Electric, v2 proxy (removed from central use) | 5.696e-15 | 1.281e-15 | 7.261e-15 | 1.104e-14 | 1.055e-15 | 2.626e-16 | 3.479e-13 | 9.636e-17 | 2.329e-15 |
| **Electric, GB grid MV (central)** | 2.369e-13 | 5.157e-14 | 3.739e-13 | 2.201e-13 | 4.338e-14 | 1.122e-14 | 1.200e-11 | 6.002e-15 | 1.563e-13 |
| Electric, onshore wind (sensitivity) | 1.249e-13 | 2.749e-14 | 2.346e-13 | 1.863e-13 | 4.062e-14 | 8.757e-15 | 9.481e-12 | 2.765e-15 | 1.550e-13 |

Compared with diesel, the electric HGV is 33% lower on CC but 4% higher on LSC and 45% higher on N. Road occupation drives LSC. Battery supply chains and electricity drive N.

### 1.4 Implementation [V]

- **`2a_PB-LCIA/PB_LCIA.py`:**
  - `bev_transport_rows()` builds the electric rows from the diesel dataset's exchanges plus the components above.
  - It checks the expected exchange set, and that doubling the demand doubles the score.
  - Regenerating into an existing workbook keeps its hand-built sheets (`Fixed choice impacts`, `Comparison`). It also repoints the electric line in `Fixed choice impacts` to the central vehicle-km row.
- **`4_Joint_MILP/without_LCA/testjoint_PB.py`:**
  - Electric journeys are scored per vehicle-km, as diesel journeys are: I_c ⊇ Σ_{j,r} 2·d_jr·(n_jr,diesel·f_c,diesel + n_jr,BEV·f_c,BEV(charging)).
  - `load_joint_inputs(wind_premium, bev_charging=None, bev_payload_t=None)` selects the charging option and the sensitivity payload. By default it takes the central values from the parameter file.
  - `bev_charging='legacy_wind_kwh_proxy'` reproduces v2 and is kept for replication only.
  - The `IS_PB_FACTOR_FILE` environment variable can point to another PB workbook.
  - The tolerance for negative solver noise in the post-solve PB-quantity check is widened from −1e-7 to −1e-5, after one solve returned −7e-7.
- **Transport costs, payloads, distances and journey logic** are unchanged.

### 1.5 References

- **ecoinvent:** ecoinvent 3.12 cut-off dataset documentation for `transport, freight, lorry, >32 metric ton, diesel, EURO 6` (HBEFA 3.1; Spielmann et al., 2007, *Transport Services*, ecoinvent report No. 14).
- **NMC811 battery:** ecoinvent 3.12 `battery, Li-ion, NMC811, rechargeable` (Dai et al., 2018, Argonne GREET battery inventory).
- **UK weights:** The Road Vehicles (Authorised Weight) and (Construction and Use) (Amendment) Regulations 2023, SI 2023/760, [explanatory memorandum](https://www.legislation.gov.uk/uksi/2023/760/pdfs/uksiem_20230760_en_001.pdf).
- **ICCT (2023):** *A comparison of the life-cycle greenhouse gas emissions of European heavy-duty vehicles and fuels* ([summary](https://theicct.org/battery-electric-trucks-emit-63-less-ghg-emissions-than-diesel/)).
- **ICCT (2021):** *Total cost of ownership and lifecycle analysis of tractor-trailers in Europe* ([link](https://theicct.org/publications/eu-tractor-trailers-analysis-aug21)).

---

## 2. Recycling residue

### 2.1 Original method [V]

The recycling processing impact and the avoided-virgin credit are scaled by the recovery fraction R, not by the input mass. The recycling activity is demanded as R kg of recycled output per kg of incoming waste:

- R = 0.8 for LDPE, LLDPE and PP;
- R = 0.7 for TPE.

The original method states that "process losses are included in the background recycling activity, so no separate treatment impact was added". The recycling charge is GBP 89/t of route input.

### 2.2 What the ecoinvent datasets contain [V]

The recycling datasets are defined **per kg of recycled output**. Each consumes r_in > 1 kg of waste and treats its own process losses internally.

| Polymer | Recycling dataset (RER) | Code | Waste input per kg output, r_in | Dataset yield, 1/r_in |
|---|---|---|---|---|
| LDPE, LLDPE | treatment of waste polyethylene, low density, packaging, recycling | `c46c8b81606c3281d7169f02969dcf23` | 1.1810 | 0.847 |
| PP | treatment of waste polypropylene, recycling | `444df76f6a91bfd5e500e4f74552bde9` | 1.2056 | 0.829 |
| TPE (existing proxy) | treatment of waste plastic, mixed, recycling | `6960ecbe92ab9e1e0d711c8dfe546b18` | 1.1408 | 0.877 |

Demanding R kg of output therefore treats R × r_in kg of each incoming kilogram. The original statement holds only when R equals the dataset yield. Here R is lower, so part of each kilogram was never treated.

| Polymer | R | Covered by the dataset, R × r_in | **Untreated residue, 1 − R × r_in** |
|---|---|---|---|
| LDPE, LLDPE | 0.80 | 0.9448 kg | **0.0552 kg per kg** |
| PP | 0.80 | 0.9645 kg | **0.0355 kg per kg** |
| TPE | 0.70 | 0.7985 kg | **0.2015 kg per kg** |

### 2.3 Correction [V for arithmetic, A for the pathway]

**Route factor:**

f_route = f_production + f_autoclave + R·f_recycling − R·s·f_virgin + **(1 − R·r_in)·f_residue**

- s = 0.81, the existing substitution factor.
- r_in is read from each dataset's exchanges at run time, as the sum of its "…for recycling" waste inputs.
- The pipeline stops if R·r_in > 1.

**Residue pathway:** `market group for waste plastic, mixture` (RER, `6260d213d2ebf93961d0bb53748656ed`). This is the pathway the recycling datasets themselves use for their main plastic losses, so the residue is treated consistently with them. It is a European mix of incineration and landfill and includes onward transport [A].

**Per kg of residue:**

| Category | CC | OA | BII | P | AAL | FW | O3 | LSC | N |
|---|---|---|---|---|---|---|---|---|---|
| Per kg of residue | 3.738e-13 | 8.607e-14 | 3.325e-13 | 4.841e-15 | 1.358e-15 | 2.848e-12 | 8.688e-15 | 2.131e-15 | 4.289e-16 |

**Double counting, costs and transport:**

- **Double counting.** Only 1 − R·r_in is added, so the losses already treated inside each dataset are not counted again.
- **Credits, recovery fractions and the GBP 89/t recycling charge** are unchanged. The charge is per tonne of route input, so it is taken to cover disposal of residue arising at the recycler [A].
- **Transport.** None is added on the model side, because the residue arises at the recycler.

**Implementation:**

- **`2_LCA/lca_pipeline/plastics_lca.py`:** a new `recycling_residue_treatment` life-cycle stage, which is end-of-life treatment.
- **`2_LCA/parameters/lca_parameters.json`:** the stage is controlled by `plastics.recycling_residue_treatment`, enabled here. If the block is missing, the code default is disabled, so other parameter sets are unaffected.

**Checks [V]:**

- With the stage disabled, the pipeline reproduces the previous master workbook.
- With it enabled, only the four mechanical-recycling routes change.

**Effect on the PB coefficients:**

| Recycling route | CC | LSC | N |
|---|---|---|---|
| TPE | +11.5% | +0.8% | +0.09% |
| PP | +3.7% | negligible | negligible |
| LDPE/LLDPE | +5.9% | negligible | negligible |

### 2.4 Worked example: 100 kg sent to recycling [V]

Native PB units; output from `analysis/example.py` (`analysis/worked_example.json`).

| Stage | TPE CC (R = 0.7) | PP CC (R = 0.8) |
|---|---|---|
| Autoclave, 80 kWh GB MV | 5.229e-12 | 5.229e-12 |
| Recycling activity: 70 or 80 kg output, consuming 79.85 or 96.45 kg waste | 1.466e-11 | 1.419e-11 |
| **Residue added: 20.15 or 3.55 kg** | **7.529e-12** | **1.328e-12** |
| Avoided virgin: 56.7 kg PU or 64.8 kg PP | −5.936e-11 | −3.026e-11 |
| **End-of-life net, before → after** | −3.947e-11 → −3.194e-11 | −1.085e-11 → −9.518e-12 |

**Mass balance for TPE:** 79.85 kg is processed and treated inside the dataset, and 20.15 kg of residue is now treated, giving 100 kg in total.

**Earlier estimate.** An earlier rough estimate assumed the whole 20–30% loss was untreated and gave about +14% on CC. The re-optimised effect on the cost-only design is **+3.85%** (CC 7.1685e-7 → 7.4444e-7 W/m²). LSC changes by +0.12% and N by +0.04%. If the residue went to UK energy-from-waste instead, the CC change would be about +5.3% [A, sensitivity not implemented].

---

## 3. Results

These results are a full re-optimisation with GAMS/CPLEX:

- **Solves:** 188 across 8 scenarios, all optimal to a relative gap ≤ 1e-9.
- **Methods:** the PB v2 Method A (ε-constraint) and Method B (stage 1 minimises the peak transgression P\*; stage 2 minimises cost at max(1, P\*)).
- **Budgets:** GVA budgets are the v2 constants. Status Quo (SQ) budgets are recomputed from each scenario's BAU (B = I_BAU/U).
- **BAU is unchanged**, because BAU is all-landfill and all-diesel, so neither correction touches it. **The SQ budgets are therefore identical to v2.**

The full tables, decisions and ε-fronts are in [`tables.md`](tables.md).

### 3.1 Summary

| Scenario | Cost-only CC (W/m²) | Cost-only T_SQ LSC / N | **P\*_SQ** (binds) | SQ stage-2 ΔZ, p = 0 (GBP/yr) | Electric journeys, SQ stage 2 | **P\*_GVA** (binds) | GVA ΔZ at α = 1, p = 0.05 | GVA ε-min ΔZ / electric journeys |
|---|---|---|---|---|---|---|---|---|
| S0 original (replicates v2) | 7.169e-7 | 1.0805 / 1.0223 | 1.0627 (LSC) | 3,725 | 41 | 0.4204 (CC) | 435,750 | 6,649 / 36 |
| H electric HGV, grid | 7.169e-7 | 1.0805 / 1.0223 | 1.0781 (LSC) | 14,938,746 | 0 | 0.4222 (CC) | 435,750 | 6,634 / 32 |
| H, wind charging | same | same | 1.0781 | 14,938,798 | 0 | 0.4213 | – | 6,779 / 37 |
| H, 18 t payload | same | same | 1.0781 | 14,938,798 | 0 | 0.4224 | – | 8,923 / 37 |
| R residue | 7.444e-7 | 1.0819 / 1.0227 | 1.0641 (LSC) | 3,725 | 41 | 0.4369 (CC) | 439,805 | 6,647 / 33 |
| **HR corrected model (both)** | **7.444e-7** | **1.0819 / 1.0227** | **1.0793 (LSC)** | **14,938,747** | **0** | **0.4386 (CC)** | **439,805** | **6,878 / 37** |
| HR, wind charging | same | same | 1.0792 | 14,938,798 | 0 | 0.4376 | – | 6,980 / 39 |
| HR, 18 t payload | same | same | 1.0792 | 14,938,798 | 0 | 0.4388 | – | 9,158 / 40 |

### 3.2 Changes relative to v2 [V]

- **Costs:**
  - The cost-only design and its cost (GBP 479,752,294.02/yr) are unchanged in every scenario.
  - The S0 scenario reproduces the v2 costs to the penny, including SQ stage 2 at GBP 479,756,018.94.
- **SQ (still infeasible):**
  - Under v2, the 41 waste journeys went electric for about GBP 3.7k/yr. With the corrected factor, the electric HGV no longer reduces LSC or N, so all journeys stay diesel.
  - The minimum SQ transgression rises from 1.063 to 1.079, and LSC binds. SQ N at stage 2 is 1.029.
  - The SQ stage-2 cost sits on a cost cliff. In HR, the ε-front costs GBP 1.4k–56.5k/yr down to α = 1.0797, then jumps to GBP 14.9M/yr from α = 1.0796. The jump comes from reallocating batches between sites and moving about 284 t/yr of PP from recycling to EfW. Report the front, not the single stage-2 value.
- **GVA (still feasible; CC binds):**
  - P\* rises from 0.420 to 0.439, mostly because of the residue.
  - The electric HGV is still selected at the tightest GVA point (32–40 of about 41 journeys).
  - Meeting GVA at a 5% wind premium costs GBP 439,805/yr instead of 435,750.
- **Sensitivities:**
  - Wind charging and the 18 t payload do not change any SQ decision.
  - The 18 t payload makes the GVA endpoint about GBP 2,300/yr dearer.
- **Unchanged decisions:** manufacturing electricity sourcing (100% wind at p = 0, grid at p > 0 when unconstrained) and cost-only plastic routing.

### 3.3 Numerical note [V]

Repeated GVA stage-1 solves differ in P\* by about 1.3e-4 relative (0.42039 in v2 against 0.42044 here) for factor perturbations of about 3e-6, with CPLEX reporting a zero gap both times. Treat GVA P\* as ±1.5e-4. The differences between scenarios above are larger than this.

---

## 4. Reproducing the analysis

### 4.1 What is committed and what is not

**Committed** (no restricted ecoinvent data):

- code and parameter files;
- the PB coefficient workbooks, which are characterised per-unit PB results only:
  - `2a_PB-LCIA/PB_LCIA_perkg.xlsx` (corrected routes plus electric HGV rows);
  - `inputs/PB_LCIA_perkg__original_routes_with_bev.xlsx` (pre-residue routes plus electric HGV rows, used by the S0 and H scenarios);
- all optimisation results (`runs_*.json`, `tables.md`);
- the analysis scripts with their derived outputs. These hold characterised scores and derived quantities only; individual ecoinvent exchange amounts are printed by `residue.py` but deliberately not saved.

**Not committed:**

- The **master route-factor workbooks**, which are ecoinvent-derived and licensed. They are git-ignored, as before, and you regenerate them below.
- The ecoinvent database and Brightway project.

### 4.2 Requirements

- **ecoinvent 3.12 cut-off licence**, imported into the Brightway project `bw_ecoinvent_3_12_cutoff__lldpe_pb` (database `ecoinvent-3.12-cutoff`). This is the existing project setup, with the pbaesa methods prepared by `PB_LCIA.py`.
- **GAMS with CPLEX** for the MILP, as for PB v2.
- **Python environment:** the existing project environment (Pyomo, pandas, openpyxl, bw2data, bw2calc).

### 4.3 Steps (from the repository root)

```bash
# 1. Master workbooks (licensed; not committed)
cd 2_LCA
python run_lca_pipeline.py                         # corrected -> 2_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx
python run_lca_pipeline.py --set plastics.recycling_residue_treatment.enabled=false \
    --output ../local_inputs/master_lca_route_factor_database_ecoinvent_3_12__original.xlsx   # pre-residue, for S0/H
cd ..

# 2. (Optional) regenerate the committed PB coefficient workbooks
python 2a_PB-LCIA/PB_LCIA.py                       # -> 2a_PB-LCIA/PB_LCIA_perkg.xlsx
python 2a_PB-LCIA/PB_LCIA.py --source local_inputs/master_lca_route_factor_database_ecoinvent_3_12__original.xlsx \
    --output "4_Joint_MILP/with_PB/PB Analysis/v3_corrections/inputs/PB_LCIA_perkg__original_routes_with_bev.xlsx"

# 3. Quick check against the committed results (8 solves, a few minutes)
cd "4_Joint_MILP/with_PB/PB Analysis/v3_corrections"
python verify.py

# 4. Full re-optimisation, then the summary tables
python pb_corrections.py S0_original H_bev_grid Hs_bev_wind Hp_bev_grid_18t \
    R_residue HR_bev_grid_residue HRs_bev_wind_residue HRp_bev_grid_18t_residue
python summarise.py                                # -> tables.md
```

**Notes on the steps:**

- **Master locations.** `pb_corrections.py` and `verify.py` read the masters from the paths above. Set `PB_V3_MASTER_RESIDUE` or `PB_V3_MASTER_ORIGINAL` to use other locations.
- **Formula values in Excel.** `PB_LCIA.py` writes into an existing workbook and keeps its `Fixed choice impacts` sheet. Formula results in that sheet refresh the next time the file is opened in Excel. The MILP reads only `PB impacts` and `Method notes`.
- **Plain model runs.** `testjoint_PB.py` run directly uses the corrected configuration: the corrected master, `2a_PB-LCIA/PB_LCIA_perkg.xlsx`, GB-grid charging and a 20 t payload.

---

## 5. Files

| File | Change |
|---|---|
| `2_LCA/lca_pipeline/plastics_lca.py` | `recycling_residue_treatment` stage (§2.3) |
| `2_LCA/parameters/lca_parameters.json` | `plastics.recycling_residue_treatment` block (enabled) |
| `2a_PB-LCIA/PB_LCIA.py` | electric HGV component rows; regeneration keeps hand-built sheets; repo-relative source note |
| `2a_PB-LCIA/PB_LCIA_perkg.xlsx` | regenerated from the corrected master: 57 rows, 2 new electric HGV rows, 4 recycling routes changed |
| `3_Sequential_Supply_Chain_MILP/parameters/MILP_central_params.json` | electric HGV `pb_life_cycle_inventory` block |
| `4_Joint_MILP/without_LCA/testjoint_PB.py` | electric journeys per vehicle-km; charging and payload options; `IS_PB_FACTOR_FILE`; noise tolerance |
| `.gitignore` | ignores `local_inputs/` (licensed local workbooks) |
| `v3_corrections/pb_corrections.py`, `summarise.py`, `verify.py` | scenario driver, tables, quick reproduction check |
| `v3_corrections/runs_*.json`, `tables.md` | results for the 8 scenarios |
| `v3_corrections/inputs/` | original-route PB coefficients with electric HGV rows |
| `v3_corrections/analysis/` | `residue.py` → `residue_v4.json`; `example.py` → `worked_example.json` (Brightway, read-only) |

**Effect on other models.** The regenerated master also changes the GWP recycling-route factors read by the sequential and industrial-symbiosis MILPs:

- TPE recycling: +0.327 kg CO₂e/kg;
- PP: +0.058 kg CO₂e/kg;
- LDPE/LLDPE: +0.090 kg CO₂e/kg.

This is the same correction applied consistently, but those models' saved results predate it and were not re-run here.

## 6. Assumptions and limitations

- **Electric HGV:**
  - The battery capacity, the absence of replacements, and the motor and inverter masses are assumptions.
  - ecoinvent has no electric-lorry or glider dataset, so the 40 t lorry dataset (which includes a diesel powertrain) stands in for the vehicle body.
  - Charging infrastructure is excluded.
  - The 1.8 kWh/vkm consumption is an existing project parameter.
- **Residue:**
  - The residue pathway (the European waste-plastic market group) is an assumption, as is the assumption that the recycler's charge covers residue disposal.
  - R (0.7 and 0.8) is a project parameter. If R equalled the dataset yield, the residue term would be zero.
  - The UK energy-from-waste pathway is an untested sensitivity.
- **Not changed here:** the TPE inventory (PU-foam proxy, pending supplier composition evidence) and the chilled-water inventory. Both are noted as open issues.
- **Method B stage 2** is ill-conditioned near P\* (the cost cliff), and GVA stage-1 P\* is reproducible to about ±1.5e-4.
