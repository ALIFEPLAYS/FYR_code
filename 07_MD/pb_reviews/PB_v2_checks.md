# PB analysis v2 checks

The saved runs come from commit **3642508** in the nested **11_Collaboration** repository. The branch tip, **ced7c66**, reflects later handoff edits. This audit uses the saved JSON at full precision and cross-checks the results workbook. It re-solves ten ε points in temporary directories to recover route-level HGV distances and recalculates LCIA stages to isolate credits. The model, budgets and saved results were left untouched. [Saved runs][runs] · [Results workbook][workbook] · [Handoff][handoff]

## 1. GVA network share and selling-price sensitivity

The v2 driver hard-codes **s = 0.0085** and **AF = 1.97e-4**, giving **AF × s = 1.6745e-6**. The budget is each global SOS times those two constants. The driver reads no mAb price, conversion, annual output or sector denominator for this step. The hard-coded value is consistent with rounding the earlier cost-based calculation, but the assignment has no source note tying it to that calculation. [pb_analysis_v2.py:47][s-code] · [pb_analysis_v2.py:88][gva-budget] · [runs_v2.json:26][gva-json]

The earlier allocation calculation uses **4,003.65 kg/yr** (861 batches × 4.65 kg). The SuperPro production cost is **USD 92.09802/g in 2019 prices**, rounded to USD 92.10/g for this check. The USD 200/g selling price is an assumption on the same USD2019 basis. Both use **1.02618504791 EUR2022 per USD2019**, calculated as **1 ÷ 1.2766 × (90.6 ÷ 81.1) ÷ 0.85276** (2019 USD/GBP, UK GDP deflator, 2022 GBP/EUR). EXIOBASE 3.9.6 gives UK Chemicals nec gross output of **€44,744.2686398 million** in 2022 basic prices. EUR is the denominator currency. [Allocation inputs:9][econ-input] · [pb_allocation.py:179][econ-code] · [pb_allocation.py:222][econ-share] · [Sector output:6][econ-x]

| Basis | Annual output value (million EUR2022) | Network share s | AF × s using v2 AF |
| --- | --- | --- | --- |
| Actual v2 constant | — | 0.0085 (0.85%) | 1.6745000e-06 |
| USD 92.10/g | 378.391539 | 0.0084567600 (0.845676%) | 1.66598171e-06 |
| USD 200.00/g | 821.697153 | 0.0183642996 (1.836430%) | 3.61776702e-06 |

The USD 200/g share and budget are **2.171552660×** the USD 92.10/g equivalents. Using the unrounded production cost gives **2.171599346×** and a cost-based s of **0.0084565781**. The **price ratio** columns below apply the requested α ÷ ratio directly to v2. The **computed share** columns substitute the USD 200/g share into the actual hard-coded baseline, scaling that budget by **2.160505832×**. The small difference comes from the v2 baseline rounding. [Exact cost-based budget][econ-budget]

### Cost-only T_c and Method B P*

| Category | v2 p=0 | v2 p=0.05 | Price ratio p=0 | Price ratio p=0.05 | Computed share p=0 | Computed share p=0.05 |
| --- | --- | --- | --- | --- | --- | --- |
| CC | 0.42809922 | 2.77179975 | 0.19713969 | 1.27641379 | 0.19814768 | 1.28294019 |
| OA | 0.13691844 | 0.86957656 | 0.06305094 | 0.40044001 | 0.06337332 | 0.40248748 |
| BII | 0.05162765 | 0.34321375 | 0.02377453 | 0.15804993 | 0.02389609 | 0.15885805 |
| P | 0.08536974 | 0.15626581 | 0.03931276 | 0.07196041 | 0.03951377 | 0.07232834 |
| N | 0.00077969 | 0.00171106 | 0.00035905 | 0.00078794 | 0.00036088 | 0.00079197 |
| AAL | 0.11950040 | 0.58806036 | 0.05502993 | 0.27080180 | 0.05531131 | 0.27218643 |
| FW | 0.01549682 | 0.02866541 | 0.00713629 | 0.01320042 | 0.00717278 | 0.01326792 |
| O3 | 0.00106311 | 0.00573715 | 0.00048956 | 0.00264196 | 0.00049207 | 0.00265547 |
| LSC | 0.00087344 | 0.00118918 | 0.00040222 | 0.00054762 | 0.00040428 | 0.00055042 |

The GVA P* is **0.420388633** at every premium, set by CC. It becomes **0.193588966** using the price ratio or **0.194578801** using the computed selling-price share.

### Rescaled GVA ε points

The positive premiums have identical saved caps at the precision shown, including the inserted cap of 1. [pb_analysis_v2.py:289][sweep]

| v2 α p=0 | α ÷ price ratio | α with computed share | v2 α p>0 | α ÷ price ratio | α with computed share |
| --- | --- | --- | --- | --- | --- |
| 0.42809922 | 0.19713969 | 0.19814768 | 2.77179975 | 1.27641379 | 1.28294019 |
| 0.42755147 | 0.19688745 | 0.19789415 | 2.60384482 | 1.19907054 | 1.20520148 |
| 0.42700371 | 0.19663521 | 0.19764062 | 2.43588988 | 1.12172729 | 1.12746277 |
| 0.42645596 | 0.19638297 | 0.19738709 | 2.26793495 | 1.04438404 | 1.04972406 |
| 0.42590821 | 0.19613073 | 0.19713356 | 2.09998002 | 0.96704080 | 0.97198535 |
| 0.42536045 | 0.19587849 | 0.19688003 | 1.93202508 | 0.88969755 | 0.89424664 |
| 0.42481270 | 0.19562625 | 0.19662650 | 1.76407015 | 0.81235430 | 0.81650793 |
| 0.42426495 | 0.19537401 | 0.19637297 | 1.59611521 | 0.73501106 | 0.73876922 |
| 0.42371719 | 0.19512177 | 0.19611944 | 1.42816028 | 0.65766781 | 0.66103051 |
| 0.42316944 | 0.19486953 | 0.19586591 | 1.26020534 | 0.58032456 | 0.58329180 |
| 0.42262169 | 0.19461729 | 0.19561238 | 1.09225041 | 0.50298131 | 0.50555309 |
| 0.42207393 | 0.19436505 | 0.19535885 | 1.00000000 | 0.46050000 | 0.46285457 |
| 0.42152618 | 0.19411281 | 0.19510532 | 0.92429548 | 0.42563807 | 0.42781439 |
| 0.42097843 | 0.19386057 | 0.19485179 | 0.75634054 | 0.34829482 | 0.35007568 |
| 0.42043067 | 0.19360832 | 0.19459826 | 0.58838561 | 0.27095157 | 0.27233697 |
| — | — | — | 0.42043067 | 0.19360832 | 0.19459826 |

**Designs, physical impacts and costs are unchanged for the corresponding rescaled points.** Scaling each budget by r and dividing α by r preserves the same physical limit, B × α. It also preserves the Method B stage-1 minimisers. A fixed α = 1, or a fresh application of the stage-2 rule max(1, P*) × 1.0001, defines a different physical limit under the larger budget. [pb_analysis_v2.py:230][caps] · [pb_analysis_v2.py:283][sweep]

## 2. Why the SQ budgets cannot be met

SQ sets each budget to grid BAU impact divided by global utilisation. The LSC budget is **1.151890316e-7 million km²** and the N budget is **7.917920148e-8 Tg N/yr**. Method B stage 1 reaches **P* = 1.062719240**, set by LSC, with **T_N = 1.017000577**. Stage 2 uses cap **1.062825512**. [pb_analysis_v2.py:264][sq-budget] · [pb_analysis_v2.py:283][sweep]

Even an optimistic lower bound gives **LSC 1.223802979e-7 (106.243% of budget)** and **N 8.051020447e-8 (101.681%)**. This bound gives each category its best electricity source, best route per polymer, best water pathway and zero waste transport impact. Zero shortage and the first-period stock balances require at least **861 whole batches** to supply 4,000 kg at 4.65 kg per batch. Both category minima per batch are positive, so neither budget can be reached on its own. Stage 1 gives the tighter joint peak. [pb_analysis_v2.py:114][slack] · [testjoint_PB.py:644][inventory] · [testjoint_PB.py:688][sales] · [testjoint_PB.py:910][batch-size] · [testjoint_PB.py:1451][score]

| Case | I_LSC (million km²) | T_LSC | I_N (Tg N/yr) | T_N |
| --- | --- | --- | --- | --- |
| Grid BAU | 1.884953314e-07 | 1.636400000 | 2.107196089e-07 | 2.661300000 |
| SQ B2 p=0 | 1.224247395e-07 | 1.062815945 | 8.054923660e-08 | 1.017302967 |
| SQ B2 p=0.05 | 1.224258416e-07 | 1.062825512 | 8.055357678e-08 | 1.017357782 |

Each contribution cell gives signed annual impact and its share of the total. The sum of the disjoint rows, excluding bold subtotals, reconciles to the saved figures. The plastic totals include virgin polymer production, cleaning and end-of-life. Residual incineration within the recycling route stays in that route. Avoided virgin production and EfW energy credits are listed separately. I recalculated the signed activity stages using the project’s ecoinvent 3.12/PBAESA setup in a temporary copy and checked all 34 recombined master-route factors against those in the saved factor workbook. [Master route workbook][master] · [PB_LCIA.py:154][lcia-stage] · [PB_LCIA.py:434][lcia-score] · [PB factor workbook][factors] · [Grid BAU][bau-run] · [SQ B2 p=0][sq-parity] · [SQ B2 p=0.05][sq-premium]

| Contribution | Grid BAU LSC | Grid BAU N | SQ B2 p=0 LSC | SQ B2 p=0 N | SQ B2 p=0.05 LSC | SQ B2 p=0.05 N |
| --- | --- | --- | --- | --- | --- | --- |
| **Manufacturing utilities subtotal** | 7.62981e-09 (4.048%) | 5.56534e-09 (2.641%) | 7.62981e-09 (6.232%) | 5.56534e-09 (6.909%) | 7.62981e-09 (6.232%) | 5.56534e-09 (6.909%) |
| Water for injection | 2.91971e-10 (0.155%) | 2.93984e-10 (0.140%) | 2.91971e-10 (0.238%) | 2.93984e-10 (0.365%) | 2.91971e-10 (0.238%) | 2.93984e-10 (0.365%) |
| Chilled water | 7.31775e-09 (3.882%) | 5.23469e-09 (2.484%) | 7.31775e-09 (5.977%) | 5.23469e-09 (6.499%) | 7.31775e-09 (5.977%) | 5.23469e-09 (6.498%) |
| Cooling water | 1.00999e-11 (0.005%) | 2.02724e-11 (0.010%) | 1.00999e-11 (0.008%) | 2.02724e-11 (0.025%) | 1.00999e-11 (0.008%) | 2.02724e-11 (0.025%) |
| Steam | 9.99472e-12 (0.005%) | 1.63863e-11 (0.008%) | 9.99472e-12 (0.008%) | 1.63863e-11 (0.020%) | 9.99472e-12 (0.008%) | 1.63863e-11 (0.020%) |
| **SuperPro supplemental inputs subtotal** | 9.65399e-09 (5.122%) | 4.36484e-09 (2.071%) | 9.65399e-09 (7.886%) | 4.36484e-09 (5.419%) | 9.65399e-09 (7.886%) | 4.36484e-09 (5.419%) |
| Acetic acid | 6.30822e-10 (0.335%) | 5.33414e-10 (0.253%) | 6.30822e-10 (0.515%) | 5.33414e-10 (0.662%) | 6.30822e-10 (0.515%) | 5.33414e-10 (0.662%) |
| Disodium phosphate | 2.57014e-10 (0.136%) | 5.60565e-11 (0.027%) | 2.57014e-10 (0.210%) | 5.60565e-11 (0.070%) | 2.57014e-10 (0.210%) | 5.60565e-11 (0.070%) |
| Phosphoric acid | 6.44623e-09 (3.420%) | 1.00856e-09 (0.479%) | 6.44623e-09 (5.265%) | 1.00856e-09 (1.252%) | 6.44623e-09 (5.265%) | 1.00856e-09 (1.252%) |
| Sodium chloride | 7.91125e-10 (0.420%) | 8.63190e-10 (0.410%) | 7.91125e-10 (0.646%) | 8.63190e-10 (1.072%) | 7.91125e-10 (0.646%) | 8.63190e-10 (1.072%) |
| Sodium hydroxide | 1.45865e-09 (0.774%) | 1.87067e-09 (0.888%) | 1.45865e-09 (1.191%) | 1.87067e-09 (2.322%) | 1.45865e-09 (1.191%) | 1.87067e-09 (2.322%) |
| Trisodium phosphate | 2.31778e-11 (0.012%) | 5.45318e-12 (0.003%) | 2.31778e-11 (0.019%) | 5.45318e-12 (0.007%) | 2.31778e-11 (0.019%) | 5.45318e-12 (0.007%) |
| Centrifuge cleaning effluent | 2.85438e-11 (0.015%) | 1.43426e-11 (0.007%) | 2.85438e-11 (0.023%) | 1.43426e-11 (0.018%) | 2.85438e-11 (0.023%) | 1.43426e-11 (0.018%) |
| Brine cooling | 1.84296e-11 (0.010%) | 1.31621e-11 (0.006%) | 1.84296e-11 (0.015%) | 1.31621e-11 (0.016%) | 1.84296e-11 (0.015%) | 1.31621e-11 (0.016%) |
| Fossil vent CO₂ | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Non-fossil vent CO₂ | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Grid production electricity | 1.26654e-07 (67.192%) | 1.33694e-07 (63.447%) | 0 (0%) | 0 (0%) | 3.77375e-11 (0.031%) | 3.98354e-11 (0.049%) |
| Wind production electricity | 0 (0%) | 0 (0%) | 8.16603e-08 (66.702%) | 3.69998e-08 (45.934%) | 8.16360e-08 (66.682%) | 3.69888e-08 (45.918%) |
| Landfill · EVOH | 4.92942e-10 (0.262%) | 7.56245e-10 (0.359%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Landfill · LDPE | 7.79470e-11 (0.041%) | 5.94564e-11 (0.028%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Landfill · LLDPE | 4.23189e-09 (2.245%) | 3.22077e-09 (1.528%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Landfill · Other | 3.11242e-10 (0.165%) | 4.73049e-10 (0.224%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Landfill · PP | 7.46932e-09 (3.963%) | 5.51166e-09 (2.616%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Landfill · TPE | 3.14723e-08 (16.697%) | 5.69389e-08 (27.021%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| EfW · EVOH before credits | 0 (0%) | 0 (0%) | 4.32106e-10 (0.353%) | 7.39108e-10 (0.918%) | 4.32106e-10 (0.353%) | 7.39108e-10 (0.918%) |
| EfW · EVOH · electricity credit | 0 (0%) | 0 (0%) | -1.55003e-11 (-0.013%) | -1.63622e-11 (-0.020%) | -1.55003e-11 (-0.013%) | -1.63622e-11 (-0.020%) |
| EfW · EVOH · heat credit | 0 (0%) | 0 (0%) | -3.60027e-13 (>−0.001%) | -2.61055e-13 (>−0.001%) | -3.60027e-13 (>−0.001%) | -2.61055e-13 (>−0.001%) |
| EfW · Other before credits | 0 (0%) | 0 (0%) | 2.86137e-10 (0.234%) | 4.65978e-10 (0.579%) | 2.86137e-10 (0.234%) | 4.65978e-10 (0.578%) |
| EfW · Other · electricity credit | 0 (0%) | 0 (0%) | -6.39630e-12 (-0.005%) | -6.75194e-12 (-0.008%) | -6.39630e-12 (-0.005%) | -6.75194e-12 (-0.008%) |
| EfW · Other · heat credit | 0 (0%) | 0 (0%) | -1.48567e-13 (>−0.001%) | -1.07726e-13 (>−0.001%) | -1.48567e-13 (>−0.001%) | -1.07726e-13 (>−0.001%) |
| EfW · TPE before credits | 0 (0%) | 0 (0%) | 2.45432e-11 (0.020%) | 4.59802e-11 (0.057%) | 0 (0%) | 0 (0%) |
| EfW · TPE · electricity credit | 0 (0%) | 0 (0%) | -2.63080e-13 (>−0.001%) | -2.77707e-13 (>−0.001%) | 0 (0%) | 0 (0%) |
| EfW · TPE · heat credit | 0 (0%) | 0 (0%) | -6.11055e-15 (>−0.001%) | -4.43075e-15 (>−0.001%) | 0 (0%) | 0 (0%) |
| Polyolefin recycling · LDPE before credits | 0 (0%) | 0 (0%) | 8.68411e-11 (0.071%) | 7.67252e-11 (0.095%) | 8.68411e-11 (0.071%) | 7.67252e-11 (0.095%) |
| Polyolefin recycling · LDPE · avoided virgin material | 0 (0%) | 0 (0%) | -4.00561e-11 (-0.033%) | -3.51157e-11 (-0.044%) | -4.00561e-11 (-0.033%) | -3.51157e-11 (-0.044%) |
| Polyolefin recycling · LLDPE before credits | 0 (0%) | 0 (0%) | 4.70951e-09 (3.847%) | 4.14810e-09 (5.150%) | 4.70951e-09 (3.847%) | 4.14810e-09 (5.149%) |
| Polyolefin recycling · LLDPE · avoided virgin material | 0 (0%) | 0 (0%) | -2.18092e-09 (-1.781%) | -1.90384e-09 (-2.364%) | -2.18092e-09 (-1.781%) | -1.90384e-09 (-2.363%) |
| Polyolefin recycling · PP before credits | 0 (0%) | 0 (0%) | 9.16728e-09 (7.488%) | 7.19764e-09 (8.936%) | 9.16728e-09 (7.488%) | 7.19764e-09 (8.935%) |
| Polyolefin recycling · PP · avoided virgin material | 0 (0%) | 0 (0%) | -3.77184e-09 (-3.081%) | -3.22289e-09 (-4.001%) | -3.77184e-09 (-3.081%) | -3.22289e-09 (-4.001%) |
| TPE recycling · TPE before credits | 0 (0%) | 0 (0%) | 3.17184e-08 (25.908%) | 5.80874e-08 (72.114%) | 3.17442e-08 (25.929%) | 5.81346e-08 (72.169%) |
| TPE recycling · TPE · avoided virgin material | 0 (0%) | 0 (0%) | -1.70007e-08 (-13.887%) | -3.19873e-08 (-39.711%) | -1.70145e-08 (-13.898%) | -3.20133e-08 (-39.742%) |
| **Plastic subtotal, net** | 4.40556e-08 (23.372%) | 6.69601e-08 (31.777%) | 2.34086e-08 (19.121%) | 3.35880e-08 (41.699%) | 2.33963e-08 (19.111%) | 3.35635e-08 (41.666%) |
| Diesel HGV | 4.30021e-10 (0.228%) | 8.54056e-11 (0.041%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Battery-electric HGV (wind proxy) | 0 (0%) | 0 (0%) | 3.21376e-11 (0.026%) | 1.45614e-11 (0.018%) | 3.21376e-11 (0.026%) | 1.45614e-11 (0.018%) |
| Gross mains supply | 3.24834e-11 (0.017%) | 3.28891e-11 (0.016%) | 3.24834e-11 (0.027%) | 3.28891e-11 (0.041%) | 3.24834e-11 (0.027%) | 3.28891e-11 (0.041%) |
| Discharge treatment | 4.58556e-11 (0.024%) | 2.30413e-11 (0.011%) | 0 (0%) | 0 (0%) | 0 (0%) | 0 (0%) |
| Treatment for reuse before credit | 0 (0%) | 0 (0%) | 4.58556e-11 (0.037%) | 2.30413e-11 (0.029%) | 4.58556e-11 (0.037%) | 2.30413e-11 (0.029%) |
| Avoided mains supply | 0 (0%) | 0 (0%) | -3.24834e-11 (-0.027%) | -3.28892e-11 (-0.041%) | -3.24834e-11 (-0.027%) | -3.28892e-11 (-0.041%) |
| Biomass AD before avoided products | 8.03838e-12 (0.004%) | 4.02815e-12 (0.002%) | 8.03838e-12 (0.007%) | 4.02815e-12 (0.005%) | 8.03838e-12 (0.007%) | 4.02815e-12 (0.005%) |
| Biomass AD avoided gas and fertilisers | -1.40074e-11 (-0.007%) | -1.04379e-11 (-0.005%) | -1.40074e-11 (-0.011%) | -1.04379e-11 (-0.013%) | -1.40074e-11 (-0.011%) | -1.04379e-11 (-0.013%) |
| **Total** | 1.88495e-07 (100.000%) | 2.10720e-07 (100.000%) | 1.22425e-07 (100.000%) | 8.05492e-08 (100.000%) | 1.22426e-07 (100.000%) | 8.05536e-08 (100.000%) |

The two BAU cases have the same contributions. Manufacturing utilities and the SuperPro additions are fixed per batch. Chilled water and phosphoric acid dominate those terms for LSC. Chilled water and sodium hydroxide dominate them for N. Electricity demand, polymer composition and mass, wastewater and biomass generation are also fixed per batch. IS can change electricity source, plastic routes and their credits, transport mode and journeys, and the wastewater reuse share. The battery-electric HGV factor is wind-powered traction at 1.8 kWh per vehicle-km. The two AD options share the same PB coefficient, so their labels do not affect impacts. At SQ stage 2, wind alone still contributes about 67% of LSC and 46% of N, and TPE is the largest polymer contribution. At p = 0.05 the model uses **18,800.92 kWh of grid electricity** (0.0298%) and reaches the LSC cap. [testjoint_PB.py:1216][is-balances] · [testjoint_PB.py:1451][score] · [testjoint_PB.py:1490][bio-score]

## 3. GVA sweep end point

The tightest cap is **α = 0.420430672 = P* × 1.0001** at all five premiums. Those ε endpoints **differ from stage 1** in site batches, line assignments, HGV mix, and all nine impacts. Their CC is about 0.01% above stage 1, as allowed by the cap. Stage 1 minimises the peak alone. It uses **329/328/204** batches, **4/4/3, 4/4/3, 4/4/4** USP/DSP/FF lines and battery-electric HGV exclusively. The ε points minimise cost under the relaxed cap, use **320/320/221** batches, and use a mix of both HGV modes. Their aggregate polymer routes agree with stage 1. GVA stage 2 solves a different cost problem with a cap of 1.0001. [pb_analysis_v2.py:233][caps] · [pb_analysis_v2.py:283][sweep] · [Stage 1 run][stage1] · [Parity endpoint][endpoint]

| Run | α or P* | Batches j1/j2/j3 | Grid kWh/yr | CC (W/m²) | Cost (GBP/yr) | Z − Z0 (GBP/yr) |
| --- | --- | --- | --- | --- | --- | --- |
| B1 p=0 | 0.420388633 | 329/328/204 | 0.00 | 7.0394076674e-07 | 742,281,448.99 | — |
| ε p=0.00 | 0.420430672 | 320/320/221 | 0.00 | 7.0400984688e-07 | 479,759,015.62 | 6,721.60 |
| ε p=0.05 | 0.420430672 | 320/320/221 | 21.13 | 7.0401116082e-07 | 480,335,457.87 | 583,163.86 |
| ε p=0.10 | 0.420430672 | 320/320/221 | 21.13 | 7.0401116082e-07 | 480,911,900.13 | 1,159,606.11 |
| ε p=0.15 | 0.420430672 | 320/320/221 | 21.13 | 7.0401116082e-07 | 481,488,342.38 | 1,736,048.37 |
| ε p=0.25 | 0.420430672 | 320/320/221 | 21.13 | 7.0401116082e-07 | 482,641,226.89 | 2,888,932.87 |

| Indicator | Stage 1, all p | ε p=0 | ε p=0.05 to 0.25 (at precision shown) |
| --- | --- | --- | --- |
| CC | 7.039407667e-07 | 7.040098469e-07 | 7.040111608e-07 |
| OA | 1.547425256e-07 | 1.547610257e-07 | 1.547613083e-07 |
| BII | 8.522877195e-07 | 8.524456060e-07 | 8.524472407e-07 |
| P | 1.429461911e-06 | 1.428770736e-06 | 1.428771133e-06 |
| N | 8.059873994e-08 | 8.060521942e-08 | 8.060525180e-08 |
| AAL | 2.195100903e-08 | 2.194899580e-08 | 2.194902469e-08 |
| FW | 1.082501759e-04 | 1.037088474e-04 | 1.037088769e-04 |
| O3 | 2.548953934e-08 | 2.549352243e-08 | 2.549356042e-08 |
| LSC | 1.225481865e-07 | 1.226891263e-07 | 1.226891413e-07 |

Both stage 1 and the tightest ε points total **861 batches** at every premium. The recorded slack is exactly zero, and the largest calculated unmet demand is **4.27e-11 kg**, floating-point noise. This holds across all 174 accepted runs. The omitted point has no saved demand values. [pb_analysis_v2.py:114][slack] · [pb_analysis_v2.py:145][capture]

At p = 0 both cost-only and the tightest ε point use **100% wind**. The **GBP 6,721.60/yr** increase is **GBP 3,186.45** in plastic management, **GBP 3,429.10** in waste transport and **GBP 106.06** in product freight (independently rounded). The endpoint sends EVOH and Other to landfill in place of EfW and recycles the remaining **0.21845 t/yr** of TPE. The plastic changes save **8.412e-9 W/m²** in CC. The HGV switch saves another **4.430e-9 W/m²**. Electricity, water and biomass impacts are unchanged. The AD labels at j1 and j2 change, with the same impact factor and collection cost. [Cost-only parity run][parity] · [Parity endpoint][endpoint] · [testjoint_PB.py:1243][cost] · [testjoint_PB.py:1490][bio-score]

## 4. HGV vehicle-km and plastic routing for every run

Each distance cell shows **diesel / battery-electric round-trip vehicle-km per year**. The JSON saves network-wide **journey counts** by route/mode, and polymer tonnes by route. It discards the site-level journey counts needed to convert these directly to vehicle-km. I subtracted independently scored non-HGV terms from the saved impacts and recovered mode-wide km that reproduce all nine impacts and the saved transport bill. I enumerated whole journeys across sites using saved counts, distances, site batch totals, and payload and polymer mass balances. This gives a unique route split for **164 of 174 accepted runs**, including all BAU, cost-only and Method B runs. [pb_analysis_v2.py:173][journeys] · [testjoint_PB.py:170][dist] · [testjoint_PB.py:1225][payload] · [testjoint_PB.py:1247][vehicle-cost] · [testjoint_PB.py:1499][vehicle-score]

Asterisks mark the **ten original-setting re-solves**. Each reproduces the saved impact vector, cost, batch counts and route/mode journey totals. The displayed km for those points come from the re-solve. The saved aggregates allow the other compatible assignments listed below, so they cannot independently identify the original site-level choices. The timed-out SQ point has no accepted vehicle-km or routing. The report preserves its omission after the two recorded solve sequences.

Each run references a plastic profile showing **tonnes/year** by polymer and route. **L** = landfill, **E** = EfW, **P** = polyolefin recycling, and **T** = TPE recycling. Unlisted routes have zero flow at the displayed precision. Masses are inputs to each route, including feed that later becomes recycling residue. [pb_analysis_v2.py:173][journeys] · [testjoint_PB.py:1469][plastic]

| Profile | EVOH | LDPE | LLDPE | Other | PP | TPE |
| --- | --- | --- | --- | --- | --- | --- |
| P01 | L 12.87065 | L 2.96234 | L 159.07709 | L 5.31114 | L 302.76640 | L 268.81023 |
| P02 | E 12.87065 | P 2.96234 | P 159.07709 | E 5.31114 | P 302.76640 | E 0.21845, T 268.59178 |
| P03 | L 12.87065 | P 2.96234 | P 159.07709 | L 5.31114 | P 302.76640 | T 268.81023 |
| P04 | L 1.60525, E 11.26540 | P 2.96234 | P 159.07709 | E 5.31114 | P 302.76640 | T 268.81023 |
| P05 | L 2.27239, E 10.59826 | P 2.96234 | P 159.07709 | L 1.36325, E 3.94788 | P 302.76640 | T 268.81023 |
| P06 | L 4.78352, E 8.08713 | P 2.96234 | P 159.07709 | L 0.90300, E 4.40814 | P 302.76640 | T 268.81023 |
| P07 | L 5.71777, E 7.15288 | P 2.96234 | P 159.07709 | L 1.97394, E 3.33720 | P 302.76640 | T 268.81023 |
| P08 | L 6.38491, E 6.48574 | P 2.96234 | P 159.07709 | L 3.33720, E 1.97394 | P 302.76640 | T 268.81023 |
| P09 | L 8.08713, E 4.78352 | P 2.96234 | P 159.07709 | L 3.33720, E 1.97394 | P 302.76640 | T 268.81023 |
| P10 | L 9.56703, E 3.30362 | P 2.96234 | P 159.07709 | L 3.94788, E 1.36325 | P 302.76640 | T 268.81023 |
| P11 | L 11.86856, E 1.00209 | P 2.96234 | P 159.07709 | L 3.94788, E 1.36325 | P 302.76640 | T 268.81023 |
| P12 | L 12.87065 | P 2.96234 | P 159.07709 | L 4.97619, E 0.33494 | P 302.76640 | T 268.81023 |
| P13 | E 12.87065 | P 2.96234 | P 159.07709 | E 5.31114 | P 302.76640 | T 268.81023 |

### BAU, cost-only and Method B

| Run | Plastic | Landfill | EfW | Polyolefin recycling | TPE recycling | Total |
| --- | --- | --- | --- | --- | --- | --- |
| BAU p=0.0 | P01 | 2,862 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 2,862 / 0 |
| BAU p=0.05 | P01 | 2,862 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 2,862 / 0 |
| cost-only p=0.0 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| B1 GVA p=0.0 | P03 | 0 / 198 | 0 / 0 | 0 / 5,322 | 0 / 9,400 | 0 / 14,920 |
| B2 GVA p=0.0 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| B1 SQ p=0.0 | P13 | 0 / 0 | 0 / 194 | 0 / 5,372 | 0 / 8,730 | 0 / 14,296 |
| B2 SQ p=0.0 | P02 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| cost-only p=0.05 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| B1 GVA p=0.05 | P03 | 0 / 198 | 0 / 0 | 0 / 5,322 | 0 / 9,400 | 0 / 14,920 |
| B2 GVA p=0.05 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| B1 SQ p=0.05 | P13 | 0 / 0 | 0 / 194 | 0 / 5,372 | 0 / 8,730 | 0 / 14,296 |
| B2 SQ p=0.05 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| cost-only p=0.1 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| B1 GVA p=0.1 | P03 | 0 / 198 | 0 / 0 | 0 / 5,322 | 0 / 9,400 | 0 / 14,920 |
| B1 SQ p=0.1 | P13 | 0 / 0 | 0 / 194 | 0 / 5,372 | 0 / 8,730 | 0 / 14,296 |
| cost-only p=0.15 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| B1 GVA p=0.15 | P03 | 0 / 198 | 0 / 0 | 0 / 5,322 | 0 / 9,400 | 0 / 14,920 |
| B1 SQ p=0.15 | P13 | 0 / 0 | 0 / 194 | 0 / 5,372 | 0 / 8,730 | 0 / 14,296 |
| cost-only p=0.25 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| B1 GVA p=0.25 | P03 | 0 / 198 | 0 / 0 | 0 / 5,322 | 0 / 9,400 | 0 / 14,920 |
| B1 SQ p=0.25 | P13 | 0 / 0 | 0 / 194 | 0 / 5,372 | 0 / 8,730 | 0 / 14,296 |

### Method A, p = 0.00

| Run | Plastic | Landfill | EfW | Polyolefin recycling | TPE recycling | Total |
| --- | --- | --- | --- | --- | --- | --- |
| GVA α=0.428099 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.427551 | P04 | 18 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,814 / 0 |
| GVA α=0.427004 | P05 | 18 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,814 / 0 |
| GVA α=0.426456 | P06 | 44 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,840 / 0 |
| GVA α=0.425908 | P07 | 62 / 0 | 144 / 0 | 5,322 / 0 | 8,280 / 0 | 13,808 / 0 |
| GVA α=0.425360 | P08 | 62 / 0 | 144 / 0 | 5,322 / 0 | 8,280 / 0 | 13,808 / 0 |
| GVA α=0.424813 | P09 | 44 / 18 | 0 / 132 | 5,052 / 270 | 8,280 / 0 | 13,376 / 420 |
| GVA α=0.424265 | P10 | 0 / 180 | 12 / 0 | 5,170 / 152 | 8,280 / 0 | 13,462 / 332 |
| GVA α=0.423717 | P11 | 198 / 0 | 12 / 0 | 5,322 / 0 | 8,280 / 0 | 13,812 / 0 |
| GVA α=0.423169 | P12 | 198 / 0 | 12 / 0 | 5,322 / 0 | 8,280 / 0 | 13,812 / 0 |
| GVA α=0.422622 * | P03 | 154 / 44 | 0 / 0 | 4,528 / 794 | 6,940 / 1,340 | 11,622 / 2,178 |
| GVA α=0.422074 * | P03 | 180 / 18 | 0 / 0 | 5,052 / 270 | 3,770 / 4,510 | 9,002 / 4,798 |
| GVA α=0.421526 * | P03 | 18 / 180 | 0 / 0 | 524 / 4,798 | 5,840 / 2,440 | 6,382 / 7,418 |
| GVA α=0.420978 | P03 | 198 / 0 | 0 / 0 | 1,064 / 4,258 | 2,500 / 5,780 | 3,762 / 10,038 |
| GVA α=0.420431 | P03 | 198 / 0 | 0 / 0 | 270 / 5,052 | 670 / 7,610 | 1,138 / 12,662 |
| SQ α=1.080532 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.079268 | P02 | 0 / 0 | 132 / 62 | 5,068 / 254 | 7,610 / 670 | 12,810 / 986 |
| SQ α=1.078003 | P02 | 0 / 0 | 0 / 194 | 4,156 / 1,166 | 7,670 / 610 | 11,826 / 1,970 |
| SQ α=1.076738 * | P02 | 0 / 0 | 62 / 132 | 5,018 / 304 | 5,760 / 2,520 | 10,840 / 2,956 |
| SQ α=1.075473 * | P02 | 0 / 0 | 62 / 132 | 4,544 / 778 | 5,250 / 3,030 | 9,856 / 3,940 |
| SQ α=1.074208 * | P02 | 0 / 0 | 144 / 50 | 3,516 / 1,806 | 5,210 / 3,070 | 8,870 / 4,926 |
| SQ α=1.072944 * | P02 | 0 / 0 | 194 / 0 | 2,702 / 2,620 | 4,990 / 3,290 | 7,886 / 5,910 |
| SQ α=1.071679 * | P02 | 0 / 0 | 182 / 12 | 4,358 / 964 | 2,360 / 5,920 | 6,900 / 6,896 |
| SQ α=1.070414 * | P02 | 0 / 0 | 132 / 62 | 3,344 / 1,978 | 2,440 / 5,840 | 5,916 / 7,880 |
| SQ α=1.069149 | P02 | 0 / 0 | 0 / 194 | 2,430 / 2,892 | 2,500 / 5,780 | 4,930 / 8,866 |
| SQ α=1.067885 * | P02 | 0 / 0 | 62 / 132 | 1,844 / 3,478 | 2,040 / 6,240 | 3,946 / 9,850 |
| SQ α=1.066620 | P02 | 0 / 0 | 62 / 132 | 1,620 / 3,702 | 1,280 / 7,000 | 2,962 / 10,834 |
| SQ α=1.065355 | P02 | 0 / 0 | 144 / 50 | 812 / 4,510 | 1,020 / 7,260 | 1,976 / 11,820 |
| SQ α=1.064090 | P02 | 0 / 0 | 62 / 132 | 930 / 4,392 | 0 / 8,280 | 992 / 12,804 |
| SQ α=1.062826 | P02 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |

### Method A, p = 0.05

| Run | Plastic | Landfill | EfW | Polyolefin recycling | TPE recycling | Total |
| --- | --- | --- | --- | --- | --- | --- |
| GVA α=2.771800 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.603845 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.435890 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.267935 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.099980 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.932025 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.764070 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.596115 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.428160 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.260205 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.092250 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.000000 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.924295 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.756341 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.588386 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.420431 | P03 | 62 / 136 | 0 / 0 | 406 / 4,916 | 670 / 7,610 | 1,138 / 12,662 |
| SQ α=2.974495 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.837947 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.701399 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.564851 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.428303 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.291756 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.155208 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.018660 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.882112 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.745564 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.609017 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.472469 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.335921 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.199373 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.062826 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |

### Method A, p = 0.10

| Run | Plastic | Landfill | EfW | Polyolefin recycling | TPE recycling | Total |
| --- | --- | --- | --- | --- | --- | --- |
| GVA α=2.771800 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.603845 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.435890 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.267935 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.099980 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.932025 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.764070 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.596115 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.428160 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.260205 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.092250 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=1.000000 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.924295 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.756341 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.588386 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=0.420431 | P03 | 62 / 136 | 0 / 0 | 406 / 4,916 | 670 / 7,610 | 1,138 / 12,662 |
| SQ α=2.974495 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.837947 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.701399 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.564851 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.428303 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.291756 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.155208 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.018660 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.882112 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.745564 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.609017 | P13 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=1.472469 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.335921 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.199373 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.062826 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |

### Method A, p = 0.15

| Run | Plastic | Landfill | EfW | Polyolefin recycling | TPE recycling | Total |
| --- | --- | --- | --- | --- | --- | --- |
| GVA α=2.771800 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.603845 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=2.435890 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=2.267935 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=2.099980 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.932025 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.764070 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.596115 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.428160 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.260205 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.092250 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.000000 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.924295 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.756341 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.588386 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.420431 | P03 | 18 / 180 | 0 / 0 | 0 / 5,322 | 1,120 / 7,160 | 1,138 / 12,662 |
| SQ α=2.974495 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.837947 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.701399 | — | — | — | — | — | — |
| SQ α=2.564851 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.428303 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.291756 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.155208 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.018660 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=1.882112 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=1.745564 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=1.609017 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=1.472469 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.335921 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.199373 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.062826 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |

### Method A, p = 0.25

| Run | Plastic | Landfill | EfW | Polyolefin recycling | TPE recycling | Total |
| --- | --- | --- | --- | --- | --- | --- |
| GVA α=2.771800 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| GVA α=2.603845 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=2.435890 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=2.267935 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=2.099980 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.932025 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.764070 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.596115 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.428160 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.260205 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.092250 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=1.000000 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.924295 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.756341 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.588386 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| GVA α=0.420431 | P03 | 62 / 136 | 0 / 0 | 406 / 4,916 | 670 / 7,610 | 1,138 / 12,662 |
| SQ α=2.974495 | P02 | 0 / 0 | 194 / 0 | 5,322 / 0 | 8,280 / 0 | 13,796 / 0 |
| SQ α=2.837947 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.701399 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.564851 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.428303 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.291756 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.155208 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=2.018660 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=1.882112 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=1.745564 | P03 | 198 / 0 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,800 / 0 |
| SQ α=1.609017 | P03 | 180 / 18 | 0 / 0 | 5,322 / 0 | 8,280 / 0 | 13,782 / 18 |
| SQ α=1.472469 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.335921 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.199373 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |
| SQ α=1.062826 | P13 | 0 / 0 | 0 / 194 | 0 / 5,322 | 0 / 8,280 | 0 / 13,796 |

### Compatible HGV splits for the ten re-solved points

The four pairs in each option give diesel/BEV km for **landfill, EfW, polyolefin recycling and TPE recycling**, in that order. The re-solved option is the one printed in the run tables.

| Run | Other assignments consistent with saved totals | Re-solve gap |
| --- | --- | --- |
| A GVA p=0.0 a=0.4226 | [62/136, 0/0, 4560/762, 7000/1280] | 9.968e-10 |
| A GVA p=0.0 a=0.4221 | [62/136, 0/0, 5170/152, 3770/4510] | 9.993e-10 |
| A GVA p=0.0 a=0.4215 | [136/62, 0/0, 406/4916, 5840/2440] | 9.946e-10 |
| A SQ p=0.0 a=1.0767 | [0/0, 144/50, 4916/406, 5780/2500]<br>[0/0, 62/132, 4798/524, 5980/2300] | 8.843e-10 |
| A SQ p=0.0 a=1.0755 | [0/0, 144/50, 4662/660, 5050/3230] | 8.647e-10 |
| A SQ p=0.0 a=1.0742 | [0/0, 144/50, 3296/2026, 5430/2850]<br>[0/0, 62/132, 3698/1624, 5110/3170]<br>[0/0, 62/132, 3398/1924, 5410/2870]<br>[0/0, 62/132, 3478/1844, 5330/2950]<br>[0/0, 62/132, 3178/2144, 5630/2650]<br>[0/0, 182/12, 3698/1624, 4990/3290]<br>[0/0, 182/12, 3478/1844, 5210/3070]<br>[0/0, 182/12, 3258/2064, 5430/2850] | 9.983e-10 |
| A SQ p=0.0 a=1.0729 | [0/0, 194/0, 2482/2840, 5210/3070]<br>[0/0, 194/0, 2262/3060, 5430/2850] | 5.449e-10 |
| A SQ p=0.0 a=1.0717 | [0/0, 144/50, 4256/1066, 2500/5780] | 9.708e-10 |
| A SQ p=0.0 a=1.0704 | [0/0, 12/182, 3564/1758, 2340/5940]<br>[0/0, 12/182, 3344/1978, 2560/5720]<br>[0/0, 50/144, 3666/1656, 2200/6080] | 4.663e-10 |
| A SQ p=0.0 a=1.0679 | [0/0, 182/12, 1624/3698, 2140/6140] | 7.910e-10 |

At **SQ p = 0**, cost-only used **13,796 diesel km** (194 EfW, 5,322 polyolefin recycling, 8,280 TPE recycling). Stage 2 moves all **41 journeys** to battery-electric HGV at the same routes and km. The transport increase is exactly **13,796 × (2.86 − 2.59) = GBP 3,724.92/yr**. Polymer tonnes, site batches, wind purchases, water and the other cost terms match to reporting precision. Recorded FF line counts change from **3/4/3** to **4/3/4** with no cost effect. The mode switch cuts LSC by **2.041e-9 million km²** and N by **3.971e-10 Tg N/yr**. At SQ p = 0.05, stage 2 also moves the small TPE EfW flow to recycling and shifts one batch from j1 to j3. [Cost-only parity run][parity] · [SQ stage 2 parity run][sq-parity] · [Transport prices][hgv-params]

## 5. Solver issues and plotted points

The available pre-scaling record documents false CPLEX **“integer unbounded”** stops, non-monotone costs returned as optimal near P*, and a strict-tolerance retry that hung for more than **45 minutes**. It gives no method, p, α, individual status code or gap for those attempts. No corresponding point-level record was found in the working repository, available Git history or unreachable local blobs of the nested repository. The unscaled results were discarded. The published run uses 10³ row scaling and retries rejected results at 10⁶, with a 300 s limit per attempt. [pb_analysis_v2.py:122][timelimit] · [pb_analysis_v2.py:211][retry] · [Handoff:47][handoff-solver]

### All recorded scaled rejections

Every entry is Method A. A validation rejection means a loaded residual exceeded **1e-5**. Its GAMS code and gap were dropped by the recorder. All resource stops below were **MODELSTAT=8, SOLVESTAT=3**. The final column gives the outcome of the 10⁶ attempt. [testjoint_PB.py:1297][validator] · [testjoint_PB.py:1344][gams-status] · [pb_analysis_v2.py:217][retry]

| Budget | p | α | 10³ attempt | Rejected gap | 10⁶ retry | Record |
| --- | --- | --- | --- | --- | --- | --- |
| GVA | 0.10 | 1.764070 | Validation residual 1.71065e-04 | — | Accepted, gap 9.127e-10 | [JSON:11610][solver-point-1] |
| GVA | 0.10 | 1.596115 | Validation residual 1.57082e-03 | — | Accepted, gap 1.241e-16 | [JSON:11752][solver-point-2] |
| GVA | 0.10 | 1.428160 | Validation residual 1.71065e-04 | — | Accepted, gap 1.241e-16 | [JSON:11894][solver-point-3] |
| GVA | 0.10 | 1.000000 | Validation residual 1.97440e-05 | — | Accepted, gap 0.000e+00 | [JSON:12320][solver-point-4] |
| SQ | 0.10 | 1.472469 | Validation residual 1.52886e-05 | — | Accepted, gap 1.241e-16 | [JSON:14732][solver-point-5] |
| GVA | 0.15 | 1.932025 | Validation residual 2.23070e-04 | — | Accepted, gap 3.922e-10 | [JSON:16276][solver-point-6] |
| GVA | 0.15 | 0.756341 | Time limit (300.6 s) | 1.5528e-06 | Accepted, gap 3.716e-16 | [JSON:17412][solver-point-7] |
| SQ | 0.15 | 2.701399 | Validation residual 1.52886e-5 on 1,800 s rerun | — | 1,800 s time limit, gap 1.6026e-7. Omitted | [JSON:18132][solver-point-8] |
| GVA | 0.25 | 2.603845 | Validation residual 1.52588e-05 | — | Accepted, gap 1.242e-16 | [JSON:20387][solver-point-9] |
| GVA | 0.25 | 1.428160 | Time limit (303.8 s) | 9.2981e-07 | Accepted, gap 8.812e-10 | [JSON:21381][solver-point-10] |
| GVA | 0.25 | 0.924295 | Validation residual 7.16597e-05 | — | Accepted, gap 9.954e-10 | [JSON:21949][solver-point-11] |
| SQ | 0.25 | 2.018660 | Time limit (300.6 s) | 1.1447e-06 | Accepted, gap 2.479e-16 | [JSON:23651][solver-point-12] |
| SQ | 0.25 | 1.745564 | Time limit (300.3 s) | 1.1095e-06 | Accepted, gap 9.710e-10 | [JSON:23935][solver-point-13] |

Other log warnings were tiny negative values of variables bounded at zero (roughly 1e-9 or less). The final results were accepted.

| Warned Method A run | Final gap | Log |
| --- | --- | --- |
| SQ, p=0.10, α=2.8379 | 4.969e-16 | [run_v2.log:94][warn-94] |
| GVA, p=0.25, α=2.6038 | 1.242e-16 | [run_v2.log:173][warn-173] |
| SQ, p=0.25, α=2.7014 | 3.725e-16 | [run_v2.log:197][warn-197] |

For **SQ, p = 0.15, α = 2.701398945**, the initial sequence's final resource stop was at **300.704 s**, with incumbent **GBP 479,945,304.40**, best bound **GBP 479,944,979.32** and gap **6.77327e-7**. The log preserves the final stop and earlier tiny variable-bound warnings. The retained 1,800 s retry records the 10³ validation rejection and the 10⁶ resource stop at **1,800.395 s**, with the same incumbent, best bound **GBP 479,945,227.49** and gap **1.60257e-7** (GBP **76.91**). These are solver objectives with the grid tie-break included. The failed row has no accepted cost or design. [run_v2.log:143][fail-warnings] · [run_v2.log:157][fail-300] · [runs_v2.json:18123][fail-saved] · [resolve_point.py:5][resolve]

The accepted fronts have strictly increasing reported cost and objective as α tightens. The initial run log ends with a pandas argument error during report generation after solving. The saved driver uses the appropriate keyword and supports rebuilding the workbook and figures from JSON. [run_v2.log:214][report-error] · [pb_analysis_v2.py:420][report-write] · [pb_analysis_v2.py:574][report-only]

- **Figure 1** plots all **61** Method A points at p = 0 and 0.05, with the parity fronts repeated in the insets.
- **Figures 2 and 3** plot all **153 accepted** Method A points. They omit the unresolved SQ point and connect the adjacent plotted markers. Figure 2's infeasibility-marker branch has no proven-infeasible point to display.
- **Figure 4** plots the four Method B stage-2 results. BAU, cost-only and stage 1 have no separate markers in these figures. All accepted α-max points reproduce the cost-only cost. [pb_analysis_v2.py:475][plot] · [pb_analysis_v2.py:524][plotsets] · [pb_analysis_v2.py:543][plotb]

## 6. Provenance of the climate value

**3.18e-6 W/m² is the rounded pre-v2 cost-minimisation result R2, 3.1778784908661583e-6 W/m².** It is in **BAU_vs_Cost_Minimisation.xlsx, Cost minimisation!C8**, first reachable in nested Git at **180d9c2** (workbook blob **23a7809cbb**). The earliest rounded record I found is **ec8e22e**, **without_LCA/Planetary_Boundary_impacts.xlsx, Sheet1!C4**, under “joint just cost”. The adjacent BAU cell **D4** already reads **4.836198e-6**. The companion workbook with reductions repeats the full-precision cost-only result. The literal 3.18e-6 first appears in the v2 driver and archive note at **3642508**. The name **ALFIE_CC_BAU** mislabels the case and is used only for the report comparison. [Earlier workbook][oldbook] · [Workbook with reductions][oldbook-red] · [Impact workbook][oldtable] · [pb_analysis_v2.py:58][oldcc] · [pb_analysis_v2.py:401][oldcc-report] · [Archive note:5][archive-note]

The cost-minimisation script sets annual monetary cost as the objective, and the BAU analysis driver runs that case as **R2**. The saved workbook decisions (**D417, D420, D421**) show **39,647,676.82 grid kWh** at j1 and j3 and **23,451,490.91 wind kWh** at j2 (37.1661% wind). Both electricity tariffs were GBP 0.18271/kWh and the earlier objective had no grid tie-break. R2 used **321/320/220 batches** and the same aggregate plastic routes and water reuse as v2 cost-only. The old PB reporter excluded transport. Scoring the archived R2 decisions with the v2 factors and excluding transport reproduces R2 to rounding. [scenario.py:59][oldscenario] · [scenario.py:139][oldscore] · [run_analysis.py:100][oldrun] · [Electricity tariffs:507][oldtariffs] · [testjoint_PB.py:184][prices] · [testjoint_PB.py:1270][tiebreak]

| Case | Annual CC (W/m²) | Process electricity CC | Waste transport CC | Total ÷ R2 |
| --- | --- | --- | --- | --- |
| Earlier cost-only R2 | 3.1778784909e-06 | 2.6655931002e-06 | 0 (excluded) | 1.00000× |
| V2 grid BAU | 4.8372164911e-06 | 4.1241860078e-06 | 1.0180240724e-09 | 1.52215× |
| V2 cost-only grid | 4.6413786871e-06 | 4.1241860078e-06 | 4.9072886453e-09 | 1.46053× |
| V2 cost-only wind | 7.1685214518e-07 | 1.9965946588e-07 | 4.9072886453e-09 | 0.22558× |

Replacing the old wind purchases with grid adds **1.458593e-6 W/m²**. Replacing the old grid purchases with wind removes **2.465934e-6 W/m²**. Both v2 cost-only cases then add **4.907289e-9 W/m²** for diesel waste transport. The remaining cost-only subtotal is **5.122854e-7 W/m²** in all three cases. Earlier grid BAU was already **4.836198467e-6 W/m²**. V2 grid BAU adds **1.018024e-9 W/m²** for waste transport. V2 grid BAU and cost-only grid buy the same **63.099 GWh/yr**. BAU's landfill and discharge/no-reuse choices raise its non-electricity burden. The saved electricity mix, routing and HGV accounting fully explain these differences. The Ahmed archive’s **6.606747e-7 W/m²** is the **plastic-routing contribution** in its solution-SBR sensitivity. With the batch-scaled wind electricity, the sum of the recorded contributions in that case is **1.088993e-6 W/m²**. The quoted plastic subtotal should not be compared to v2 network CC. [Historical BAU impacts:4][historic-bau] · [testjoint_PB.py:1465][power-score] · [testjoint_PB.py:1499][vehicle-score] · [Ahmed scenario:63][ahmed] · [Archived accounting:93][ahmed-scope]

## Anything wrong?

- The historical **3.18e-6** value belongs to mixed-electricity cost minimisation. The Ahmed comparison also uses a plastic subtotal as if it were a network total.
- GVA uses a rounded constant. The exact cost-based calculation gives about **0.0084566**, with the denominator in **EUR2022**. Rescaled ε points preserve the physical caps. A new fixed cap of 1 is a different check.
- The tightest GVA ε designs and impacts differ from stage 1. The parity front changes plastic routing and HGV mode even with all-wind production. Positive-premium endpoints' 100% wind label is rounded.
- The scaled sweep has **12 recovered rejects** and one omitted point. The earlier unscaled issues have no recoverable point-level audit trail.
- Battery-electric HGV impacts use wind-powered traction as a proxy. Ten saved runs needed a re-solve to obtain one route-distance split consistent with the saved aggregates.

[handoff]: PB_analysis_v2_handoff.md
[handoff-solver]: <PB_analysis_v2_handoff.md:47>
[runs]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json>
[workbook]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/results_v2.xlsx>
[solver-point-1]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:11610>
[solver-point-2]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:11752>
[solver-point-3]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:11894>
[solver-point-4]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:12320>
[solver-point-5]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:14732>
[solver-point-6]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:16276>
[solver-point-7]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:17412>
[solver-point-8]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:18132>
[solver-point-9]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:20387>
[solver-point-10]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:21381>
[solver-point-11]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:21949>
[solver-point-12]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:23651>
[solver-point-13]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:23935>
[warn-94]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/run_v2.log:94>
[warn-173]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/run_v2.log:173>
[warn-197]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/run_v2.log:197>
[s-code]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:47>
[gva-budget]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:88>
[gva-json]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:26>
[econ-input]: <../../04_Planetary_Boundaries/data/allocation_inputs_20261119.json:9>
[econ-code]: <../../04_Planetary_Boundaries/pb_allocation.py:179>
[econ-share]: <../../04_Planetary_Boundaries/pb_allocation.py:222>
[econ-x]: <../../04_Planetary_Boundaries/data/total_gva_verification_2022.json:6>
[econ-budget]: <../../04_Planetary_Boundaries/results_allocation_final/milp_budgets.json:44>
[caps]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:230>
[sweep]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:283>
[sq-budget]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:264>
[slack]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:114>
[inventory]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:644>
[sales]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:688>
[batch-size]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:910>
[score]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1451>
[master]: <../../06_Archive/Collaboration_v2/2_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx>
[lcia-stage]: <../../06_Archive/Collaboration_v2/2a_PB-LCIA/PB_LCIA.py:154>
[lcia-score]: <../../06_Archive/Collaboration_v2/2a_PB-LCIA/PB_LCIA.py:434>
[factors]: <../../06_Archive/Collaboration_v2/2a_PB-LCIA/PB_LCIA_perkg.xlsx>
[bau-run]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:65>
[sq-parity]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:2992>
[sq-premium]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:8082>
[is-balances]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1216>
[bio-score]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1490>
[stage1]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:441>
[endpoint]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:2710>
[capture]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:145>
[parity]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:315>
[cost]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1243>
[journeys]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:173>
[dist]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:170>
[payload]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1225>
[vehicle-cost]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1247>
[vehicle-score]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1499>
[plastic]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1469>
[hgv-params]: <../../06_Archive/Collaboration_v2/3_Sequential_Supply_Chain_MILP/parameters/MILP_central_params.json:547>
[timelimit]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:122>
[retry]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:211>
[validator]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1297>
[gams-status]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1344>
[fail-warnings]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/run_v2.log:143>
[fail-300]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/run_v2.log:157>
[fail-saved]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/runs_v2.json:18123>
[resolve]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/resolve_point.py:5>
[report-error]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/run_v2.log:214>
[report-write]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:420>
[report-only]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:574>
[plot]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:475>
[plotsets]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:524>
[plotb]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:543>
[oldbook]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/BAU_vs_Cost_Minimisation.xlsx>
[oldbook-red]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/BAU_vs_Cost_Minimisation_with_reduction.xlsx>
[oldtable]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/Planetary_Boundary_impacts.xlsx>
[oldcc]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:58>
[oldcc-report]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/v2/pb_analysis_v2.py:401>
[archive-note]: <../../06_Archive/Collaboration_v2/_archive/my_inventory/NOTE.md:5>
[oldscenario]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/Cost%20minimisation/scenario.py:59>
[oldscore]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/Cost%20minimisation/scenario.py:139>
[oldrun]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB%20Analysis/BAU/run_analysis.py:100>
[oldtariffs]: <../../06_Archive/Collaboration_v2/3_Sequential_Supply_Chain_MILP/parameters/MILP_central_params.json:507>
[prices]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:184>
[tiebreak]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1270>
[historic-bau]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/results_BAU/joint_planetary_boundary_impacts.csv:4>
[power-score]: <../../06_Archive/Collaboration_v2/4_Joint_MILP/without_LCA/testjoint_PB.py:1465>
[ahmed]: <../../06_Archive/PB/lcia_ahmed_20261124/data/climate_inventory_scenarios.json:63>
[ahmed-scope]: <../../06_Archive/PB/lcia_ahmed_20261124/review/exploratory_readiness_20261116/finalise.py:93>
