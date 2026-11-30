"""v3 coefficient derivation (read-only Brightway use). Writes coefficients_v3.json.

1. TPE tubing: current PU-foam proxy vs component-based SEBS compound (US 4,386,179 composition ranges),
   S-SBR/E-SBR single-dataset screens, and +/-25/50% sensitivities; revised TPE and Other route factors.
2. Chilled water: decomposition of 'market for cooling energy, at -15 °C' into electricity and non-electric
   parts; revised non-electric factor and chiller electricity per batch at several COPs.
3. BEV HGV: component factor with GB grid MV charging (central), plus checks.
"""
import json, math
from pathlib import Path
import numpy as np
import pandas as pd
import bw2data as bd
import bw2calc as bc

HERE = Path(__file__).resolve().parent
REPO = Path('/Users/a/FYR/New Code/FYR(Code)/11_Collaboration')
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb')
DB = 'ecoinvent-3.12-cutoff'
CATS = ['Climate Change', 'Ocean Acidification', 'Change in Biosphere Integrity', 'Phosphorus Cycle',
        'Atmospheric Aerosol Loading', 'Freshwater Use', 'Stratospheric Ozone Depletion',
        'Land-system Change', 'Nitrogen Cycle']          # workbook column order
METHODS = [('Planetary Boundaries', c) for c in CATS]
GWP = ('ecoinvent-3.12', 'IPCC 2021', 'climate change', 'global warming potential (GWP100)')

def node(code): return bd.get_node(database=DB, code=code)
A = dict(
    PU='c894ccbacdc341ba12f7b0fa220fa4fe', SSBR='25de786ff7fab46695b3ddfe90803994', ESBR='271187f454a81d307cfb1c90a0d9867c',
    H2='0518790ef5d66a43ab0d307504f9db89', LUBE='8e1fdcfcf3570a863d6e96d77047b0c8', PARAFFIN='76fa736e6ff717572a3eff24ed02d89f',
    PP='36eb30872d033e2374211584c468917f', PDMS='79184823b791e67618ba35475d96228b',
    COOL_MKT='c7c7d3d2867769b02e7e0ce0cf0967cd', COOL_PROD='81cb60502e513b0fa73e3ac9a67a2d5c',
    WASTE_MIX_INC='f1111594e3f6806a3dd79d2c8f7eab5e', MIX_RECYC='6960ecbe92ab9e1e0d711c8dfe546b18',
)
acts = {k: node(v) for k, v in A.items()}
for k, a in acts.items():
    print(f'{k:10s} {a["name"]} [{a["location"]}] {a["unit"]}')
_rf0 = pd.read_excel(REPO / '2_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx', sheet_name='route_factor_matrix')
gwp_method = tuple(_rf0['gwp_method'].dropna().iloc[0].split(' | '))
assert gwp_method in bd.methods, gwp_method
lca = bc.LCA({acts['PU']: 1.0}, METHODS[0]); lca.lci(factorize=True)
CM = {}
for m in METHODS + [gwp_method]:
    lca.switch_method(m); CM[m] = lca.characterization_matrix.copy()
def score(demand, methods=METHODS):
    lca.redo_lci({(a.id if hasattr(a, 'id') else a): q for a, q in demand.items()})
    return np.array([float((CM[m] * lca.inventory).sum()) for m in methods])
U = {k: score({a: 1.0}) for k, a in acts.items()}
Ug = {k: score({a: 1.0}, [gwp_method])[0] for k, a in acts.items()}
print('GWP method', gwp_method, 'PU GWP/kg', Ug['PU'])
out = dict(cats=CATS, unit_pb={k: v.tolist() for k, v in U.items()}, unit_gwp=Ug,
           datasets={k: dict(name=a['name'], location=a['location'], unit=a['unit'], code=a['code']) for k, a in acts.items()})

# ---------------------------------------------------------------- 1. TPE
# SEBS proxy = S-SBR (same anionic solution polymerisation, styrene/butadiene) + stoichiometric H2 for full
# hydrogenation of the butadiene units (C4H6 + H2 -> C4H8: 2.016/54.09 kg H2 per kg butadiene), butadiene
# ~72% of SEBS (US 4,386,179 claim 6: styrene 20-35%). Hydrogenation process energy: no data, excluded.
H2_PER_KG_SEBS = 0.72 * 2.016 / 54.09
SEBS = U['SSBR'] + H2_PER_KG_SEBS * U['H2']
SEBSg = Ug['SSBR'] + H2_PER_KG_SEBS * Ug['H2']
recipes = {   # weight fractions; US 4,386,179: oil 25-50% (cl.13), PP 5-10% (cl.16) / 2-20% (cl.15), PDMS 1-7% (cl.12)
    'SEBS compound, claim mid-points (central)': dict(SEBS=0.510, oil=0.375, PP=0.075, PDMS=0.040),
    'SEBS compound, patent-described (oil 50/PP 5/PDMS 3)': dict(SEBS=0.420, oil=0.500, PP=0.050, PDMS=0.030),
    'SEBS compound, oil-lean/PP-rich (oil 25/PP 20/PDMS 3)': dict(SEBS=0.520, oil=0.250, PP=0.200, PDMS=0.030),
}
OILS = {'lubricating oil (base-oil proxy)': 'LUBE', 'paraffin': 'PARAFFIN'}
mat = {'PU foam proxy (current)': U['PU']}
matg = {'PU foam proxy (current)': Ug['PU']}
for f in (0.5, 0.75, 1.25, 1.5):
    mat[f'PU foam proxy x{f:g}'] = f * U['PU']; matg[f'PU foam proxy x{f:g}'] = f * Ug['PU']
mat['S-SBR alone (screen)'] = U['SSBR']; matg['S-SBR alone (screen)'] = Ug['SSBR']
mat['E-SBR alone (screen)'] = U['ESBR']; matg['E-SBR alone (screen)'] = Ug['ESBR']
mat['SEBS proxy (S-SBR + H2) alone'] = SEBS; matg['SEBS proxy (S-SBR + H2) alone'] = SEBSg
for rn, r in recipes.items():
    for on, ok in OILS.items():
        if on != 'lubricating oil (base-oil proxy)' and 'central' not in rn:
            continue
        v = r['SEBS'] * SEBS + r['oil'] * U[ok] + r['PP'] * U['PP'] + r['PDMS'] * U['PDMS']
        g = r['SEBS'] * SEBSg + r['oil'] * Ug[ok] + r['PP'] * Ug['PP'] + r['PDMS'] * Ug['PDMS']
        key = rn + ('' if ok == 'LUBE' else f' [oil={on}]')
        mat[key] = v; matg[key] = g
out['tpe_materials'] = {k: v.tolist() for k, v in mat.items()}
out['tpe_materials_gwp'] = matg
out['sebs_h2_kg_per_kg'] = H2_PER_KG_SEBS

# Route deltas. TPE routes demand 1 kg virgin material (stage GWP / unit GWP) and, for recycling, an avoided-virgin
# credit; 'Other' virgin production is the mass-weighted mix of known polymers, TPE weight = m_TPE / sum(m_known).
st = pd.read_excel(REPO / '2_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx', sheet_name='lca_stage_breakdown')
g = st[st.impact_category == 'gwp']
pu_stages = g[g.code == A['PU']]
amounts = {}
for _, r in pu_stages.iterrows():
    amounts.setdefault((r.optimisation_flow, r.pathway), {})[r.life_cycle_stage] = r.impact_factor / Ug['PU']
rf = pd.read_excel(REPO / '2_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx', sheet_name='route_factor_matrix')
known = rf[(rf.source_module == 'sut_plastics') & (rf.material_or_service != 'Other')].drop_duplicates('material_or_service')
w_tpe = float(known.loc[known.material_or_service == 'TPE', 'represented_quantity_per_batch'].iloc[0] / known.represented_quantity_per_batch.sum())
for path in rf[rf.optimisation_flow == 'sut_plastic__Other'].pathway:
    amounts[('sut_plastic__Other', path)] = {'virgin_polymer_production (TPE share of mix)': w_tpe}
out['pu_stage_amounts'] = {f'{k[0]}||{k[1]}': v for k, v in amounts.items()}
out['w_tpe_in_other_mix'] = w_tpe
pb = pd.read_excel(REPO / '2a_PB-LCIA/PB_LCIA_perkg.xlsx', sheet_name='PB impacts').set_index(['Optimisation flow', 'Environmental pathway'])
routes = {}
for mname, v in mat.items():
    rows = {}
    for (flow, path), stg in amounts.items():
        n = sum(stg.values())
        new = pb.loc[(flow, path), CATS].to_numpy(float) + n * (v - U['PU'])
        rows[f'{flow}||{path}'] = dict(zip(CATS, new.tolist()))
    routes[mname] = rows
out['tpe_route_factors'] = routes
out['tpe_route_original'] = {f'{f}||{p}': dict(zip(CATS, pb.loc[(f, p), CATS].to_numpy(float).tolist())) for (f, p) in amounts}

# Residual-treatment gap in the TPE recycling route: 30% unrecovered, no treatment stage in the master workbook.
rec = acts['MIX_RECYC']
out['mixed_recycling_exchanges'] = [(e.input['name'], e.input['location'], e['amount'], e['unit']) for e in rec.technosphere()]
inc_sign = math.copysign(1.0, acts['WASTE_MIX_INC'].rp_exchange()['amount'])
out['residual_incineration_per_kg_TPE'] = (0.3 * inc_sign * U['WASTE_MIX_INC']).tolist()

# ---------------------------------------------------------------- 2. Chilled water
cool = acts['COOL_PROD']
el = [e for e in cool.technosphere() if 'electricity' in e.input['name']]
assert len(el) == 1
kwh_per_MJ = el[0]['amount']; el_act = el[0].input
non_el = U['COOL_MKT'] - kwh_per_MJ * score({el_act: 1.0})
COP_ecoinvent = 1.0 / (3.6 * kwh_per_MJ)
carnot = lambda te, tc: (te + 273.15) / (tc - te)
eta2 = COP_ecoinvent / carnot(-15.0, 45.0)
COP_carnot_scaled = eta2 * carnot(5.0, 45.0)
DUTY = 3639.38842975   # MJ/batch (173.966942 t x 4.184 kJ/kg/K x 5 K), master route_factor_matrix
cw = dict(kwh_per_MJ_ecoinvent=kwh_per_MJ, electricity_input=f"{el_act['name']} [{el_act['location']}]",
          COP_ecoinvent=COP_ecoinvent, eta2=eta2, COP_carnot_scaled_5C=COP_carnot_scaled,
          duty_MJ_per_batch=DUTY, original_factor=U['COOL_MKT'].tolist(), non_electric_factor=non_el.tolist(),
          electricity_share_of_original={c: float(1 - n / o) if o else None for c, n, o in zip(CATS, non_el, U['COOL_MKT'])})
cw['scenarios'] = {}
for name, cop in (('COP 4.5 (central)', 4.5), ('COP Carnot-scaled', COP_carnot_scaled), ('COP ecoinvent -15C', COP_ecoinvent), ('COP 6.0', 6.0)):
    cw['scenarios'][name] = dict(COP=cop, kwh_per_batch=DUTY / (3.6 * cop))
out['chilled_water'] = cw

# ---------------------------------------------------------------- 3. BEV (reuse v2 component model; charging = GB grid MV)
prev = json.loads((HERE.parent / 'hgv/hgv_pb_results.json').read_text())
prev_cats = prev['cats']
def reorder(vals): d = dict(zip(prev_cats, vals)); return [d[c] for c in CATS]
out['bev'] = {k: reorder(v['total']) for k, v in prev['variants'].items()}
out['diesel'] = reorder(prev['diesel_vkm'])
(HERE / 'coefficients_v3.json').write_text(json.dumps(out, indent=1, default=str))

ab = ['CC', 'OA', 'BII', 'P', 'AAL', 'FW', 'O3', 'LSC', 'N']
print('\nTPE material per kg       ' + ' '.join(f'{a:>9}' for a in ab) + '   GWP kgCO2e')
for k, v in mat.items(): print(f'{k[:55]:55s}', ' '.join(f'{x:9.2e}' for x in v), f'{matg[k]:7.3f}')
print('\nw_tpe', w_tpe, 'H2 kg/kg', H2_PER_KG_SEBS)
print('pu stage amounts', {k: v for k, v in amounts.items()})
print('\nmixed recycling exchanges', out['mixed_recycling_exchanges'])
print('residual incineration per kg TPE', ' '.join(f'{x:9.2e}' for x in out['residual_incineration_per_kg_TPE']))
print('\nchilled water', {k: v for k, v in cw.items() if k not in ('original_factor', 'non_electric_factor')})
print('orig ', ' '.join(f'{x:9.2e}' for x in U['COOL_MKT']))
print('nonel', ' '.join(f'{x:9.2e}' for x in non_el))
