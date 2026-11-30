# PB v2 investigation: electric-HGV inventory and Status Quo infeasibility

Date: 2026-11-29. Scope: the joint MILP and PB-LCIA used by PB analysis v2 (`11_Collaboration`, branch `pb-analysis-v2`, saved runs `4_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json`).

**Nothing in the model, budgets, coefficients or saved results was changed.** All experiments ran on a copy of the model in a scratch folder. The only code change in that copy lets the battery-electric HGV mode read a per-vehicle-km factor from a JSON file. Without that switch the copy reproduces the original runs exactly. The scripts, the patch (`testjoint_PB_scratch_patch.diff`) and the raw outputs are in `PB_v2_HGV_SQ_investigation_work/`. LCIA used the existing Brightway project `bw_ecoinvent_3_12_cutoff__lldpe_pb` (ecoinvent 3.12 cut-off with the pbaesa PB methods), read-only, with the same characterisation as `2a_PB-LCIA/PB_LCIA.py`.

Labels: **[V]** verified against code, data or a re-run; **[A]** depends on a stated assumption; **[P]** proposed improvement.

---

## 0. Reproduction check [V]

The scratch copy, with the switch off, reproduces the saved v2 runs exactly:

- BAU: GBP 480,066,835.29.
- SQ Method B stage 1: P* = 1.0627192403.
- SQ stage 2: GBP 479,756,018.94 at p = 0 and GBP 480,332,312.54 at p = 0.05.
- GVA stage 1: GBP 742,281,448.99.
- GVA tightest ε points: GBP 479,759,015.62 at p = 0 and GBP 480,335,457.87 at p = 0.05.

Recomputing the diesel factor from ecoinvent matches the saved factor-workbook row to within 4e-7 (relative) in all nine categories. The SQ optimistic bound was also recomputed independently: LSC 1.22380e-7 (T = 1.06243) and N 8.05102e-8 (T = 1.01681). Both match PB_v2_checks.md.

---

## 1. Electric HGV life cycle inventory

### 1.1 What the model uses now [V]

| | Diesel articulated HGV | Battery-electric articulated HGV |
|---|---|---|
| Code | `testjoint_PB.py:1507-1510` | `testjoint_PB.py:1511-1516` |
| Inventory | `transport, freight, lorry, >32 metric ton, diesel, EURO 6` (RER, ecoinvent 3.12 cut-off, code `14ef57aa…`), 1 tkm × 15.96 t = 1 vehicle-km (`PB_LCIA.py:271-287`) | No dataset. 1.8 kWh/vkm × `electricity production, wind, 1-3MW turbine, onshore` (GB) |
| Vehicle class | >32 t gross vehicle weight; dataset average gross weight 29.96 t; vehicle = `lorry, 40 metric ton` | "34–40 t articulated" (parameter text) |
| Load basis of the factor | European average load of 15.96 t, including empty running | Energy at the socket "at trunk-road speeds"; load not stated |
| Payload in the MILP | 20 t (`MILP_central_params.json`) | 20 t, with no payload loss for battery mass |
| Functional unit in the MILP | Vehicle-km, 2 × distance × journeys (both legs) | Same |
| Life cycle stages | Diesel production (well-to-tank), exhaust, 40 t lorry manufacture with end-of-life (lorry production includes `market for used lorry, 40 metric ton`), maintenance, road construction and maintenance, tyre/brake/road wear | Wind generation only. No vehicle, battery, motor, maintenance, road, wear, end-of-life, transmission/distribution losses or charging infrastructure |

The diesel dataset is a full life cycle and the BEV proxy is not, so **the two modes are scored on inconsistent system boundaries**. The vehicle-km unit and the 20 t payload are applied consistently, but the payload assumption is optimistic for the BEV. The wind source is also hard-wired for the BEV. It does not follow the site's grid/wind decision or the premium p, and the BEV electricity is not in the site energy balance. The haulier's £2.86/vkm rate already pays for that energy. Charging the BEV on 100% onshore wind is therefore **not justified** by any modelled contract or decision; the attributional default would be the GB grid mix.

### 1.2 Is there a BEV HGV dataset in ecoinvent 3.12? [V]

There is no battery-electric lorry transport dataset. Every `transport, freight, lorry…` activity is diesel, FAME or reefer, and the only electric transport activities are trolleybus, train and e-bike. The database does contain the parts needed to build one: `lorry production, 40 metric ton`, `maintenance, lorry 40 metric ton`, Li-ion battery packs (`market for battery, Li-ion, NMC811/LFP…, rechargeable`, per kg), `market for electric motor, vehicle`, `market for inverter, for electric passenger car`, `market for used Li-ion battery`, road and road-wear datasets, and the GB electricity markets.

### 1.3 Revised BEV factor (experimental foreground model) [A]

The revised factor per vehicle-km is built from ecoinvent datasets, using pbaesa factors via the same LCA engine (`hgv_pb.py`):

- **Vehicle:** one `lorry, 40 metric ton` (RER, with end-of-life) spread over the lifetime implied by the diesel dataset, 649,292 vkm. This chassis still includes a diesel engine, which overstates the BEV slightly.
- **Battery:** 600 kWh NMC811 pack at the ecoinvent basis of 0.149 kWh/kg (4,027 kg), no replacement, plus `used Li-ion battery` treatment.
- **Drivetrain:** 250 kg electric motor and 40 kg inverter.
- **Maintenance, road infrastructure and wear:** the same per vkm as diesel.
- **Energy:** 1.8 kWh/vkm.
- **Excluded:** charging infrastructure (no suitable dataset).

| Factor per vehicle-km | CC | OA | BII | P | N | AAL | FW | O3 | LSC |
|---|---|---|---|---|---|---|---|---|---|
| Diesel (current; unchanged) | 3.557e-13 | 8.037e-14 | 4.516e-13 | 1.027e-13 | 2.984e-14 | 8.030e-15 | 4.128e-12 | 9.359e-15 | 1.503e-13 |
| BEV current proxy (1.8 kWh wind) | 5.696e-15 | 1.281e-15 | 7.261e-15 | 1.104e-14 | 1.055e-15 | 2.626e-16 | 3.479e-13 | 9.636e-17 | 2.329e-15 |
| **BEV revised, central (wind)** | 1.249e-13 | 2.749e-14 | 2.346e-13 | 1.863e-13 | 4.062e-14 | 8.757e-15 | 9.481e-12 | 2.765e-15 | 1.550e-13 |
| BEV revised, GB grid MV | 2.369e-13 | 5.157e-14 | 3.739e-13 | 2.201e-13 | 4.338e-14 | 1.122e-14 | 1.200e-11 | 6.002e-15 | 1.563e-13 |
| BEV revised, no vehicle at all (lower bound) | 1.088e-13 | 2.386e-14 | 2.174e-13 | 1.536e-13 | 3.378e-14 | 8.104e-15 | 8.644e-12 | 2.562e-15 | 1.532e-13 |
| Ratio central / diesel | 0.35 | 0.34 | 0.52 | 1.81 | **1.36** | 1.09 | 2.30 | 0.30 | **1.03** |
| Ratio central / current proxy | 22 | 21 | 32 | 17 | 38 | 33 | 27 | 29 | **67** |

Five other variants were tested: LFP 600 kWh; NMC 400 kWh; NMC 800 kWh with one replacement and road wear scaled by vehicle weight; GB grid LV; and a variant with no vehicle at all. Their LSC is 1.02–1.26 × diesel and their N 1.13–1.97 × diesel (`hgv_pb_results.json`).

**Why the proxy understates BEV impacts [V]:**

| Stage | Diesel LSC | Diesel N | BEV-central LSC | BEV-central N |
|---|---|---|---|---|
| Road infrastructure | 96.3% | 20.7% | 93.3% | 15.2% |
| Vehicle manufacture and end-of-life | 1.2% | 22.9% | 1.2% | 16.8% |
| Maintenance | 0.5% | 52.9% | 0.5% | 38.8% |
| Fuel production | 2.0% | 3.5% | – | – |
| Exhaust | ~0% | ~0% | – | – |
| Battery manufacture and end-of-life | – | – | 3.4% | 25.0% |
| Traction electricity (wind) | – | – | 1.5% | 2.6% |

pbaesa LSC weights all land occupation equally (1e-12 million km² per m²·a). Road occupation is therefore almost the whole of HGV LSC. pbaesa N counts only fertiliser-N added in the supply chain (the single flow `N, soil`). In the proxy, road (and everything else) is effectively missing. So the proxy's apparent 98% LSC saving over diesel is an artefact of the system boundary. With road included, the BEV is no better than diesel on LSC and is worse on N. The BEV advantage holds for CC, OA, BII and O3 (0.30–0.52 × diesel), but it is far smaller than the proxy suggests (about 0.02 × diesel).

### 1.4 Effect on the optimal transport decisions (MILP re-runs) [V for the runs, A for the factors]

The diesel coefficient does not change, so the SQ BAU (diesel-only) and its budgets are unchanged. The re-solved BAU gives the same impact vector. This means the "original budgets" and "recomputed budgets" tests are the same case. For context, diesel transport is only 0.23% of BAU LSC, 0.04% of BAU N and 0.02% of BAU CC, so even a ±50% diesel revision would move the SQ budgets by at most about 0.1%.

| Run (p = 0 unless stated) | BEV factor | P* | T_LSC | T_N | BEV journeys of 41 | Cost (GBP/yr) | Z − Z0 |
|---|---|---|---|---|---|---|---|
| SQ stage 2 | current proxy (saved) | 1.06272 | 1.06282 | 1.01730 | 41 | 479,756,018.94 | **+3,724.92** |
| SQ stage 2 | revised central (wind) | **1.07806** | 1.07816 | 1.02892 | **0** | 494,691,092.11 | +14,938,798.09 |
| SQ stage 2 | grid MV / LFP / NMC 400 / high / no-vehicle | 1.07806–1.07808 | 1.0782 | 1.0289 | 0 | 494.69M | +14.94M |
| SQ stage 2, p = 0.05 | revised central | 1.07806 | 1.07816 | 1.02892 | 0 | 495,267,534.56 | +15.52M |
| GVA stage 2 | all variants | 0.4204 → 0.4212 (central) | – | – | 0 (same as cost-only) | 479,752,294.02 | 0 |
| GVA tightest ε point | revised central | – | – | – | 36–37 | 479,759,167.36 | +6,873 (vs +6,722) |

What this shows:

1. **The SQ "switch all 41 journeys to electric for £3,724.92/yr" result is an artefact of the proxy.** With any boundary-consistent BEV factor, the electric HGV is worse than diesel in LSC and N, the two categories that bind under SQ. The optimiser keeps all 41 journeys on diesel.
2. **The SQ peak P\* rises from 1.0627 to 1.0781, and it is still LSC-bound.** About 0.015 of the old 0.018 reduction below the cost-only value (1.0805) came from the proxy HGV saving, which does not exist.
3. **The remaining SQ reductions are expensive.** The re-run ε-sweep (SQ, p = 0, revised central factor) has 15 points, all solved to a gap of 1e-9 or less:
   - From α = 1.0805 down to 1.0787 it costs GBP 1.4k–44.5k/yr, by moving PP from recycling to EfW (up to 224 t/yr) and shifting batches from j2 to j3.
   - From α = 1.0785 down to P\* (1.0782) it jumps to GBP 14.9M/yr. The model must reallocate batches (j1/j2/j3 = 363/178/320) and add lines, which adds GBP 6.85M capital and GBP 8.03M operating cost.

   Stage 2 sits exactly at this cliff, so the Method B stage-2 cost is very sensitive to the transport coefficient.
4. **Under GVA the BEV still wins on CC.** P\* moves from 0.4204 to 0.4212, the tightest ε point uses BEVs for 36–37 of 41 journeys, and the cost changes by only +GBP 152/yr. GVA conclusions are essentially unchanged.

---

## 2. Status Quo infeasibility: land-system change and nitrogen

### 2.1 Contribution breakdown [V]

The table below comes from the model's own post-solve scoring (`calculate_planetary_boundary_impacts`, contributions by component) for re-solved designs. Plastic rows are route-net: virgin production, cleaning and end-of-life minus credits. %B is the share of the SQ budget (B_LSC = 1.151890e-7 million km², B_N = 7.917920e-8 Tg N/yr). PB_v2_checks.md §2 gives the same numbers split further into credit stages.

| Activity | Nature | BAU LSC | BAU % | SQ-B2 LSC | SQ-B2 % | %B | BAU N | BAU % | SQ-B2 N | SQ-B2 % | %B |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Electricity, UK grid | qty fixed, source chosen | 1.267e-7 | 67.2 | 0 | 0 | 0 | 1.337e-7 | 63.4 | 0 | 0 | 0 |
| Electricity, onshore wind | qty fixed, source chosen | 0 | 0 | 8.166e-8 | **66.7** | 70.9 | 0 | 0 | 3.700e-8 | **45.9** | 46.7 |
| TPE (PU-foam proxy) route | mass fixed, route chosen | 3.147e-8 | 16.7 | 1.474e-8 | 12.0 | 12.8 | 5.694e-8 | 27.0 | 2.615e-8 | **32.5** | 33.0 |
| PP route | mass fixed, route chosen | 7.469e-9 | 4.0 | 5.395e-9 | 4.4 | 4.7 | 5.512e-9 | 2.6 | 3.975e-9 | 4.9 | 5.0 |
| LLDPE route | mass fixed, route chosen | 4.232e-9 | 2.2 | 2.529e-9 | 2.1 | 2.2 | 3.221e-9 | 1.5 | 2.244e-9 | 2.8 | 2.8 |
| EVOH, Other, LDPE routes | mass fixed, route chosen | 8.82e-10 | 0.5 | 7.42e-10 | 0.6 | 0.6 | 1.29e-9 | 0.6 | 1.22e-9 | 1.5 | 1.5 |
| Chilled water (GLO cooling energy, −15 °C) | fixed SuperPro | 7.318e-9 | 3.9 | 7.318e-9 | 6.0 | 6.4 | 5.235e-9 | 2.5 | 5.235e-9 | 6.5 | 6.6 |
| Phosphoric acid | fixed SuperPro | 6.446e-9 | 3.4 | 6.446e-9 | 5.3 | 5.6 | 1.009e-9 | 0.5 | 1.009e-9 | 1.3 | 1.3 |
| NaOH | fixed SuperPro | 1.459e-9 | 0.8 | 1.459e-9 | 1.2 | 1.3 | 1.871e-9 | 0.9 | 1.871e-9 | 2.3 | 2.4 |
| NaCl, acetic acid, phosphates, WFI, other utilities | fixed SuperPro | 2.06e-9 | 1.1 | 2.06e-9 | 1.7 | 1.8 | 1.82e-9 | 0.9 | 1.82e-9 | 2.3 | 2.3 |
| Waste transport | optimisable | 4.30e-10 | 0.23 | 3.21e-11 | 0.03 | 0.03 | 8.54e-11 | 0.04 | 1.46e-11 | 0.02 | 0.02 |
| Water, biomass | reuse chosen / fixed | 7.2e-11 | 0.04 | 4.0e-11 | 0.03 | 0.03 | 5.0e-11 | 0.02 | 1.7e-11 | 0.02 | 0.02 |
| **Total** | | **1.885e-7** | | **1.224e-7** | | **106.3** | **2.107e-7** | | **8.055e-8** | | **101.7** |

Grouped shares at the SQ stage-2 design:

| Category | Electricity | Plastics | Fixed SuperPro chemicals and utilities | Transport, water, biomass |
|---|---|---|---|---|
| LSC | 66.7% | 19.1% | 14.1% | 0.06% |
| N | 45.9% | 41.7% | 12.3% | 0.04% |

Fixed versus optimisable [V]:

- **Fixed per batch, from SuperPro:** chemicals, utilities, electricity kWh (73,285.9 kWh/batch), polymer masses (873.2 kg/batch: TPE 312.2, PP 351.6, LLDPE 184.8, …), wastewater and biomass.
- **Fixed overall:** the 861 batches needed for 4,000 kg/yr.
- **Chosen by the MILP:** electricity source (grid or onshore wind only), plastic route per polymer, HGV mode and journeys, water reuse share, and site/line allocation.

At the optimistic bound every choice is already at its best: wind, recycling for polyolefins and TPE, EfW for EVOH/Other, reuse, and zero transport. The bound still leaves an excess of 7.19e-9 LSC (6.24%) and 1.33e-9 N (1.68%). The **infeasibility therefore sits entirely in fixed quantities and in the limited menu of options.**

### 2.2 Where wind electricity's LSC and N come from [V] (`contrib.py`)

For `electricity production, wind, 1-3MW turbine, onshore` (GB):

- **LSC: 1.294e-15 per kWh**, i.e. 1.29e-3 m²·a of land occupation per kWh.
  - Inputs: 82.7% from `market for wind turbine, 2MW, onshore` and 17.2% from the network connection.
  - Elementary flows: occupation of road network 48.4%, industrial area 23.3%, rail/road embankment 10.6%, dump site 9.7%, mineral extraction 3.3%.
  - Processes: `road construction` (RoW, access roads in the turbine inventory) 56.3%, `wind turbine network connection construction` 16.3%, turbine construction 3.8%, tailings 3.3%.
- **N: 5.864e-16 per kWh.** All of it is the pbaesa `N, soil` flow from upstream fertiliser "nutrient supply" activities reached through the turbine supply chain: urea 38.8% (RoW), NPK 15-15-15 16.8%, monoammonium phosphate 5.7%, and others. 95.3% enters via the turbine itself.

Wind's advantage over the GB grid (`market for electricity, medium voltage`, 2.007e-15 LSC and 2.119e-15 N per kWh) is only **35.5% for LSC** and **72.3% for N**. The SQ test needs cuts of 1 − 1/U relative to BAU: **38.9% for LSC** and **62.4% for N**. Electricity is about two-thirds of BAU LSC, and wind cannot deliver a 38.9% cut on its own share. That is the core reason LSC is infeasible.

### 2.3 How much would need to change (existing budgets held fixed) [V given the linear model]

Single-lever reductions from the SQ stage-2 design. Each line is the cut needed in that contributor alone; the binding category is in brackets.

- **Electricity per batch: −8.86%** (LSC). N alone needs −3.70%. Equivalently, the per-kWh supply factor must be at most 1.179e-15 LSC and 5.65e-16 N.
- **TPE route impact or mass: −49.1%** (LSC). N needs −5.2%.
- **All single-use plastic mass: about −31%** (LSC binding; interpolated between −25% → T_LSC 1.012 and −49% → 0.963). N meets the budget at about −4%.
- **Chilled water: −98.9%** (LSC). N needs −26%.
- **PP route −134%, phosphoric acid −136%:** impossible alone.
- **Transport, water and biomass:** together below 0.1% of the excess, so irrelevant.

Alternative electricity technologies for site supply, everything else unchanged. Only grid and onshore wind are MILP options, so these are not in the model.

| ecoinvent 3.12, GB | LSC per kWh | N per kWh | T_LSC | T_N |
|---|---|---|---|---|
| Onshore wind 1–3 MW (current) | 1.294e-15 | 5.86e-16 | 1.063 | 1.017 |
| Onshore wind >3 MW | 1.417e-15 | 2.94e-15 | 1.130 | 2.889 |
| Offshore wind 1–3 MW | 4.00e-16 | 7.51e-16 | **0.573** | 1.148 |
| Nuclear PWR (illustrative) | 2.46e-16 | 3.74e-16 | **0.489** | **0.848** |
| Hydro run-of-river | 4.59e-15 | 1.09e-16 | 2.867 | 0.637 |
| PV 3 kWp roof (multi-Si) | 2.19e-15 | 4.78e-15 | 1.556 | 4.356 |

### 2.4 Is the SQ test even reachable by reducing consumption? (allocation methodology) [V]

The SQ budget is B = I_BAU / U, so the test reduces to **I_design / I_BAU ≤ 1/U**. The current values are 0.649 for LSC (needs ≤ 0.611) and 0.382 for N (needs ≤ 0.376).

A plant-design change, such as less electricity or plastic per batch, also applies to the BAU of that same plant. Recomputing the budgets consistently then removes most of the apparent benefit:

| Lever (SQ-B2 design) | T_LSC, budget fixed | T_N, budget fixed | T_LSC, budget recomputed | T_N, budget recomputed |
|---|---|---|---|---|
| Electricity per batch −8.9% | 1.000 | 0.976 | 1.063 | 1.034 |
| Electricity per batch −50% | 0.708 | 0.784 | **1.067** | **1.148** |
| All plastic mass −49% | 0.963 | 0.809 | 1.088 | 0.959 |
| Chilled water −50% | 1.031 | 0.984 | 1.052 | 0.997 |
| Offshore wind (new technology option) | 0.573 | 1.148 | 0.573 | 1.148 |
| TPE material → silicone, as a design substitution (BAU stays PU) | 0.991 | 0.758 | 0.991 | 0.758 |
| TPE proxy → silicone, as a data correction (BAU changes too) | 0.991 | 0.758 | 1.103 | 0.978 |
| Offshore wind + TPE → silicone substitution | **0.501** | **0.889** | **0.501** | **0.889** |

The TPE rows use `silicone product production` (RER): 4.07e-14 LSC and 3.37e-14 N per kg, against 1.116e-13 and 2.100e-13 for the PU-foam proxy. Recycling credits were scaled by 0.567 kg avoided per kg. These rows are illustrative [A].

The conclusions [V given the linear model]:

- **Cutting consumption satisfies the fixed budgets** (−8.9% electricity is enough).
- **Under a consistently recomputed SQ budget, cutting consumption does not achieve compliance.** Cutting electricity makes T_N worse, because grid electricity is a larger share of BAU N (63%) than wind is of the design's N (46%).
- Compliance under SQ needs options that **widen the gap between the design and BAU**: a lower-LSC electricity source than onshore wind, or material substitution and end-of-life options that BAU does not get.

### 2.5 Attribution of the infeasibility

| Candidate cause | Verdict |
|---|---|
| Fixed SuperPro requirements | Contributing. Fixed chemicals and utilities are 14% of LSC and 12% of N and cannot be optimised; chilled water and phosphoric acid dominate LSC, chilled water and NaOH dominate N. On their own they are smaller than the gap left by electricity. |
| Electricity consumption per batch | Main driver in absolute terms: 66.7% of LSC and 45.9% of N. With fixed budgets, an 8.86% cut is enough. With recomputed SQ budgets it is not a remedy. |
| Impacts of the available electricity technologies | **Primary cause.** The only renewable option, onshore wind 1–3 MW, cuts LSC by only 35.5% versus grid; SQ requires 38.9%. Its LSC is turbine access roads and grid connection land use. |
| Single-use plastic and polymer composition | **Primary cause for N** (TPE is 32.5% of N) and secondary for LSC (19.1%). The TPE proxy (TDI flexible PU foam) is a weak match for TPE tubing and has the highest N and LSC per kg of the polymers tested. |
| Waste management and recycling limits | Limited headroom. All routes are already at their best at the bound. The 0.81 quality factor and the yields cap the credits, and the TPE recycling route nets −13.9% LSC / −39.7% N credit against its own +25.9% / +72.1% burden. |
| SQ allocation methodology | **Structural cause.** The budget is set as a uniform relative cut on the network's own BAU (−38.9% LSC, −62.4% N), whatever the levers available. Feasibility is a ratio test that depends on how BAU is defined. A different BAU (e.g. a different TPE proxy, or chilled water on site power) changes the budgets in step. |

This infeasibility is specific to this plant's inventory, this two-option electricity menu, the PU-foam TPE proxy and the SQ rule. **It is not a general result for mAb manufacturing.** Offshore wind combined with a lower-impact tubing material meets both budgets (T_LSC 0.50, T_N 0.89).

---

## 3. Assumptions and limitations

- The revised BEV factor is a foreground model built from ecoinvent datasets, not an ecoinvent BEV-lorry dataset; none exists in 3.12. Assumed: 600 kWh NMC811 battery at 0.149 kWh/kg and 649,292 vkm life, no replacement; 250 kg motor and 40 kg inverter (passenger-car inverter dataset); maintenance, road and wear equal to diesel; charging infrastructure excluded. The conclusion (BEV LSC ≥ diesel, N > diesel) holds across all variants, including one with no vehicle at all, because road infrastructure is about 93% of LSC in both modes.
- Payload is 20 t for both modes. Real BEV payload is likely lower because of battery mass, which would add BEV journeys. Plastic waste is probably volume-limited, so 20 t is optimistic for both.
- pbaesa factors were developed for ecoinvent 3.10.1 and matched to 3.12 by identifier (as in `PB_LCIA.py`). pbaesa N covers only fertiliser-N supply, and its LSC weights all land occupation equally.
- Lever scenarios (§2.3–2.4) rescale the model's linear contributions and were not re-optimised, except the BEV runs and the ε-sweep. Electricity and TPE alternatives are illustrative and are not MILP options.
- The TPE → silicone figures assume the same mass and the same recycling route and credit ratio. Recyclability of silicone tubing has not been verified.
- Unresolved SuperPro inputs (media, resins, buffers, membranes) stay excluded, as in v2. Adding them would raise both BAU and the design, and under SQ the net effect on T depends on how they are allocated.

## 4. Recommendations [P]

1. **Replace the BEV proxy** with the component-based per-vkm factor (§1.3), or at minimum add road, vehicle, maintenance and battery to the 1.8 kWh term. Report the BEV comparison with matched boundaries.
2. **Link BEV charging electricity to an explicit assumption:** GB grid as the default, or the site's own grid/wind choice if charging happens on site. Do not hard-wire it to wind.
3. **Model a battery payload penalty** (for example 16–18 t) in the BEV journey constraint, or justify volume-limited loads.
4. **Re-run Method A and B with the revised factor and report the SQ cost cliff** at α ≈ 1.0786. Present Method B stage 2 alongside the ε front, since the stage-2 point sits on a GBP 14.9M step.
5. **Add electricity technologies** to the IS menu (offshore wind PPA, and grid with storage), with matching prices.
6. **Revisit the TPE inventory proxy.** Use a TPE- or silicone-tubing inventory, or justify PU foam, and run a sensitivity. Under SQ, report whether a change is a design substitution or a data correction, because a correction also shifts BAU and the budgets.
7. **Route chilled-water (and other utility) electricity** through the site electricity decision instead of the global cooling-energy market.
8. **Report SQ feasibility as the ratio test** I_design/I_BAU ≤ 1/U. State that consumption cuts which also apply to BAU do not improve SQ compliance, and pair SQ with GVA as the absolute check.

## 5. Key findings for the report and presentation

- The diesel HGV factor is a full life-cycle ecoinvent 3.12 dataset; the electric-HGV proxy counts only wind generation. **The proxy understates BEV LSC by 67× and N by 38×.**
- ecoinvent 3.12 has no battery-electric lorry dataset. A boundary-consistent BEV built from ecoinvent components is **better than diesel for climate (0.35×) but no better for land-system change (1.03×) and worse for nitrogen (1.36×)**, because road infrastructure dominates land use for both.
- With the corrected factor, the **Status Quo "all 41 journeys electric for £3.7k/yr" decision disappears**. Journeys stay diesel, the minimum SQ transgression rises from 1.063 to 1.078 (still LSC), and reaching it costs about £14.9M/yr through site reallocation. GVA results are unchanged.
- **SQ infeasibility is structural, not inevitable:**
  - Onshore wind cuts LSC by only 35.5% against the 38.9% SQ requires.
  - TPE tubing (PU-foam proxy) is a third of N.
  - Fixed SuperPro chemicals and utilities add 12–14%.
- With budgets held fixed, cutting electricity per batch by about 9% would suffice. Under a consistently recomputed SQ budget, consumption cuts do not help. Compliance needs new options such as **offshore wind plus a lower-impact tubing material (T_LSC 0.50, T_N 0.89)**.
