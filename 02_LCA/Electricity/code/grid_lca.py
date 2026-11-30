"""Score mapped NESO technologies with the canonical Brightway project and GWP method.

Run this file with the installed Brightway interpreter before run_transition.py.
It creates a derived coefficient table, not a second LCA model.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--module-dir", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--lca-workbook", type=Path, help="Fresh canonical LCA workbook (defaults to 02_LCA/outputs)")
    args = parser.parse_args()
    root = args.project_root.resolve()
    module = args.module_dir.resolve()
    sys.path.insert(0, str(root / "02_LCA"))

    import bw2calc as bc
    import bw2data as bd
    from lca_pipeline.config import load_settings
    from lca_pipeline.lcia_methods import CARBON_FOOTPRINT_METHOD

    settings = load_settings(root / "02_LCA")
    bd.projects.set_current(settings["brightway"]["project"])
    db_name = settings["brightway"]["background_database"]
    if CARBON_FOOTPRINT_METHOD not in bd.methods:
        raise RuntimeError(f"Canonical GWP method unavailable: {CARBON_FOOTPRINT_METHOD}")

    mapping = pd.read_csv(module / "inputs" / "technology_mapping.csv").fillna("")
    expected = {"neso_type", "neso_subtype", "ecoinvent_code", "activity_name", "location", "mapping_status"}
    if not expected <= set(mapping):
        raise ValueError("Incomplete NESO technology mapping")
    if mapping.duplicated(["neso_type", "neso_subtype"]).any():
        raise ValueError("Duplicate NESO technology mapping")
    lca_workbook = (args.lca_workbook or root / "02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx").resolve()
    if not lca_workbook.is_file():
        raise FileNotFoundError(f"Fresh canonical LCA workbook missing: {lca_workbook}")
    canonical_routes = pd.read_excel(lca_workbook, sheet_name="route_factor_matrix")

    def canonical_electricity_code(pathway: str) -> str:
        rows = canonical_routes.loc[
            canonical_routes["optimisation_flow"].eq("manufacturing__electricity")
            & canonical_routes["pathway"].eq(pathway),
            "activity_codes",
        ].dropna().astype(str).unique()
        if len(rows) != 1:
            raise ValueError(f"Expected one resolved LCA activity code for {pathway}; found {len(rows)}")
        return rows[0]

    wind_rows = mapping.loc[mapping["mapping_status"].eq("canonical_wind_activity")]
    if len(wind_rows) != 1 or str(wind_rows.iloc[0]["ecoinvent_code"]) != canonical_electricity_code("electricity_renewable_onshore_wind"):
        raise ValueError("Onshore wind mapping no longer matches the resolved canonical LCA activity")

    def score(activity):
        lca = bc.LCA({activity: 1.0}, CARBON_FOOTPRINT_METHOD)
        lca.lci()
        lca.lcia()
        return float(lca.score)

    scores = {}
    for code in mapping["ecoinvent_code"].unique():
        activity = bd.get_activity((db_name, str(code)))
        matched = mapping.loc[mapping["ecoinvent_code"].eq(code)]
        for row in matched.itertuples(index=False):
            if activity.get("name") != row.activity_name or activity.get("location") != row.location:
                raise ValueError(f"Activity metadata mismatch for {row.neso_type}/{row.neso_subtype}: {activity.key}")
        if activity.get("unit") != "kilowatt hour" or "electricity" not in activity.get("reference product", ""):
            raise ValueError(f"Mapping is not a kWh electricity activity: {activity.key}")
        scores[code] = score(activity)
    mapping["gwp_kgco2e_per_kwh"] = mapping["ecoinvent_code"].map(scores)
    mapping["brightway_project"] = bd.projects.current
    mapping["ecoinvent_database"] = db_name
    mapping["gwp_method"] = " | ".join(CARBON_FOOTPRINT_METHOD)
    out = module / "outputs" / "technology_lca_factors.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    mapping.to_csv(out, index=False)
    database = bd.Database(db_name)
    def exact(name, product):
        matches = [a for a in database if a.get("name") == name and a.get("reference product") == product and a.get("location") == "GB"]
        if len(matches) != 1:
            raise ValueError(f"Expected one GB ecoinvent electricity activity {name}; found {len(matches)}")
        return matches[0]
    high = exact("electricity, high voltage, production mix", "electricity, high voltage")
    medium = exact("market for electricity, medium voltage", "electricity, medium voltage")
    if medium.key[1] != canonical_electricity_code("electricity_grid_uk_bau"):
        raise ValueError("GB medium-voltage market no longer matches the resolved canonical LCA activity")
    high_score, medium_score = score(high), score(medium)
    bridge = pd.DataFrame([{
        "high_voltage_production_mix_kgco2e_per_kwh": high_score,
        "medium_voltage_market_kgco2e_per_kwh": medium_score,
        "voltage_bridge_kgco2e_per_kwh": medium_score - high_score,
        "high_voltage_code": high.key[1], "medium_voltage_code": medium.key[1],
        "method": " | ".join(CARBON_FOOTPRINT_METHOD),
    }])
    bridge.to_csv(module / "outputs" / "grid_voltage_bridge.csv", index=False)
    print(f"Scored {len(scores)} unique activities, {len(mapping)} NESO mappings: {out}")


if __name__ == "__main__":
    main()
