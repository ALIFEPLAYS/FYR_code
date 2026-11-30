"""Planetary-boundary budgets for the UK mAb network: total GVA (Hartmann et al. 2026, Eq. 7).

Single entry point for PB budgets. It reads only committed data files, so it runs without EXIOBASE,
Brightway or the MILP. The joint MILP should call ``budget_vector()``.

Ability to pay (Hjalsted et al. 2021) and the total-FCE variants (Oosterhoff et al. 2023 and the
published workbook) were archived on 24 Nov 2026. See archive/allocation_multimethod_20261124/.

Three separate steps:

1. Geography (who gets the SOS): equal per capita, w_r = Pop_r / Pop_world (Hartmann Eq. 2, PBAESA
   2022 weights), for the 49 EXIOBASE regions.

2. Sector (which economic activity in r generates that value): Hartmann et al. (2026) Eqs. 1, 4, 6-9,
   production perspective with total value:
       AF_j = sum_r w_r * GVA^total_{j,r} / GVA_r,
       GVA^total_{j,r} = alpha_{r,j} * m_j * GVA^direct_j,      m_j = (v L)_j / v_j   (type-I multiplier)
   For j = GB Chemicals nec, (vL)_j = 0.99999995, so m_j GVA_j equals gross output x_j. The published
   workbook used a broadcasting error instead (see tools/verify_total_gva.py). total_gva_terms("published")
   reproduces it for validation only.

3. Network (our share of the sector): Hartmann's usage notes recommend disaggregating by the share of
   the sector's economic value attributable to the system (e.g. turnover). Under Eq. 7 the sector's total
   GVA is its gross output, so the matched key is the network's gross output:  s = V_net / x_j.

    budget_c = SOS_c * AF_j * s          utilisation_c = impact_c / budget_c
"""
from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
EXIO_TERMS = DATA / "exiobase_alternatives_2022.json"
# Built by tools/build_ability_to_pay_weights.py. Total GVA uses only its World Bank population shares
# (population sensitivities) and region income groups (high-income-supplier input origin).
WORLDBANK_WEIGHTS = DATA / "ability_to_pay_weights.json"
ECON_INPUTS = DATA / "allocation_inputs_20261119.json"
ONS_ABS = DATA / "ons/abssectionsas.xlsx"
IMPACTS = ROOT / "lcia/results/annual_impacts.csv"   # Alfie PB_LCIA factors x saved decisions (lcia/annual_impacts.py)
TARGET = ("GB", "Chemicals nec")   # NACE 21 -> EXIOBASE p24.d / i24.d (public concordance)

# Global safe operating space, native PBAESA control-variable units (CF workbook, sheet 2; nitrogen from
# the pinned implementation). Retained so impacts and budgets share one method version.
SOS = {
    "Climate Change": 1.0,                     # W/m2 energy imbalance
    "Change in Biosphere Integrity": 10.0,     # % BII
    "Ocean Acidification": 0.688,              # Omega_arag
    "Stratospheric Ozone Depletion": 14.5,     # DU
    "Phosphorus Cycle": 10.0,                  # Tg P/yr
    "Nitrogen Cycle": 62.0,                    # Tg N/yr
    "Freshwater Use": 4000.0,                  # km3/yr
    "Atmospheric Aerosol Loading": 0.11,       # AOD
    "Land-system Change": 85.1,                # million km2
}
CATEGORIES = tuple(SOS)


# --------------------------------------------------------------------------- input loading
def _json(path):
    return json.loads(Path(path).read_text())


def _positive(value, label):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{label} must be finite and positive, got {value!r}")
    return value


def exiobase_terms():
    """Committed EXIOBASE 3.9.6 (2022, ixi) extract for GB Chemicals nec and the 49 regions."""
    d = _json(EXIO_TERMS)
    if d["target"]["region"] != TARGET[0] or d["target"]["sector"] != TARGET[1]:
        raise ValueError("EXIOBASE extract is not for GB Chemicals nec")
    if len(d["regions"]) != 49 or abs(sum(d["target"]["alpha_by_region"]) - 1) > 1e-9:
        raise ValueError("EXIOBASE extract failed its region/input-share checks")
    return d


def population_weights():
    """PBAESA/Hartmann 2022 equal-per-capita weights (Eq. 2), by EXIOBASE region."""
    d = exiobase_terms()
    return dict(zip(d["regions"], d["population_weight"]))


# --------------------------------------------------------------------------- input origin (Eqs. 8-9)
NETWORK_COSTS = DATA / "network_cost_structure.json"
AUDIT_TERMS = DATA / "exiobase_audit_terms_2022.json"
INPUT_ORIGINS = {
    "sector_average": "EXIOBASE first-tier input shares of GB Chemicals nec (Hartmann default). PRIMARY.",
    "network_costs": ("SuperPro cost structure: facility, labour, QC, utilities and waste are UK (70.2%); purchased "
                      "raw materials and consumables (29.8%) are imported at the sector's intermediate-import ratio "
                      "and regional mix."),
    "network_costs_high_income_suppliers": ("As network_costs, but imported goods come only from high-income regions "
                                            "(pro rata to the sector mix), as for single-use consumables and media."),
    "network_costs_all_purchases_imported": ("SuperPro cost structure with all purchased goods imported in the "
                                             "sector's regional mix (largest foreign share; bound)."),
    "domestic_only": "All first-tier inputs from GB, i.e. only the GB term of Hartmann Eq. 1 (bound).",
    "full_supply_chain": ("Regional origin of all value added embodied in the sector's output (v L), instead of "
                          "first-tier inputs; tests Hartmann's Eqs. 8-9 simplification."),
}


def input_shares(origin="sector_average"):
    """alpha_r: share of first-tier inputs (intermediates + own value added) supplied by region r."""
    d = exiobase_terms()
    regions, t = d["regions"], d["target"]
    sector = dict(zip(regions, t["alpha_by_region"]))
    if origin == "sector_average":
        return sector
    foreign = {r: a for r, a in sector.items() if r != "GB"}
    if origin == "domestic_only":
        return {r: (1.0 if r == "GB" else 0.0) for r in regions}
    if origin == "full_supply_chain":
        shares = _json(AUDIT_TERMS)["full_supply_chain_value_added_share"]
        return {r: shares[r] for r in regions}
    costs = _json(NETWORK_COSTS)
    goods = costs["purchased_goods_share"]
    # Sector intermediate-import ratio: foreign first-tier inputs / all intermediate inputs.
    va_share = t["direct_gva"] / t["gross_output"]
    import_ratio = sum(foreign.values()) / (1 - va_share)
    if origin == "network_costs":
        imported, mix = goods * import_ratio, foreign
    elif origin == "network_costs_high_income_suppliers":
        income = _json(WORLDBANK_WEIGHTS)["region_income_group"]
        imported, mix = goods * import_ratio, {r: a for r, a in foreign.items() if income[r] == "High income"}
    elif origin == "network_costs_all_purchases_imported":
        imported, mix = goods, foreign
    else:
        raise KeyError(f"Unknown input origin {origin!r}; choose from {sorted(INPUT_ORIGINS)}")
    total = sum(mix.values())
    shares = {r: imported * mix.get(r, 0.0) / total for r in regions}
    shares["GB"] = 1 - imported
    return shares


# --------------------------------------------------------------------------- sector factor (step 2)
def total_gva_terms(multiplier="eq7", input_origin="sector_average"):
    """GVA^total_{j,r} / GVA_r for each region r (Hartmann Eqs. 4, 6-9).

    multiplier="eq7"       type-I GVA multiplier as defined in the paper (used for budgets)
    multiplier="published" the multiplier PBAESA actually computed (broadcasting error; validation only)
    input_origin           which first-tier input shares alpha_r to use (see INPUT_ORIGINS)
    """
    d = exiobase_terms()
    t = d["target"]
    m = {"eq7": t["m_eq7"], "published": t["m_implemented"]}[multiplier]
    alpha = input_shares(input_origin)
    return {r: alpha[r] * m * t["direct_gva"] / g for r, g in zip(d["regions"], d["gva_by_region_eur_m"])}


def sector_factor(terms, weights):
    """Hartmann Eq. 1: AF_j = sum_r w_r * term_r."""
    if set(terms) != set(weights):
        raise ValueError("Region sets of value terms and geographical weights differ")
    return sum(weights[r] * terms[r] for r in terms)


# --------------------------------------------------------------------------- network share (step 3)
def ons_gross_operating_margin(sic="21.1", year=2022):
    """(aGVA - employment costs) / turnover from ONS ABS. Gross surplus can include
    depreciation already counted in SuperPro. Use this only as an illustrative uplift."""
    df = pd.read_excel(ONS_ABS, "Section C", header=None)
    row = df[(df[0].astype(str).str.strip() == sic) & (df[2].astype(str).str.strip() == str(year))]
    if len(row) != 1:
        raise ValueError(f"ONS ABS row SIC {sic} {year} not found exactly once")
    turnover, agva, employment = (float(row.iloc[0][k]) for k in (4, 5, 7))
    return dict(sic=sic, year=year, turnover_gbp_m=turnover, agva_gbp_m=agva, employment_gbp_m=employment,
                margin=(agva - employment) / turnover)


def usd2019_to_eur2022(deflate=True, *, pharma_index=None):
    """EUR2022 per USD2019 for UK production: USD->GBP (2019), UK GDP deflator 2019->2022, GBP->EUR (2022)."""
    c = _json(ECON_INPUTS)["currency_conversion"]
    usd_per_gbp = _positive(c["USD_per_GBP_2019"]["value"], "USD/GBP 2019")
    ratio = _positive(c["UK_GDP_deflator_2022"]["value"], "deflator") / _positive(c["UK_GDP_deflator_2019"]["value"], "deflator")
    if pharma_index is not None:
        ppi = c["pharma_output_price_indices"][pharma_index]
        ratio = _positive(ppi["2022"], "2022 PPI") / _positive(ppi["2019"], "2019 PPI")
    gbp_per_eur = _positive(c["GBP_per_EUR_2022"]["value"], "GBP/EUR 2022")
    return (1 / usd_per_gbp) * (ratio if deflate else 1.0) / gbp_per_eur


def annual_mass_kg():
    p = _json(ECON_INPUTS)["production"]
    return _positive(p["annual_batches"]["value"], "batches") * _positive(p["batch_size_kg"]["value"], "batch size")


VALUE_BASES = {
    "cost": "SuperPro full unit production cost (USD2019 92.10/g), GDP-deflated. Zero-margin output-value proxy. REFERENCE.",
    "cost_no_inflation": "As 'cost' without 2019->2022 price inflation (stand-in for a flat pharma producer price index).",
    "cost_plus_margin_SIC21.1": "Cost / (1 - ONS SIC 21.1 gross operating margin): illustrative uplift for basic pharmaceutical products.",
    "cost_ppi_C211": "SuperPro cost with ONS domestic basic pharmaceutical products price index.",
    "cost_ppi_C212": "SuperPro cost with ONS domestic pharmaceutical preparations price index.",
    "cost_plus_margin_SIC21": "Cost / (1 - ONS SIC 21 gross operating margin): illustrative uplift for all pharmaceuticals.",
}


def network_value_eur_m(basis="cost"):
    """Annual value of the network's output, million EUR2022 (the unit of EXIOBASE x)."""
    usd_per_g = _positive(_json(ECON_INPUTS)["unit_value_scenarios_USD2019_per_g"]["superpro_unit_production_cost"]["value"],
                          "unit cost")
    base = annual_mass_kg() * 1000 * usd_per_g / 1e6
    if basis == "cost":
        return base * usd2019_to_eur2022()
    if basis == "cost_no_inflation":
        return base * usd2019_to_eur2022(deflate=False)
    if basis in ("cost_ppi_C211", "cost_ppi_C212"):
        return base * usd2019_to_eur2022(pharma_index=basis.rsplit("_", 1)[1])
    if basis in VALUE_BASES and basis.startswith("cost_plus_margin_SIC"):
        return base * usd2019_to_eur2022() / (1 - ons_gross_operating_margin(basis.split("SIC")[1])["margin"])
    raise KeyError(f"Unknown value basis {basis!r}; choose from {sorted(VALUE_BASES)}")


def network_share(basis="cost"):
    """s = V_net / x_j, both million EUR2022 at basic prices."""
    return network_value_eur_m(basis) / _positive(exiobase_terms()["target"]["gross_output"], "sector output")


# --------------------------------------------------------------------------- method
@dataclass(frozen=True)
class Method:
    key: str
    label: str
    role: str
    geography: str
    value: str
    note: str = ""


METHODS = {
    "total_gva": Method("total_gva", "Total GVA (Hartmann Eq. 7)", "primary", "equal per capita",
                        "total GVA, Eq. 7"),
}

POPULATION_CASES = (
    "hartmann_reference", "hartmann_normalised", "worldbank_hartmann", "worldbank_EXIO3",
)


def geographical_weights(population_case="hartmann_reference"):
    """Equal-per-capita weights. Sensitivities use normalised PBAESA or World Bank population shares."""
    if population_case not in POPULATION_CASES:
        raise KeyError(population_case)
    if population_case == "hartmann_reference":
        return population_weights()
    if population_case == "hartmann_normalised":
        weights = population_weights()
        return {r: share / sum(weights.values()) for r, share in weights.items()}
    case = {"worldbank_hartmann": "primary_2022_MER", "worldbank_EXIO3": "sensitivity_2022_MER_EXIO3"}[population_case]
    return _json(WORLDBANK_WEIGHTS)["cases"][case]["population_share_by_region"]


@dataclass(frozen=True)
class Allocation:
    method: Method
    value_basis: str
    input_origin: str
    sector_factor: float
    network_share: float
    network_value_eur_m: float
    budgets: dict = field(repr=False)
    population_case: str = "hartmann_reference"

    @property
    def sos_fraction(self):
        return self.sector_factor * self.network_share


def _check_method(method):
    if method not in METHODS:
        raise KeyError(f"Allocation method {method!r} is not available. Only 'total_gva' is current; ability to pay "
                       "and the FCE variants are in archive/allocation_multimethod_20261124/.")


def allocate(method="total_gva", value_basis="cost", input_origin="sector_average", *,
             population_case="hartmann_reference"):
    """Total-GVA budgets. Defaults are the documented primary choices."""
    _check_method(method)
    weights = geographical_weights(population_case)
    af = sector_factor(total_gva_terms("eq7", input_origin), weights)
    value = network_value_eur_m(value_basis)
    s = value / _positive(exiobase_terms()["target"]["gross_output"], "sector output")
    budgets = {c: sos * af * s for c, sos in SOS.items()}
    return Allocation(METHODS["total_gva"], value_basis, input_origin, af, s, value, budgets,
                      population_case=population_case)


def budget_vector(method="total_gva", value_basis="cost", input_origin="sector_average", *,
                  population_case="hartmann_reference"):
    """MILP entry point: {PB category: allocated annual budget in native PBAESA units}."""
    return dict(allocate(method, value_basis, input_origin, population_case=population_case).budgets)


def envelope(category="Climate Change", case="two_stage"):
    """Utilisation over every combination of value basis x input origin (assumptions compound
    multiplicatively, so one-at-a-time ranges understate the spread). Returns (min, max) dicts."""
    impact = load_impacts(case)[category]["value"]
    rows = [dict(value_basis=b, input_origin=o, utilisation=impact / budget_vector("total_gva", b, o)[category])
            for b in VALUE_BASES for o in INPUT_ORIGINS]
    return min(rows, key=lambda r: r["utilisation"]), max(rows, key=lambda r: r["utilisation"])


def regional_contributions(input_origin="sector_average"):
    """Share of the sector factor that each region contributes (sums to one)."""
    terms, w = total_gva_terms("eq7", input_origin), population_weights()
    af = sector_factor(terms, w)
    return {r: w[r] * terms[r] / af for r in terms}


# --------------------------------------------------------------------------- impacts and utilisation
def load_impacts(case="two_stage"):
    """Annual characterised impacts of a saved network case (read-only; never modified here)."""
    with IMPACTS.open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["case_id"] == case]
    out = {r["category"]: dict(value=float(r["annual_impact"]), unit=r["unit"]) for r in rows}
    if set(out) != set(SOS):
        raise ValueError(f"Impact categories for {case} do not match the nine PBAESA indicators")
    return out


def utilisation(impacts, budgets):
    """{category: impact / budget}. 1.0 means the allocated budget is fully used."""
    return {c: float(impacts[c]["value"] if isinstance(impacts[c], dict) else impacts[c]) / _positive(budgets[c], c)
            for c in CATEGORIES}
