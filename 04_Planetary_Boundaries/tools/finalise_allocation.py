"""Final PB allocation results: total GVA (Hartmann et al. 2026, Eq. 7).

Ability to pay and the FCE variants were archived on 24 Nov 2026 (archive/allocation_multimethod_20261124/,
which also holds the earlier two-method version of this script and its outputs).

Reads only committed files and writes 04_Planetary_Boundaries/results_allocation_final/:
  utilisation_summary.csv     nine indicators: budget, impact, % of budget used, exceeded flag
  budgets_long.csv            every value basis x indicator (budget, impact, utilisation)
  sensitivity_climate.csv     climate utilisation under every documented total-GVA variant
  envelope_climate.csv        value basis x input origin combinations
  crossed_climate_*.csv       input origin x population weights x value basis
  regional_contributions.csv  where the budget comes from (EXIOBASE region shares)
  milp_budgets.json           budget vector for the joint MILP
  utilisation_by_boundary.svg, climate_sensitivity.svg
  validation.json, provenance.json

Run from the repository root:
    .venv/bin/python -B 04_Planetary_Boundaries/tools/finalise_allocation.py
"""
import csv
import hashlib
import json
import math
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pb_allocation as pa  # noqa: E402

OUT = ROOT / "results_allocation_final"
VERIFY = ROOT / "data/total_gva_verification_2022.json"
IMPACTS_SHA256 = "4105bad8512fb919e2c079c6c5dc27a962d4f92ba9712d36cbf557f8144c4cd5"  # lcia/results/annual_impacts.csv
AUDIT = ROOT / "data/audit_from_raw_2022.json"
SHORT = {"Climate Change": "Climate change", "Ocean Acidification": "Ocean acidification",
         "Atmospheric Aerosol Loading": "Aerosol loading", "Phosphorus Cycle": "Phosphorus cycle",
         "Change in Biosphere Integrity": "Biosphere integrity", "Freshwater Use": "Freshwater use",
         "Stratospheric Ozone Depletion": "Ozone depletion", "Nitrogen Cycle": "Nitrogen cycle",
         "Land-system Change": "Land-system change"}
ORIGIN_LABELS = {"network_costs": "inputs: network cost structure",
                 "network_costs_high_income_suppliers": "inputs: network costs, high-income suppliers",
                 "network_costs_all_purchases_imported": "inputs: all purchased goods imported",
                 "domestic_only": "inputs: all from UK (bound)",
                 "full_supply_chain": "inputs: full-supply-chain regional split"}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_csv(path, rows):
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def fmt(v):
    return float(f"{v:.6g}")


# --------------------------------------------------------------------------- tables
def long_rows(impacts):
    rows = []
    for basis in pa.VALUE_BASES:
        a = pa.allocate("total_gva", basis)
        u = pa.utilisation(impacts, a.budgets)
        for c in pa.CATEGORIES:
            rows.append(dict(method="total_gva", value_basis=basis, category=c, unit=impacts[c]["unit"],
                             global_sos=pa.SOS[c], sector_factor=fmt(a.sector_factor),
                             network_share=fmt(a.network_share), sos_fraction=fmt(a.sos_fraction),
                             budget=fmt(a.budgets[c]), annual_impact=fmt(impacts[c]["value"]),
                             utilisation_pct=fmt(100 * u[c]), exceeded="YES" if u[c] > 1 else "no"))
    return rows


def summary_rows(impacts):
    a = pa.allocate()
    u = pa.utilisation(impacts, a.budgets)
    return [dict(category=c, unit=impacts[c]["unit"], global_sos=pa.SOS[c], annual_impact=fmt(impacts[c]["value"]),
                 total_gva_budget=fmt(a.budgets[c]), total_gva_pct=round(100 * u[c], 4),
                 exceeded="YES" if u[c] > 1 else "no")
            for c in sorted(pa.CATEGORIES, key=lambda c: -u[c])]


def sensitivity_rows(impacts):
    climate = impacts["Climate Change"]["value"]
    out = []

    def add(variant, note, **kw):
        a = pa.allocate("total_gva", **kw)
        out.append(dict(method="total_gva", variant=variant, value_basis=a.value_basis, input_origin=a.input_origin,
                        population_case=a.population_case, sos_fraction=fmt(a.sos_fraction),
                        climate_pct=round(100 * climate / a.budgets["Climate Change"], 3), note=note))

    add("central", "SuperPro cost, 2022 weights")
    add("no 2019-2022 price inflation", "Flat price scenario", value_basis="cost_no_inflation")
    add("cost + SIC 21.1 operating margin", "Illustrative gross margin uplift (basic pharmaceutical products)",
        value_basis="cost_plus_margin_SIC21.1")
    add("cost + SIC 21 operating margin", "Illustrative gross margin uplift (all pharmaceuticals)",
        value_basis="cost_plus_margin_SIC21")
    for series in ("C211", "C212"):
        add(f"ONS {series} price index", "Domestic output price index proxy", value_basis=f"cost_ppi_{series}")
    for case, label in (("hartmann_normalised", "Hartmann weights normalised"),
                        ("worldbank_hartmann", "World Bank, Hartmann mapping"),
                        ("worldbank_EXIO3", "World Bank, EXIO3 mapping")):
        add(label, "Population-weight scenario", population_case=case)
    for origin, label in ORIGIN_LABELS.items():
        add(label, pa.INPUT_ORIGINS[origin], input_origin=origin)
    return out


def envelope_rows(impacts):
    """Climate utilisation for every value basis x input origin combination (assumptions compound)."""
    climate = impacts["Climate Change"]["value"]
    combos = [(b, o, 100 * climate / pa.budget_vector("total_gva", b, o)["Climate Change"])
              for b in pa.VALUE_BASES for o in pa.INPUT_ORIGINS]
    lo, hi = min(c[2] for c in combos), max(c[2] for c in combos)
    return [dict(method="total_gva", value_basis=b, input_origin=o, climate_pct=round(u, 3),
                 exceeded="YES" if u > 100 else "no", extreme="min" if u == lo else ("max" if u == hi else ""))
            for b, o, u in combos]


def crossed_climate_rows(impacts):
    """Discrete stress tests. Procurement, population weights and output valuation vary independently.
    The archived pipeline's physical-inventory replay scenarios are not available for Alfie's inventory."""
    inventory = {"reference": impacts["Climate Change"]["value"]}
    shares = {basis: pa.network_share(basis) for basis in pa.VALUE_BASES}
    climate_sos = pa.SOS["Climate Change"]
    rows = []
    for origin, case in product(pa.INPUT_ORIGINS, pa.POPULATION_CASES):
        factor = pa.allocate("total_gva", input_origin=origin, population_case=case).sector_factor
        for basis, share in shares.items():
            budget = climate_sos * factor * share
            for name, impact in inventory.items():
                rows.append(dict(method="total_gva", value_basis=basis, input_origin=origin, weight_case=case,
                                 inventory_case=name, budget_W_m2=budget, impact_W_m2=impact,
                                 climate_pct=100 * impact / budget))
    return rows


def crossed_climate_extrema(rows):
    return [dict(extreme=pick.__name__, **pick(rows, key=lambda row: row["climate_pct"])) for pick in (min, max)]


def regional_rows():
    d = pa.exiobase_terms()
    alpha, alpha_net = pa.input_shares("sector_average"), pa.input_shares("network_costs")
    share, share_net = pa.regional_contributions(), pa.regional_contributions("network_costs")
    pop = pa.population_weights()
    gva = dict(zip(d["regions"], d["gva_by_region_eur_m"]))
    income = json.loads(pa.WORLDBANK_WEIGHTS.read_text())["region_income_group"]
    rows = [dict(region=r, income_group=income[r], input_share_sector_average=fmt(alpha[r]),
                 input_share_network_costs=fmt(alpha_net[r]), population_weight=fmt(pop[r]),
                 sos_per_eur_gva_vs_GB=fmt((pop[r] / gva[r]) / (pop["GB"] / gva["GB"])),
                 share_of_total_gva_budget=fmt(share[r]),
                 share_of_total_gva_budget_network_costs=fmt(share_net[r])) for r in d["regions"]]
    return sorted(rows, key=lambda r: -r["share_of_total_gva_budget"])


def milp_record(impacts):
    a = pa.allocate()
    return dict(
        description=("Annual PB budgets for the saved UK mAb network (4,003.65 kg/yr bulk drug substance), native "
                     "PBAESA control-variable units, 2022. Use as fixed parameters: never as decision variables."),
        default_method="total_gva", value_basis="cost", status="exploratory fixed-budget scenario",
        reference=dict(annual_mass_kg=pa.annual_mass_kg(), product_gate="Bulk mAb drug substance",
                       numerator="Partial characterised two-stage inventory", input_origin="sector_average",
                       population_case="hartmann_reference", output_value_note=pa.VALUE_BASES["cost"]),
        formula="budget_c = SOS_c x AF x (V_net / x_GB,Chemicals nec)",
        units={c: impacts[c]["unit"] for c in pa.CATEGORIES}, global_sos=pa.SOS,
        methods={"total_gva": dict(label=a.method.label, role=a.method.role, geography=a.method.geography,
                                   value_perspective=a.method.value, sector_factor=a.sector_factor,
                                   network_share=a.network_share, sos_fraction=a.sos_fraction, budgets=a.budgets)},
        sensitivity_sos_fractions={"total_gva": {f"{b}|{o}": pa.allocate("total_gva", b, o).sos_fraction
                                                 for b in pa.VALUE_BASES for o in pa.INPUT_ORIGINS}},
        sensitivity_note=("Each sensitivity is the global SOS vector times the listed fraction "
                          "(key = value_basis|input_origin). Run MILP sensitivities by rescaling, not by "
                          "letting the solver choose a variant."),
        archived_methods=("ability to pay and total FCE variants: archive/allocation_multimethod_20261124/"))


# --------------------------------------------------------------------------- validation
def validate(impacts):
    checks = []

    def check(name, ok, detail):
        checks.append(dict(check=name, passed=bool(ok), detail=detail))

    v = json.loads(VERIFY.read_text())["target"]
    eq7 = pa.allocate().sector_factor
    pub = pa.sector_factor(pa.total_gva_terms("published"), pa.population_weights())
    check("eq7_factor_two_independent_routes", math.isclose(eq7, v["af_eq7"], rel_tol=1e-9),
          f"A-based extract {eq7:.10e} vs Z/solve-based {v['af_eq7']:.10e}")
    check("pbaesa_formula_reproduces_published", math.isclose(v["af_pbaesa_formula"], v["af_published"], rel_tol=1e-6),
          f"broadcasting formula {v['af_pbaesa_formula']:.10e} vs workbook {v['af_published']:.10e}")
    check("published_factor_differs_from_eq7", abs(v["af_eq7_over_published"] - 1) > 0.1,
          f"Eq.7 / published = {v['af_eq7_over_published']:.4f}")
    check("published_multiplier_reproduces_workbook", math.isclose(pub, v["af_published"], rel_tol=1e-9), f"{pub:.10e}")
    check("total_gva_equals_output_for_target", abs(v["vL"] - 1) < 1e-6,
          f"(vL)_j = {v['vL']:.9f}; m_j GVA_j = {v['total_gva_eq7_eur_m']:.2f} vs x_j {v['gross_output_eur_m']:.2f} M EUR")
    pop_wb = pa.geographical_weights("worldbank_hartmann")
    pop_pb = pa.population_weights()
    worst = max(abs(pop_wb[r] / pop_pb[r] - 1) for r in pop_pb)
    check("country_mapping_matches_pbaesa_population", worst < 0.07 and abs(pop_wb["GB"] / pop_pb["GB"] - 1) < 0.01,
          f"worst regional population-share deviation {100 * worst:.1f}%, GB {100 * (pop_wb['GB'] / pop_pb['GB'] - 1):+.2f}%")
    check("population_weights_sum_to_one", abs(sum(pop_pb.values()) - 1) < 1e-3, f"sum {sum(pop_pb.values()):.9f}")
    a = pa.allocate()
    hand = pa.SOS["Climate Change"] * eq7 * pa.network_value_eur_m() / pa.exiobase_terms()["target"]["gross_output"]
    check("budget_equals_hand_arithmetic", math.isclose(a.budgets["Climate Change"], hand, rel_tol=1e-12), f"{hand:.6e} W/m2")
    check("network_value_matches_previous_review", math.isclose(pa.network_value_eur_m(), 378.4, rel_tol=1e-3),
          f"{pa.network_value_eur_m():.3f} M EUR2022")
    for origin in pa.INPUT_ORIGINS:
        s = pa.input_shares(origin)
        check(f"input_shares_sum_to_one_{origin}", abs(sum(s.values()) - 1) < 1e-12 and min(s.values()) >= 0,
              f"foreign share {1 - s['GB']:.4f}")
    if AUDIT.exists():
        aud = json.loads(AUDIT.read_text())
        climate = impacts["Climate Change"]["value"]
        dev = abs(100 * climate / a.budgets["Climate Change"] / aud["climate_utilisation_pct"]["total_gva_eq7"] - 1)
        check("independent_raw_audit_agrees", dev < 1e-9,
              f"climate result recomputed from raw EXIOBASE/World Bank/SuperPro; rel. deviation {dev:.1e}")
        sos = aud["checks"]["sos_code_vs_workbook"]
        check("sos_matches_pbaesa_code_and_cf_workbook",
              all(math.isclose(pa.SOS[c], code) and (wbv is None or math.isclose(code, wbv)) for c, (code, wbv) in sos.items()),
              "nine SOS values (nitrogen from PBAESA code; eight also in the CF workbook)")
    check("impacts_unchanged", sha256(pa.IMPACTS) == IMPACTS_SHA256, "lcia/results/annual_impacts.csv hash")
    failed = [c for c in checks if not c["passed"]]
    if failed:
        raise AssertionError("; ".join(f"{c['check']}: {c['detail']}" for c in failed))
    return checks


# --------------------------------------------------------------------------- charts (hand-written SVG)
STYLE = ("<style>.bg{fill:#fcfcfb}.t1{fill:#0b0b0b}.t2{fill:#52514e}.grid{stroke:#e4e3df}.ref{stroke:#0b0b0b}"
         ".over{fill:#f3f2ef}.s1{fill:#2a78d6}.ring{stroke:#fcfcfb}"
         ".halo{stroke:#fcfcfb;stroke-width:4px;paint-order:stroke;stroke-linejoin:round}"
         "@media (prefers-color-scheme: dark){.bg{fill:#1a1a19}.t1{fill:#f0efec}.t2{fill:#c3c2b7}.grid{stroke:#34332f}"
         ".ref{stroke:#f0efec}.over{fill:#24231f}.s1{fill:#3987e5}.ring{stroke:#1a1a19}.halo{stroke:#1a1a19}}</style>")


def chart_boundaries(path, rows):
    """Dot plot, log x (0.01%-1000%), total GVA utilisation per boundary."""
    left, right, top, row_h = 190, 840, 90, 34
    width, height = 900, top + len(rows) * row_h + 60
    lo, hi = -2.0, 3.0
    X = lambda pct: left + (math.log10(max(pct, 10 ** lo)) - lo) / (hi - lo) * (right - left)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
         'font-family="Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">', STYLE,
         f'<rect class="bg" width="{width}" height="{height}"/>',
         '<title id="t">PB budget utilisation by boundary: total GVA</title>',
         '<desc id="d">Log-scale utilisation (% of allocated budget) for nine PBAESA indicators. Values in utilisation_summary.csv.</desc>',
         '<text class="t1" x="20" y="30" font-size="17" font-weight="600">Share of allocated PB budget used, by boundary (total GVA)</text>',
         '<text class="t2" x="20" y="50" font-size="12">Saved two-stage network, 2022, SuperPro cost valuation, Alfie PB_LCIA factors; '
         'incomplete characterised subtotal. Log scale; 100% = allocated budget.</text>']
    axis_y = top + len(rows) * row_h
    p.append(f'<rect class="over" x="{X(100):.1f}" y="{top - 8}" width="{right - X(100):.1f}" height="{axis_y - top + 8}"/>')
    p.append(f'<text class="t2" x="{(X(100) + right) / 2:.1f}" y="{top - 14}" font-size="11" text-anchor="middle">budget exceeded</text>')
    for e in range(int(lo), int(hi) + 1):
        v = 10 ** e
        p.append(f'<line class="grid" x1="{X(v):.1f}" y1="{top - 8}" x2="{X(v):.1f}" y2="{axis_y}"/>'
                 f'<text class="t2" x="{X(v):.1f}" y="{axis_y + 16}" font-size="11" text-anchor="middle">{v:g}%</text>')
    p.append(f'<line class="ref" x1="{X(100):.1f}" y1="{top - 8}" x2="{X(100):.1f}" y2="{axis_y}" stroke-width="2" stroke-dasharray="5 3"/>')
    for k, r in enumerate(rows):
        y = top + k * row_h + row_h / 2
        g = r["total_gva_pct"]
        p.append(f'<text class="t1" x="{left - 12}" y="{y + 4:.1f}" font-size="12" text-anchor="end">{SHORT[r["category"]]}</text>')
        p.append(f'<g><title>{SHORT[r["category"]]}, total GVA: {g:.3g}%</title>'
                 f'<circle class="s1 ring" cx="{X(g):.1f}" cy="{y:.1f}" r="6" stroke-width="2"/></g>')
        p.append(f'<text class="t1 halo" x="{X(g) + 10:.1f}" y="{y + 4:.1f}" font-size="11">{g:.3g}%</text>')
    p.append("</svg>")
    Path(path).write_text("\n".join(p) + "\n", encoding="utf-8")


def chart_sensitivity(path, rows):
    left, right, top, bar_h, gap, vmax = 330, 810, 80, 18, 9, 250.0
    width, height = 900, top + len(rows) * (bar_h + gap) + 60
    X = lambda v: left + min(v, vmax) / vmax * (right - left)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
         'font-family="Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">', STYLE,
         f'<rect class="bg" width="{width}" height="{height}"/>',
         '<title id="t">Climate utilisation: sensitivity of the total-GVA budget</title>',
         '<desc id="d">Bar length is climate budget utilisation in percent, linear from zero, capped at 250%. '
         'Values in sensitivity_climate.csv.</desc>',
         '<text class="t1" x="20" y="30" font-size="17" font-weight="600">Climate utilisation under documented total-GVA variants</text>',
         '<text class="t2" x="20" y="50" font-size="12">Linear scale from 0; bars capped at 250% (value printed). 100% = allocated budget.</text>']
    axis_y = top + len(rows) * (bar_h + gap)
    for tick in (0, 50, 100, 150, 200, 250):
        p.append(f'<line class="grid" x1="{X(tick):.1f}" y1="{top - 6}" x2="{X(tick):.1f}" y2="{axis_y}"/>'
                 f'<text class="t2" x="{X(tick):.1f}" y="{axis_y + 16}" font-size="11" text-anchor="middle">{tick}%</text>')
    p.append(f'<line class="ref" x1="{X(100):.1f}" y1="{top - 10}" x2="{X(100):.1f}" y2="{axis_y}" stroke-width="2" stroke-dasharray="5 3"/>')
    for k, r in enumerate(rows):
        y = top + k * (bar_h + gap)
        v = r["climate_pct"]
        p.append(f'<text class="t1" x="{left - 10}" y="{y + bar_h / 2 + 4:.1f}" font-size="11" text-anchor="end">{r["variant"]}</text>')
        p.append(f'<g><title>{r["variant"]}: {v:.1f}%</title><rect class="s1" x="{left}" y="{y}" '
                 f'width="{max(X(v) - left, 1):.1f}" height="{bar_h}" rx="4"/></g>')
        lx = X(100) + 6 if 85 < v < 100 else X(v) + 6
        p.append(f'<text class="t1 halo" x="{lx:.1f}" y="{y + bar_h / 2 + 4:.1f}" font-size="11">'
                 f'{v:,.1f}%{" ▸" if v > vmax else ""}</text>')
    p.append(f'<text class="t2" x="20" y="{axis_y + 40}" font-size="11">One assumption changed at a time. Combined extremes '
             'are in envelope_climate.csv and crossed_climate_extrema.csv.</text></svg>')
    Path(path).write_text("\n".join(p) + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- main
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    impacts = pa.load_impacts()
    checks = validate(impacts)
    summary = summary_rows(impacts)
    sens = sensitivity_rows(impacts)
    write_csv(OUT / "utilisation_summary.csv", summary)
    write_csv(OUT / "budgets_long.csv", long_rows(impacts))
    write_csv(OUT / "sensitivity_climate.csv", sens)
    write_csv(OUT / "regional_contributions.csv", regional_rows())
    write_csv(OUT / "envelope_climate.csv", envelope_rows(impacts))
    crossed = crossed_climate_rows(impacts)
    write_csv(OUT / "crossed_climate_sensitivity.csv", crossed)
    write_csv(OUT / "crossed_climate_extrema.csv", crossed_climate_extrema(crossed))
    (OUT / "milp_budgets.json").write_text(json.dumps(milp_record(impacts), indent=1) + "\n")
    chart_boundaries(OUT / "utilisation_by_boundary.svg", summary)
    chart_sensitivity(OUT / "climate_sensitivity.svg", sens)
    (OUT / "validation.json").write_text(json.dumps(dict(passed=True, checks=checks), indent=1) + "\n")
    inputs = [pa.EXIO_TERMS, pa.WORLDBANK_WEIGHTS, pa.ECON_INPUTS, pa.ONS_ABS, pa.IMPACTS, pa.NETWORK_COSTS,
              pa.AUDIT_TERMS, AUDIT, VERIFY, ROOT / "pb_allocation.py", Path(__file__)]
    outputs = sorted(p for p in OUT.iterdir() if p.is_file() and p.name != "provenance.json")
    (OUT / "provenance.json").write_text(json.dumps(dict(
        inputs={str(p.resolve().relative_to(ROOT.parent)): sha256(p) for p in inputs},
        outputs={p.name: sha256(p) for p in outputs}), indent=1) + "\n")
    print(f"{len(checks)} checks passed")
    for r in summary:
        print(f"  {SHORT[r['category']]:20s} total GVA {r['total_gva_pct']:9.4f}%  exceeded: {r['exceeded']}")


if __name__ == "__main__":
    main()
