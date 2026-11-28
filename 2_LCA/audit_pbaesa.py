"""Audit bundled pbaesa factors without registering methods or editing exchanges.

Run: python audit_pbaesa.py
This checks database-level mapping, not inventory-weighted coverage or PB scores.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from importlib.metadata import distribution
from pathlib import Path

import bw2data as bd
import pandas as pd


def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--settings', type=Path, default=root / 'parameters/lca_parameters.json')
    parser.add_argument('--output', type=Path, default=root / 'outputs/pbaesa_audit.json')
    args = parser.parse_args()
    settings = json.loads(args.settings.read_text(encoding='utf-8-sig'))['brightway']
    project = settings['project']
    if project not in bd.projects:
        raise ValueError(f'Project does not exist: {project}; no project was created.')
    bd.projects.set_current(project)
    biosphere = settings['biosphere_database']
    if biosphere not in bd.databases:
        raise ValueError(f'Biosphere database does not exist: {biosphere}')

    package = distribution('pbaesa')
    filename = 'Characterization Factors_for_eco3101.xlsx'
    source = Path(package.locate_file('pbaesa/data/' + filename))
    table = pd.read_excel(source, sheet_name='Characterization Factors')
    metadata_columns = ['Code', 'Name', 'Compartment', 'Sub-Compartment', 'Unit']
    if not set(metadata_columns).issubset(table.columns):
        raise ValueError('Unexpected factor table structure; review installed package.')
    # The installed 0.1.1 importer skips the first row containing indicator units.
    if pd.notna(table.iloc[0]['Code']):
        raise ValueError('Expected a units row before the factor data.')
    indicators = [column for column in table if column not in metadata_columns]
    table = table.iloc[1:].copy()
    flows = {str(flow['code']): flow for flow in bd.Database(biosphere)}
    missing, differences, invalid = [], [], []
    matched = 0
    codes = set()

    def clean(value):
        return '' if pd.isna(value) else str(value).strip()

    # Only spelling aliases are normalised; no numerical unit conversion is made.
    unit_aliases = {'kg': 'kilogram', 'm3': 'cubic meter', 'm2': 'square meter',
                    'm2a': 'square meter-year', 'kBq': 'kilo Becquerel',
                    'MJ': 'megajoule', 'Sm3': 'standard cubic meter',
                    'm2*year': 'square meter-year', 'm3*year': 'cubic meter-year'}

    for index, row in table.iterrows():
        code = clean(row['Code'])
        codes.add(code)
        for indicator in indicators:
            try:
                valid = math.isfinite(float(row[indicator]))
            except (TypeError, ValueError):
                valid = False
            if not valid:
                invalid.append({'excel_row': int(index) + 2, 'code': code,
                                'indicator': indicator, 'value': clean(row[indicator])})
        if code not in flows:
            missing.append({key: clean(row[key]) for key in metadata_columns})
            continue
        matched += 1
        flow = flows[code]
        expected_categories = [clean(row['Compartment']), clean(row['Sub-Compartment'])]
        expected_categories = [value for value in expected_categories if value]
        actual_categories = list(flow.get('categories', ()))
        # Brightway commonly omits the explicit "unspecified" subcompartment.
        if expected_categories[-1:] == ['unspecified']:
            expected_categories = expected_categories[:-1]
        if actual_categories[-1:] == ['unspecified']:
            actual_categories = actual_categories[:-1]
        expected_unit = unit_aliases.get(clean(row['Unit']), clean(row['Unit']))
        actual_unit = flow.get('unit', '')
        reasons = []
        if clean(row['Name']) != flow.get('name', ''):
            reasons.append('name')
        if expected_categories != actual_categories:
            reasons.append('categories')
        if expected_unit != actual_unit:
            reasons.append('unit')
        if reasons:
            differences.append({'code': code, 'review_fields': reasons,
                'source': {key: clean(row[key]) for key in metadata_columns},
                'target': {'name': flow.get('name'), 'categories': actual_categories,
                           'unit': actual_unit}})

    uncovered = [{'code': code, 'name': flow.get('name'),
                  'categories': list(flow.get('categories', ())), 'unit': flow.get('unit')}
                 for code, flow in flows.items() if code not in codes]
    summary = {
        'pbaesa_version': package.version, 'project': project, 'biosphere': biosphere,
        'factor_source': str(source),
        'factor_source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'cwd_factor_override_exists': (Path.cwd() / filename).exists(),
        'factor_rows': len(table), 'matched_code_rows': matched,
        'missing_code_rows': len(missing), 'metadata_review_rows': len(differences),
        'invalid_factor_values': len(invalid),
        'duplicate_code_rows': int(table['Code'].duplicated(keep=False).sum()),
        'biosphere_flows_without_bundled_factor_row': len(uncovered),
        'registered_pb_methods': [list(m) for m in bd.methods if m[0] == 'Planetary Boundaries'],
        'scope': 'Bundled factor mapping only; no method registration or activity modifications.',
        'limitations': [
            'Unmapped biosphere flows are not necessarily relevant to the chosen activities.',
            'No inventory-weighted coverage or score/scaling tests have been performed.',
            'Nitrogen uses a separate synthetic flow and is not covered by this table audit.',
            'Metadata differences need review; name differences alone do not prove incompatibility.',
            'A factor workbook in the working directory overrides bundled data in pbaesa 0.1.1.',
        ],
    }
    report = {'summary': summary, 'missing_codes': missing, 'metadata_review': differences,
              'invalid_factors': invalid, 'biosphere_flows_without_factor_row': uncovered}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f'Audit report: {args.output.resolve()}')


if __name__ == '__main__':
    main()
