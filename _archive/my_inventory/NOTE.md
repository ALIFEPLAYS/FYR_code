# Ahmed's separate PB-LCIA climate inventory (not used in v2)

## Two climate values

| Inventory | Network climate impact | Status |
| --- | --- | --- |
| Alfie's PB-LCIA factors (`2a_PB-LCIA/PB_LCIA_perkg.xlsx`) | 3.18e-6 W/m² (value as quoted) | **Used for all v2 results** |
| Ahmed's separate inventory | 6.60e-7 W/m² (6.6067e-7 in `climate_inventory_scenarios.json`) | Archived, not used |

The two values differ by about a factor of five (3.18e-6 / 6.60e-7 ≈ 4.8). **The cause is unresolved.**

What the v2 code produces with Alfie's factors (now including waste transport):
- grid BAU: 4.837e-6 W/m²
- cost-only joint design at wind/grid price parity (all wind): 7.17e-7 W/m²
- cost-only joint design with any wind premium (all grid, optimised plastics/water): 4.64e-6 W/m²

Neither matches 3.18e-6 exactly. See `4_Joint_MILP/with_PB/PB Analysis/results_v2.xlsx`, sheet `checks`. The 6.60e-7 value was computed on a wind-electricity joint plan (861 batches, 3 sites). So part of the "factor of five" may be a comparison between a grid design and a wind design, not a difference between the inventories.

## Where the files are

Ahmed's inventory is not in this repository (ALIFEPLAYS/FYR_code). It is in the parent working folder `FYR(Code)`, a separate git repository, at

    07_PB/archive/lcia_ahmed_20261124/
      data/climate_inventory_scenarios.json      <- holds 6.606747e-07 W/m2 (the 'x' + 'B' + 'E' ... terms)
      results/network_results.csv, results/network_components.csv
      results_final/, results_v2/, review/      <- outputs of the same pipeline
      core.py, network.py, assess.py, improvements.py, prepare.py, run.py   <- code that produced them

`git mv` cannot move files between repositories. That folder is also already an archive, and most of it is uncommitted work on another branch (`codex/pb-environmental-assessment`). So the files were left in place, unedited. This note stands in for them here.

No second set of PB-LCIA factors was found inside this repository. `2a_PB-LCA /PB_LCIA_perkg.xlsx` (trailing space in the folder name) and `2a_PB-LCIA/PB_LCIA_perkg_with_diesel.xlsx` hold the same factor values as `2a_PB-LCIA/PB_LCIA_perkg.xlsx`; they are older copies of Alfie's file.

## Most likely causes to check

1. **Different ecoinvent activities or characterisation factors.** Ahmed matched by UUID plus name, compartment and unit, with CAS synonyms (2,681 of 2,684 factors). Alfie used the pbaesa 3.10.1 to 3.12 identifier match. Compare the grid-electricity, LLDPE/PP/TPE and landfill per-unit climate factors line by line.
2. **Unit scale: kWh vs MWh.** A per-MWh factor applied to kWh, or the reverse, gives a factor of 1000, not 5. But a partial unit slip in one large term (electricity is about 85% of the grid BAU climate impact) could give a factor of about 5.
3. **Per batch vs per year.** Check that both multiply by 861 batches (or the solved site batches) exactly once.
4. **Missing or extra terms:**
   - electricity source (grid in BAU vs wind in the joint plan);
   - plastic routing (landfill vs recycling, and whether recycling credits are included; the archive README says Ahmed's excludes them);
   - waste transport (now included in v2);
   - SuperPro supplemental chemicals and vent CO₂.
