"""Independent 2026-2040 snapshots of the canonical IS MILP."""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import math
import os
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

from source_data import YEARS, desnz_wholesale, neso_generation

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
OUTPUT = HERE / "outputs"
INPUT = HERE / "input_data"
LCA_FILE = ROOT / "02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx"
EFW = "incineration_efw_heat_electricity"
BEV = "battery_electric_articulated_hgv"
WHITELIST = {
    "electricity_cost_gbp_per_kwh", "electricity_gwp_kg_per_kwh",
    "transport_gwp_kg_per_km", "autoclave_cost_gbp_per_t",
    "plastic_gwp_kg_per_kg", "recovered_value_gbp_per_t",
}


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_core():
    if not LCA_FILE.exists():
        raise FileNotFoundError(f"Current canonical Brightway workbook missing: {LCA_FILE}")
    os.environ["IS_LCA_ROUTE_FACTOR_FILE"] = str(LCA_FILE)
    core = load_module(ROOT / "03_Sequential_Modelling/Industrial_Symbiosis" / "code" / "run_master_MILP.py", "transition_core")
    # Redirect the canonical solver's diagnostic files into this standalone module.
    core.RESULT_DIR = OUTPUT
    core.GAMS_LOG_DIR = OUTPUT / "gams_logs"
    core.GAMS_WORK_DIR = OUTPUT / "gams_work"
    core.GAMS_SOLVE_REPORT = OUTPUT / "gams_solve_report.csv"
    core.GAMS_PREFLIGHT_LOG = core.GAMS_LOG_DIR / "0000_gams_preflight.log"
    core.GAMS_TEE = False
    core.GAMS_LOG_DIR.mkdir(parents=True, exist_ok=True)
    return core


def load_reporting():
    return load_module(ROOT / "03_Sequential_Modelling/Industrial_Symbiosis" / "code" / "routing_comparison.py", "transition_reporting")


def source_inputs(canonical_data):
    wholesale = desnz_wholesale(INPUT / "Annex_M_assumptions_growth_price.ods")
    config = json.loads((ROOT / "05_Joint_MILP/electricity_scenarios/electricity_decarb_scenario_config.json").read_text())
    pathway = str(config["neso_fes_pathway"])
    neso = neso_generation(INPUT / "fes2025_es1_v006.csv", pathway)
    factors = pd.read_csv(OUTPUT / "technology_lca_factors.csv")
    bridge = pd.read_csv(OUTPUT / "grid_voltage_bridge.csv").iloc[0]
    keyed = factors.set_index(["neso_type", "neso_subtype"])
    neso["gwp_kgco2e_per_kwh"] = [
        float(keyed.loc[(row.Type, row.SubType), "gwp_kgco2e_per_kwh"])
        for row in neso.itertuples(index=False)
    ]
    neso["weighted_gwp"] = neso["share"] * neso["gwp_kgco2e_per_kwh"]
    annual = neso.groupby("year", as_index=False).agg(
        domestic_generation_twh=("generation_twh", "sum"),
        domestic_generation_gwp_kgco2e_per_kwh=("weighted_gwp", "sum"),
    )
    annual = annual.merge(wholesale, on="year", validate="one_to_one")
    # The mapped NESO mix is a domestic-generation proxy, whereas the canonical
    # coefficient is an ecoinvent GB medium-voltage consumption market. Use the
    # former only for its relative annual change, anchored to the latter in 2026.
    # Keep the canonical high-to-medium-voltage increment additive and fixed.
    raw_2026 = float(annual.loc[annual.year.eq(2026),
                                "domestic_generation_gwp_kgco2e_per_kwh"].iloc[0])
    if not math.isfinite(raw_2026) or raw_2026 <= 0:
        raise ValueError("NESO 2026 domestic-generation GWP must be positive")
    high = float(bridge["high_voltage_production_mix_kgco2e_per_kwh"])
    medium = float(bridge["medium_voltage_market_kgco2e_per_kwh"])
    voltage = float(bridge["voltage_bridge_kgco2e_per_kwh"])
    canonical = float(canonical_data.electricity_gwp_kg_per_kwh["grid"])
    if not math.isclose(high + voltage, medium, rel_tol=0, abs_tol=1e-10):
        raise ValueError("Inconsistent ecoinvent electricity-voltage bridge")
    if not math.isclose(medium, canonical, rel_tol=0, abs_tol=1e-10):
        raise ValueError("Scored ecoinvent market differs from the canonical MILP grid factor")
    annual["neso_generation_ratio_to_2026"] = (
        annual["domestic_generation_gwp_kgco2e_per_kwh"] / raw_2026
    )
    annual["raw_mapped_grid_gwp_kgco2e_per_kwh"] = (
        annual["domestic_generation_gwp_kgco2e_per_kwh"] + voltage
    )
    annual["grid_gwp_kgco2e_per_kwh"] = (
        high * annual["neso_generation_ratio_to_2026"] + voltage
    )
    annual["voltage_bridge_kgco2e_per_kwh"] = voltage
    if not math.isclose(float(annual.loc[annual.year.eq(2026),
                                         "grid_gwp_kgco2e_per_kwh"].iloc[0]),
                        canonical, rel_tol=0, abs_tol=1e-10):
        raise AssertionError("2026 prospective grid factor must reproduce the canonical MILP")
    baseline_grid = canonical_data.electricity_cost_gbp_per_kwh["grid"] * 1000
    if not math.isclose(baseline_grid, 182.71, abs_tol=0.01):
        raise ValueError(f"Canonical delivered-grid 2026 price is £{baseline_grid:.2f}/MWh, expected £182.71")
    w2026 = float(annual.loc[annual.year.eq(2026), "wholesale_gbp2026_per_mwh"].iloc[0])
    adder = baseline_grid - w2026
    annual["delivered_adder_gbp2026_per_mwh"] = adder
    annual["grid_price_gbp2026_per_mwh"] = annual["wholesale_gbp2026_per_mwh"] + adder
    if config["cppa_tariff_rule"] != "annual_grid_price_parity":
        raise ValueError("Only the documented annual grid-price parity rule is supported")
    # The canonical 2026 model places the wind/cPPA option at grid-price parity.
    # Continue that neutral comparator each year: a tariff premium or discount
    # would require contract evidence and is not inferred from wholesale prices.
    annual["cppa_price_gbp2026_per_mwh"] = annual["grid_price_gbp2026_per_mwh"]
    annual["cppa_minus_grid_gbp2026_per_mwh"] = 0.0
    annual["cppa_tariff_rule"] = config["cppa_tariff_rule"]
    annual["canonical_grid_gwp_kgco2e_per_kwh"] = canonical_data.electricity_gwp_kg_per_kwh["grid"]
    annual["canonical_wind_gwp_kgco2e_per_kwh"] = canonical_data.electricity_gwp_kg_per_kwh["wind"]
    carbon = float(canonical_data.lifecycle_carbon_value_gbp_per_t)
    annual["carbon_value_gbp2026_per_tco2e"] = carbon
    # In £/MWh, the carbon-valued GWP difference is also the cPPA tariff
    # premium at which the two electricity options tie in the linear objective.
    annual["cppa_break_even_premium_gbp2026_per_mwh"] = carbon * (
        annual["grid_gwp_kgco2e_per_kwh"] - annual["canonical_wind_gwp_kgco2e_per_kwh"]
    )
    annual["cppa_switching_price_gbp2026_per_mwh"] = (
        annual["grid_price_gbp2026_per_mwh"]
        + annual["cppa_break_even_premium_gbp2026_per_mwh"]
    )
    annual["cppa_objective_headroom_gbp2026_per_mwh"] = (
        annual["cppa_switching_price_gbp2026_per_mwh"]
        - annual["cppa_price_gbp2026_per_mwh"]
    )
    annual["grid_vs_canonical_kgco2e_per_kwh"] = annual["grid_gwp_kgco2e_per_kwh"] - annual["canonical_grid_gwp_kgco2e_per_kwh"]
    annual["grid_vs_canonical_percent"] = 100 * annual["grid_vs_canonical_kgco2e_per_kwh"] / annual["canonical_grid_gwp_kgco2e_per_kwh"]
    annual["price_source"] = "DESNZ EEP February 2026 Annex M Reference; volume-weighted wholesale; 2024 prices converted to constant 2026 GBP"
    annual["mix_source"] = (f"ecoinvent 3.12 GB medium-voltage market 2026 anchor; NESO FES2025 ES1 {pathway} "
                            "relative domestic primary-generation change; storage discharge and interconnectors excluded")
    annual.to_csv(OUTPUT / "annual_inputs.csv", index=False)
    neso.to_csv(OUTPUT / "neso_generation_mapping_audit.csv", index=False)
    return annual


def polymer_scenarios():
    values = pd.read_csv(HERE / "inputs" / "polymer_value_scenarios.csv")
    required = {(year, case) for year in YEARS for case in ("weak_market", "stable_market", "supported_demand")}
    seen = set(zip(values.year, values.scenario))
    if seen != required or len(values) != len(required):
        raise ValueError("Polymer scenario file must contain each 2026-2040 year/case exactly once")
    columns = ["LDPE_LLDPE_multiplier", "PP_multiplier", "TPE_multiplier"]
    if values[columns].isna().any().any() or (values[columns] < 0).any().any():
        raise ValueError("Invalid recovered-polymer value multipliers")
    if not (values.loc[values.year.eq(2026), columns] == 1.0).all().all():
        raise ValueError("All 2026 polymer scenarios must start at canonical 2026 values")
    return values.set_index(["year", "scenario"])


def set_override(data, field, key, value, year, case, reason, unit, audit):
    if field not in WHITELIST:
        raise ValueError(f"Disallowed model override: {field}")
    target = getattr(data, field)
    if key not in target:
        raise KeyError((field, key))
    old = float(target[key])
    value = float(value)
    if not math.isfinite(value):
        raise ValueError(f"Non-finite override {field}/{key}")
    if math.isclose(old, value, rel_tol=0, abs_tol=1e-12):
        return
    target[key] = value
    audit.append({
        "year": year, "scenario": case, "parameter": field,
        "key": "/".join(key) if isinstance(key, tuple) else str(key),
        "canonical_baseline_value": old, "override_value": value,
        "unit": unit, "source_or_reason": reason,
    })


def verify_unchanged(base, changed):
    for name, old in vars(base).items():
        if name in WHITELIST:
            continue
        new = getattr(changed, name)
        if isinstance(old, pd.DataFrame):
            pd.testing.assert_frame_equal(old, new)
        elif old != new:
            raise AssertionError(f"Non-whitelisted canonical parameter changed: {name}")


def year_data(base, row, polymer_row, lca_settings, year, case):
    data = copy.deepcopy(base)
    audit = []
    grid_price = float(row.grid_price_gbp2026_per_mwh) / 1000
    grid_gwp = float(row.grid_gwp_kgco2e_per_kwh)
    old_grid_gwp = float(base.electricity_gwp_kg_per_kwh["grid"])
    delta_gwp = grid_gwp - old_grid_gwp
    set_override(data, "electricity_cost_gbp_per_kwh", "grid", grid_price, year, case,
                 "DESNZ volume-weighted wholesale plus fixed 2026 delivered adder", "GBP2026/kWh", audit)
    set_override(data, "electricity_cost_gbp_per_kwh", "wind", float(row.cppa_price_gbp2026_per_mwh)/1000,
                 year, case, "Annual available cPPA at grid-delivered-price parity; canonical 2026 comparator", "GBP2026/kWh", audit)
    set_override(data, "electricity_gwp_kg_per_kwh", "grid", grid_gwp, year, case,
                 "2026 ecoinvent GB market anchor; NESO domestic-generation relative change; fixed voltage bridge", "kgCO2e/kWh", audit)
    # Both the all-in electric HGV GWP and autoclave cost are explicit functions
    # of the GB grid factor/price in the canonical loader.
    bev_kwh_per_km = base.transport_gwp_kg_per_km[BEV] / old_grid_gwp
    set_override(data, "transport_gwp_kg_per_km", BEV, bev_kwh_per_km * grid_gwp, year, case,
                 "Canonical electric-HGV socket kWh/km x prospective GB grid GWP", "kgCO2e/vehicle-km", audit)
    for site in data.sites:
        set_override(data, "autoclave_cost_gbp_per_t", site,
                     base.autoclave_cost_gbp_per_t[site] * grid_price / base.electricity_cost_gbp_per_kwh["grid"],
                     year, case, "Canonical autoclave kWh/t x prospective delivered-grid price", "GBP2026/t input", audit)
    e_export = float(lca_settings["plastics"]["efw_electricity_kwh_per_kg"])
    e_auto = float(lca_settings["plastics"]["autoclave_kwh_per_kg"])
    for p in data.polymers:
        for route in data.routes:
            if route == EFW:
                new = base.plastic_gwp_kg_per_kg[p, route] - e_export * delta_gwp
                reason = "Canonical EfW net factor with only avoided-electricity credit updated; gross and heat unchanged"
            elif base.autoclave_required[p, route]:
                new = base.plastic_gwp_kg_per_kg[p, route] + e_auto * delta_gwp
                reason = "Explicit canonical GB-grid autoclave kWh/kg component of route GWP"
            else:
                continue
            set_override(data, "plastic_gwp_kg_per_kg", (p, route), new, year, case,
                         reason, "kgCO2e/kg input plastic", audit)
    for p in data.polymers:
        field = "LDPE_LLDPE_multiplier" if p in ("LDPE", "LLDPE") else f"{p}_multiplier"
        if field not in polymer_row.index:
            continue
        multiplier = float(polymer_row[field])
        for route in data.routes:
            if base.value_capture[p, route] and base.recovered_value_gbp_per_t[p, route] > 0:
                set_override(data, "recovered_value_gbp_per_t", (p, route),
                             base.recovered_value_gbp_per_t[p, route] * multiplier,
                             year, case, "Provisional configurable market multiplier on canonical 2026 sale value",
                             "GBP2026/t recovered output", audit)
    verify_unchanged(base, data)
    changed_keys = {
        (field, "/".join(key) if isinstance(key, tuple) else str(key))
        for field in WHITELIST
        for key, old in getattr(base, field).items()
        if not math.isclose(float(old), float(getattr(data, field)[key]), rel_tol=0, abs_tol=1e-12)
    }
    audited_keys = {(row["parameter"], row["key"]) for row in audit}
    if changed_keys != audited_keys:
        raise AssertionError(f"Override audit mismatch: missing={changed_keys-audited_keys}, extra={audited_keys-changed_keys}")
    return data, audit


def case_outputs(core, reporting, model, result, baseline_model, rf):
    routes, sites, mix = core.solution_decisions(model, result)
    # Reuse the existing model's KPI and reporting functions. The core MILP
    # currently optimises GWP and reports DALY; its existing routing report
    # supplies fossil-resource and water-scarcity LCIA from the same workbook.
    static_metrics = {
        key: baseline_model.expressions[key].evaluate(result.x)
        for key in ("cost", "gwp", "policy_cost", "freshwater", "recovered", "residual", "circularity_loss")
    }
    static_result = replace(result, metrics=static_metrics)
    static_daly = core.evaluate_human_health_daly(baseline_model, static_result)
    static_ecosystem = core.evaluate_ecosystem_quality(baseline_model, static_result)
    static_routes, static_sites, static_mix = core.solution_decisions(baseline_model, static_result)
    components = reporting.calculate_impact_components({
        "case_id": result.case_id, "routes": static_routes, "sites": static_sites, "mix": static_mix,
        "metrics": {"gwp": static_metrics["gwp"], "human_health_daly": static_daly,
                    "ecosystem_quality": static_ecosystem},
    }, baseline_model.data, rf, baseline_model.data.total_batches)
    fossil = sum(components["fossil_resource"].values())
    water = sum(components["water_scarcity"].values())
    row = {
        "cost_gbp2026_per_year": float(result.metrics["cost"]),
        "monetised_objective_gbp2026_per_year": float(result.metrics["policy_cost"]),
        "gwp_kgco2e_per_year": float(result.metrics["gwp"]),
        "fossil_resource_use_kg_oil_eq_per_year": fossil,
        "water_scarcity_m3_world_eq_per_year": water,
        "freshwater_withdrawal_m3_per_year": float(result.metrics["freshwater"]),
        "human_health_daly_per_year": float(core.evaluate_human_health_daly(model, result)),
        "ecosystem_quality_species_year_per_year": float(core.evaluate_ecosystem_quality(model, result)),
        "recovered_polymer_t_per_year": float(result.metrics["recovered"]),
        "grid_kwh_per_year": float(sites.grid_kwh.sum()),
        "wind_kwh_per_year": float(sites.wind_kwh.sum()),
        "water_reused_m3_per_year": float(sites.water_reused_m3.sum()),
        "diesel_journeys_per_year": float(sites.diesel_journeys.sum()),
        "bev_journeys_per_year": float(sites.bev_journeys.sum()),
        "biomass_t_per_year": float(sites.biomass_kg_per_year.sum()) / 1000.0,
        "biomass_useful_heat_gj_per_year": float(sites.biomass_useful_heat_mj_per_year.sum()) / 1000.0,
        "biomass_gwp_kgco2e_per_year": sum(
            float(s.biomass_kg_per_year) * model.data.biomass_route_factors[str(s.biomass_route)]["gwp"]
            for s in sites.itertuples(index=False)
        ),
        "biomass_routes_by_site": "; ".join(
            f"{s.location}: {s.biomass_route}" for s in sites.itertuples(index=False)
        ),
        "decision_snapshot": core.compact_decision_text(model, result),
    }
    return row, routes, sites, mix


def identity_check(core, reporting, base, rf):
    model = core.build_linear_model(base)
    direct = core.solve_model(model, "CANONICAL_2026_DIRECT", "policy_cost")
    if not direct.success:
        raise RuntimeError(direct.message)
    wrapper_data = copy.deepcopy(base)
    verify_unchanged(base, wrapper_data)
    wrapper_model = core.build_linear_model(wrapper_data)
    wrapped = core.solve_model(wrapper_model, "WRAPPER_2026_ZERO_OVERRIDES", "policy_cost")
    if not wrapped.success:
        raise RuntimeError(wrapped.message)
    a, ar, ass, am = case_outputs(core, reporting, model, direct, model, rf)
    b, br, bss, bm = case_outputs(core, reporting, wrapper_model, wrapped, model, rf)
    rows = []
    for key in sorted(a):
        if key in ("decision_snapshot", "biomass_routes_by_site"):
            continue
        x, y = float(a[key]), float(b[key])
        tolerance = max(1e-6, abs(x) * 1e-8)
        rows.append({"quantity": key, "canonical": x, "zero_override_wrapper": y,
                     "absolute_difference": abs(y-x), "tolerance": tolerance,
                     "pass": abs(y-x) <= tolerance})
    for label, left, right, cols in [
        ("route", ar, br, ["site", "polymer", "route", "transport_mode", "tonnes_per_year"]),
        ("site", ass, bss, ["site", "annual_batches", "is_low_batch_location", "grid_kwh", "wind_kwh", "water_reused_m3", "biomass_route", "biomass_kg_per_year"]),
        ("transport", am, bm, ["route", "transport_mode", "tonnes_per_year", "journeys_per_year"]),
    ]:
        x = left[cols].sort_values(cols[:-1]).reset_index(drop=True)
        y = right[cols].sort_values(cols[:-1]).reset_index(drop=True)
        passed = x.equals(y) or x.round(6).equals(y.round(6))
        rows.append({"quantity": f"discrete_and_flow::{label}", "canonical": str(x.to_dict("records")),
                     "zero_override_wrapper": str(y.to_dict("records")), "absolute_difference": "",
                     "tolerance": "same decisions; flows within 1e-6", "pass": passed})
    result = pd.DataFrame(rows)
    result.to_csv(OUTPUT / "baseline_identity_check.csv", index=False)
    if not result["pass"].all():
        raise AssertionError("2026 zero-override identity failed; see outputs/baseline_identity_check.csv")
    # The dated historical CSV was produced with an older workbook. Preserve a
    # separate comparison so that an old result is not silently called current.
    historical = ROOT / "03_Sequential_Modelling/Industrial_Symbiosis" / "results" / "industrial_symbiosis_optimisation_results_20260723" / "case_summary.csv"
    if historical.exists():
        old = pd.read_csv(historical).loc[lambda d: d.case_id.eq("OPT_COST_PLUS_CARBON_VALUE")]
        if len(old) == 1:
            pd.DataFrame([{"metric": k, "historical_value": old.iloc[0][k], "current_canonical_value": v,
                           "difference": v-float(old.iloc[0][k])}
                          for k,v in [("cost",a["cost_gbp2026_per_year"]),("gwp",a["gwp_kgco2e_per_year"]),
                                      ("policy_cost",a["monetised_objective_gbp2026_per_year"]),
                                      ("freshwater",a["freshwater_withdrawal_m3_per_year"])]]).to_csv(
                OUTPUT / "historical_reference_comparison.csv", index=False)
    return model


def route_margins(data, year, case):
    carbon = data.lifecycle_carbon_value_gbp_per_t
    def per_tonne(p, route, site):
        options = []
        for mode in data.transport_modes:
            if not data.eligibility[p, route]:
                continue
            distance = data.roundtrip_multiplier[site, route, mode] * data.distance_km[site, route]
            payload = data.payload_t[mode]
            transport_cost = distance * data.transport_cost_gbp_per_km[mode] / payload
            transport_gwp = distance * data.transport_gwp_kg_per_km[mode] / payload
            private = (data.route_cost_gbp_per_t[p, route]
                       + data.autoclave_required[p, route] * data.autoclave_cost_gbp_per_t[site]
                       - data.value_capture[p, route] * data.recovered_value_gbp_per_t[p, route] * data.recovery_yield[p, route]
                       + transport_cost)
            objective = private + carbon * (data.plastic_gwp_kg_per_kg[p, route] + transport_gwp / 1000)
            options.append((objective, private, mode))
        if not options:
            return None
        return (min(option[0] for option in options),
                min(option[1] for option in options))
    rows = []
    for p in data.polymers:
        for site in data.sites:
            landfill, efw = per_tonne(p, "landfill_all", site), per_tonne(p, EFW, site)
            if landfill and efw:
                rows.append({"year": year, "scenario": case, "polymer": p, "site": site,
                             "margin_type": "EfW_minus_landfill_objective", "gbp2026_per_t": efw[0]-landfill[0],
                             "sign_convention": "negative favours EfW", "calculation": "canonical route coefficients plus full-payload transport approximation"})
            recycling = [per_tonne(p, r, site) for r in data.routes if r.startswith("mechanical_recycling")]
            recycling = [x for x in recycling if x]
            disposal = [x for x in (landfill, efw) if x]
            if recycling and disposal:
                best_recycling_private = min(x[1] for x in recycling)
                best_disposal_private = min(x[1] for x in disposal)
                best_recycling_policy = min(x[0] for x in recycling)
                best_disposal_policy = min(x[0] for x in disposal)
                rows.append({"year": year, "scenario": case, "polymer": p, "site": site,
                             "margin_type": "recycling_private_margin", "gbp2026_per_t": best_disposal_private-best_recycling_private,
                             "sign_convention": "positive favours recycling", "calculation": "canonical route coefficients plus full-payload transport approximation"})
                rows.append({"year": year, "scenario": case, "polymer": p, "site": site,
                             "margin_type": "recycling_policy_margin", "gbp2026_per_t": best_disposal_policy-best_recycling_policy,
                             "sign_convention": "positive favours recycling", "calculation": "canonical route coefficients plus carbon-valued GWP and full-payload transport approximation"})
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-only", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Continue a checkpointed run with the same inputs and configuration")
    args = parser.parse_args()
    OUTPUT.mkdir(exist_ok=True)
    core = load_core()
    reporting = load_reporting()
    base = core.load_model_data()
    rf = pd.read_excel(LCA_FILE, sheet_name="route_factor_matrix")
    identity_file = OUTPUT / "baseline_identity_check.csv"
    if args.resume and identity_file.exists() and pd.read_csv(identity_file)["pass"].all():
        baseline_model = core.build_linear_model(base)
        print("Using the previously passed 2026 zero-override identity check", flush=True)
    else:
        baseline_model = identity_check(core, reporting, base, rf)
        print("2026 zero-override canonical identity passed", flush=True)
    if args.baseline_only:
        return
    annual_inputs = source_inputs(base)
    scenarios = polymer_scenarios()
    lca_settings = json.loads((ROOT / "02_LCA" / "lca_parameters.json").read_text())
    if args.resume and (OUTPUT / "annual_results.csv").exists():
        results = pd.read_csv(OUTPUT / "annual_results.csv").to_dict("records")
        routes_all = [pd.read_csv(OUTPUT / "annual_decisions.csv")]
        sites_all = [pd.read_csv(OUTPUT / "annual_site_decisions.csv")]
        mix_all = [pd.read_csv(OUTPUT / "annual_route_mix.csv")]
        overrides = pd.read_csv(OUTPUT / "parameter_overrides.csv").to_dict("records")
        margins = pd.read_csv(OUTPUT / "route_margins.csv").to_dict("records")
        print(f"Resuming {len(results)} checkpointed cases", flush=True)
    else:
        results, routes_all, sites_all, mix_all, overrides, margins = [], [], [], [], [], []
    completed = {(int(row["year"]), str(row["scenario"])) for row in results}
    def save_progress():
        pd.DataFrame(results).to_csv(OUTPUT / "annual_results.csv", index=False)
        pd.concat(routes_all, ignore_index=True).to_csv(OUTPUT / "annual_decisions.csv", index=False)
        pd.concat(sites_all, ignore_index=True).to_csv(OUTPUT / "annual_site_decisions.csv", index=False)
        pd.concat(mix_all, ignore_index=True).to_csv(OUTPUT / "annual_route_mix.csv", index=False)
        pd.DataFrame(overrides).to_csv(OUTPUT / "parameter_overrides.csv", index=False)
        pd.DataFrame(margins).to_csv(OUTPUT / "route_margins.csv", index=False)
    for input_row in annual_inputs.itertuples(index=False):
        year = int(input_row.year)
        for case in ("weak_market", "stable_market", "supported_demand"):
            if (year, case) in completed:
                continue
            data, changes = year_data(base, input_row, scenarios.loc[(year,case)], lca_settings, year, case)
            model = core.build_linear_model(data)
            solved = core.solve_model(model, f"TRANSITION_{case}_{year}", "policy_cost")
            if not solved.success:
                raise RuntimeError(f"{year}/{case}: {solved.message}")
            values, routes, sites, mix = case_outputs(core, reporting, model, solved, baseline_model, rf)
            results.append({"year": year, "scenario": case, "solver_status": solved.message, **values})
            for table, collector in ((routes,routes_all),(sites,sites_all),(mix,mix_all)):
                table.insert(0,"scenario",case); table.insert(0,"year",year); collector.append(table)
            overrides.extend(changes)
            margins.extend(route_margins(data,year,case))
            print(f"{year} {case}: cost £{values['cost_gbp2026_per_year']/1e6:.2f}m; GWP {values['gwp_kgco2e_per_year']/1e6:.2f} kt; recovered {values['recovered_polymer_t_per_year']:.1f} t",flush=True)
        save_progress()
    # Two controlled diagnostics separate the grid-factor mechanism from
    # changing market prices, and the stated policy objective from private
    # cost alone. Neither changes the central annual scenario definitions.
    diagnostics = []
    grid_2026 = float(annual_inputs.loc[annual_inputs.year.eq(2026), "grid_gwp_kgco2e_per_kwh"].iloc[0])
    for input_row in annual_inputs.itertuples(index=False):
        year = int(input_row.year)
        for diagnostic, row, case, objective in (
            ("grid_factor_held_at_2026", input_row._replace(grid_gwp_kgco2e_per_kwh=grid_2026), "stable_market", "policy_cost"),
            ("private_cost_objective", input_row, "weak_market", "cost"),
        ):
            data, _ = year_data(base, row, scenarios.loc[(year, case)], lca_settings, year, case)
            model = core.build_linear_model(data)
            solved = core.solve_model(model, f"DIAGNOSTIC_{diagnostic}_{year}", objective)
            if not solved.success:
                raise RuntimeError(f"{year}/{diagnostic}: {solved.message}")
            values, routes, sites, _ = case_outputs(core, reporting, model, solved, baseline_model, rf)
            recycled_t = float(routes.loc[routes.route.str.startswith("mechanical_recycling"), "tonnes_per_year"].sum())
            diagnostics.append({"year": year, "diagnostic": diagnostic, "polymer_scenario": case,
                                "optimised_objective": objective, **values,
                                "recycled_input_t_per_year": recycled_t})
        pd.DataFrame(diagnostics).to_csv(OUTPUT / "diagnostic_counterfactuals.csv", index=False)
    selected_recycling = pd.concat(routes_all, ignore_index=True).loc[
        lambda x: x.route.str.startswith("mechanical_recycling"),
        ["year", "scenario", "site", "polymer", "tonnes_per_year"],
    ]
    local = pd.DataFrame(margins).loc[
        lambda x: x.margin_type.isin(("recycling_private_margin", "recycling_policy_margin"))
    ]
    joined = local.merge(selected_recycling, on=["year", "scenario", "site", "polymer"], validate="many_to_one")
    summary = []
    for (year, case, margin_type), frame in joined.groupby(["year", "scenario", "margin_type"]):
        w = frame.tonnes_per_year.to_numpy()
        v = frame.gbp2026_per_t.to_numpy()
        summary.append({"year": year, "scenario": case, "margin_type": margin_type,
                        "selected_recycling_input_t": float(w.sum()),
                        "mass_weighted_mean_gbp2026_per_t": float((w*v).sum()/w.sum()),
                        "site_polymer_min_gbp2026_per_t": float(v.min()),
                        "site_polymer_max_gbp2026_per_t": float(v.max()),
                        "method": "separate private/policy transport optima; local best eligible recycling versus best disposal; full-payload approximation; policy-selected input-mass weights"})
    pd.DataFrame(summary).to_csv(OUTPUT / "recycling_margin_summary.csv", index=False)
    # Publication counterfactuals use matched copies of the same annual data:
    # 15 grid-only policy cases and 45 private-cost polymer cases.
    from run_publication_refinement import main as publication_main
    publication_main()


if __name__ == "__main__":
    main()
