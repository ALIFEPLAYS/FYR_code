"""Independent audit of transition output dimensions, units and central assumptions."""

from __future__ import annotations
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
O = HERE / "outputs"


def main() -> None:
    annual_all = pd.read_csv(O / "annual_inputs.csv").sort_values("year")
    annual = annual_all.loc[annual_all.year.between(2026, 2040)].copy()
    results = pd.read_csv(O / "annual_results.csv")
    diagnostics = pd.read_csv(O / "diagnostic_counterfactuals.csv")
    margins = pd.read_csv(O / "recycling_margin_summary.csv")
    audit = pd.read_csv(O / "parameter_overrides.csv")
    identity = pd.read_csv(O / "baseline_identity_check.csv")
    years = set(range(2026, 2041))
    cases = {"weak_market", "stable_market", "supported_demand"}
    if not (annual_all.year.is_unique):
        raise AssertionError('Validation failed at validate_results.py:23')
    anchor = annual_all.loc[annual_all.year.eq(2026)].iloc[0]
    if not (np.isclose(anchor.grid_gwp_kgco2e_per_kwh, anchor.canonical_grid_gwp_kgco2e_per_kwh, atol=1e-10)):
        raise AssertionError('Validation failed at validate_results.py:25')
    if not (np.isclose(anchor.neso_generation_ratio_to_2026, 1.0, atol=1e-12)):
        raise AssertionError('Validation failed at validate_results.py:27')
    if not (np.allclose(annual_all.grid_gwp_kgco2e_per_kwh, (anchor.canonical_grid_gwp_kgco2e_per_kwh - anchor.voltage_bridge_kgco2e_per_kwh) * annual_all.neso_generation_ratio_to_2026 + annual_all.voltage_bridge_kgco2e_per_kwh, atol=1e-10)):
        raise AssertionError('Validation failed at validate_results.py:28')
    if not (np.allclose(annual_all.raw_mapped_grid_gwp_kgco2e_per_kwh, annual_all.domestic_generation_gwp_kgco2e_per_kwh + annual_all.voltage_bridge_kgco2e_per_kwh, atol=1e-10)):
        raise AssertionError('Validation failed at validate_results.py:33')
    if not (set(annual.year) == years and len(annual) == 15):
        raise AssertionError('Validation failed at validate_results.py:36')
    if not (set(zip(results.year, results.scenario)) == {(y, c) for y in years for c in cases}):
        raise AssertionError('Validation failed at validate_results.py:37')
    if not (len(results) == 45 and results.solver_status.str.contains('optimal').all()):
        raise AssertionError('Validation failed at validate_results.py:38')
    if not (set(zip(diagnostics.year, diagnostics.diagnostic)) == {(y, c) for y in years for c in ('grid_factor_held_at_2026', 'private_cost_objective')}):
        raise AssertionError('Validation failed at validate_results.py:39')
    if not (len(diagnostics) == 30):
        raise AssertionError('Validation failed at validate_results.py:42')
    if not (identity['pass'].astype(str).str.lower().eq('true').all()):
        raise AssertionError('Validation failed at validate_results.py:43')
    if not (np.allclose(annual.cppa_price_gbp2026_per_mwh, annual.grid_price_gbp2026_per_mwh)):
        raise AssertionError('Validation failed at validate_results.py:44')
    if not (np.allclose(annual.cppa_minus_grid_gbp2026_per_mwh, 0)):
        raise AssertionError('Validation failed at validate_results.py:45')
    carbon = annual.carbon_value_gbp2026_per_tco2e.iloc[0]
    if not (np.allclose(annual.carbon_value_gbp2026_per_tco2e, carbon)):
        raise AssertionError('Validation failed at validate_results.py:47')
    expected_premium = carbon * (annual.grid_gwp_kgco2e_per_kwh -
                                 annual.canonical_wind_gwp_kgco2e_per_kwh)
    if not (np.allclose(annual.cppa_break_even_premium_gbp2026_per_mwh, expected_premium)):
        raise AssertionError('Validation failed at validate_results.py:50')
    if not ((expected_premium > 0).all()):
        raise AssertionError('Validation failed at validate_results.py:51')
    if not (np.allclose(results.monetised_objective_gbp2026_per_year, results.cost_gbp2026_per_year + carbon * results.gwp_kgco2e_per_year / 1000, atol=0.01)):
        raise AssertionError('Validation failed at validate_results.py:52')
    stable = results[results.scenario.eq("stable_market")].sort_values("year")
    frozen = diagnostics[diagnostics.diagnostic.eq("grid_factor_held_at_2026")].sort_values("year")
    if not (np.isclose(stable.iloc[0].gwp_kgco2e_per_year, frozen.iloc[0].gwp_kgco2e_per_year, atol=1e-05)):
        raise AssertionError('Validation failed at validate_results.py:57')
    if not (len(margins) == 90):
        raise AssertionError('Validation failed at validate_results.py:59')
    if not (set(margins.margin_type) == {'recycling_private_margin', 'recycling_policy_margin'}):
        raise AssertionError('Validation failed at validate_results.py:60')
    if not (set(audit.parameter) <= {'electricity_cost_gbp_per_kwh', 'electricity_gwp_kg_per_kwh', 'transport_gwp_kg_per_km', 'autoclave_cost_gbp_per_t', 'plastic_gwp_kg_per_kg', 'recovered_value_gbp_per_t'}):
        raise AssertionError('Validation failed at validate_results.py:61')
    if not (not audit.loc[audit.parameter.eq('electricity_cost_gbp_per_kwh') & audit.key.eq('wind'), 'source_or_reason'].str.contains('0.90').any()):
        raise AssertionError('Validation failed at validate_results.py:66')
    # These two archived diagnostics are checked when retained, but a fresh
    # production run does not need to recreate historical exploratory files.
    switch_file = O / "electricity_switch_test.csv"
    if switch_file.exists():
        switch = pd.read_csv(switch_file).sort_values("offset_from_threshold_gbp2026_per_mwh")
        if not (len(switch) == 2):
            raise AssertionError('Validation failed at validate_results.py:73')
        if not (switch.selected_electricity.tolist() == ['cPPA', 'grid']):
            raise AssertionError('Validation failed at validate_results.py:74')
        if not (np.allclose(switch.threshold_gbp2026_per_mwh, annual.loc[annual.year.eq(2040), 'cppa_switching_price_gbp2026_per_mwh'].iloc[0])):
            raise AssertionError('Validation failed at validate_results.py:75')
    recycling_grid_file = O / "recycling_grid_factor_effect.csv"
    if recycling_grid_file.exists():
        recycling_grid = pd.read_csv(recycling_grid_file)
        if not (len(recycling_grid) == 30):
            raise AssertionError('Validation failed at validate_results.py:80')
        if not (np.allclose(recycling_grid.loc[recycling_grid.margin_type.eq('recycling_private_margin'), 'grid_factor_effect_gbp2026_per_t'], 0, atol=1e-09)):
            raise AssertionError('Validation failed at validate_results.py:81')
    pairs = pd.read_csv(O / "publication_grid_only_pairs.csv")
    private = pd.read_csv(O / "publication_private_results.csv")
    decisions = pd.read_csv(O / "publication_decision_summary.csv")
    private_routes = pd.read_csv(O / "publication_private_routes.csv")
    private_sites = pd.read_csv(O / "publication_private_sites.csv")
    grid_routes = pd.read_csv(O / "publication_grid_only_routes.csv")
    grid_sites = pd.read_csv(O / "publication_grid_only_sites.csv")
    efw = pd.read_csv(O / "publication_efw_pathway.csv")
    if not (len(pairs) == 15 and set(pairs.year) == years):
        raise AssertionError('Validation failed at validate_results.py:91')
    if not (pairs.grid_only_solver_status.str.contains('optimal').all()):
        raise AssertionError('Validation failed at validate_results.py:92')
    if not (pairs.cppa_available_solver_status.str.contains('optimal').all()):
        raise AssertionError('Validation failed at validate_results.py:93')
    if not (np.allclose(pairs.private_cost_of_cppa_access_gbp2026_per_year, 0, atol=0.01)):
        raise AssertionError('Validation failed at validate_results.py:94')
    if not ((pairs.gwp_avoided_by_cppa_access_kgco2e_per_year > 0).all()):
        raise AssertionError('Validation failed at validate_results.py:95')
    if not ((pairs.objective_advantage_of_cppa_access_gbp2026_per_year > 0).all()):
        raise AssertionError('Validation failed at validate_results.py:96')
    if not (np.allclose(pairs.objective_advantage_of_cppa_access_gbp2026_per_year, carbon * pairs.gwp_avoided_by_cppa_access_kgco2e_per_year / 1000, atol=0.01)):
        raise AssertionError('Validation failed at validate_results.py:97')
    if not (len(private) == 45 and private.solver_status.str.contains('optimal').all()):
        raise AssertionError('Validation failed at validate_results.py:99')
    if not (set(zip(private.year, private.scenario)) == {(y, c) for y in years for c in cases}):
        raise AssertionError('Validation failed at validate_results.py:100')
    if not (len(decisions) == 60):
        raise AssertionError('Validation failed at validate_results.py:101')
    if not (set(zip(private_routes.year, private_routes.scenario)) == {(y, c) for y in years for c in cases}):
        raise AssertionError('Validation failed at validate_results.py:102')
    if not (set(zip(private_sites.year, private_sites.scenario)) == {(y, c) for y in years for c in cases}):
        raise AssertionError('Validation failed at validate_results.py:103')
    if not (set(grid_routes.year) == years and set(grid_sites.year) == years):
        raise AssertionError('Validation failed at validate_results.py:104')
    central_routes = pd.read_csv(O / "annual_decisions.csv").loc[
        lambda x: x.scenario.eq("stable_market")]
    keys = ["year","site","polymer","route","transport_mode"]
    route_match = central_routes[keys+["tonnes_per_year"]].merge(
        grid_routes[keys+["tonnes_per_year"]],on=keys,how="outer",
        suffixes=("_access","_grid_only"),validate="one_to_one")
    if not (np.allclose(route_match.tonnes_per_year_access.fillna(0), route_match.tonnes_per_year_grid_only.fillna(0), atol=1e-06)):
        raise AssertionError('Validation failed at validate_results.py:111')
    rec = private_routes.loc[private_routes.route.str.startswith("mechanical_recycling")].groupby(
        ["year","scenario"]).tonnes_per_year.sum().reset_index(name="recycled_input")
    private_decisions = decisions.loc[decisions.comparison.eq("private_cost")]
    checked = private_decisions.merge(rec,on=["year","scenario"],how="left",validate="one_to_one")
    if not (np.allclose(checked.recycled_input.fillna(0), checked.recycled_input_t_per_year, atol=1e-06)):
        raise AssertionError('Validation failed at validate_results.py:117')
    if not ((decisions.loc[decisions.comparison.eq('grid_only_policy_cost'), 'wind_kwh_per_year'].abs() < 1e-06).all()):
        raise AssertionError('Validation failed at validate_results.py:118')
    comparison = results.merge(private, on=["year","scenario"], suffixes=("_policy","_private"),
                               validate="one_to_one")
    if not ((comparison.cost_gbp2026_per_year_private <= comparison.cost_gbp2026_per_year_policy + 0.01).all()):
        raise AssertionError('Validation failed at validate_results.py:122')
    if not ((comparison.monetised_objective_gbp2026_per_year_policy <= comparison.monetised_objective_gbp2026_per_year_private + 0.01).all()):
        raise AssertionError('Validation failed at validate_results.py:124')
    if not (len(efw) == 15 and set(efw.year) == years):
        raise AssertionError('Validation failed at validate_results.py:126')
    if not (np.allclose(efw.net_efw_gwp_kgco2e_per_kg, efw.gross_before_energy_credits_kgco2e_per_kg - efw.avoided_electricity_gwp_kgco2e_per_kg - efw.avoided_heat_gwp_kgco2e_per_kg)):
        raise AssertionError('Validation failed at validate_results.py:127')
    if not (np.allclose(efw.gross_before_energy_credits_kgco2e_per_kg, efw.gross_before_energy_credits_kgco2e_per_kg.iloc[0])):
        raise AssertionError('Validation failed at validate_results.py:131')
    print(f"PASS: {len(results)} central solves, {len(diagnostics)} controlled diagnostics, "
          f"{len(pairs)} grid-only pairs, {len(private)} private-cost solves; "
          "2026 identity, parity, objective and EfW checks")


if __name__ == "__main__":
    main()
