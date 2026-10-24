"""Data integrity and objective checks for prospective annual results."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--module", type=Path, default=Path(__file__).resolve().parents[1])
    a = parser.parse_args()
    out = a.module / "outputs"
    scenarios = pd.read_csv(out / "scenario_definition.csv")
    results = pd.read_csv(out / "annual_solution_results.csv")
    bau = pd.read_csv(out / "annual_bau_results.csv")
    if not (len(scenarios) == 90 and len(results) == 180 and (len(bau) == 15)):
        raise AssertionError('Validation failed at validate_roadmap.py:21')
    if not (not scenarios.duplicated(['scenario_id', 'year']).any()):
        raise AssertionError('Validation failed at validate_roadmap.py:22')
    if not (not results.duplicated(['scenario_id', 'year', 'objective']).any()):
        raise AssertionError('Validation failed at validate_roadmap.py:23')
    if not (set(results.objective) == {'cost', 'policy_cost'}):
        raise AssertionError('Validation failed at validate_roadmap.py:24')
    if not (set(results.year) == set(range(2026, 2041))):
        raise AssertionError('Validation failed at validate_roadmap.py:25')
    if not (set(zip(results.scenario_id, results.year)) == set(zip(scenarios.scenario_id, scenarios.year))):
        raise AssertionError('Validation failed at validate_roadmap.py:26')
    if not (results.solver_status.str.contains('optimal').all()):
        raise AssertionError('Validation failed at validate_roadmap.py:27')
    if not (not results[['cost_gbp2026_per_year', 'gwp_kgco2e_per_year', 'fossil_resource_use_kg_oil_eq_per_year', 'water_scarcity_m3_world_eq_per_year', 'freshwater_withdrawal_m3_per_year', 'human_health_daly_per_year']].isna().any().any()):
        raise AssertionError('Validation failed at validate_roadmap.py:28')
    objective = (results.cost_gbp2026_per_year +
                 results.carbon_value_gbp2026_per_tco2e * results.gwp_kgco2e_per_year / 1000)
    if not (np.allclose(objective, results.monetised_objective_gbp2026_per_year, atol=0.0001)):
        raise AssertionError('Validation failed at validate_roadmap.py:35')
    private = results[results.objective.eq("cost")].set_index(["scenario_id", "year"])
    policy = results[results.objective.eq("policy_cost")].set_index(["scenario_id", "year"])
    if not ((policy.cost_gbp2026_per_year >= private.cost_gbp2026_per_year - 0.0001).all()):
        raise AssertionError('Validation failed at validate_roadmap.py:38')
    if not ((policy.monetised_objective_gbp2026_per_year <= private.monetised_objective_gbp2026_per_year + 0.0001).all()):
        raise AssertionError('Validation failed at validate_roadmap.py:39')
    for year, group in results.groupby("year"):
        b = bau.loc[bau.year.eq(year)].iloc[0]
        for key in ("cost_gbp2026_per_year", "gwp_kgco2e_per_year",
                    "fossil_resource_use_kg_oil_eq_per_year",
                    "water_scarcity_m3_world_eq_per_year",
                    "freshwater_withdrawal_m3_per_year", "human_health_daly_per_year"):
            if not (np.allclose(group[f'bau_{key}'], b[key], atol=1e-05)):
                raise AssertionError('Validation failed at validate_roadmap.py:47')
    # Audit the exact-optimum reuse theorem: every inherited restricted private
    # row agrees with an unrestricted private optimum that uses zero wind.
    for (market, year), g in results[results.objective.eq("cost")].groupby(["polymer_case", "year"]):
        if not (len(g) == 2):
            raise AssertionError('Validation failed at validate_roadmap.py:51')
        parity = g[g.cppa_case.eq("parity_access")].iloc[0]
        grid = g[g.cppa_case.eq("grid_only_access")].iloc[0]
        if not (abs(parity.wind_kwh_per_year) < 1e-06):
            raise AssertionError('Validation failed at validate_roadmap.py:54')
        for k in ("cost_gbp2026_per_year", "gwp_kgco2e_per_year",
                  "recovered_polymer_t_per_year", "recycled_input_t_per_year"):
            if not (abs(parity[k] - grid[k]) < 0.0001):
                raise AssertionError('Validation failed at validate_roadmap.py:57')
    if not ((results.loc[results.cppa_case.eq('grid_only_access'), 'wind_kwh_per_year'].abs() < 1e-06).all()):
        raise AssertionError('Validation failed at validate_roadmap.py:58')
    for row in results.itertuples(index=False):
        by_polymer = json.loads(row.route_by_polymer_json)
        mass = sum(sum(routes["route_input_t_per_year"].values()) for routes in by_polymer.values())
        total = row.recycled_input_t_per_year + row.efw_input_t_per_year + row.landfill_input_t_per_year
        if not (abs(mass - total) < 0.0001):
            raise AssertionError('Validation failed at validate_roadmap.py:63')
        if not (abs(row.electricity_wind_share - row.wind_kwh_per_year / (row.wind_kwh_per_year + row.grid_kwh_per_year)) < 1e-09):
            raise AssertionError('Validation failed at validate_roadmap.py:64')
    print("PASS: 90 scenario-years, 180 optima, 15 BAU years; objective, dominance, exact-reuse and route-mass checks")


if __name__ == "__main__":
    main()
