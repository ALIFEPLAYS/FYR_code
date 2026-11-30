"""Status-quo (SQ) downscaling of Ehrenstein et al. (2020), Eq. 2, for the mAb network.

    SoSOS_b^SQ = SOS_b * imp_b^BAU / imp_b^world

imp_BAU   = cradle-to-gate pressure of the incumbent producing the same economic output
            as the network: GB 'Chemicals nec' total intensity (S . L[:, j]) x V_net.
imp_world = global annual pressure (industries + final demand), same stressor basis.

Utilisation = I_net / SoSOS^SQ = (I_net / imp_BAU) x (imp_world / SOS_b).
The second factor, T_b, is the global transgression ratio. It is also the utilisation a
"functional" SQ would give a design identical to its own business-as-usual baseline.

Stressor proxies (EXIOBASE 3.9.6, 2022 ixi):
  climate  - CO2, CH4, N2O (non-biogenic) weighted with PBAESA climate CFs
  ocean ac.- CO2, CH4 weighted with PBAESA ocean-acidification CFs
  water    - blue water consumption
  P, N     - nutrient losses to water (agriculture + waste); INDICATIVE ONLY: these are not
             the PBAESA control variables (P flow to ocean after fate; N fixation)
Ozone, aerosols, land and biosphere integrity need satellites that are not available locally.

Read-only. Run from the repository root:
    .venv/bin/python -B 04_Planetary_Boundaries/tools/status_quo_allocation.py --exiobase /Users/a/Downloads/IOT_2022_ixi
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "04_Planetary_Boundaries/results_status_quo/status_quo.json"
V_NET_EUR_M = 378.4  # SuperPro cost floor, EUR2022 M/yr (data/allocation_inputs_20261119.json)
SOS = {"Climate Change": 1.0, "Ocean Acidification": 0.688, "Freshwater Use": 4000.0,
       "Phosphorus Cycle": 10.0, "Nitrogen Cycle": 62.0}
CF = {"Climate Change": {"CO2": 2.35e-13, "CH4": 1.59e-12, "N2O": 4.64e-11},
      "Ocean Acidification": {"CO2": 5.4698e-14, "CH4": 1.5008e-13}}
NUTRIENTS = {"Phosphorus Cycle": ["P - agriculture - water", "P - waste - water"],
             "Nitrogen Cycle": ["N - agriculture - water", "N - waste - water"]}


def network_impacts():
    df = pd.read_csv(ROOT / "04_Planetary_Boundaries/lcia/results/annual_impacts.csv")
    df = df[df.case_id == "two_stage"]
    return dict(zip(df.category, df.annual_impact))


def read_ext(exio, folder, cols):
    F = pd.read_csv(exio / folder / "F.txt", sep="\t", header=[0, 1], index_col=0)
    FY = pd.read_csv(exio / folder / "F_Y.txt", sep="\t", header=[0, 1], index_col=0)
    return F.reindex(columns=pd.MultiIndex.from_tuples(cols)), FY


def gas(frame, g):
    rows = [r for r in frame.index if r.split(" ")[0] == g and "bio" not in r.lower()]
    return frame.loc[rows].sum()


def stressor(frame, cat):
    if cat in CF:
        return sum(k * gas(frame, g) for g, k in CF[cat].items())
    if cat == "Freshwater Use":
        return frame.loc[[r for r in frame.index if r.startswith("Water Consumption Blue")]].sum() * 1e-3
    return frame.loc[NUTRIENTS[cat]].sum()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exiobase", type=Path, required=True)
    exio = ap.parse_args().exiobase
    x = pd.read_csv(exio / "x.txt", sep="\t", index_col=[0, 1]).iloc[:, 0]
    cols = list(x.index)
    j = cols.index(("GB", "Chemicals nec"))
    A = pd.read_csv(exio / "A.txt", sep="\t", header=[0, 1], index_col=[0, 1]).to_numpy()
    e = np.zeros(A.shape[0]); e[j] = 1.0
    l_j = np.linalg.solve(np.eye(A.shape[0]) - A, e)  # column j of the Leontief inverse
    del A
    xv = x.to_numpy()
    ext = {"air_emissions": read_ext(exio, "air_emissions", cols), "water": read_ext(exio, "water", cols),
           "nutrients": read_ext(exio, "nutrients", cols)}
    folder = {"Climate Change": "air_emissions", "Ocean Acidification": "air_emissions",
              "Freshwater Use": "water", "Phosphorus Cycle": "nutrients", "Nitrogen Cycle": "nutrients"}
    I_net = network_impacts()
    eq7_share = 1.972932187632152e-4 * V_NET_EUR_M / x.iloc[j]  # corrected total-GVA x output share
    res = {"method": "Ehrenstein et al. 2020 Eq. 2, incumbent = GB Chemicals nec at network output value",
           "V_net_EUR_M": V_NET_EUR_M, "eq7_share_for_comparison": eq7_share, "indicators": {}}
    for cat, fold in folder.items():
        F, FY = ext[fold]
        f = stressor(F, cat).to_numpy()
        fy = stressor(FY, cat).to_numpy()
        m = float(np.divide(f, xv, out=np.zeros_like(f), where=xv > 0) @ l_j)
        world = float(f.sum() + fy.sum())
        share = m * V_NET_EUR_M / world
        budget = SOS[cat] * share
        entry = {"sq_share": share, "share_vs_eq7": share / eq7_share, "sq_budget": budget,
                 "I_net": I_net[cat], "sq_util_pct": 100 * I_net[cat] / budget,
                 "status": "indicative proxy" if cat in NUTRIENTS else "computed"}
        if cat not in NUTRIENTS:  # same units as SOS, so T is meaningful
            entry["global_transgression_T"] = world / SOS[cat]
            entry["network_over_incumbent"] = I_net[cat] / (m * V_NET_EUR_M)
        res["indicators"][cat] = entry
    res["source_sha256"] = {p: hashlib.sha256((exio / p).read_bytes()).hexdigest()
                            for p in ["x.txt", "A.txt", "air_emissions/F.txt", "water/F.txt", "nutrients/F.txt"]}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=2))
    for cat, v in res["indicators"].items():
        print(f"{cat:22s} SQ util {v['sq_util_pct']:8.3f}%  share/Eq7 {v['share_vs_eq7']:.2f}  "
              f"T {v.get('global_transgression_T', float('nan')):.2f}  ({v['status']})")


if __name__ == "__main__":
    main()
