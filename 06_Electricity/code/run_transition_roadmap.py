"""Prospective factorial annual snapshots using the canonical IS MILP.

The grid-only state is a controlled procurement-availability counterfactual.
Parity access is the documented neutral tariff assumption, not a price forecast.
Each scenario/year/objective is solved independently or read from an exact
previous solve of the same annual model and objective.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

import pandas as pd

from run_transition import (HERE, OUTPUT, LCA_FILE, EFW, case_outputs,
                            load_core, load_reporting, polymer_scenarios,
                            source_inputs, year_data)

MARKETS = ("weak_market", "stable_market", "supported_demand")
PROCUREMENT = ("parity_access", "grid_only_access")
OBJECTIVES = ("cost", "policy_cost")
KPI_COLS = ("cost_gbp2026_per_year", "monetised_objective_gbp2026_per_year",
            "gwp_kgco2e_per_year", "fossil_resource_use_kg_oil_eq_per_year",
            "water_scarcity_m3_world_eq_per_year", "freshwater_withdrawal_m3_per_year",
            "human_health_daly_per_year", "ecosystem_quality_species_year_per_year",
            "recovered_polymer_t_per_year")


def scenario_id(procurement: str, market: str) -> str:
    return ("parity" if procurement == "parity_access" else "grid_only") + "_" + market


def definition(annual: pd.DataFrame, polymer: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for a in annual.itertuples(index=False):
        for procurement in PROCUREMENT:
            for market in MARKETS:
                p = polymer.loc[(int(a.year), market)]
                sid = scenario_id(procurement, market)
                rows.append({
                    "scenario_id": sid, "year": int(a.year),
                    "cppa_case": procurement, "polymer_case": market,
                    "grid_price_gbp2026_per_mwh": a.grid_price_gbp2026_per_mwh,
                    "cppa_price_gbp2026_per_mwh": (a.cppa_price_gbp2026_per_mwh
                        if procurement == "parity_access" else float("nan")),
                    "cppa_premium_gbp2026_per_mwh": (0.0 if procurement == "parity_access" else float("nan")),
                    "cppa_available": procurement == "parity_access",
                    "grid_gwp_kgco2e_per_kwh": a.grid_gwp_kgco2e_per_kwh,
                    "wind_gwp_kgco2e_per_kwh": a.canonical_wind_gwp_kgco2e_per_kwh,
                    "carbon_value_gbp2026_per_tco2e": a.carbon_value_gbp2026_per_tco2e,
                    "LDPE_LLDPE_multiplier": p.LDPE_LLDPE_multiplier,
                    "PP_multiplier": p.PP_multiplier,
                    "TPE_multiplier": p.TPE_multiplier,
                    "polymer_value_multiplier": p.LDPE_LLDPE_multiplier,
                    "electricity_source": a.mix_source,
                    "electricity_price_source": a.price_source,
                    "wind_lca_source": "LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx; fixed wind factor",
                    "carbon_value_source": "current canonical IS MILP lifecycle carbon value; fixed",
                    "polymer_value_source": "Provisional stress-test multipliers in inputs/polymer_value_scenarios.csv; not a market forecast",
                    "procurement_source": ("Canonical 2026 grid/cPPA tariff parity extended as a neutral conditional comparison"
                        if procurement == "parity_access" else
                        "Controlled counterfactual: wind procurement unavailable; no projected premium implied"),
                    "price_basis": "constant 2026 GBP; delivered industrial grid price = DESNZ wholesale + fixed 2026 delivery adder",
                    "base_year": 2026,
                    "interpolation_rule": "Use listed annual DESNZ and NESO source values; polymer multipliers explicitly listed annually",
                    "extrapolation_rule": "None within 2026–2040; source files extend to 2050",
                    "technical_parameter_rule": "Canonical recovery yields, route coefficients and wind LCA held fixed except explicit annual grid-linked terms",
                    "scenario_interpretation": "Conditional futures, not probabilities or forecasts",
                })
    return pd.DataFrame(rows)


def summarise_routes(routes: pd.DataFrame, sites: pd.DataFrame) -> dict:
    routes = routes.copy()
    routes["tonnes_per_year"] = routes["tonnes_per_year"].astype(float)
    sums = routes.groupby("route").tonnes_per_year.sum()
    recycled = float(sum(v for k, v in sums.items() if k.startswith("mechanical_recycling")))
    by_polymer = {}
    for p, group in routes.groupby("polymer"):
        r = group.groupby("route").tonnes_per_year.sum().sort_values(ascending=False)
        by_polymer[p] = {
            "dominant_route": str(r.index[0]),
            "route_input_t_per_year": {str(k): round(float(v), 8) for k, v in r.items()},
        }
    low = sites.loc[sites.is_low_batch_location.astype(str).str.lower().isin(("true", "1"))]
    if len(low) != 1:
        raise ValueError(f"Expected one low-batch site, got {len(low)}")
    return {
        "recycled_input_t_per_year": recycled,
        "efw_input_t_per_year": float(sums.get(EFW, 0.0)),
        "landfill_input_t_per_year": float(sums.get("landfill_all", 0.0)),
        "low_batch_site": str(low.iloc[0].location),
        "route_by_polymer_json": json.dumps(by_polymer, sort_keys=True),
        "biomass_routes_by_site": "; ".join(
            f"{s.location}: {s.biomass_route}" for s in sites.itertuples(index=False)
        ),
        "biomass_t_per_year": float(sites.biomass_kg_per_year.sum()) / 1000.0,
        "biomass_useful_heat_gj_per_year": float(sites.biomass_useful_heat_mj_per_year.sum()) / 1000.0,
        **{f"{p}_dominant_route": by_polymer[p]["dominant_route"] for p in by_polymer},
    }


def existing_rows() -> list[dict]:
    central = pd.read_csv(OUTPUT / "annual_results.csv")
    central_routes = pd.read_csv(OUTPUT / "annual_decisions.csv")
    central_sites = pd.read_csv(OUTPUT / "annual_site_decisions.csv")
    private = pd.read_csv(OUTPUT / "publication_private_results.csv")
    private_routes = pd.read_csv(OUTPUT / "publication_private_routes.csv")
    private_sites = pd.read_csv(OUTPUT / "publication_private_sites.csv")
    grid = pd.read_csv(OUTPUT / "publication_grid_only_pairs.csv")
    grid_routes = pd.read_csv(OUTPUT / "publication_grid_only_routes.csv")
    grid_sites = pd.read_csv(OUTPUT / "publication_grid_only_sites.csv")
    rows = []
    for market in MARKETS:
        for year in range(2026, 2041):
            for objective, table, routes, sites in (
                ("policy_cost", central, central_routes, central_sites),
                ("cost", private, private_routes, private_sites),
            ):
                old = table.loc[(table.year == year) & (table.scenario == market)]
                if not (len(old) == 1 and 'optimal' in str(old.iloc[0].solver_status)):
                    raise AssertionError('Validation failed at run_transition_roadmap.py:124')
                rr = routes.loc[(routes.year == year) & (routes.scenario == market)]
                ss = sites.loc[(sites.year == year) & (sites.scenario == market)]
                rows.append({"scenario_id": scenario_id("parity_access", market),
                             "year": year, "cppa_case": "parity_access", "polymer_case": market,
                             "objective": objective, "solve_origin": "prior exact annual MILP solve",
                             "solver_status": old.iloc[0].solver_status,
                             **old.iloc[0].drop(labels=["year", "scenario", "solver_status"]).to_dict(),
                             **summarise_routes(rr, ss)})
            if market == "stable_market":
                old = grid.loc[(grid.year == year) & (grid.scenario == market)]
                if not (len(old) == 1 and 'optimal' in str(old.iloc[0].grid_only_solver_status)):
                    raise AssertionError('Validation failed at run_transition_roadmap.py:135')
                rr = grid_routes.loc[(grid_routes.year == year) & (grid_routes.scenario == market)]
                ss = grid_sites.loc[(grid_sites.year == year) & (grid_sites.scenario == market)]
                row = {
                    "scenario_id": scenario_id("grid_only_access", market),
                    "year": year, "cppa_case": "grid_only_access", "polymer_case": market,
                    "objective": "policy_cost", "solve_origin": "prior exact annual MILP solve",
                    "solver_status": old.iloc[0].grid_only_solver_status,
                    "cost_gbp2026_per_year": old.iloc[0].grid_only_cost_gbp2026_per_year,
                    "monetised_objective_gbp2026_per_year": old.iloc[0].grid_only_objective_gbp2026_per_year,
                    "gwp_kgco2e_per_year": old.iloc[0].grid_only_gwp_kgco2e_per_year,
                    "recovered_polymer_t_per_year": old.iloc[0].grid_only_recovered_polymer_t_per_year,
                    "decision_snapshot": old.iloc[0].grid_only_decision_snapshot,
                    "grid_kwh_per_year": float(ss.grid_kwh.sum()),
                    "wind_kwh_per_year": float(ss.wind_kwh.sum()),
                    "water_reused_m3_per_year": float(ss.water_reused_m3.sum()),
                    "biomass_gwp_kgco2e_per_year": float(old.iloc[0].get("grid_only_biomass_gwp_kgco2e_per_year", float("nan"))),
                    **summarise_routes(rr, ss),
                }
                # Other LCA indicators for this exact grid-only solution are
                # evaluated from its fixed decision vector in the canonical
                # annual model below; this avoids treating absent data as zero.
                rows.append(row)
    return rows


def save_raw(rows: list[dict], bau_rows: list[dict]):
    pd.DataFrame(rows).to_csv(OUTPUT / "annual_solution_results_raw.csv", index=False)
    pd.DataFrame(bau_rows).to_csv(OUTPUT / "annual_bau_results.csv", index=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    core, reporting = load_core(), load_reporting()
    base = core.load_model_data()
    baseline_model = core.build_linear_model(base)
    rf = pd.read_excel(LCA_FILE, sheet_name="route_factor_matrix")
    annual = source_inputs(base).sort_values("year")
    polymer = polymer_scenarios()
    settings = json.loads((HERE.parent / "parameters" / "lca_parameters.json").read_text())
    definition(annual, polymer).to_csv(OUTPUT / "scenario_definition.csv", index=False)
    if args.resume and (OUTPUT / "annual_solution_results_raw.csv").exists():
        rows = pd.read_csv(OUTPUT / "annual_solution_results_raw.csv").to_dict("records")
        bau_rows = (pd.read_csv(OUTPUT / "annual_bau_results.csv").to_dict("records")
                    if (OUTPUT / "annual_bau_results.csv").exists() else [])
    else:
        rows, bau_rows = existing_rows(), []
    # For every private-cost optimum, the unrestricted solve uses zero wind.
    # Removing an unused option leaves that feasible optimum in the restricted
    # set and cannot improve the minimum. It is therefore an exact grid-only
    # optimum for the identical annual coefficients, not an estimated result.
    known = {(str(x["scenario_id"]), int(x["year"]), str(x["objective"])) for x in rows}
    inherited = []
    for old in rows:
        if old["cppa_case"] != "parity_access" or old["objective"] != "cost":
            continue
        if abs(float(old["wind_kwh_per_year"])) > 1e-7:
            raise AssertionError("Private optimum uses cPPA; grid-only cannot inherit it")
        sid = scenario_id("grid_only_access", str(old["polymer_case"]))
        key = (sid, int(old["year"]), "cost")
        if key not in known:
            inherited.append({**old, "scenario_id": sid, "cppa_case": "grid_only_access",
                              "solve_origin": "exact optimum certified: unrestricted private solution uses zero wind"})
            known.add(key)
    rows.extend(inherited)
    completed = {(str(x["scenario_id"]), int(x["year"]), str(x["objective"])) for x in rows}
    bau_completed = {int(x["year"]) for x in bau_rows}
    print(f"Reusing {len(completed)} exact prior solutions; {len(bau_completed)} BAU years", flush=True)
    for a in annual.itertuples(index=False):
        year = int(a.year)
        for market in MARKETS:
            data, _ = year_data(base, a, polymer.loc[(year, market)], settings, year, market)
            if market == "stable_market" and year not in bau_completed:
                bau_model = core.build_linear_model(data)
                bau = core.evaluate_bau(bau_model)
                values, routes, sites, _ = case_outputs(core, reporting, bau_model, bau, baseline_model, rf)
                bau_rows.append({"year": year, "benchmark": "fixed physical BAU, annual exogenous coefficients",
                                 **values, **summarise_routes(routes, sites)})
                bau_completed.add(year)
                save_raw(rows, bau_rows)
            grid_data = copy.deepcopy(data)
            for site in grid_data.sites:
                grid_data.electricity_available[site, "wind"] = 0
            for objective in OBJECTIVES:
                sid = scenario_id("grid_only_access", market)
                key = (sid, year, objective)
                if key in completed:
                    continue
                model = core.build_linear_model(grid_data)
                solve = core.solve_model(model, f"ROADMAP_{sid}_{objective}_{year}", objective)
                if not solve.success:
                    save_raw(rows, bau_rows)
                    raise RuntimeError((key, solve.message))
                values, routes, sites, _ = case_outputs(core, reporting, model, solve, baseline_model, rf)
                rows.append({"scenario_id": sid, "year": year,
                             "cppa_case": "grid_only_access", "polymer_case": market,
                             "objective": objective, "solve_origin": "new exact annual MILP solve",
                             "solver_status": solve.message, **values, **summarise_routes(routes, sites)})
                completed.add(key)
                save_raw(rows, bau_rows)
                print(f"{key}: recovered {values['recovered_polymer_t_per_year']:.3f} t", flush=True)
    if len(completed) != 180 or len(bau_completed) != 15:
        raise AssertionError((len(completed), len(bau_completed)))
    frame = pd.DataFrame(rows)
    bau = pd.DataFrame(bau_rows).set_index("year")
    # Complete the inherited stable/grid-only paired row by reconstructing
    # its KPI vector from the freshly solved identical annual configuration.
    # The paired result stores route/site summaries but not a decision vector;
    # re-solve below if its extra LCIA columns remain missing.
    missing = frame[list(KPI_COLS) + ["biomass_gwp_kgco2e_per_year"]].isna().any(axis=1)
    if missing.any():
        for i in frame.index[missing]:
            r = frame.loc[i]
            a = annual.loc[annual.year.eq(int(r.year))].iloc[0]
            data, _ = year_data(base, a, polymer.loc[(int(r.year), r.polymer_case)], settings,
                                int(r.year), r.polymer_case)
            for site in data.sites:
                data.electricity_available[site, "wind"] = 0
            model = core.build_linear_model(data)
            solve = core.solve_model(model, f"ROADMAP_COMPLETE_{r.scenario_id}_{r.objective}_{int(r.year)}", r.objective)
            if not solve.success:
                raise RuntimeError(solve.message)
            values, routes, sites, _ = case_outputs(core, reporting, model, solve, baseline_model, rf)
            for key, value in values.items():
                frame.at[i, key] = value
            frame.at[i, "solve_origin"] = "paired prior solution verified by new exact annual MILP solve"
    for k in KPI_COLS:
        frame[f"bau_{k}"] = frame.year.map(bau[k])
        frame[f"vs_bau_{k}_absolute"] = frame[k] - frame[f"bau_{k}"]
        frame[f"vs_bau_{k}_percent"] = 100 * (frame[k] / frame[f"bau_{k}"] - 1)
    # Same-year private optimum is the correct comparator for policy solutions.
    private = frame.loc[frame.objective.eq("cost")].set_index(["scenario_id", "year"])
    for k in ("cost_gbp2026_per_year", "gwp_kgco2e_per_year", "recovered_polymer_t_per_year"):
        frame[f"private_optimum_{k}"] = [private.loc[(r.scenario_id, r.year), k]
                                                for r in frame.itertuples(index=False)]
        frame[f"vs_private_optimum_{k}_absolute"] = frame[k] - frame[f"private_optimum_{k}"]
    frame["electricity_wind_share"] = frame.wind_kwh_per_year / (frame.wind_kwh_per_year + frame.grid_kwh_per_year)
    frame["electricity_choice"] = frame.electricity_wind_share.map(
        lambda x: "cPPA" if x > .999 else ("grid" if x < .001 else "mixed"))
    frame = frame.merge(pd.read_csv(OUTPUT / "scenario_definition.csv"), on=["scenario_id", "year", "cppa_case", "polymer_case"], validate="many_to_one")
    frame.sort_values(["cppa_case", "polymer_case", "year", "objective"]).to_csv(
        OUTPUT / "annual_solution_results.csv", index=False)
    print(f"Saved {len(frame)} scenario/year/objective solutions and {len(bau)} annual BAU benchmarks", flush=True)


if __name__ == "__main__":
    main()
