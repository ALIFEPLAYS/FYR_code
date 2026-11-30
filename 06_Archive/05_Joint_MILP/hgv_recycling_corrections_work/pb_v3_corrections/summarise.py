"""Build markdown tables from runs_v3.jsonl -> tables_v3.md"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
R = [json.loads(l) for l in open(HERE / 'runs_v3.jsonl')]
AB = {'Climate Change': 'CC', 'Ocean Acidification': 'OA', 'Change in Biosphere Integrity': 'BII', 'Phosphorus Cycle': 'P',
      'Nitrogen Cycle': 'N', 'Atmospheric Aerosol Loading': 'AAL', 'Freshwater Use': 'FW',
      'Stratospheric Ozone Depletion': 'O3', 'Land-system Change': 'LSC'}
CATS = list(AB)
MAIN = ['S0_original', 'H1_bev_grid', 'H1s_bev_wind', 'H1p_bev_grid_payload18', 'T1_tpe_sebs', 'C1_chw_cop4.5', 'ALL', 'ALLp_payload18']
SENS = ['Ts_pu_x0.5', 'Ts_pu_x0.75', 'Ts_pu_x1.25', 'Ts_pu_x1.5', 'Ts_sebs_patent', 'Ts_sebs_pprich', 'Ts_sebs_paraffin',
        'Cs_cop_carnot', 'Cs_cop_1.41', 'Cs_cop_6']
def get(s, lab):
    return next((r for r in R if r['scenario'] == s and r['label'] == lab), None)
L = []
def table(head, rows):
    L.append('| ' + ' | '.join(head) + ' |'); L.append('|' + '---|' * len(head))
    for r in rows: L.append('| ' + ' | '.join(str(x) for x in r) + ' |')
    L.append('')
f3 = lambda x: f'{x:.3e}'
# A. BAU impacts and SQ budgets
L.append('### A. BAU absolute impacts (= SQ budget × U)\n')
table(['Scenario'] + [AB[c] for c in CATS], [[s] + [f3(get(s, 'BAU p=0.0')['impact'][c]) for c in CATS] for s in MAIN + SENS])
L.append('### B. SQ budgets B_SQ = I_BAU / U\n')
table(['Scenario'] + [AB[c] for c in CATS], [[s] + [f3(get(s, 'budgets')['budgets']['SQ'][c]) for c in CATS] for s in MAIN + SENS])
# C. cost-only impacts and utilisation
L.append('### C. Cost-only design (p = 0): absolute impacts, T_SQ and T_GVA\n')
rows = []
for s in MAIN + SENS:
    r = get(s, 'cost-only p=0.0')
    rows.append([s, f"{r['total_cost']:,.2f}"] + [f3(r['impact'][c]) for c in CATS])
table(['Scenario', 'Z0 (GBP/yr)'] + [AB[c] for c in CATS], rows)
rows = []
for s in MAIN + SENS:
    r = get(s, 'cost-only p=0.0')
    rows.append([s] + [f"{r['T_SQ'][c]:.4f}" for c in CATS] + [f"{max(r['T_GVA'].values()):.4f}"])
table(['Scenario'] + [f'T_SQ {AB[c]}' for c in CATS] + ['max T_GVA'], rows)
rows = []
for s in MAIN:
    r = get(s, 'cost-only p=0.05')
    rows.append([s, f"{r['impact']['Climate Change']:.4e}", f"{r['T_SQ']['Climate Change']:.4f}", f"{r['T_GVA']['Climate Change']:.4f}",
                 f"{r['T_SQ']['Land-system Change']:.4f}", f"{r['T_SQ']['Nitrogen Cycle']:.4f}", f"{r['wind_share_total']:.3f}"])
table(['Scenario (cost-only p=0.05, all grid)', 'CC', 'T_SQ CC', 'T_GVA CC', 'T_SQ LSC', 'T_SQ N', 'wind share'], rows)
# D. Method B
L.append('### D. Method B and GVA ε endpoint\n')
rows = []
for s in MAIN + SENS:
    b1, b2 = get(s, 'B1 SQ p=0.0'), get(s, 'B2 SQ p=0.0')
    b2b = get(s, 'B2 SQ p=0.05')
    z0, z05 = get(s, 'cost-only p=0.0')['total_cost'], (get(s, 'cost-only p=0.05') or {}).get('total_cost')
    g1, g2 = get(s, 'B1 GVA p=0.0'), get(s, 'B2 GVA p=0.05')
    ga = get(s, 'A GVA p=0.0 a=min')
    bev = lambda r: sum(v for k, v in r['journeys'].items() if 'battery' in k) if r else '–'
    rows.append([s, f"{b1['P_star']:.5f}", AB[b1['binding']], f"{b2['T']['Land-system Change']:.4f}", f"{b2['T']['Nitrogen Cycle']:.4f}",
                 f"{b2['total_cost'] - z0:,.0f}", (f"{b2b['total_cost'] - z05:,.0f}" if b2b else '–'), bev(b2),
                 f"{g1['P_star']:.5f}", AB[g1['binding']], (f"{g2['total_cost'] - z05:,.0f}" if g2 and z05 else '–'),
                 (f"{ga['total_cost'] - z0:,.0f}" if ga else '–'), bev(ga)])
table(['Scenario', 'P*_SQ', 'binds', 'B2 T_LSC', 'B2 T_N', 'B2 SQ ΔZ p=0', 'B2 SQ ΔZ p=0.05', 'BEV jrn (B2 SQ)', 'P*_GVA', 'binds',
       'B2 GVA ΔZ p=0.05', 'GVA ε-min ΔZ p=0', 'BEV jrn (ε-min)'], rows)
# E. Designs
L.append('### E. Designs (p = 0)\n')
def design(r):
    routes = {}
    for k, v in r['plastic_t'].items():
        p, rt = k.split('|')
        if v > 1e-3:
            routes.setdefault(p, []).append(f"{rt.replace('mechanical_recycling_', 'rec_').replace('incineration_efw_heat_electricity', 'EfW').replace('landfill_all', 'LF')} {v:.1f}")
    return '; '.join(f'{p}: ' + ', '.join(v) for p, v in sorted(routes.items()))
rows = []
for s in MAIN:
    for lab in ('cost-only p=0.0', 'B2 SQ p=0.0', 'A GVA p=0.0 a=min'):
        r = get(s, lab)
        if not r: continue
        j = {k.replace('battery_electric_articulated_hgv', 'BEV').replace('diesel_articulated_hgv', 'D').replace('mechanical_recycling_', 'rec_').replace('incineration_efw_heat_electricity', 'EfW').replace('landfill_all', 'LF'): v for k, v in r['journeys'].items() if v}
        rows.append([s, lab, '/'.join(str(x) for x in r['batches'].values()), f"{r['wind_share_total']:.3f}",
                     f"{sum(r['grid_kwh'].values()) + sum(r['wind_kwh'].values()):,.0f}", design(r), ', '.join(f'{k} {v}' for k, v in j.items()),
                     f"{sum(r['reuse_m3'].values()):,.0f}"])
table(['Scenario', 'Run', 'batches j1/j2/j3', 'wind share', 'kWh/yr', 'plastic routes (t/yr)', 'journeys', 'reuse m³/yr'], rows)
# F. costs
L.append('### F. Annual cost breakdown (GBP/yr)\n')
cols = [(s, lab) for s in ('S0_original', 'C1_chw_cop4.5', 'ALL') for lab in ('cost-only p=0.0', 'B2 SQ p=0.0')]
terms = list(get('S0_original', 'cost-only p=0.0')['costs'])
rows = [[t] + [f"{get(s, lab)['costs'][t]:,.0f}" for s, lab in cols] for t in terms]
rows.append(['**Total (excl. tie-break)**'] + [f"{get(s, lab)['total_cost']:,.2f}" for s, lab in cols])
table(['Term'] + [f'{s} {lab}' for s, lab in cols], rows)
(HERE / 'tables_v3.md').write_text('\n'.join(L))
print('\n'.join(L))
