"""Recycling-residue accounting check (read-only; needs a licensed ecoinvent 3.12 Brightway project).

Writes residue_v4.json: derived quantities (waste input per kg output, untreated share) and characterised PB
scores only. Individual ecoinvent exchange amounts are printed to the console but deliberately not saved.
"""
import json, math
from pathlib import Path
import numpy as np, pandas as pd
import bw2data as bd, bw2calc as bc
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb')
DB = 'ecoinvent-3.12-cutoff'
CATS = ['Climate Change', 'Ocean Acidification', 'Change in Biosphere Integrity', 'Phosphorus Cycle',
        'Atmospheric Aerosol Loading', 'Freshwater Use', 'Stratospheric Ozone Depletion', 'Land-system Change', 'Nitrogen Cycle']
M = [('Planetary Boundaries', c) for c in CATS]
REC = {'PP': ('8bd7b6b3', 0.8), 'LDPE': (None, 0.8), 'LLDPE': (None, 0.8), 'TPE': (None, 0.7)}
st = pd.read_excel(REPO / '02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx', sheet_name='lca_stage_breakdown')
g = st[(st.impact_category == 'gwp') & (st.pathway == 'mechanical_recycling_main_residual_incineration')]
out = {}
first = None
def scores(demand):
    global lca, first
    if first is None:
        lca = bc.LCA({k: v for k, v in demand.items()}, M[0]); lca.lci(factorize=True); first = 1
    lca.redo_lci({k.id: v for k, v in demand.items()})
    s = []
    for m in M:
        lca.switch_method(m); lca.lcia(); s.append(lca.score)
    return np.array(s)
# residue pathway used inside the recycling datasets
mg = next(a for a in bd.Database(DB) if a['name'] == 'market group for waste plastic, mixture' and a['location'] == 'RER')
mg_sign = math.copysign(1.0, mg.rp_exchange()['amount'])
print('market group', mg['name'], mg['location'], mg['code'], 'rp amount', mg.rp_exchange()['amount'])
for e in mg.technosphere(): print('   ', f"{e['amount']:.4f}", e.input['name'], e.input['location'])
mix_tree = []
for e in mg.technosphere():
    for e2 in e.input.technosphere():
        mix_tree.append((e['amount'] * e2['amount'], e2.input['name'], e2.input['location']))
agg = {}
for amt, n, l in mix_tree:
    k = 'incineration' if 'incineration' in n else ('landfill' if 'landfill' in n else n)
    agg[k] = agg.get(k, 0) + amt
print('   treatment shares (2 levels):', {k: round(v, 4) for k, v in agg.items()})
mg_pb = scores({mg: mg_sign})   # per kg residue treated (positive physical waste)
# UK EfW sensitivity: per kg = EfW route (TPE) minus its virgin production (from PB workbook stage arithmetic)
pb = pd.read_excel(REPO / '04_Planetary_Boundaries/PB_LCIA_perkg.xlsx', sheet_name='PB impacts').set_index(['Optimisation flow', 'Environmental pathway'])
pu = bd.get_node(database=DB, code='c894ccbacdc341ba12f7b0fa220fa4fe')
efw_uk = pb.loc[('sut_plastic__TPE', 'incineration_efw_heat_electricity'), CATS].to_numpy(float) - scores({pu: 1.0})
print('residue factor per kg: market group RER', ' '.join(f'{x:.3e}' for x in mg_pb))
print('residue factor per kg: UK EfW (mixed plastic, net of GB credits)', ' '.join(f'{x:.3e}' for x in efw_uk))
for pol in ['LDPE', 'LLDPE', 'PP', 'TPE']:
    row = g[(g.material_or_service == pol) & (g.life_cycle_stage == 'plastic_end_of_life')].iloc[0]
    a = bd.get_node(database=DB, code=row.code)
    R = float(row.recycling_recovery_fraction)
    waste_in = [e for e in a.technosphere() if e.input.get('reference product', '').startswith('waste') and 'for recycling' in e.input.get('reference product', '')]
    r_in = sum(e['amount'] for e in waste_in)
    covered = R * r_in
    gap = max(0.0, 1.0 - covered)
    out[pol] = dict(dataset=a['name'], location=a['location'], code=a['code'], reference_product=a.get('reference product'),
                    waste_input_per_kg_output=r_in, dataset_yield=1 / r_in, model_recovery=R,
                    covered_waste_input_per_kg=covered, untreated_per_kg=gap,
                    residue_pb_market_group=(gap * mg_pb).tolist(), residue_pb_uk_efw=(gap * efw_uk).tolist())
    print(f"{pol}: {a['name']} [{a['location']}] r_in={r_in:.4f} yield={1/r_in:.4f} R={R} covered={covered:.4f} gap={gap:.4f}")
out['market_group'] = dict(name=mg['name'], location=mg['location'], code=mg['code'], sign=mg_sign, pb_per_kg=mg_pb.tolist())
out['uk_efw_per_kg'] = efw_uk.tolist()
out['cats'] = CATS
# network effect on the v2 cost-only design (t/yr recycled)
co = next(r for r in json.loads((REPO / '05_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json').read_text())['runs'] if r['label'] == 'cost-only p=0.0')
rec_t = {p: sum(v for k, v in co['plastic_t'].items() if k.startswith(p + '|mechanical')) for p in ['LDPE', 'LLDPE', 'PP', 'TPE']}
add_mg = sum(1000 * rec_t[p] * np.array(out[p]['residue_pb_market_group']) for p in rec_t)
add_uk = sum(1000 * rec_t[p] * np.array(out[p]['residue_pb_uk_efw']) for p in rec_t)
old_est = 9.8e-8
base = np.array([co['impact'][c] for c in CATS])
out['network'] = dict(recycled_t=rec_t, add_market_group=add_mg.tolist(), add_uk_efw=add_uk.tolist(), base=base.tolist(),
                      pct_market_group=(100 * add_mg / base).tolist(), pct_uk_efw=(100 * add_uk / base).tolist())
print('recycled t/yr', rec_t)
print('cost-only p=0 % change (market group):', {c[:6]: round(v, 3) for c, v in zip(CATS, 100 * add_mg / base)})
print('cost-only p=0 % change (UK EfW):     ', {c[:6]: round(v, 3) for c, v in zip(CATS, 100 * add_uk / base)})
print('v3 estimate was +9.8e-8 W/m2 =', 100 * old_est / base[0], '% ; corrected CC add', add_mg[0], add_uk[0])
(HERE / 'residue_v4.json').write_text(json.dumps(out, indent=1, default=str))
