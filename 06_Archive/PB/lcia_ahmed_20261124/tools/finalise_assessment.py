"""Export reviewed saved PB subtotals and explicitly conditional budget comparisons.

Run from any directory with Python 3.11+. This script imports neither Brightway nor
the MILP, changes no source results, and performs no optimisation. No unverified
network entitlement is promoted to a verified budget.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LATEST = ROOT / "review/exploratory_readiness_20261116"
ALLOCATIONS = (
    "direct final consumption expenditure", "total final consumption expenditure",
    "direct gross value added", "total gross value added",
)
LIMITATION = (
    "INCOMPLETE characterised subtotal; conditional partial fabrication; unverified "
    "electricity replication and TPE inventory; missing logistics/cold chain, "
    "materials, heat conversion, reuse increments and elementary-flow CFs"
)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    if not rows:
        raise ValueError(f"Refusing empty result: {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def positive(value, label):
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{label} must be finite and positive")
    return value


def metrics(impact, budget):
    """Null entitlement is unavailable; never interpret null as zero or within."""
    impact = float(impact)
    if not math.isfinite(impact):
        raise ValueError("Impact must be finite")
    if budget is None:
        return dict(ratio=None, percent_used=None, percent_above_or_below=None,
                    above_or_below="unavailable", limit_status="UNAVAILABLE")
    ratio = impact / positive(budget, "Budget")
    deviation = 100 * (ratio - 1)
    return dict(ratio=ratio, percent_used=100 * ratio,
                percent_above_or_below=deviation,
                above_or_below="above" if deviation > 0 else "below" if deviation < 0 else "at",
                limit_status="EXCEEDS_CONDITIONAL_LIMIT" if ratio > 1 else "WITHIN_CONDITIONAL_LIMIT")


def load_sources():
    paths = {
        "latest_impacts": LATEST / "impact_comparison.json",
        "latest_validation": LATEST / "validation.json",
        "latest_manifest": LATEST / "implementation_manifest.json",
        "latest_summary": LATEST / "assessment_summary.json",
        "allocation_review": ROOT / "review/preconstraint_audit_20261114/allocation_review.json",
        "sector_budgets": ROOT / "results_v2/sector_budgets.csv",
        "economic_evidence_status": ROOT / "data/economic_allocation.json",
        "saved_sites": ROOT.parent / "05_Joint_MILP/results/site_decisions.csv",
        "saved_routes": ROOT.parent / "05_Joint_MILP/results/polymer_routing.csv",
        "decision_coefficients": LATEST / "decision_coefficients.json",
        "original_results": ROOT / "results/network_results.csv",
        "revised_results": ROOT / "results_v2/network_results.csv",
    }
    for path in paths.values():
        if not path.is_file():
            raise FileNotFoundError(f"Required saved evidence unavailable: {path}")
    impacts = json.loads(paths["latest_impacts"].read_text())["results"]
    sectors = read_csv(paths["sector_budgets"])
    allocation = json.loads(paths["allocation_review"].read_text())
    return paths, impacts, sectors, allocation


def validate_sources(impacts, sectors):
    """Fail on duplicate/missing indicators, mismatched units or budget arithmetic."""
    sector_index = {}
    categories = set()
    for row in sectors:
        key = row["category"], row["allocation"]
        if key in sector_index:
            raise ValueError(f"Duplicate sector budget: {key}")
        if row["allocation"] not in ALLOCATIONS:
            raise ValueError(f"Unexpected allocation: {row['allocation']}")
        expected = positive(row["global_sos"], "Global SOS") * positive(row["sector_factor"], "Sector factor")
        if not math.isclose(expected, positive(row["sector_budget"], "Sector budget"), rel_tol=1e-12):
            raise ValueError(f"Inconsistent sector budget: {key}")
        sector_index[key] = row
        categories.add(row["category"])
    if len(categories) != 9 or len(sector_index) != 36:
        raise ValueError("Expected nine indicators and four allocation methods")
    groups = {}
    seen = set()
    for row in impacts:
        group = tuple(row[k] for k in ("case_id", "accounting", "material_scenario", "electricity_scenario"))
        key = (*group, row["category"])
        if key in seen:
            raise ValueError(f"Duplicate impact: {key}")
        seen.add(key)
        groups.setdefault(group, set()).add(row["category"])
        reference = sector_index.get((row["category"], ALLOCATIONS[0]))
        if reference is None or reference["unit"] != row["unit"]:
            raise ValueError(f"Missing indicator or mismatched units: {key}")
        if not math.isfinite(float(row["new_subtotal"])):
            raise ValueError(f"Nonfinite impact: {key}")
    if any(value != categories for value in groups.values()) or len(groups) != 36:
        raise ValueError("Expected complete coverage of both cases, accounting cases and nine scenarios")
    return sector_index


def scenarios(allocation):
    """Use saved shares once; GVA disaggregation is an alternative, not a multiplier."""
    rows = []
    for method in ALLOCATIONS:
        direct = method.startswith("direct")
        scope = "DIAGNOSTIC_SCOPE_MISMATCH: direct sector budget vs whole-chain footprint" if direct else "whole-chain comparison; allocation and inventory remain conditional"
        for name, share, evidence in (
            ("legacy_0.1_percent", 0.001, "ILLUSTRATIVE_LEGACY_SHARE; no measured entitlement"),
            ("conditional_turnover", allocation["network_sector_shares"]["turnover"],
             "CONDITIONAL_ECONOMIC_DISAGGREGATION; turnover approximates output; 2022 fixed reference"),
        ):
            rows.append(dict(allocation_scenario=name, allocation_method=method,
                             network_sector_share=positive(share, "Network sector share"),
                             allocation_status=evidence, scope_status=scope))
        if "gross value added" in method:
            for endpoint in ("low", "high"):
                rows.append(dict(allocation_scenario=f"conditional_gva_{endpoint}",
                                 allocation_method=method,
                                 network_sector_share=positive(allocation["network_sector_shares"][f"gva_{endpoint}"], "GVA share"),
                                 allocation_status="CONDITIONAL_GVA_DISAGGREGATION; sector-average upstream value assumption",
                                 scope_status=scope))
    if any(r["network_sector_share"] > 1 for r in rows):
        raise ValueError("Network economic share exceeds sector")
    return rows


def comparison(impact, sector_index, scenario):
    sector = sector_index[impact["category"], scenario["allocation_method"]]
    budget = float(sector["sector_budget"]) * scenario["network_sector_share"]
    return dict(case_id=impact["case_id"], accounting=impact["accounting"],
                material_scenario=impact["material_scenario"],
                electricity_scenario=impact["electricity_scenario"],
                category=impact["category"], annual_impact=float(impact["new_subtotal"]),
                impact_unit=impact["unit"], allocated_budget=budget, budget_unit=sector["unit"],
                **metrics(impact["new_subtotal"], budget), **scenario,
                minimum_sector_share_required=float(impact["new_subtotal"])/float(sector["sector_budget"]),
                scientific_status=LIMITATION)


def reference(impacts):
    return [r for r in impacts if r["accounting"] == "attributed"
            and r["material_scenario"] == "legacy_foam"
            and r["electricity_scenario"] == "batch_scaled"]


def replay_hotspots(paths, current):
    """Multiply exported coefficients by saved decisions; never attach them to MILP."""
    coefficients = json.loads(paths['decision_coefficients'].read_text())['rows']
    sites, routes = read_csv(paths['saved_sites']), read_csv(paths['saved_routes'])
    output=[]
    for case in ('two_stage','joint'):
        ss=[r for r in sites if r['case_id']==case]
        totals={}
        for r in coefficients:
            if r['accounting']!='attributed' or r['material_scenario']!='legacy_foam':
                continue
            var,sel=r['variable_family'],r['selector']
            component=var
            if var=='B':
                quantity=sum(float(s['annual_batches']) for s in ss)
                component='non-electric manufacture, chemicals and conditional partial fabrication'
            elif var=='E':
                quantity=sum(float(s[sel['source']+'_kwh']) for s in ss)
                component='electricity_'+sel['source']
            elif var in ('f','qREU','bio_q'):
                field={'f':'fresh_utility_water_m3','qREU':'wastewater_to_reuse_m3','bio_q':'biomass_kg_per_year'}[var]
                quantity=sum(float(s[field]) for s in ss)
                component={'f':'fresh utility water','qREU':'wastewater treatment','bio_q':'biomass AD proxy'}[var]
            elif var=='qDIR':
                quantity=sum(float(s['effluent_discharged_m3'])+float(s['water_reused_m3'])-float(s['wastewater_to_reuse_m3']) for s in ss)
                component='wastewater treatment'
            elif var=='x':
                quantity=sum(float(s['tonnes_per_year']) for s in routes if s['case_id']==case
                             and s['polymer']==sel['polymer'] and s['lca_pathway']==sel['pathway'])
                component=sel['polymer']+' resin and waste route'
            else:
                raise ValueError(f'Unrecognised driver: {var}')
            for category,factor in r['PB_coefficients'].items():
                totals[category,component]=totals.get((category,component),0)+quantity*float(factor)
        for ref in [r for r in current if r['case_id']==case]:
            subtotal=float(ref['new_subtotal'])
            replay=sum(value for (category,_),value in totals.items() if category==ref['category'])
            if not math.isclose(subtotal,replay,rel_tol=1e-7,abs_tol=1e-20):
                raise ValueError(f"Saved decision replay does not reproduce {case}/{ref['category']}")
            for (category,component),value in totals.items():
                if category==ref['category']:
                    output.append(dict(case_id=case,category=category,component=component,annual_impact=value,
                                       unit=ref['unit'],percent_of_characterised_subtotal=100*value/subtotal,
                                       status='MODELLED HOTSPOT; uncertain proxy and incomplete inventory; arithmetic replay only'))
    return output


def draw_chart(path, rows):
    """Dependency-free SVG export; every series carries its allocation assumption."""
    categories = [r["category"] for r in rows if r["allocation_method"] == "total final consumption expenditure"
                  and r["allocation_scenario"] == "legacy_0.1_percent" and r["case_id"] == "two_stage"]
    categories.sort(key=lambda c: next(r["percent_used"] for r in rows if r["category"] == c
                    and r["allocation_method"] == "total final consumption expenditure"
                    and r["allocation_scenario"] == "legacy_0.1_percent" and r["case_id"] == "two_stage"), reverse=True)
    series = [
        ("legacy_0.1_percent", "total final consumption expenditure", "Illustrative 0.1% share · total FCE", "#cb5b35"),
        ("legacy_0.1_percent", "total gross value added", "Illustrative 0.1% share · total GVA", "#d89f43"),
        ("conditional_turnover", "total final consumption expenditure", "Conditional turnover share · total FCE", "#1b786c"),
        ("conditional_turnover", "total gross value added", "Conditional turnover share · total GVA", "#3978ac"),
    ]
    width, height, left, top, plot_width = 1200, 940, 275, 180, 800
    max_value = max(r["percent_used"] for r in rows if r["case_id"] == "two_stage"
                    and not r["allocation_method"].startswith("direct"))
    xmax = max(120, math.ceil(max_value / 50)*50)
    scale = plot_width/xmax
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
           '<title id="title">PB utilisation: partial inventory and conditional budgets</title>',
           '<desc id="desc">Saved two-stage optimised network. Dashed line marks 100 percent of each assumed budget. These are incomplete subtotals and do not establish sustainability.</desc>',
           '<rect width="100%" height="100%" fill="white"/>',
           '<g font-family="Arial, sans-serif" fill="#202b35">',
           '<text x="32" y="36" font-size="24" font-weight="bold">PB utilisation — partial reference inventory</text>',
           '<text x="32" y="62" font-size="15">Saved two-stage optimised network · 861 batches/year · attributed accounting</text>',
           '<text x="32" y="84" font-size="14">Legacy foam and batch-scaled electricity are unverified assumptions. Actual entitlement remains unresolved.</text>']
    for i, (_, _, label, colour) in enumerate(series):
        x, y = 32+(i%2)*565, 109+(i//2)*25
        svg += [f'<rect x="{x}" y="{y}" width="15" height="12" fill="{colour}"/>',
                f'<text x="{x+23}" y="{y+11}" font-size="14">{html.escape(label)}</text>']
    for tick in range(0, xmax+1, 50):
        x = left+tick*scale
        svg += [f'<line x1="{x}" x2="{x}" y1="{top-8}" y2="{top+9*74}" stroke="#dbe0e5"/>',
                f'<text x="{x}" y="{top+9*74+25}" text-anchor="middle" font-size="13">{tick}%</text>']
    for n, category in enumerate(categories):
        y = top+n*74
        svg.append(f'<text x="{left-12}" y="{y+35}" text-anchor="end" font-size="14">{html.escape(category)}</text>')
        for k,(scenario,method,_,colour) in enumerate(series):
            r = next(r for r in rows if r["case_id"] == "two_stage" and r["category"] == category
                     and r["allocation_scenario"] == scenario and r["allocation_method"] == method)
            value = r["percent_used"]
            svg += [f'<rect x="{left}" y="{y+k*15}" width="{max(value*scale,0.8):.3f}" height="11" fill="{colour}"/>',
                    f'<text x="{left+value*scale+5:.3f}" y="{y+k*15+10}" font-size="11">{value:.2f}%</text>']
    x = left+100*scale
    svg += [f'<line x1="{x}" x2="{x}" y1="{top-12}" y2="{top+9*74}" stroke="#202b35" stroke-width="2" stroke-dasharray="6 4"/>',
            f'<text x="{x}" y="{top-18}" text-anchor="middle" font-size="13" font-weight="bold">100% assumed limit</text>',
            '<text x="32" y="925" font-size="13">Lower bars describe characterised subtotals relative to conditional budgets; missing impacts are not zero.</text></g></svg>']
    path.write_text("\n".join(svg), encoding="utf-8")


def export(output):
    paths, impacts, sectors, allocation = load_sources()
    index = validate_sources(impacts, sectors)
    choices = scenarios(allocation)
    current = reference(impacts)
    rows = [comparison(r,index,s) for r in current for s in choices]
    all_rows = [comparison(r,index,s) for r in impacts for s in choices]
    output.mkdir(parents=True, exist_ok=True)
    write_csv(output/"reference_budget_comparison.csv",rows)
    write_csv(output/"all_scenario_budget_comparisons.csv",all_rows)
    verified = [dict(case_id=r["case_id"], accounting=r["accounting"], category=r["category"],
                     annual_impact=r["new_subtotal"], impact_unit=r["unit"],
                     allocated_budget=None, budget_unit=r["unit"], **metrics(r["new_subtotal"],None),
                     allocation_status="UNRESOLVED_NETWORK_ENTITLEMENT", scientific_status=LIMITATION)
                for r in current]
    write_csv(output/"verified_entitlement_status.csv",verified)
    annual = [dict(case_id=r["case_id"], case_description="saved two-stage optimised network" if r["case_id"] == "two_stage" else "saved joint optimised network",
                   category=r["category"], annual_impact=r["new_subtotal"], unit=r["unit"],
                   annual_batches=861, annual_electricity_kwh=r["annual_electricity_kwh"],
                   inventory_status=LIMITATION, unoptimised_baseline_available=False) for r in current]
    write_csv(output/"annual_impacts.csv",annual)
    write_csv(output/"reference_hotspots.csv",replay_hotspots(paths,current))
    write_csv(output/"indicator_coverage.csv",[
        dict(category=c,availability="partial characterised subtotal",note="Published legacy indicator; incomplete LCI/CF coverage") for c in sorted({r['category'] for r in current})
    ] + [dict(category=c,availability="UNAVAILABLE",note=n) for c,n in (
        ("Novel entities", "No validated PB method and complete inventory in current package"),
        ("Freshwater change: green water", "Bluewater consumption is represented; green-water metric unavailable"),
        ("Biosphere integrity: genetic diversity", "BII proxy does not cover genetic-diversity boundary"),
        ("Biogeochemical flows: phosphorus applied to soils", "Freshwater-to-ocean phosphorus flow is represented; soil/application subindicator unavailable"),
    )])
    # Reconcile historical climate using the same budget denominator, rather than
    # conflating inventory updates with economic allocation changes.
    history=[]
    for case in ('two_stage','joint'):
        for label,key in (("original screening","original_results"),("revised assessment","revised_results")):
            candidates=[r for r in read_csv(paths[key]) if r['case_id']==case and r['accounting']=='attributed'
                        and r['category']=='Climate Change' and r['allocation']=='total final consumption expenditure']
            # Archived screening has multiple assumed-share rows. Impact is unchanged.
            values={float(r['impact']) for r in candidates}
            if len(values)!=1: raise ValueError(f"Ambiguous historic climate subtotal: {label}/{case}")
            value=values.pop();budget=float(index['Climate Change','total final consumption expenditure']['sector_budget'])*.001
            history.append(dict(case_id=case,inventory_revision=label,annual_impact=value,unit=index['Climate Change','total final consumption expenditure']['unit'],
                                allocation_scenario="illustrative 0.1% sector share / total FCE",allocated_budget=budget,**metrics(value,budget)))
        r=next(r for r in current if r['case_id']==case and r['category']=='Climate Change')
        for s in choices:
            c=comparison(r,index,s)
            history.append(dict(case_id=case,inventory_revision="latest partial reference",annual_impact=c['annual_impact'],unit=c['impact_unit'],
                                allocation_scenario=f"{s['allocation_scenario']} / {s['allocation_method']}",allocated_budget=c['allocated_budget'],
                                **metrics(c['annual_impact'],c['allocated_budget'])))
    write_csv(output/"climate_reconciliation.csv",history)
    draw_chart(output/"pb_utilisation.svg", rows)
    paths['exporter_code']=Path(__file__).resolve()
    manifest=dict(schema_version=1,inputs={str(p.relative_to(ROOT.parent)):sha256(p) for p in paths.values()},
                  latest_source_selector=dict(material_scenario="legacy_foam",electricity_scenario="batch_scaled",accounting="attributed"),
                  current_reference_rows=len(current),allocation_scenarios=len(choices),
                  comparison_rows=len(rows),all_scenario_rows=len(all_rows),
                  verified_entitlement_available=False,full_lci_recalculated=False,milp_modified=False,
                  budget_formula="global_sos * sector_factor * one network_sector_share",
                  percentage_formula="100 * annual_impact / allocated_budget",
                  signed_deviation_formula="percent_used - 100; positive=above, negative=below",
                  unit_interpretation="Footprints of one year of activity in original PBAESA control-variable units; do not append /year to state variables or convert these directly to kgCO2e.",
                  source_evidence_status="Archived audit evidence reused; source economic assumptions not promoted to verified entitlement",
                  limitations=LIMITATION,
                  checks=["nine indicators complete in every saved scenario","no duplicate indicator/scenario rows","impact and budget units match","sector_budget equals global SOS times sector factor","positive finite budgets and shares"])
    manifest['outputs']={p.name:sha256(p) for p in sorted(output.iterdir()) if p.is_file() and p.name!='provenance.json'}
    (output/'provenance.json').write_text(json.dumps(manifest,indent=2,allow_nan=False)+'\n')
    print(f"Exported {len(current)} reference subtotals and {len(all_rows)} conditional comparisons to {output}")
    return manifest


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'results_final')
    export(parser.parse_args().output.resolve())
