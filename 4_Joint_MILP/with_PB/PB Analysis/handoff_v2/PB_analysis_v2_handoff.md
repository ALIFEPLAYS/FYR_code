# PB analysis v2: results handoff

A self-contained summary of the v2 planetary-boundary (PB) analysis of the joint mAb supply-chain + industrial-symbiosis (IS) MILP. Every number below was produced by the code on local git branch `pb-analysis-v2` (commit `3642508`) of the repository ALIFEPLAYS/FYR_code. The tables were generated directly from the saved runs (`runs_v2.json`).

## 1. Model and setup

- **Model:** one annual MILP that jointly decides site opening (3 UK sites j1–j3), production lines and batches (861 batches/yr, 4,000 kg/yr mAb demand) and IS options:
  - grid vs onshore-wind electricity at each site;
  - routing of six single-use plastic polymers (landfill, energy-from-waste (EfW), mechanical recycling) by diesel or battery-electric HGV;
  - on-site wastewater treatment for water reuse;
  - biomass to anaerobic digestion.
- **Solver:** GAMS/CPLEX, relative MIP gap 1e-9. Costs are GBP 2026/yr.
- **Objective:** total annual cost + a GBP 1e-4/kWh tie-break on grid electricity, which makes wind win when prices are equal. The tie-break is excluded from every reported cost.
- **Unmet-demand slack** is fixed to zero in every run.
- **Wind price:** price_wind = (1 + p) × price_grid, with grid at GBP 0.18271/kWh.
  - p = 0 is price parity (central case).
  - p = 0.05 is an illustrative corporate PPA premium.
  - Method A was also run at p = 0.10, 0.15 and 0.25.
- **PB impacts I_c** (nine categories, pbaesa / Hartmann et al. method, ecoinvent 3.12) come from Alfie's PB-LCIA per-unit factors (`2a_PB-LCIA/PB_LCIA_perkg.xlsx`). They cover:
  - manufacturing utilities and SuperPro chemicals;
  - electricity by source;
  - plastic routes (including recycling credits);
  - wastewater and water reuse (credit);
  - biomass AD (credit);
  - plastic-waste transport: 2 × distance × journeys × the diesel-HGV factor per vehicle-km.

  There is no battery-electric HGV PB factor. That mode is scored as 1.8 kWh/vehicle-km of onshore-wind electricity (a proxy).
- **Categories:** CC climate change (W/m²), OA ocean acidification, BII biosphere integrity, P phosphorus, N nitrogen, AAL aerosols, FW freshwater use, O3 stratospheric ozone, LSC land-system change.
- **BAU** (Cian's definition, all impacts above included): grid electricity only, all plastic to landfill by diesel HGV, no water reuse, biomass to AD gas supply. Sites and batches are still optimised.

## 2. Budgets B_c (two downscaling methods)

- **GVA:** B_c = SOS_c × AF × s, with AF = 1.97e-4 (sector allocation factor) and s = 0.0085 (network share of the sector). The overall share is 1.6745e-6. SOS_c are the pbaesa global safe operating spaces.
- **SQ (status quo):** B_c = I_c^BAU / U_c. U_c is the current global transgression level (state / boundary). By construction, BAU has T_c = U_c.
- **Transgression level:** T_c = I_c / B_c. T > 1 means the budget is exceeded.
- **Comparison with the earlier analysis:** the new GVA budgets are 0.0938 × the earlier ("GVA share high") budgets in every category, i.e. 10.7 times tighter. The earlier GVA/SQ hybrid method is dropped.

## 3. Methods

- **Cost-only:** minimise the objective with no PB constraints. This gives Z0(p), its design and its T_c.
- **Method A (ε-constraint):** minimise the objective subject to I_c / B_c ≤ α for all nine categories, with one α for every category.
  - α runs over 15 evenly spaced values from α_max = max_c T_c(cost-only) down to α_min = P* × (1 + 1e-4).
  - α = 1 is added when it lies in that range.
- **Method B (two-stage peak transgression):**
  - Stage 1: min t s.t. t ≥ I_c / B_c for all c. This gives P*, which doesn't depend on p.
  - Stage 2: minimise the objective s.t. I_c / B_c ≤ max(1, P*) × (1 + 1e-4).
- **Numerics:** the PB rows are passed to CPLEX multiplied by 1e3 on both sides, with a 1e6 retry. With unscaled rows, CPLEX gave false "integer unbounded" stops and non-monotone "optimal" costs near P*. After scaling, every point but one solved to proven optimality.

## 4. Headline results

1. **Cost of the network:** Z0 = GBP 479,752,294.02/yr at every p. This matches the earlier model run exactly.
   - At p = 0 the cost-only design uses 100% wind.
   - At any p > 0 it switches to 100% grid at the same cost.
   - So Z0 doesn't move with p, but the impacts and T_c do.
2. **GVA budgets:**
   - At p = 0 the cost-only design already meets every budget (max T = 0.428, CC), so meeting GVA costs nothing.
   - With any wind premium the cost-only design uses grid and transgresses CC (T = 2.77).
   - Meeting the budgets (α = 1) costs about GBP 0.44M/yr at p = 0.05, 0.87M at 0.10, 1.31M at 0.15 and 2.18M at 0.25.
   - P* = 0.420, set by CC.
3. **SQ budgets:** no design meets all of them. P* = 1.063 is set by LSC, and N stays at 1.017.
   - At p = 0, reaching P* costs only GBP 3.7k/yr.
   - At p = 0.05 it costs GBP 0.58M/yr. That design is essentially all-wind, because CC binds before LSC/N.
4. **Binding categories:**
   - GVA: only CC binds, at every p.
   - SQ: LSC at p = 0; at p ≥ 0.05, CC at loose α, then N and LSC near P*.
   - OA, BII, P, AAL, FW and O3 never bind under either method.
5. **What the constraints change:** almost entirely the grid-to-wind switch. The wind-share-vs-α path is the same for every p; only its cost scales with p. Plastic routing (recycling for polyolefins, EfW for EVOH/Other) and water reuse are already chosen at cost-only.
6. **IS share of cost:** 2.40–2.51% of the roughly GBP 480M total (GBP 11.5–12.1M/yr). Electricity is about 97% of the IS cost. The supply chain is dominated by manufacturing operating cost (GBP 335.4M) and annualised capital (GBP 138.9M).
7. **The cost increase is roughly linear in p:** at the tightest ε point, about GBP 0.58M/yr per 5% wind premium. That is close to p × the electricity bill (GBP 11.53M × p).

## 5. Data
### Budgets

| Cat | SOS | B_GVA | old GVA-high | U_c | I_BAU | B_SQ |
|---|---|---|---|---|---|---|
| CC | 1 | 1.6745e-06 | 1.7853e-05 | 3.1 | 4.8372e-06 | 1.5604e-06 |
| OA | 0.688 | 1.1521e-06 | 1.2283e-05 | 1.0141 | 1.0439e-06 | 1.0293e-06 |
| BII | 10 | 1.6745e-05 | 1.7853e-04 | 2.3 | 5.9912e-06 | 2.6049e-06 |
| P | 10 | 1.6745e-05 | 1.7853e-04 | 0.4 | 2.7918e-06 | 6.9795e-06 |
| N | 62 | 1.0382e-04 | 1.1069e-03 | 2.6613 | 2.1072e-07 | 7.9179e-08 |
| AAL | 0.11 | 1.8419e-07 | 1.9638e-06 | 0.5 | 1.1148e-07 | 2.2295e-07 |
| FW | 4000 | 6.6980e-03 | 7.1412e-02 | 0.65 | 2.2356e-04 | 3.4393e-04 |
| O3 | 14.5 | 2.4280e-05 | 2.5887e-04 | 0.42 | 1.5527e-07 | 3.6969e-07 |
| LSC | 85.1 | 1.4250e-04 | 1.5193e-03 | 1.6364 | 1.8850e-07 | 1.1519e-07 |

### Cost-only runs (Z0) and transgression levels T_c = I_c/B_c

| p | Z0 (GBP/yr) | wind share | method | CC | OA | BII | P | N | AAL | FW | O3 | LSC | max T |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0.0 | 479,752,294.02 | 100% | GVA | 0.428 | 0.137 | 0.052 | 0.085 | 0.001 | 0.120 | 0.015 | 0.001 | 0.001 | 0.428 |
| 0.0 | 479,752,294.02 | 100% | SQ | 0.459 | 0.153 | 0.332 | 0.205 | 1.022 | 0.099 | 0.302 | 0.070 | 1.081 | 1.081 |
| 0.05 | 479,752,294.02 | 0% | GVA | 2.772 | 0.870 | 0.343 | 0.156 | 0.002 | 0.588 | 0.029 | 0.006 | 0.001 | 2.772 |
| 0.05 | 479,752,294.02 | 0% | SQ | 2.974 | 0.973 | 2.206 | 0.375 | 2.244 | 0.486 | 0.558 | 0.377 | 1.471 | 2.974 |
| 0.1 | 479,752,294.02 | 0% | GVA | 2.772 | 0.870 | 0.343 | 0.156 | 0.002 | 0.588 | 0.029 | 0.006 | 0.001 | 2.772 |
| 0.1 | 479,752,294.02 | 0% | SQ | 2.974 | 0.973 | 2.206 | 0.375 | 2.244 | 0.486 | 0.558 | 0.377 | 1.471 | 2.974 |
| 0.15 | 479,752,294.02 | 0% | GVA | 2.772 | 0.870 | 0.343 | 0.156 | 0.002 | 0.588 | 0.029 | 0.006 | 0.001 | 2.772 |
| 0.15 | 479,752,294.02 | 0% | SQ | 2.974 | 0.973 | 2.206 | 0.375 | 2.244 | 0.486 | 0.558 | 0.377 | 1.471 | 2.974 |
| 0.25 | 479,752,294.02 | 0% | GVA | 2.772 | 0.870 | 0.343 | 0.156 | 0.002 | 0.588 | 0.029 | 0.006 | 0.001 | 2.772 |
| 0.25 | 479,752,294.02 | 0% | SQ | 2.974 | 0.973 | 2.206 | 0.375 | 2.244 | 0.486 | 0.558 | 0.377 | 1.471 | 2.974 |

### Method B (two-stage peak transgression)

| method | p | P* | category setting P* | stage-2 cap | stage-2 cost (GBP/yr) | Z − Z0 | wind share | T_CC | T_OA | T_BII | T_P | T_N | T_AAL | T_FW | T_O3 | T_LSC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| GVA | 0.0 | 0.4204 | CC | 1.00010 | 479,752,294.02 | +0.00 | 100.0% | 0.428 | 0.137 | 0.052 | 0.085 | 0.001 | 0.120 | 0.015 | 0.001 | 0.001 |
| SQ | 0.0 | 1.0627 | LSC | 1.06283 | 479,756,018.94 | +3,724.92 | 100.0% | 0.456 | 0.152 | 0.330 | 0.205 | 1.017 | 0.098 | 0.302 | 0.069 | 1.063 |
| GVA | 0.05 | 0.4204 | CC | 1.00010 | 480,188,044.36 | +435,750.34 | 75.6% | 1.000 | 0.316 | 0.123 | 0.103 | 0.001 | 0.234 | 0.019 | 0.002 | 0.001 |
| SQ | 0.05 | 1.0627 | LSC | 1.06283 | 480,332,312.54 | +580,018.52 | 100.0% | 0.457 | 0.152 | 0.330 | 0.205 | 1.017 | 0.098 | 0.302 | 0.070 | 1.063 |

### Method A (ε-constraint sweeps): every point

**GVA, p = 0.0** (α_max = 0.4281, α_min = 0.4204)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 0.4281 | optimal | 0 | CC | 100.0% | 2.9e-10 |
| 0.4276 | optimal | 358 | CC | 100.0% | 1.2e-16 |
| 0.4270 | optimal | 723 | CC | 100.0% | 1.2e-16 |
| 0.4265 | optimal | 1,159 | CC | 100.0% | 0.0e+00 |
| 0.4259 | optimal | 1,437 | CC | 100.0% | 7.5e-16 |
| 0.4254 | optimal | 1,802 | CC | 100.0% | 2.5e-16 |
| 0.4248 | optimal | 2,191 | CC | 100.0% | 1.8e-10 |
| 0.4243 | optimal | 2,538 | CC | 100.0% | 2.0e-10 |
| 0.4237 | optimal | 2,909 | CC | 100.0% | 1.0e-09 |
| 0.4232 | optimal | 3,274 | CC | 100.0% | 0.0e+00 |
| 0.4226 | optimal | 3,891 | CC | 100.0% | 1.0e-09 |
| 0.4221 | optimal | 4,598 | CC | 100.0% | 1.0e-09 |
| 0.4215 | optimal | 5,306 | CC | 100.0% | 9.9e-10 |
| 0.4210 | optimal | 6,013 | CC | 100.0% | 9.9e-10 |
| 0.4204 | optimal | 6,722 | CC | 100.0% | 9.1e-10 |

**SQ, p = 0.0** (α_max = 1.0805, α_min = 1.0628)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 1.0805 | optimal | 0 | LSC | 100.0% | 1.2e-16 |
| 1.0793 | optimal | 266 | LSC | 100.0% | 7.1e-10 |
| 1.0780 | optimal | 532 | LSC | 100.0% | 9.3e-10 |
| 1.0767 | optimal | 798 | LSC | 100.0% | 8.8e-10 |
| 1.0755 | optimal | 1,064 | LSC | 100.0% | 8.6e-10 |
| 1.0742 | optimal | 1,330 | LSC | 100.0% | 1.0e-09 |
| 1.0729 | optimal | 1,596 | LSC | 100.0% | 5.4e-10 |
| 1.0717 | optimal | 1,862 | LSC | 100.0% | 9.7e-10 |
| 1.0704 | optimal | 2,128 | LSC | 100.0% | 4.7e-10 |
| 1.0691 | optimal | 2,394 | LSC | 100.0% | 1.0e-09 |
| 1.0679 | optimal | 2,660 | LSC | 100.0% | 7.9e-10 |
| 1.0666 | optimal | 2,925 | LSC | 100.0% | 9.4e-10 |
| 1.0654 | optimal | 3,191 | LSC | 100.0% | 7.0e-10 |
| 1.0641 | optimal | 3,457 | LSC | 100.0% | 1.9e-10 |
| 1.0628 | optimal | 3,725 | LSC | 100.0% | 0.0e+00 |

**GVA, p = 0.05** (α_max = 2.7718, α_min = 0.4204)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.7718 | optimal | 0 | CC | 0.0% | 1.2e-16 |
| 2.6038 | optimal | 41,303 | CC | 7.2% | 3.7e-16 |
| 2.4359 | optimal | 82,612 | CC | 14.3% | 6.3e-10 |
| 2.2679 | optimal | 123,921 | CC | 21.5% | 6.7e-10 |
| 2.1000 | optimal | 165,230 | CC | 28.7% | 1.2e-16 |
| 1.9320 | optimal | 206,540 | CC | 35.8% | 2.5e-16 |
| 1.7641 | optimal | 247,849 | CC | 43.0% | 4.0e-10 |
| 1.5961 | optimal | 289,158 | CC | 50.2% | 1.2e-16 |
| 1.4282 | optimal | 330,467 | CC | 57.3% | 0.0e+00 |
| 1.2602 | optimal | 371,776 | CC | 64.5% | 2.5e-16 |
| 1.0923 | optimal | 413,086 | CC | 71.7% | 6.5e-10 |
| 1.0000 | optimal | 435,775 | CC | 75.6% | 0.0e+00 |
| 0.9243 | optimal | 454,395 | CC | 78.8% | 1.2e-16 |
| 0.7563 | optimal | 495,704 | CC | 86.0% | 0.0e+00 |
| 0.5884 | optimal | 537,013 | CC | 93.2% | 1.2e-16 |
| 0.4204 | optimal | 583,164 | CC | 100.0% | 6.9e-10 |

**SQ, p = 0.05** (α_max = 2.9745, α_min = 1.0628)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.9745 | optimal | 0 | CC | 0.0% | 1.2e-16 |
| 2.8379 | optimal | 31,290 | CC | 5.4% | 0.0e+00 |
| 2.7014 | optimal | 62,586 | CC | 10.9% | 2.5e-16 |
| 2.5649 | optimal | 93,881 | CC | 16.3% | 1.2e-16 |
| 2.4283 | optimal | 125,177 | CC | 21.7% | 1.2e-16 |
| 2.2918 | optimal | 156,473 | CC | 27.1% | 3.7e-16 |
| 2.1552 | optimal | 187,769 | CC | 32.6% | 2.5e-16 |
| 2.0187 | optimal | 219,065 | CC | 38.0% | 1.2e-16 |
| 1.8821 | optimal | 250,361 | CC | 43.4% | 2.5e-16 |
| 1.7456 | optimal | 281,657 | CC | 48.9% | 5.0e-16 |
| 1.6090 | optimal | 312,953 | CC | 54.3% | 5.3e-10 |
| 1.4725 | optimal | 363,837 | N | 63.1% | 9.7e-10 |
| 1.3359 | optimal | 428,291 | N | 74.3% | 3.3e-10 |
| 1.1994 | optimal | 492,745 | N | 85.5% | 3.7e-16 |
| 1.0628 | optimal | 580,019 | LSC | 100.0% | 2.5e-16 |

**GVA, p = 0.1** (α_max = 2.7718, α_min = 0.4204)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.7718 | optimal | 0 | CC | 0.0% | 9.8e-10 |
| 2.6038 | optimal | 82,583 | CC | 7.2% | 0.0e+00 |
| 2.4359 | optimal | 165,201 | CC | 14.3% | 5.0e-10 |
| 2.2679 | optimal | 247,820 | CC | 21.5% | 1.2e-16 |
| 2.1000 | optimal | 330,438 | CC | 28.7% | 3.1e-10 |
| 1.9320 | optimal | 413,056 | CC | 35.8% | 1.2e-16 |
| 1.7641 | optimal | 495,675 | CC | 43.0% | 9.1e-10 |
| 1.5961 | optimal | 578,293 | CC | 50.2% | 1.2e-16 |
| 1.4282 | optimal | 660,912 | CC | 57.3% | 1.2e-16 |
| 1.2602 | optimal | 743,530 | CC | 64.5% | 5.5e-10 |
| 1.0923 | optimal | 826,148 | CC | 71.7% | 3.7e-16 |
| 1.0000 | optimal | 871,527 | CC | 75.6% | 0.0e+00 |
| 0.9243 | optimal | 908,767 | CC | 78.8% | 3.7e-16 |
| 0.7563 | optimal | 991,385 | CC | 86.0% | 2.5e-16 |
| 0.5884 | optimal | 1,074,003 | CC | 93.2% | 0.0e+00 |
| 0.4204 | optimal | 1,159,606 | CC | 100.0% | 3.8e-10 |

**SQ, p = 0.1** (α_max = 2.9745, α_min = 1.0628)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.9745 | optimal | 0 | CC | 0.0% | 8.9e-10 |
| 2.8379 | optimal | 62,556 | CC | 5.4% | 5.0e-16 |
| 2.7014 | optimal | 125,148 | CC | 10.9% | 8.1e-10 |
| 2.5649 | optimal | 187,740 | CC | 16.3% | 2.5e-16 |
| 2.4283 | optimal | 250,332 | CC | 21.7% | 5.0e-16 |
| 2.2918 | optimal | 312,923 | CC | 27.1% | 0.0e+00 |
| 2.1552 | optimal | 375,515 | CC | 32.6% | 9.8e-10 |
| 2.0187 | optimal | 438,107 | CC | 38.0% | 9.3e-10 |
| 1.8821 | optimal | 500,699 | CC | 43.4% | 2.5e-10 |
| 1.7456 | optimal | 563,290 | CC | 48.9% | 0.0e+00 |
| 1.6090 | optimal | 625,882 | CC | 54.3% | 3.3e-10 |
| 1.4725 | optimal | 726,641 | N | 62.7% | 1.2e-16 |
| 1.3359 | optimal | 855,549 | N | 73.9% | 8.6e-10 |
| 1.1994 | optimal | 984,457 | N | 85.1% | 1.2e-16 |
| 1.0628 | optimal | 1,156,289 | LSC | 100.0% | 0.0e+00 |

**GVA, p = 0.15** (α_max = 2.7718, α_min = 0.4204)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.7718 | optimal | 0 | CC | 0.0% | 1.2e-16 |
| 2.6038 | optimal | 123,524 | CC | 7.0% | 1.2e-16 |
| 2.4359 | optimal | 247,452 | CC | 14.1% | 2.5e-16 |
| 2.2679 | optimal | 371,379 | CC | 21.3% | 5.0e-16 |
| 2.1000 | optimal | 495,307 | CC | 28.5% | 7.4e-16 |
| 1.9320 | optimal | 619,235 | CC | 35.6% | 3.9e-10 |
| 1.7641 | optimal | 743,162 | CC | 42.8% | 6.3e-10 |
| 1.5961 | optimal | 867,090 | CC | 49.9% | 3.7e-16 |
| 1.4282 | optimal | 991,017 | CC | 57.1% | 3.7e-16 |
| 1.2602 | optimal | 1,114,945 | CC | 64.3% | 2.6e-10 |
| 1.0923 | optimal | 1,238,872 | CC | 71.4% | 2.5e-16 |
| 1.0000 | optimal | 1,306,940 | CC | 75.4% | 2.5e-10 |
| 0.9243 | optimal | 1,362,800 | CC | 78.6% | 6.2e-16 |
| 0.7563 | optimal | 1,486,727 | CC | 85.8% | 3.7e-16 |
| 0.5884 | optimal | 1,610,655 | CC | 92.9% | 4.3e-10 |
| 0.4204 | optimal | 1,736,048 | CC | 100.0% | 9.1e-10 |

**SQ, p = 0.15** (α_max = 2.9745, α_min = 1.0628)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.9745 | optimal | 0 | CC | 0.0% | 1.2e-16 |
| 2.8379 | optimal | 93,484 | CC | 5.2% | 1.5e-10 |
| 2.7014 | NOT SOLVED (time limit; incumbent GBP 479,945,304, bound 479,945,227) | – | – | – | 1.6e-7 |
| 2.5649 | optimal | 281,260 | CC | 16.1% | 9.6e-10 |
| 2.4283 | optimal | 375,147 | CC | 21.5% | 1.2e-16 |
| 2.2918 | optimal | 469,035 | CC | 26.9% | 6.2e-16 |
| 2.1552 | optimal | 562,923 | CC | 32.4% | 8.6e-10 |
| 2.0187 | optimal | 656,810 | CC | 37.8% | 6.2e-16 |
| 1.8821 | optimal | 750,698 | CC | 43.2% | 5.0e-16 |
| 1.7456 | optimal | 844,586 | CC | 48.6% | 9.9e-10 |
| 1.6090 | optimal | 938,473 | CC | 54.1% | 9.6e-10 |
| 1.4725 | optimal | 1,088,088 | N | 62.7% | 0.0e+00 |
| 1.3359 | optimal | 1,281,450 | N | 73.9% | 3.8e-10 |
| 1.1994 | optimal | 1,474,812 | N | 85.1% | 1.2e-16 |
| 1.0628 | optimal | 1,732,560 | LSC | 100.0% | 2.5e-16 |

**GVA, p = 0.25** (α_max = 2.7718, α_min = 0.4204)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.7718 | optimal | 0 | CC | 0.0% | 1.2e-16 |
| 2.6038 | optimal | 203,672 | CC | 7.0% | 1.2e-16 |
| 2.4359 | optimal | 410,218 | CC | 14.1% | 6.2e-16 |
| 2.2679 | optimal | 616,764 | CC | 21.3% | 6.6e-10 |
| 2.1000 | optimal | 823,310 | CC | 28.5% | 3.0e-10 |
| 1.9320 | optimal | 1,029,856 | CC | 35.6% | 9.3e-10 |
| 1.7641 | optimal | 1,236,402 | CC | 42.8% | 1.0e-09 |
| 1.5961 | optimal | 1,442,948 | CC | 49.9% | 1.0e-09 |
| 1.4282 | optimal | 1,649,493 | CC | 57.1% | 8.8e-10 |
| 1.2602 | optimal | 1,856,039 | CC | 64.3% | 5.4e-10 |
| 1.0923 | optimal | 2,062,585 | CC | 71.4% | 9.9e-10 |
| 1.0000 | optimal | 2,176,032 | CC | 75.4% | 1.2e-16 |
| 0.9243 | optimal | 2,269,131 | CC | 78.6% | 1.0e-09 |
| 0.7563 | optimal | 2,475,677 | CC | 85.8% | 6.5e-10 |
| 0.5884 | optimal | 2,682,223 | CC | 92.9% | 7.7e-10 |
| 0.4204 | optimal | 2,888,933 | CC | 100.0% | 2.1e-10 |

**SQ, p = 0.25** (α_max = 2.9745, α_min = 1.0628)

| α | status | Z − Z0 (GBP/yr) | binding | wind share | gap |
|---|---|---|---|---|---|
| 2.9745 | optimal | 0 | CC | 0.0% | 3.2e-10 |
| 2.8379 | optimal | 153,606 | CC | 5.2% | 8.8e-10 |
| 2.7014 | optimal | 310,085 | CC | 10.6% | 3.7e-16 |
| 2.5649 | optimal | 466,564 | CC | 16.1% | 1.0e-09 |
| 2.4283 | optimal | 623,044 | CC | 21.5% | 8.8e-10 |
| 2.2918 | optimal | 779,523 | CC | 26.9% | 3.7e-16 |
| 2.1552 | optimal | 936,003 | CC | 32.4% | 7.5e-10 |
| 2.0187 | optimal | 1,092,482 | CC | 37.8% | 2.5e-16 |
| 1.8821 | optimal | 1,248,961 | CC | 43.2% | 2.5e-16 |
| 1.7456 | optimal | 1,405,441 | CC | 48.6% | 9.7e-10 |
| 1.6090 | optimal | 1,561,920 | CC | 54.1% | 9.4e-10 |
| 1.4725 | optimal | 1,810,982 | N | 62.7% | 9.9e-10 |
| 1.3359 | optimal | 2,133,252 | N | 73.9% | 1.2e-16 |
| 1.1994 | optimal | 2,455,522 | N | 85.1% | 1.2e-16 |
| 1.0628 | optimal | 2,885,101 | LSC | 100.0% | 1.2e-16 |

### Annual cost breakdown (GBP/yr)

| term | BAU p=0.0 | BAU p=0.05 | cost-only p=0.0 | B2 GVA p=0.0 | B2 SQ p=0.0 | cost-only p=0.05 | B2 GVA p=0.05 | B2 SQ p=0.05 |
|---|---|---|---|---|---|---|---|---|
| SC capital (annualised) | 138,926,331 | 138,926,331 | 138,926,331 | 138,926,331 | 138,926,331 | 138,926,331 | 138,926,331 | 138,926,331 |
| SC manufacturing operating | 335,375,357 | 335,375,357 | 335,375,357 | 335,375,357 | 335,375,357 | 335,375,357 | 335,375,357 | 335,375,357 |
| SC product freight | 405,815 | 405,815 | 406,910 | 406,910 | 406,910 | 406,910 | 407,016 | 407,016 |
| SC storage handling | 1,638 | 1,638 | 1,638 | 1,638 | 1,638 | 1,638 | 1,638 | 1,638 |
| SC site activation | 307 | 307 | 307 | 307 | 307 | 307 | 307 | 307 |
| SC embedded electricity deduction | -6,453,689 | -6,453,689 | -6,453,689 | -6,453,689 | -6,453,689 | -6,453,689 | -6,453,689 | -6,453,689 |
| IS plastic management | 228,163 | 228,163 | -93,926 | -93,926 | -93,926 | -93,926 | -94,009 | -94,009 |
| IS waste transport | 7,413 | 7,413 | 35,732 | 35,732 | 39,457 | 35,732 | 35,732 | 39,457 |
| IS electricity | 11,528,849 | 11,528,849 | 11,528,849 | 11,528,849 | 11,528,849 | 11,528,849 | 11,964,576 | 12,105,120 |
| IS water | 46,512 | 46,512 | 24,647 | 24,647 | 24,647 | 24,647 | 24,647 | 24,647 |
| IS biomass | 138 | 138 | 138 | 138 | 138 | 138 | 138 | 138 |
| Tie-break (solver only) | 6,310 | 6,310 | 0 | 0 | 0 | 6,310 | 1,540 | 2 |
| **IS total** | 11,811,075 | 11,811,075 | 11,495,439 | 11,495,439 | 11,499,164 | 11,495,439 | 11,931,084 | 12,075,352 |
| **Total (excl. tie-break)** | 480,066,835 | 480,066,835 | 479,752,294 | 479,752,294 | 479,756,019 | 479,752,294 | 480,188,044 | 480,332,313 |
| IS share of total | 2.46% | 2.46% | 2.40% | 2.40% | 2.40% | 2.40% | 2.48% | 2.51% |

### Designs

| run | batches j1/j2/j3 | wind share j1/j2/j3 | water reuse m³/yr j1/j2/j3 | plastic polymer:route |
|---|---|---|---|---|
| BAU p=0.0 | 328/328/205 | 0%/0%/0% | 0/0/0 | EVOH:landfill; LDPE:landfill; LLDPE:landfill; Other:landfill; PP:landfill; TPE:landfill |
| BAU p=0.05 | 328/328/205 | 0%/0%/0% | 0/0/0 | EVOH:landfill; LDPE:landfill; LLDPE:landfill; Other:landfill; PP:landfill; TPE:landfill |
| cost-only p=0.0 | 321/320/220 | 100%/100%/100% | 2167/2160/1485 | EVOH:EfW; LDPE:recyc_polyolefins; LLDPE:recyc_polyolefins; Other:EfW; PP:recyc_polyolefins; TPE:EfW; TPE:recyc_tpe_tubing |
| B2 GVA p=0.0 | 321/320/220 | 100%/100%/100% | 2167/2160/1485 | EVOH:EfW; LDPE:recyc_polyolefins; LLDPE:recyc_polyolefins; Other:EfW; PP:recyc_polyolefins; TPE:EfW; TPE:recyc_tpe_tubing |
| B2 SQ p=0.0 | 321/320/220 | 100%/100%/100% | 2167/2160/1485 | EVOH:EfW; LDPE:recyc_polyolefins; LLDPE:recyc_polyolefins; Other:EfW; PP:recyc_polyolefins; TPE:EfW; TPE:recyc_tpe_tubing |
| cost-only p=0.05 | 321/320/220 | 0%/0%/0% | 2167/2160/1485 | EVOH:EfW; LDPE:recyc_polyolefins; LLDPE:recyc_polyolefins; Other:EfW; PP:recyc_polyolefins; TPE:EfW; TPE:recyc_tpe_tubing |
| B2 GVA p=0.05 | 320/320/221 | 100%/34%/100% | 2160/2160/1492 | EVOH:EfW; LDPE:recyc_polyolefins; LLDPE:recyc_polyolefins; Other:EfW; PP:recyc_polyolefins; TPE:recyc_tpe_tubing |
| B2 SQ p=0.05 | 320/320/221 | 100%/100%/100% | 2160/2160/1492 | EVOH:EfW; LDPE:recyc_polyolefins; LLDPE:recyc_polyolefins; Other:EfW; PP:recyc_polyolefins; TPE:recyc_tpe_tubing |
Column notes:
- Z − Z0 is relative to the cost-only run at the same p.
- "binding" is the category with the largest T_c at that point.
- B1 (stage-1) designs are not shown: they minimise peak T only and ignore cost (about GBP 742M/yr), so they are not real options.
- At p = 0, the GVA tightest ε point (α = 0.4204) does not match Method B stage 2, because P* < 1 means stage 2 is capped at 1.0001, not at P*.

## 6. Checks and open issues

- **Checks passed:**
  - No unmet demand anywhere.
  - Every ε front is non-decreasing in cost as α tightens.
  - For SQ, the tightest ε point equals the Method B stage-2 cost to GBP 0.00.
  - Impacts computed in the optimisation agree with an independent post-solve scoring to 1e-7.
- **One unsolved point:** SQ, p = 0.15, α = 2.7014. After 1,800 s CPLEX had a feasible cost of GBP 479,945,304 and a lower bound of GBP 479,945,227 (gap 1.6e-7, about GBP 77), short of the required 1e-9. The point is omitted from the plots.
- **Climate impact discrepancy (unresolved):** v2 gives these climate impacts:

  | Case | CC (W/m²) |
  |---|---|
  | Grid BAU | 4.837e-6 |
  | Cost-only, grid (p > 0) | 4.64e-6 |
  | Cost-only, wind (p = 0) | 7.17e-7 |

  A previously quoted network value of 3.18e-6 W/m² for Alfie's inventory is **not reproduced** by any v2 run. A separate (Ahmed) inventory gave 6.60e-7 W/m² on a wind-electricity joint plan. Its closeness to the v2 wind design suggests that much of the "factor of five" is a grid-vs-wind comparison. Other possible causes still to check:
  - different ecoinvent activities or characterisation factors;
  - kWh vs MWh;
  - per batch vs per year;
  - recycling credits.
- **Proxies and assumptions:**
  - Battery-electric HGV PB impact is a wind-kWh proxy.
  - External-steam biomass uses the AD factor.
  - Some SuperPro inputs (media, resins, buffers, membranes, effluent releases) are unresolved and excluded.
  - Novel entities are not covered.
- **Electricity dominates:** grid electricity alone is about 85% of BAU CC. Results are therefore very sensitive to the grid factor (6.54e-14 W/m² per kWh) vs onshore wind (3.16e-15).

## 7. Figures (two-column report format; PDF and PNG in `with_PB/PB Analysis/figures_v2/`)

- `fig1_pareto_main`: Method A Pareto fronts, Z − Z0 vs α, with GVA and SQ panels, p = 0 and 0.05. The p = 0 front sits in a zoomed inset because it spans α of about 0.42–0.43 (GVA) and 1.06–1.08 (SQ) at only GBP 0–7k.
- `fig2_pareto_sensitivity`: the same fronts for p = 0, 0.05, 0.10, 0.15 and 0.25.
- `fig3_wind_share`: wind share of total electricity vs α. The lines overlap for every p.
- `fig4_methodB_transgression`: the nine T_c at Method B stage 2, GVA and SQ, p = 0 and 0.05, with T = 1 marked. P* and Z − Z0 are in the legend.
