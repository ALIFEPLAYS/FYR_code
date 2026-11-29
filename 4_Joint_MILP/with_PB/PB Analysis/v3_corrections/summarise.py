"""Markdown comparison tables from runs_<scenario>.json -> tables.md"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORDER = ['S0_original', 'H_bev_grid', 'Hs_bev_wind', 'Hp_bev_grid_18t', 'R_residue', 'HR_bev_grid_residue',
         'HRs_bev_wind_residue', 'HRp_bev_grid_18t_residue']
AB = {'Climate Change': 'CC', 'Ocean Acidification': 'OA', 'Change in Biosphere Integrity': 'BII', 'Phosphorus Cycle': 'P',
      'Nitrogen Cycle': 'N', 'Atmospheric Aerosol Loading': 'AAL', 'Freshwater Use': 'FW',
      'Stratospheric Ozone Depletion': 'O3', 'Land-system Change': 'LSC'}
CATS = list(AB)
D = {s: json.loads((HERE / f'runs_{s}.json').read_text()) for s in ORDER if (HERE / f'runs_{s}.json').exists()}
L = []
def get(s, lab): return next((r for r in D[s]['runs'] if r.get('label') == lab), None)
def table(head, rows):
    L.append('| ' + ' | '.join(head) + ' |'); L.append('|' + '---|' * len(head))
    L.extend('| ' + ' | '.join(str(x) for x in r) + ' |' for r in rows); L.append('')
bad = [(s, r['label'], r['status'], r.get('gap')) for s in D for r in D[s]['runs'] if r['status'] != 'ok' or (r.get('gap') or 0) > 1e-9]
L.append(f'Solves: {sum(len(D[s]["runs"]) for s in D)}; not optimal to 1e-9: {bad}\n')
L.append('### BAU impacts and SQ budgets\n')
table(['Scenario'] + [AB[c] for c in CATS], [[s] + [f"{get(s, 'BAU p=0.0')['impact'][c]:.4e}" for c in CATS] for s in D])
table(['Scenario'] + [f'B_SQ {AB[c]}' for c in CATS], [[s] + [f"{D[s]['budgets']['SQ'][c]:.4e}" for c in CATS] for s in D])
L.append('### Cost-only design: costs, impacts, utilisation (p = 0)\n')
table(['Scenario', 'Z0 (GBP/yr)'] + [AB[c] for c in CATS],
      [[s, f"{get(s, 'cost-only p=0.0')['total_cost']:,.2f}"] + [f"{get(s, 'cost-only p=0.0')['impact'][c]:.4e}" for c in CATS] for s in D])
table(['Scenario'] + [f'T_SQ {AB[c]}' for c in CATS] + ['max T_GVA'],
      [[s] + [f"{get(s, 'cost-only p=0.0')['T_by_method']['SQ'][c]:.4f}" for c in CATS]
       + [f"{max(get(s, 'cost-only p=0.0')['T_by_method']['GVA'].values()):.4f}"] for s in D])
L.append('### Minimum transgression (Method B), binding category, costs and HGV decisions\n')
rows = []
for s in D:
    co0 = get(s, 'cost-only p=0.0'); co5 = get(s, 'cost-only p=0.05')
    bev = lambda r: sum(v for k, v in r['journeys'].items() if 'battery' in k) if r else '–'
    r = [s]
    for m in ('SQ', 'GVA'):
        b1, b2, b25 = get(s, f'B1 {m} p=0.0'), get(s, f'B2 {m} p=0.0'), get(s, f'B2 {m} p=0.05')
        r += [f"{b1['P_star']:.5f}", AB[b1['binding']], f"{b2['total_cost'] - co0['total_cost']:,.0f}",
              (f"{b25['total_cost'] - co5['total_cost']:,.0f}" if b25 and co5 else '–'), bev(b2)]
    a = get(s, 'A GVA p=0.0 a=min'); r += [f"{a['total_cost'] - co0['total_cost']:,.0f}", bev(a)]
    rows.append(r)
table(['Scenario', 'P*_SQ', 'binds', 'SQ B2 ΔZ p=0', 'SQ B2 ΔZ p=0.05', 'BEV jrn SQ B2', 'P*_GVA', 'binds', 'GVA B2 ΔZ p=0',
       'GVA B2 ΔZ p=0.05', 'BEV jrn GVA B2', 'GVA ε-min ΔZ p=0', 'BEV jrn GVA ε-min'], rows)
L.append('### Stage-2 transgression vectors (p = 0)\n')
for m in ('SQ', 'GVA'):
    table(['Scenario'] + [AB[c] for c in CATS], [[s] + [f"{get(s, f'B2 {m} p=0.0')['T'][c]:.4f}" for c in CATS] for s in D])
L.append('### Decisions (p = 0)\n')
def routes(r):
    out = {}
    for k, v in r['plastic_t'].items():
        p, rt = k.split('|')
        if v > 1e-3:
            out.setdefault(p, []).append(f"{rt.replace('mechanical_recycling_', 'rec ').replace('incineration_efw_heat_electricity', 'EfW').replace('landfill_all', 'LF')} {v:.1f}")
    return '; '.join(f'{p}: ' + ', '.join(v) for p, v in sorted(out.items()))
def jr(r):
    return ', '.join(f"{k.replace('battery_electric_articulated_hgv', 'BEV').replace('diesel_articulated_hgv', 'D').replace('mechanical_recycling_', 'rec ').replace('incineration_efw_heat_electricity', 'EfW').replace('landfill_all', 'LF')} {v}" for k, v in r['journeys'].items() if v)
rows = []
for s in D:
    for lab in ('cost-only p=0.0', 'B2 SQ p=0.0', 'A GVA p=0.0 a=min', 'B2 GVA p=0.05'):
        r = get(s, lab)
        if r:
            rows.append([s, lab, '/'.join(map(str, r['batches'].values())), f"{r['wind_share_total']:.3f}", routes(r), jr(r)])
table(['Scenario', 'Run', 'batches', 'wind share', 'plastic routes (t/yr)', 'journeys'], rows)
L.append('### ε-fronts at p = 0 (ΔZ GBP/yr vs α)\n')
for s in D:
    for m in ('SQ', 'GVA'):
        pts = sorted([r for r in D[s]['runs'] if r.get('role') in ('A', 'A_min') and r.get('method') == m and r['p'] == 0.0],
                     key=lambda r: -r['alpha'])
        if len(pts) > 3:
            z0 = get(s, 'cost-only p=0.0')['total_cost']
            L.append(f"- **{s} {m}:** " + '; '.join(f"{r['alpha']:.5f}: {r['total_cost'] - z0:,.0f}" for r in pts))
L.append('')
L.append('### Annual cost breakdown, cost-only p = 0 and SQ stage 2 p = 0 (GBP/yr)\n')
cols = [(s, lab) for s in ('S0_original', 'HR_bev_grid_residue') for lab in ('cost-only p=0.0', 'B2 SQ p=0.0') if s in D]
terms = list(get('S0_original', 'cost-only p=0.0')['costs'])
table(['Term'] + [f'{s} {lab}' for s, lab in cols],
      [[t] + [f"{get(s, lab)['costs'][t]:,.0f}" for s, lab in cols] for t in terms]
      + [['**Total**'] + [f"{get(s, lab)['total_cost']:,.2f}" for s, lab in cols]])
(HERE / 'tables.md').write_text('\n'.join(L), encoding='utf-8')
print('\n'.join(L))
