"""Annual network PB impacts from Alfie's per-unit factors and the saved MILP decisions.

Mirrors calculate_planetary_boundary_impacts() in Alfie's 4_Joint_MILP/without_LCA/jointmodel_MILP
(ALIFEPLAYS/FYR_code, feature/final-pb-allocation a183674, lines 1355-1475). It uses the same flows,
pathways, units and credit conventions, but reads lcia/milp_decisions instead of a solved Pyomo model:

    site_batches       -> site_decisions.annual_batches
    E[j, grid|wind]    -> grid_kwh, wind_kwh
    x[j, p, r, l]      -> polymer_routing.tonnes_per_year (summed over modes; lca_pathway = mapped route)
    f[j], u[j]         -> fresh_utility_water_m3, water_reused_m3
    qDIR, qREU         -> effluent_discharged_m3, wastewater_to_reuse_m3
    bio_q[j, route]    -> biomass_kg_per_year for biomass_route

Run from the repository root (after PB_LCIA.py):
    .venv/bin/python -B 04_Planetary_Boundaries/lcia/annual_impacts.py
Writes 04_Planetary_Boundaries/lcia/results/. Nothing outside that folder is changed.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
FACTORS = HERE / "PB_LCIA_perkg.xlsx"
MASTER = REPO / "02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx"
# Saved decisions of the carbon-valuation joint benchmark (now archived in
# 06_Archive/05_Joint_MILP/with_LCA_carbon_valuation); pinned here as inputs.
DECISIONS = HERE / "milp_decisions"
ARCHIVED_IMPACTS = REPO / "06_Archive/04_Planetary_Boundaries/lcia_ahmed_20261124/results_final/annual_impacts.csv"
OUT = HERE / "results"
CASES = {"two_stage": "saved two-stage optimised network", "joint": "saved joint optimised network"}
STATUS = ("INCOMPLETE: Alfie PB_LCIA route factors (pbaesa UUID matching) x saved decisions, MILP reporting "
          "accounting; embedded plastic/biomass/water-reuse credits retained; excludes transport/cold chain, "
          "SUT fabrication proxy, media/buffers; external-steam biomass uses the AD biomethane proxy")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load():
    factors = pd.read_excel(FACTORS, sheet_name="PB impacts")
    notes = pd.read_excel(FACTORS, sheet_name="Method notes").set_index("Item")["Details"]
    require(notes.get("Source SHA256") == sha256(MASTER),
            "PB_LCIA_perkg.xlsx was not built from the current master LCA workbook; rerun PB_LCIA.py.")
    indicators = list(factors.columns[3:12])
    units = {i: str(notes.get(i, "")).replace(" per route unit (column C)", "") for i in indicators}
    keys = ["Optimisation flow", "Environmental pathway"]
    require(not factors.duplicated(keys).any(), "Duplicate PB flow/pathway factors.")
    for i in indicators:
        factors[i] = pd.to_numeric(factors[i], errors="raise")
        require(factors[i].map(math.isfinite).all(), f"Non-finite factor: {i}")
    inventory = pd.read_excel(MASTER, sheet_name="route_factor_matrix").set_index(["optimisation_flow", "pathway"])
    return factors.set_index(keys), inventory, indicators, units


def contributions(case, factors, inventory, indicators):
    sites = pd.read_csv(DECISIONS / "site_decisions.csv")
    polymers = pd.read_csv(DECISIONS / "polymer_routing.csv")
    sites, polymers = sites[sites.case_id.eq(case)], polymers[polymers.case_id.eq(case)]
    require(len(sites) and not sites.site.duplicated().any(), f"Missing/duplicate sites for {case}")
    rows = []

    def add(site, component, flow, pathway, quantity, unit):
        key = (flow, pathway)
        require(key in factors.index and key in inventory.index, f"Missing PB/physical row for {key}")
        require(factors.loc[key, "Per-unit basis"] == unit == inventory.loc[key, "optimisation_quantity_unit"],
                f"Unit mismatch for {key}; expected {unit}")
        require(math.isfinite(quantity) and quantity >= -1e-7, f"Invalid quantity {site}/{component}: {quantity}")
        rows.append({"case_id": case, "site": site, "component": component, "optimisation_flow": flow,
                     "pathway": pathway, "annual_quantity": quantity, "quantity_unit": unit,
                     **{i: quantity * float(factors.loc[key, i]) for i in indicators}})

    reuse = ("plant_wastewater", "treatment_for_utility_reuse")
    has_water_credit = "avoided_utility_water_supply" in str(inventory.loc[reuse, "life_cycle_stages"])
    for s in sites.itertuples():
        for service, unit in [("wfi", "kilogram"), ("chilled_water", "megajoule"),
                              ("cooling_water", "megajoule"), ("steam", "megajoule")]:
            flow = f"manufacturing__{service}"
            per_batch = float(inventory.loc[(flow, "baseline_supply"), "represented_quantity_per_batch"])
            add(s.site, service, flow, "baseline_supply", s.annual_batches * per_batch, unit)
        add(s.site, "electricity_grid", "manufacturing__electricity", "electricity_grid_uk_bau", s.grid_kwh, "kilowatt hour")
        add(s.site, "electricity_wind", "manufacturing__electricity", "electricity_renewable_onshore_wind",
            s.wind_kwh, "kilowatt hour")
        site_polymers = polymers[polymers.site.eq(s.site)]
        for (p, r, pathway), g in site_polymers.groupby(["polymer", "route", "lca_pathway"]):
            add(s.site, f"plastic_{p}_{r}", f"sut_plastic__{p}", pathway, 1000.0 * g.tonnes_per_year.sum(), "kg")
        water = s.fresh_utility_water_m3 + (s.water_reused_m3 if has_water_credit else 0.0)
        add(s.site, "utility_water_before_embedded_reuse_credit", "fresh_utility_water",
            "fresh_utility_water_supply", water, "m3")
        add(s.site, "qDIR", "plant_wastewater", "treatment_and_discharge", s.effluent_discharged_m3, "m3")
        add(s.site, "qREU", "plant_wastewater", "treatment_for_utility_reuse", s.wastewater_to_reuse_m3, "m3")
        require(s.biomass_route in {"ad_gas_supply", "ad_external_steam"}, f"Unmapped biomass route {s.biomass_route}")
        add(s.site, s.biomass_route + ("_AD_proxy" if s.biomass_route == "ad_external_steam" else ""),
            "residual_biomass", "ad_biomethane_digestate", s.biomass_kg_per_year, "kg")
    return pd.DataFrame(rows), sites


def main():
    factors, inventory, indicators, units = load()
    OUT.mkdir(exist_ok=True)
    details, summary = [], []
    for case, description in CASES.items():
        detail, sites = contributions(case, factors, inventory, indicators)
        details.append(detail)
        for i in indicators:
            summary.append({"case_id": case, "case_description": description, "category": i,
                            "annual_impact": math.fsum(detail[i]), "unit": units[i],
                            "annual_batches": float(sites.annual_batches.sum()),
                            "annual_electricity_kwh": float(sites.grid_kwh.sum() + sites.wind_kwh.sum()),
                            "inventory_status": STATUS, "unoptimised_baseline_available": False})
    summary = pd.DataFrame(summary)
    summary.to_csv(OUT / "annual_impacts.csv", index=False)
    pd.concat(details).to_csv(OUT / "annual_contributions.csv", index=False)

    old = pd.read_csv(ARCHIVED_IMPACTS)[["case_id", "category", "annual_impact"]]
    cmp = summary[["case_id", "category", "annual_impact"]].merge(old, on=["case_id", "category"],
                                                                 suffixes=("_alfie", "_archived"))
    cmp["ratio_alfie_over_archived"] = cmp.annual_impact_alfie / cmp.annual_impact_archived
    cmp.to_csv(OUT / "comparison_vs_archived.csv", index=False)
    (OUT / "provenance.json").write_text(json.dumps({
        "factors": {"file": str(FACTORS.relative_to(REPO)), "sha256": sha256(FACTORS)},
        "master_workbook_sha256": sha256(MASTER),
        "decisions_sha256": {f: sha256(DECISIONS / f) for f in ("site_decisions.csv", "polymer_routing.csv")},
        "accounting": "Alfie jointmodel_MILP calculate_planetary_boundary_impacts (a183674), saved decisions",
    }, indent=2))
    print(cmp.to_string(index=False, float_format=lambda v: f"{v:.4g}"))


if __name__ == "__main__":
    main()
