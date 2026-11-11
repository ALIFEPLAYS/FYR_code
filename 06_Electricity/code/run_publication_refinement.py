"""Matched annual counterfactuals using the existing canonical single-period MILP.

This adds no equations: each comparison starts from the same annual ModelData,
then changes only wind availability or the objective passed to solve_model.
"""

from __future__ import annotations

import copy
import argparse
import json
import numpy as np
import pandas as pd

from run_transition import (HERE, LCA_FILE, OUTPUT, EFW, case_outputs,
                            load_core, load_reporting, polymer_scenarios,
                            source_inputs, year_data)


def decision_row(year, scenario, comparison, values, routes, sites):
    recycled = routes.loc[routes.route.str.startswith("mechanical_recycling"), "tonnes_per_year"].sum()
    efw = routes.loc[routes.route.eq(EFW), "tonnes_per_year"].sum()
    landfill = routes.loc[routes.route.eq("landfill_all"), "tonnes_per_year"].sum()
    return {
        "year": year, "scenario": scenario, "comparison": comparison,
        "selected_electricity": "cPPA" if values["wind_kwh_per_year"] > 1 else "grid",
        "wind_kwh_per_year": values["wind_kwh_per_year"],
        "grid_kwh_per_year": values["grid_kwh_per_year"],
        "recycled_input_t_per_year": float(recycled),
        "efw_input_t_per_year": float(efw),
        "landfill_input_t_per_year": float(landfill),
        "recovered_polymer_t_per_year": values["recovered_polymer_t_per_year"],
        "water_reused_m3_per_year": values["water_reused_m3_per_year"],
        "bev_journeys_per_year": values["bev_journeys_per_year"],
        "diesel_journeys_per_year": values["diesel_journeys_per_year"],
        "decision_snapshot": values["decision_snapshot"],
    }


def efw_pathway_table(base, annual, settings, scenarios):
    """Use the exact annual model route coefficients, with workbook decomposition."""
    rf = pd.read_excel(LCA_FILE, sheet_name="route_factor_matrix")
    efw = rf.loc[(rf.optimisation_flow == "sut_plastic__LDPE") &
                 (rf.pathway == EFW)].iloc[0]
    export = float(settings["plastics"]["efw_electricity_kwh_per_kg"])
    heat = -float(efw["gwp__efw_heat_credit"])
    rows = []
    for row in annual.itertuples(index=False):
        year = int(row.year)
        data, _ = year_data(base, row, scenarios.loc[(year, "stable_market")],
                            settings, year, "stable_market")
        credit_elec = export * float(row.grid_gwp_kgco2e_per_kwh)
        net = data.plastic_gwp_kg_per_kg["LDPE", EFW]
        rows.append({
            "year": year, "polymer": "LDPE", "electricity_export_kwh_per_kg": export,
            "avoided_electricity_gwp_kgco2e_per_kg": credit_elec,
            "avoided_heat_gwp_kgco2e_per_kg": heat,
            "gross_before_energy_credits_kgco2e_per_kg": net + credit_elec + heat,
            "net_efw_gwp_kgco2e_per_kg": net,
            "net_landfill_gwp_kgco2e_per_kg": data.plastic_gwp_kg_per_kg["LDPE", "landfill_all"],
            "efw_minus_landfill_gwp_kgco2e_per_kg": net - data.plastic_gwp_kg_per_kg["LDPE", "landfill_all"],
            "heat_credit_assumption": "Fixed canonical useful-heat displacement coefficient",
            "lca_source": "LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx route_factor_matrix; annual grid factor from NESO FES2025 ES1",
        })
    result = pd.DataFrame(rows)
    if not (np.allclose(result.gross_before_energy_credits_kgco2e_per_kg, result.gross_before_energy_credits_kgco2e_per_kg.iloc[0])):
        raise AssertionError('Validation failed at run_publication_refinement.py:66')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--resume', action='store_true',
                        help='Continue saved same-input publication solves after an interrupted solver run')
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    core, reporting = load_core(), load_reporting()
    base = core.load_model_data()
    baseline_model = core.build_linear_model(base)
    rf = pd.read_excel(LCA_FILE, sheet_name="route_factor_matrix")
    annual = source_inputs(base).sort_values("year")
    scenarios = polymer_scenarios()
    settings = json.loads((HERE.parent / "parameters" / "lca_parameters.json").read_text())
    central = pd.read_csv(OUTPUT / "annual_results.csv")
    if not (len(central) == 45 and central.solver_status.str.contains('optimal').all()):
        raise AssertionError('Validation failed at run_publication_refinement.py:85')
    if not (set(zip(central.year, central.scenario)) == {(y, s) for y in range(2026, 2041) for s in ('weak_market', 'stable_market', 'supported_demand')}):
        raise AssertionError('Validation failed at run_publication_refinement.py:86')
    pairs, private, decisions, grid_route_tables = [], [], [], []
    private_route_tables, private_site_tables, grid_site_tables = [], [], []
    if args.resume:
        for name, target in [
            ('publication_grid_only_pairs.csv',pairs),
            ('publication_private_results.csv',private),
            ('publication_decision_summary.csv',decisions)]:
            if (OUTPUT/name).exists():
                target.extend(pd.read_csv(OUTPUT/name).to_dict('records'))
        for name, target in [
            ('publication_grid_only_routes.csv',grid_route_tables),
            ('publication_grid_only_sites.csv',grid_site_tables),
            ('publication_private_routes.csv',private_route_tables),
            ('publication_private_sites.csv',private_site_tables)]:
            if (OUTPUT/name).exists():
                target.append(pd.read_csv(OUTPUT/name))
    completed_grid = {int(item['year']) for item in pairs}
    completed_private = {(int(item['year']),str(item['scenario'])) for item in private}
    for row in annual.itertuples(index=False):
        year = int(row.year)
        for scenario in ("weak_market", "stable_market", "supported_demand"):
            data, _ = year_data(base, row, scenarios.loc[(year, scenario)],
                                settings, year, scenario)
            if scenario == "stable_market" and year not in completed_grid:
                grid_data = copy.deepcopy(data)
                for site in grid_data.sites:
                    grid_data.electricity_available[site, "wind"] = 0
                # Availability is the only data change in this paired comparison.
                for name, value in vars(data).items():
                    if name != "electricity_available":
                        other = getattr(grid_data, name)
                        if isinstance(value, pd.DataFrame):
                            pd.testing.assert_frame_equal(value, other)
                        else:
                            if not (other == value):
                                raise AssertionError('Validation failed at run_publication_refinement.py:123')
                grid_model = core.build_linear_model(grid_data)
                grid_solve = core.solve_model(grid_model, f"PUBLICATION_GRID_ONLY_{year}", "policy_cost")
                if not grid_solve.success:
                    raise RuntimeError((year, "grid-only", grid_solve.message))
                grid_values, grid_routes, grid_sites, _ = case_outputs(
                    core, reporting, grid_model, grid_solve, baseline_model, rf)
                c = central.loc[(central.year == year) &
                                (central.scenario == scenario)].iloc[0]
                row_pair = {"year": year, "scenario": scenario,
                            "grid_only_solver_status": grid_solve.message,
                            "cppa_available_solver_status": c.solver_status,
                            "grid_only_cost_gbp2026_per_year": grid_values["cost_gbp2026_per_year"],
                            "cppa_available_cost_gbp2026_per_year": c.cost_gbp2026_per_year,
                            "private_cost_of_cppa_access_gbp2026_per_year": c.cost_gbp2026_per_year-grid_values["cost_gbp2026_per_year"],
                            "grid_only_gwp_kgco2e_per_year": grid_values["gwp_kgco2e_per_year"],
                            "cppa_available_gwp_kgco2e_per_year": c.gwp_kgco2e_per_year,
                            "gwp_avoided_by_cppa_access_kgco2e_per_year": grid_values["gwp_kgco2e_per_year"]-c.gwp_kgco2e_per_year,
                            "grid_only_objective_gbp2026_per_year": grid_values["monetised_objective_gbp2026_per_year"],
                            "cppa_available_objective_gbp2026_per_year": c.monetised_objective_gbp2026_per_year,
                            "objective_advantage_of_cppa_access_gbp2026_per_year": grid_values["monetised_objective_gbp2026_per_year"]-c.monetised_objective_gbp2026_per_year,
                            "grid_only_recovered_polymer_t_per_year": grid_values["recovered_polymer_t_per_year"],
                            "cppa_available_recovered_polymer_t_per_year": c.recovered_polymer_t_per_year,
                            "grid_only_decision_snapshot": grid_values["decision_snapshot"],
                            "cppa_available_decision_snapshot": c.decision_snapshot}
                pairs.append(row_pair)
                decisions.append(decision_row(year, scenario, "grid_only_policy_cost",
                                              grid_values, grid_routes, grid_sites))
                # Keep site/polymer decisions, rather than only a compact label.
                grid_routes.insert(0, "scenario", scenario)
                grid_routes.insert(0, "year", year)
                grid_route_tables.append(grid_routes)
                grid_sites.insert(0, "scenario", scenario)
                grid_sites.insert(0, "year", year)
                grid_site_tables.append(grid_sites)
            if (year,scenario) in completed_private:
                continue
            model = core.build_linear_model(data)
            solved = core.solve_model(model, f"PUBLICATION_PRIVATE_{scenario}_{year}", "cost")
            if not solved.success:
                raise RuntimeError((year, scenario, "private", solved.message))
            values, routes, sites, _ = case_outputs(core, reporting, model, solved,
                                                     baseline_model, rf)
            private.append({"year": year, "scenario": scenario,
                            "solver_status": solved.message, **values})
            decisions.append(decision_row(year, scenario, "private_cost",
                                          values, routes, sites))
            routes.insert(0, "scenario", scenario)
            routes.insert(0, "year", year)
            private_route_tables.append(routes)
            sites.insert(0, "scenario", scenario)
            sites.insert(0, "year", year)
            private_site_tables.append(sites)
            print(f"{year} {scenario}: private recovered {values['recovered_polymer_t_per_year']:.1f} t", flush=True)
        pd.DataFrame(pairs).to_csv(OUTPUT / "publication_grid_only_pairs.csv", index=False)
        pd.DataFrame(private).to_csv(OUTPUT / "publication_private_results.csv", index=False)
        pd.DataFrame(decisions).to_csv(OUTPUT / "publication_decision_summary.csv", index=False)
        pd.concat(grid_route_tables, ignore_index=True).to_csv(
            OUTPUT / "publication_grid_only_routes.csv", index=False)
        pd.concat(grid_site_tables, ignore_index=True).to_csv(
            OUTPUT / "publication_grid_only_sites.csv", index=False)
        pd.concat(private_route_tables, ignore_index=True).to_csv(
            OUTPUT / "publication_private_routes.csv", index=False)
        pd.concat(private_site_tables, ignore_index=True).to_csv(
            OUTPUT / "publication_private_sites.csv", index=False)
    efw_pathway_table(base, annual, settings, scenarios).to_csv(
        OUTPUT / "publication_efw_pathway.csv", index=False)


if __name__ == "__main__":
    main()
