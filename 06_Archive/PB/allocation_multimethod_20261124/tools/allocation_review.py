"""Planetary-boundary allocation review (19 November 2026).

Recalculates the network's allocated safe-operating-space (SOS) budgets under the
allocation methods that are consistent with Hartmann et al. (2026), compares them with
the historical illustrative 0.1% share, and writes validated results to
``07_PB/results_allocation_review/``. Nothing in ``results_final/`` or the MILP changes.

Run from the repository root:

    .venv/bin/python -B 07_PB/tools/allocation_review.py

Formulae (category c, global SOS_c in native PB units):

    budget_c = SOS_c x f                     f = fraction of global SOS for the network
    utilisation_c = 100 x impact_c / budget_c

    Output key (Hartmann usage notes: disaggregate a sector "using turnover data"):
        f = AF_sector(total FCE or total GVA) x V_net / x_sector
        V_net = annual mass x ex-works unit value, converted to EUR2022 basic prices
        x_sector = EXIOBASE 2022 gross output of GB Chemicals nec

    Product-level consumption share (sensitivity; Bjorn/Ryberg-style, no double counting):
        f = POP_GB/POP_world x V_net / UK total final consumption expenditure

Why the output key matches the total-GVA factor: PBAESA computes total GVA of a sector as
m_j x GVA_j = (v L)_j x x_j. EXIOBASE gives (v L)_j = 1, so total GVA = gross output and the
network's matched share is its share of sector output. The earlier "network direct GVA /
sector direct GVA" key assumes the network has the sector's multiplier (2.76), implying a
network value-chain GVA larger than its own output; that scenario is retired.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
INPUTS = ROOT / "data/allocation_inputs_20261119.json"
EXIO = ROOT / "data/exiobase_reference_2022.json"
FACTORS = ROOT / "data/Allocation Factors_2022.xlsx"
CF_WORKBOOK = ROOT / "vendor/pbaesa/pbaesa/data/Characterization factors_for_eco3101.xlsx"
IMPACTS = ROOT / "results_final/annual_impacts.csv"
SAVED_COMPARISON = ROOT / "results_final/reference_budget_comparison.csv"
MILP_COMPARISON = REPO / "05_Joint_MILP/results/comparison.csv"
OUTPUT = ROOT / "results_allocation_review"
REFERENCE_CASE = "two_stage"

# Global SOS and native units retained from the pinned PBAESA method (see methods.md).
# Eight values are re-read from the CF workbook in validate(); nitrogen (62 Tg N/year)
# is defined in the pinned implementation, not in that sheet, and is checked against
# the saved results_final budgets instead.
SOS = {
    "Climate Change": 1.0,
    "Change in Biosphere Integrity": 10.0,
    "Ocean Acidification": 0.688,
    "Stratospheric Ozone Depletion": 14.5,
    "Phosphorus Cycle": 10.0,
    "Nitrogen Cycle": 62.0,
    "Freshwater Use": 4000.0,
    "Atmospheric Aerosol Loading": 0.11,
    "Land-system Change": 85.1,
}
FACTOR_COLUMNS = {
    "direct FCE": "Allocation factors calculated \nvia direct final consumption expenditure",
    "total FCE": "Allocation factors calculated \nvia total final consumption expenditure",
    "direct GVA": "Allocation factors calculated \nvia direct gross value added",
    "total GVA": "Allocation factors calculated \nvia total gross value added",
}
# Values reproduced by the 14 November review; used as regression anchors.
PRIOR_MULTIPLIER = 1.0261850479108974
PRIOR_TURNOVER_SHARE = 0.018364299571605774
LIMITATION = ("Incomplete characterised subtotal of the saved two-stage network "
              "(results_final reference case); missing inventory is not zero.")


# ----------------------------------------------------------------------------- helpers
def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def positive(value, label):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{label} must be finite and positive, got {value!r}")
    return value


def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"Refusing to write empty table {path}")
    with Path(path).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def usd2019_to_eur2022_multiplier(conv):
    """EUR2022 per USD2019: USD->GBP (2019 rate), UK GDP deflator 2019->2022, GBP->EUR (2022)."""
    usd_per_gbp = positive(conv["USD_per_GBP_2019"]["value"], "USD/GBP 2019")
    d19 = positive(conv["UK_GDP_deflator_2019"]["value"], "deflator 2019")
    d22 = positive(conv["UK_GDP_deflator_2022"]["value"], "deflator 2022")
    gbp_per_eur = positive(conv["GBP_per_EUR_2022"]["value"], "GBP/EUR 2022")
    return (1 / usd_per_gbp) * (d22 / d19) / gbp_per_eur


def network_value_eur2022_million(mass_kg, usd2019_per_g, multiplier):
    """Annual ex-works value, million EUR2022. kg x 1000 g/kg x $/g / 1e6."""
    return positive(mass_kg, "mass") * 1000 * positive(usd2019_per_g, "unit value") / 1e6 * multiplier


def utilisation(impact, budget):
    impact = float(impact)
    if not math.isfinite(impact) or impact < 0:
        raise ValueError(f"Impact must be finite and non-negative, got {impact!r}")
    ratio = impact / positive(budget, "budget")
    return ratio, 100 * ratio


# ------------------------------------------------------------------------------ loading
def load_factors(regions_sectors):
    df = pd.read_excel(FACTORS)
    df.columns = ["region", "sector"] + list(FACTOR_COLUMNS)
    out = {}
    for region, sector in regions_sectors:
        row = df[(df.region == region) & (df.sector == sector)]
        if len(row) != 1:
            raise ValueError(f"Expected one allocation-factor row for {region} {sector}, found {len(row)}")
        out[(region, sector)] = {k: float(row.iloc[0][k]) for k in FACTOR_COLUMNS}
    sums = {k: float(df[k].sum()) for k in FACTOR_COLUMNS}
    return out, sums


def load_impacts(case=REFERENCE_CASE):
    rows = [r for r in read_csv(IMPACTS) if r["case_id"] == case]
    impacts = {}
    for r in rows:
        if r["category"] in impacts:
            raise ValueError(f"Duplicate impact {r['category']}")
        impacts[r["category"]] = dict(value=float(r["annual_impact"]), unit=r["unit"],
                                      batches=float(r["annual_batches"]))
    if set(impacts) != set(SOS):
        raise ValueError(f"Impact categories {sorted(impacts)} do not match the nine PB indicators")
    return impacts


# ------------------------------------------------------------------------------ methods
def build_methods(inputs, exio, factors):
    prod = inputs["production"]
    mass = positive(prod["annual_batches"]["value"], "batches") * positive(prod["batch_size_kg"]["value"], "batch size")
    mult = usd2019_to_eur2022_multiplier(inputs["currency_conversion"])
    tgt = exio["target"]
    x_sector = positive(tgt["gross_output"], "sector output")
    af = factors[(tgt["region"], tgt["sector"])]
    pop = positive(inputs["population_weight_GB"]["value"], "GB population weight")
    uk_fce = positive(exio["uk_total_fce"], "UK FCE")
    values = {}
    for key, rec in inputs["unit_value_scenarios_USD2019_per_g"].items():
        values[key] = dict(usd_per_g=rec["value"], status=rec["status"],
                           eur_m=network_value_eur2022_million(mass, rec["value"], mult))
    cost, price = values["superpro_unit_production_cost"], values["inherited_selling_price"]

    def output_key(vkey, value, factor, role, status, label, assumption):
        share = value["eur_m"] / x_sector
        return dict(method_id=f"output_{vkey}_{factor.replace(' ', '')}", label=label, role=role,
                    evidence_status=status, allocation_principle=f"Hartmann {factor} x network/sector output",
                    sector_factor_type=factor, sector_factor=af[factor],
                    unit_value_usd2019_per_g=value["usd_per_g"], network_value_eur2022_m=value["eur_m"],
                    network_share=share, sos_fraction=af[factor] * share, key_assumptions=assumption)

    common = ("sector-average downstream/upstream value structure and input origin; "
              "ex-works bulk drug-substance value at basic prices; 2022 EXIOBASE reference; "
              "UK GDP deflator 2019->2022")
    methods = [
        output_key("cost", cost, "total GVA", "PRIMARY at publication-factor level (superseded: see alternatives/ Eq. 7 correction)", "verified_model_output",
                   "Output share at SuperPro cost floor x total GVA", common + "; value = full production cost (zero profit)"),
        output_key("cost", cost, "total FCE", "PRIMARY companion (consumption perspective; published factor)", "verified_model_output",
                   "Output share at SuperPro cost floor x total FCE", common + "; value = full production cost (zero profit)"),
        output_key("price200", price, "total GVA", "CONDITIONAL scenario (unsourced price)", "assumption",
                   "Output share at $200/g x total GVA", common + "; value = unsourced $200/g selling price"),
        output_key("price200", price, "total FCE", "CONDITIONAL scenario (unsourced price)", "assumption",
                   "Output share at $200/g x total FCE (previous central case)", common + "; value = unsourced $200/g selling price"),
    ]
    for vkey, value, status in (("cost", cost, "verified_model_output"), ("price200", price, "assumption")):
        share = value["eur_m"] / uk_fce
        methods.append(dict(
            method_id=f"consumption_{vkey}", label=f"UK consumption share ({'cost floor' if vkey == 'cost' else '$200/g'})",
            role="SENSITIVITY (product-level consumption-based, non-overlapping)", evidence_status=status,
            allocation_principle="population share x network value / UK total FCE (no sector, no supply-chain uplift)",
            sector_factor_type="none", sector_factor=None, unit_value_usd2019_per_g=value["usd_per_g"],
            network_value_eur2022_m=value["eur_m"], network_share=share, sos_fraction=pop * share,
            key_assumptions="all output consumed in the UK at ex-works value; budget intended for a cradle-to-grave "
                            "footprint, so a cradle-to-gate inventory is compared with a larger scope budget"))
    legacy = positive(inputs["legacy_illustrative_share"]["value"], "legacy share")
    for factor in ("total FCE", "total GVA"):
        methods.append(dict(
            method_id=f"legacy_0.1pct_{factor.replace(' ', '')}", label=f"Illustrative 0.1% x {factor}",
            role="HISTORICAL (illustrative; no economic basis)", evidence_status="illustrative",
            allocation_principle=f"Hartmann {factor} x fixed 0.1% of sector", sector_factor_type=factor,
            sector_factor=af[factor], unit_value_usd2019_per_g=legacy * x_sector / mult / mass * 1e3,
            network_value_eur2022_m=legacy * x_sector, network_share=legacy, sos_fraction=af[factor] * legacy,
            key_assumptions="0.1% implies an ex-works value below the network's own production cost"))
    gva = inputs["retired_inherited_network_gva_USD2019_million"]
    for end in ("low", "high"):
        net_gva = gva[end] * mult
        share = net_gva / positive(tgt["direct_gva"], "sector GVA")
        methods.append(dict(
            method_id=f"retired_gva_share_{end}", label=f"Network/sector direct-GVA share x total GVA ({end})",
            role="RETIRED (internally inconsistent; traceability only)", evidence_status="assumption",
            allocation_principle="Hartmann total GVA x network direct GVA / sector direct GVA",
            sector_factor_type="total GVA", sector_factor=af["total GVA"], unit_value_usd2019_per_g=None,
            network_value_eur2022_m=net_gva, network_share=share, sos_fraction=af["total GVA"] * share,
            key_assumptions=f"implies network value-chain GVA {tgt['type_I_gva_multiplier'] * net_gva:.0f} M EUR "
                            f"> network output {price['eur_m']:.0f} M EUR"))
    for m in methods:
        if not 0 < m["network_share"] < 1:
            raise ValueError(f"Network share outside (0,1): {m['method_id']}")
        positive(m["sos_fraction"], m["method_id"])
    context = dict(mass_kg=mass, multiplier=mult, values=values, x_sector=x_sector, af=af, pop=pop, uk_fce=uk_fce)
    return methods, context


def budget_rows(methods, impacts):
    rows = []
    for m in methods:
        for cat, sos in SOS.items():
            budget = sos * m["sos_fraction"]
            ratio, pct = utilisation(impacts[cat]["value"], budget)
            rows.append(dict(category=cat, unit=impacts[cat]["unit"], annual_impact=impacts[cat]["value"],
                             method_id=m["method_id"], role=m["role"], evidence_status=m["evidence_status"],
                             global_sos=sos, sos_fraction=m["sos_fraction"], allocated_budget=budget,
                             ratio=ratio, utilisation_percent=pct,
                             budget_exceeded="YES" if ratio > 1 else "no", scientific_status=LIMITATION))
    return rows


def price_sensitivity(context, impacts, prices=(25, 50, 92.09802, 150, 200, 300, 500, 1000, 2000, 5000)):
    rows = []
    for factor in ("total GVA", "total FCE"):
        for p in prices:
            v = network_value_eur2022_million(context["mass_kg"], p, context["multiplier"])
            f = context["af"][factor] * v / context["x_sector"]
            for cat, sos in SOS.items():
                ratio, pct = utilisation(impacts[cat]["value"], sos * f)
                rows.append(dict(sector_factor_type=factor, unit_value_usd2019_per_g=p, category=cat,
                                 network_share=v / context["x_sector"], utilisation_percent=pct,
                                 budget_exceeded="YES" if ratio > 1 else "no"))
    breakeven = []
    for factor in ("total GVA", "total FCE"):
        per_usd = context["af"][factor] * context["mass_kg"] * 1e-3 * context["multiplier"] / context["x_sector"]
        for cat, sos in SOS.items():
            # utilisation = 100 at price p* where impact = sos x per_usd x p*
            breakeven.append(dict(sector_factor_type=factor, category=cat,
                                  breakeven_usd2019_per_g=impacts[cat]["value"] / (sos * per_usd),
                                  cost_floor_usd2019_per_g=context["values"]["superpro_unit_production_cost"]["usd_per_g"]))
    return rows, breakeven


def sector_sensitivity(exio, factors, context, impacts):
    rows = []
    climate = impacts["Climate Change"]["value"]
    for s in exio["sectors"]:
        key = (s["region"], s["sector"])
        for factor in ("total GVA", "total FCE"):
            intensity = factors[key][factor] / positive(s["gross_output"], "output")
            row = dict(region=s["region"], sector=s["sector"], sector_factor_type=factor,
                       sector_factor=factors[key][factor], gross_output_eur2022_m=s["gross_output"],
                       sos_fraction_per_eur_m_output=intensity,
                       relative_to_GB_chemicals_nec=intensity / (context["af"][factor] / context["x_sector"]))
            for vkey in ("superpro_unit_production_cost", "inherited_selling_price"):
                f = intensity * context["values"][vkey]["eur_m"]
                row[f"climate_utilisation_percent_{vkey}"] = 100 * climate / (SOS["Climate Change"] * f)
            row["retained"] = "yes" if key == (exio["target"]["region"], exio["target"]["sector"]) else "comparison only"
            rows.append(row)
    return rows


# ----------------------------------------------------------------------------- validation
def validate(inputs, exio, factors, sums, methods, context, impacts):
    checks = []

    def check(name, passed, detail):
        checks.append(dict(check=name, passed=bool(passed), detail=detail))

    tgt = exio["target"]
    af = factors[(tgt["region"], tgt["sector"])]
    check("factor_values_GB_chemicals_nec",
          all(math.isclose(af[k], v, rel_tol=1e-12) for k, v in
              {"direct FCE": 0.0001600290608500635, "total FCE": 0.000853319862693829,
               "direct GVA": 5.02383680092526e-05, "total GVA": 0.0004161413565987638}.items()),
          "Allocation Factors_2022.xlsx GB Chemicals nec equals the values used since 14 November")
    check("direct_factors_partition_SOS", abs(sums["direct FCE"] - 1) < 1e-3 and abs(sums["direct GVA"] - 1) < 1e-3,
          f"sum direct FCE {sums['direct FCE']:.6f}, direct GVA {sums['direct GVA']:.6f} (gate-to-gate partition)")
    check("total_factors_nonadditive", sums["total FCE"] > 1 and sums["total GVA"] > 1,
          f"sum total FCE {sums['total FCE']:.3f}, total GVA {sums['total GVA']:.3f}: supply-chain overlap, "
          "consistent with cradle-to-gate footprints (Hartmann usage notes); budgets must never be summed")
    sos_sheet = pd.read_excel(CF_WORKBOOK, sheet_name="Safe Operating Space")
    sheet = dict(zip(sos_sheet.iloc[:, 0], sos_sheet.iloc[:, 2]))
    check("sos_matches_cf_workbook", all(math.isclose(sheet[c], SOS[c]) for c in sheet) and len(sheet) == 8,
          "eight SOS values equal the pinned CF workbook; nitrogen checked against saved budgets")
    batches = inputs["production"]["annual_batches"]["value"]
    mass_ok = math.isclose(context["mass_kg"], 4003.65, rel_tol=1e-12)
    if MILP_COMPARISON.is_file():
        milp = {r["case"]: (float(r["batches"]), float(r["delivered_kg"])) for r in read_csv(MILP_COMPARISON)}
        mass_ok = mass_ok and all(math.isclose(b, batches) and math.isclose(kg, context["mass_kg"], rel_tol=1e-9)
                                  for b, kg in milp.values())
    check("annual_mass", mass_ok and all(math.isclose(i["batches"], batches) for i in impacts.values()),
          f"{batches} batches x 4.65 kg = {context['mass_kg']:.2f} kg/year; equals MILP delivered_kg and impact basis")
    check("currency_multiplier_reproduced", math.isclose(context["multiplier"], PRIOR_MULTIPLIER, rel_tol=1e-12),
          f"EUR2022 per USD2019 = {context['multiplier']:.10f}")
    price_share = context["values"]["inherited_selling_price"]["eur_m"] / context["x_sector"]
    check("turnover_share_reproduced", math.isclose(price_share, PRIOR_TURNOVER_SHARE, rel_tol=1e-12),
          f"$200/g: {context['values']['inherited_selling_price']['eur_m']:.3f} M EUR / {context['x_sector']:.3f} = {price_share:.9f}")
    vl = tgt["value_added_multiplier_vL"]
    check("total_gva_equals_output", abs(vl - 1) < 1e-6 and
          math.isclose(tgt["total_gva_before_regional_split"], tgt["gross_output"], rel_tol=1e-6),
          f"(vL)_j = {vl:.9f}; total GVA {tgt['total_gva_before_regional_split']:.2f} = output {tgt['gross_output']:.2f} M EUR")
    retired = [m for m in methods if m["method_id"].startswith("retired")]
    implied = [tgt["type_I_gva_multiplier"] * m["network_value_eur2022_m"] for m in retired]
    check("retired_gva_key_inconsistent", all(v > context["values"]["inherited_selling_price"]["eur_m"] for v in implied),
          f"implied network value-chain GVA {min(implied):.0f}-{max(implied):.0f} M EUR exceeds network output; key rejected")
    legacy = next(m for m in methods if m["method_id"] == "legacy_0.1pct_totalFCE")
    floor = context["values"]["superpro_unit_production_cost"]["usd_per_g"]
    check("legacy_share_below_cost_floor", legacy["unit_value_usd2019_per_g"] < floor,
          f"0.1% of sector output = ${legacy['unit_value_usd2019_per_g']:.2f}/g, below SuperPro cost ${floor:.2f}/g")
    check("cost_floor_below_assumed_price",
          floor < context["values"]["inherited_selling_price"]["usd_per_g"],
          f"cost ${floor:.2f}/g < price $200/g (implied gross margin "
          f"{100 * (1 - floor / 200):.1f}%)")
    if SAVED_COMPARISON.is_file():
        saved = {(r["category"], r["allocation_method"]): float(r["allocated_budget"])
                 for r in read_csv(SAVED_COMPARISON)
                 if r["case_id"] == REFERENCE_CASE and r["allocation_scenario"] == "conditional_turnover"}
        mine = {"total final consumption expenditure": "output_price200_totalFCE",
                "total gross value added": "output_price200_totalGVA"}
        frac = {m["method_id"]: m["sos_fraction"] for m in methods}
        ok = all(math.isclose(SOS[c] * frac[mine[a]], b, rel_tol=1e-12)
                 for (c, a), b in saved.items() if a in mine)
        check("reproduces_results_final_budgets", ok and len([k for k in saved if k[1] in mine]) == 18,
              "18 saved $200/g output-share budgets (incl. nitrogen SOS 62) reproduced to 1e-12")
    units = {c: impacts[c]["unit"] for c in SOS}
    expected = {"Climate Change": "W/m²", "Change in Biosphere Integrity": "%", "Ocean Acidification": "Ωarag",
                "Stratospheric Ozone Depletion": "DU", "Phosphorus Cycle": "Tg P/year", "Nitrogen Cycle": "Tg N/year",
                "Freshwater Use": "km³/year", "Atmospheric Aerosol Loading": "AOD", "Land-system Change": "km2"}
    check("impact_units_match_sos_units", all(expected[c] in units[c] for c in SOS),
          "each impact is in the native unit of its SOS (impact and budget share one unit)")
    failed = [c for c in checks if not c["passed"]]
    if failed:
        raise AssertionError("Validation failed: " + "; ".join(f"{c['check']}: {c['detail']}" for c in failed))
    return checks


# ---------------------------------------------------------------------------------- chart
CHART_METHODS = [  # (method_id, legend label, light colour, dark colour, marker)
    ("legacy_0.1pct_totalFCE", "Historical: illustrative 0.1% × total FCE", "#6250d6", "#9085e9", "square"),
    ("output_cost_totalGVA", "Primary: cost-floor output share × total GVA", "#2a78d6", "#3987e5", "circle"),
    ("output_cost_totalFCE", "Primary companion: cost-floor output share × total FCE", "#1baf7a", "#199e70", "diamond"),
    ("output_price200_totalGVA", "Conditional: $200/g output share × total GVA", "#eb6834", "#d95926", "triangle"),
]
SHORT = {"Climate Change": "Climate change", "Ocean Acidification": "Ocean acidification",
         "Atmospheric Aerosol Loading": "Aerosol loading", "Phosphorus Cycle": "Phosphorus cycle",
         "Change in Biosphere Integrity": "Biosphere integrity", "Freshwater Use": "Freshwater use",
         "Stratospheric Ozone Depletion": "Ozone depletion", "Nitrogen Cycle": "Nitrogen cycle",
         "Land-system Change": "Land-system change"}


def _marker(shape, x, y, cls):
    if shape == "circle":
        return f'<circle class="{cls}" cx="{x:.1f}" cy="{y:.1f}" r="5.5"/>'
    if shape == "square":
        return f'<rect class="{cls}" x="{x - 5:.1f}" y="{y - 5:.1f}" width="10" height="10" rx="1.5"/>'
    if shape == "diamond":
        return f'<path class="{cls}" d="M{x:.1f} {y - 6.5:.1f} L{x + 6.5:.1f} {y:.1f} L{x:.1f} {y + 6.5:.1f} L{x - 6.5:.1f} {y:.1f} Z"/>'
    return f'<path class="{cls}" d="M{x:.1f} {y - 6.5:.1f} L{x + 6.5:.1f} {y + 5:.1f} L{x - 6.5:.1f} {y + 5:.1f} Z"/>'


def _style(series):
    light = "".join(f".s{i}{{fill:{c};}}" for i, (_, _, c, _, _) in enumerate(series))
    dark = "".join(f".s{i}{{fill:{c};}}" for i, (_, _, _, c, _) in enumerate(series))
    return (f"<style>.bg{{fill:#fcfcfb}}.t1{{fill:#0b0b0b}}.t2{{fill:#52514e}}.grid{{stroke:#e4e3df}}"
            f".ref{{stroke:#0b0b0b}}.ring{{stroke:#fcfcfb;stroke-width:2}}{light}"
            f"@media (prefers-color-scheme: dark){{.bg{{fill:#1a1a19}}.t1{{fill:#f0efec}}.t2{{fill:#c3c2b7}}"
            f".grid{{stroke:#34332f}}.ref{{stroke:#f0efec}}.ring{{stroke:#1a1a19}}{dark}}}</style>")


def draw_utilisation_chart(path, rows):
    pct = {(r["category"], r["method_id"]): r["utilisation_percent"] for r in rows}
    cats = sorted(SOS, key=lambda c: -pct[(c, "output_cost_totalGVA")])
    lo, hi = 0.001, 1000.0
    left, right, top, row_h = 190, 860, 118, 46
    dodge = (-13.5, -4.5, 4.5, 13.5)
    width, height = 900, top + row_h * len(cats) + 70

    def X(v):
        return left + (math.log10(max(v, lo)) - math.log10(lo)) / (math.log10(hi) - math.log10(lo)) * (right - left)

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
             f'font-family="Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">',
             _style(CHART_METHODS), f'<rect class="bg" width="{width}" height="{height}"/>',
             '<title id="t">PB budget utilisation by allocation method</title>',
             '<desc id="d">Utilisation of the allocated budget for nine PB indicators under four allocation methods, '
             'log scale; 100% marks the allocated limit. Values are in utilisation_table.csv.</desc>',
             '<text class="t1" x="20" y="30" font-size="17" font-weight="600">PB budget utilisation by allocation method</text>',
             '<text class="t2" x="20" y="50" font-size="12">Saved two-stage network, 861 batches/yr, incomplete characterised subtotal. '
             'Log scale; 100% = allocated budget.</text>']
    for i, (_, label, _, _, shape) in enumerate(CHART_METHODS):
        lx, ly = 20 + (i % 2) * 440, 74 + (i // 2) * 20
        parts.append(_marker(shape, lx + 6, ly - 4, f"s{i}"))
        parts.append(f'<text class="t1" x="{lx + 18}" y="{ly}" font-size="12">{label}</text>')
    axis_y = top + row_h * len(cats)
    for tick in (0.001, 0.01, 0.1, 1, 10, 100, 1000):
        x = X(tick)
        parts.append(f'<line class="grid" x1="{x:.1f}" y1="{top - 8}" x2="{x:.1f}" y2="{axis_y}" stroke-width="1"/>')
        lab = f"{tick:g}%" if tick < 1 else f"{tick:,.0f}%"
        parts.append(f'<text class="t2" x="{x:.1f}" y="{axis_y + 18}" font-size="11" text-anchor="middle">{lab}</text>')
    parts.append(f'<line class="ref" x1="{X(100):.1f}" y1="{top - 12}" x2="{X(100):.1f}" y2="{axis_y}" stroke-width="2" stroke-dasharray="5 3"/>')
    parts.append(f'<text class="t1" x="{X(100) + 6:.1f}" y="{top - 14}" font-size="11" font-weight="600">100% limit</text>')
    for r, cat in enumerate(cats):
        y = top + row_h * r + row_h / 2
        parts.append(f'<text class="t1" x="{left - 12}" y="{y + 4:.1f}" font-size="12.5" text-anchor="end">{SHORT[cat]}</text>')
        for i, (mid, label, _, _, shape) in enumerate(CHART_METHODS):
            v = pct[(cat, mid)]
            parts.append(f'<g><title>{SHORT[cat]} | {label}: {v:.3g}%</title>{_marker(shape, X(v), y + dodge[i], f"s{i} ring")}</g>')
            if cat == "Climate Change":
                parts.append(f'<text class="t1" x="{X(v) + 10:.1f}" y="{y + dodge[i] + 3.5:.1f}" font-size="10">{v:.3g}%</text>')
    parts.append(f'<text class="t2" x="{left}" y="{axis_y + 40}" font-size="11">Utilisation = annual impact ÷ allocated budget. '
                 'Below 100% applies only to the characterised subtotal; it does not establish absolute sustainability.</text>')
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n", encoding="utf-8")


def draw_price_chart(path, price_rows, floor):
    series = [("total GVA", "Climate, output share × total GVA", "#2a78d6", "#3987e5", "circle"),
              ("total FCE", "Climate, output share × total FCE", "#1baf7a", "#199e70", "diamond")]
    pts = {s[0]: [(r["unit_value_usd2019_per_g"], r["utilisation_percent"]) for r in price_rows
                  if r["category"] == "Climate Change" and r["sector_factor_type"] == s[0]] for s in series}
    left, right, top, bottom = 90, 840, 100, 400
    width, height = 900, 460
    xl, xh, yl, yh = 20, 5000, 0.1, 1000

    def X(v):
        return left + (math.log10(v) - math.log10(xl)) / (math.log10(xh) - math.log10(xl)) * (right - left)

    def Y(v):
        return bottom - (math.log10(v) - math.log10(yl)) / (math.log10(yh) - math.log10(yl)) * (bottom - top)

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
             f'font-family="Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">',
             _style(series).replace(".s0{", ".l0{stroke:#2a78d6;fill:none}.s0{").replace(".s1{", ".l1{stroke:#1baf7a;fill:none}.s1{"),
             f'<rect class="bg" width="{width}" height="{height}"/>',
             '<title id="t">Climate utilisation versus assumed mAb value</title>',
             '<desc id="d">Climate-change budget utilisation falls in inverse proportion to the assumed ex-works mAb value. '
             'Values are in price_sensitivity.csv.</desc>',
             '<text class="t1" x="20" y="30" font-size="17" font-weight="600">Climate utilisation versus assumed mAb value</text>',
             '<text class="t2" x="20" y="50" font-size="12">Turnover-type allocation scales the budget linearly with price, so utilisation is inversely proportional to price.</text>']
    for i, (_, label, _, _, shape) in enumerate(series):
        lx = 20 + i * 330
        parts.append(_marker(shape, lx + 6, 70, f"s{i}"))
        parts.append(f'<text class="t1" x="{lx + 18}" y="74" font-size="12">{label}</text>')
    for t in (20, 50, 100, 200, 500, 1000, 2000, 5000):
        parts.append(f'<line class="grid" x1="{X(t):.1f}" y1="{top}" x2="{X(t):.1f}" y2="{bottom}"/>')
        parts.append(f'<text class="t2" x="{X(t):.1f}" y="{bottom + 18}" font-size="11" text-anchor="middle">${t:,}</text>')
    for t in (0.1, 1, 10, 100, 1000):
        parts.append(f'<line class="grid" x1="{left}" y1="{Y(t):.1f}" x2="{right}" y2="{Y(t):.1f}"/>')
        parts.append(f'<text class="t2" x="{left - 8}" y="{Y(t) + 4:.1f}" font-size="11" text-anchor="end">{t:g}%</text>')
    parts.append(f'<text class="t2" x="{(left + right) / 2}" y="{bottom + 40}" font-size="12" text-anchor="middle">'
                 'Ex-works unit value of bulk mAb (USD2019 per g, log scale)</text>')
    parts.append(f'<line class="ref" x1="{left}" y1="{Y(100):.1f}" x2="{right}" y2="{Y(100):.1f}" stroke-width="2" stroke-dasharray="5 3"/>')
    parts.append(f'<text class="t1" x="{right - 4}" y="{Y(100) - 6:.1f}" font-size="11" font-weight="600" text-anchor="end">100% limit</text>')
    for v, lab in ((floor, f"SuperPro cost ${floor:.2f}/g (verified)"), (200, "$200/g (unsourced)")):
        parts.append(f'<line class="ref" x1="{X(v):.1f}" y1="{top}" x2="{X(v):.1f}" y2="{bottom}" stroke-width="1" stroke-dasharray="2 3"/>')
        parts.append(f'<text class="t2" x="{X(v) + (4 if v == 200 else -4):.1f}" y="{top + 12}" font-size="11" '
                     f'text-anchor="{"start" if v == 200 else "end"}">{lab}</text>')
    for i, (key, label, _, _, shape) in enumerate(series):
        line = " ".join(f"{'M' if k == 0 else 'L'}{X(p):.1f} {Y(u):.1f}" for k, (p, u) in enumerate(pts[key]) if xl <= p <= xh)
        parts.append(f'<path class="l{i}" d="{line}" stroke-width="2"/>')
        for p, u in pts[key]:
            if p in (floor, 200):
                parts.append(f'<g><title>{label} at ${p:.2f}/g: {u:.3g}%</title>{_marker(shape, X(p), Y(u), f"s{i} ring")}</g>')
                parts.append(f'<text class="t1" x="{X(p) + 9:.1f}" y="{Y(u) + (-6 if i == 0 else 14):.1f}" font-size="11">{u:.3g}%</text>')
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------------- export
def wide_table(methods, rows):
    order = ["output_cost_totalGVA", "output_cost_totalFCE", "output_price200_totalGVA", "output_price200_totalFCE",
             "consumption_cost", "consumption_price200", "legacy_0.1pct_totalFCE", "legacy_0.1pct_totalGVA"]
    idx = {(r["category"], r["method_id"]): r for r in rows}
    out = []
    for cat in SOS:
        rec = dict(category=cat, unit=idx[(cat, order[0])]["unit"], annual_impact=idx[(cat, order[0])]["annual_impact"])
        for mid in order:
            rec[f"budget__{mid}"] = idx[(cat, mid)]["allocated_budget"]
            rec[f"utilisation_pct__{mid}"] = idx[(cat, mid)]["utilisation_percent"]
            rec[f"exceeded__{mid}"] = idx[(cat, mid)]["budget_exceeded"]
        out.append(rec)
    return out


def export(output):
    output.mkdir(parents=True, exist_ok=True)
    inputs = json.loads(INPUTS.read_text())
    exio = json.loads(EXIO.read_text())
    keys = [(s["region"], s["sector"]) for s in exio["sectors"]]
    factors, sums = load_factors(keys)
    impacts = load_impacts()
    methods, context = build_methods(inputs, exio, factors)
    checks = validate(inputs, exio, factors, sums, methods, context, impacts)
    rows = budget_rows(methods, impacts)
    price_rows, breakeven = price_sensitivity(context, impacts)
    sectors = sector_sensitivity(exio, factors, context, impacts)

    write_csv(output / "allocation_methods.csv", methods)
    write_csv(output / "budget_comparison_long.csv", rows)
    write_csv(output / "utilisation_table.csv", wide_table(methods, rows))
    write_csv(output / "price_sensitivity.csv", price_rows)
    write_csv(output / "breakeven_unit_value.csv", breakeven)
    write_csv(output / "sector_sensitivity.csv", sectors)
    (output / "validation.json").write_text(json.dumps(dict(passed=True, checks=checks), indent=1) + "\n")
    draw_utilisation_chart(output / "utilisation_comparison.svg", rows)
    draw_price_chart(output / "climate_price_sensitivity.svg", price_rows,
                     context["values"]["superpro_unit_production_cost"]["usd_per_g"])
    sources = [INPUTS, EXIO, FACTORS, CF_WORKBOOK, IMPACTS, SAVED_COMPARISON, MILP_COMPARISON, Path(__file__)]
    produced = sorted(p for p in output.iterdir() if p.is_file() and p.name != "provenance.json")
    provenance = dict(generated_by="07_PB/tools/allocation_review.py", reference_case=REFERENCE_CASE,
                      inputs={str(p.relative_to(REPO)): sha256(p) for p in sources if p.is_file()},
                      outputs={p.name: sha256(p) for p in produced},
                      note="Deterministic: rerunning with unchanged inputs reproduces these output hashes.")
    (output / "provenance.json").write_text(json.dumps(provenance, indent=1) + "\n")
    return methods, rows, checks


def main():
    parser = argparse.ArgumentParser(description="PB allocation review")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    methods, rows, checks = export(args.output)
    print(f"{len(checks)} validation checks passed; wrote {args.output}")
    for m in methods:
        clim = next(r for r in rows if r["method_id"] == m["method_id"] and r["category"] == "Climate Change")
        print(f"  {m['method_id']:<28} share {m['network_share']:.6%}  SOS fraction {m['sos_fraction']:.4e}  "
              f"climate {clim['utilisation_percent']:8.2f}%")


if __name__ == "__main__":
    main()
