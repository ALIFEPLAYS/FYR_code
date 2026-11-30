"""TPE (SEBS compound) inventory v4: refined component model, sensitivities, route factors and test PB workbooks.
Read-only Brightway use. Writes tpe_v4.json and two TEST PB workbooks into the worktree's git-ignored local_inputs/."""
import json, math, shutil
from pathlib import Path
import numpy as np, pandas as pd
import bw2data as bd, bw2calc as bc
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
W = Path('/Users/a/FYR/New Code/FYR(Code)/11_Collaboration_pb_v3')
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb')
DB = 'ecoinvent-3.12-cutoff'
CATS = ['Climate Change', 'Ocean Acidification', 'Change in Biosphere Integrity', 'Phosphorus Cycle',
        'Atmospheric Aerosol Loading', 'Freshwater Use', 'Stratospheric Ozone Depletion', 'Land-system Change', 'Nitrogen Cycle']
M = [('Planetary Boundaries', c) for c in CATS]
n = lambda code: bd.get_node(database=DB, code=code)
A = dict(PU=n('c894ccbacdc341ba12f7b0fa220fa4fe'), SSBR=n('25de786ff7fab46695b3ddfe90803994'),
         H2=n('0518790ef5d66a43ab0d307504f9db89'), LUBE=n('8e1fdcfcf3570a863d6e96d77047b0c8'),
         PARAFFIN=n('76fa736e6ff717572a3eff24ed02d89f'), PP=n('36eb30872d033e2374211584c468917f'),
         PDMS=n('79184823b791e67618ba35475d96228b'), EXTR=n('674894c69f907e027849fc6f6d804dd9'))
lca = bc.LCA({A['PU']: 1.0}, M[0]); lca.lci(factorize=True)
CM = {}
for m in M:
    lca.switch_method(m); CM[m] = lca.characterization_matrix.copy()
gwp_m = tuple(pd.read_excel(W / 'local_inputs/master_lca_route_factor_database_ecoinvent_3_12__original.xlsx',
                            sheet_name='route_factor_matrix')['gwp_method'].dropna().iloc[0].split(' | '))
lca.switch_method(gwp_m); CG = lca.characterization_matrix.copy()
def sc(demand):
    lca.redo_lci({a.id: q for a, q in demand.items()})
    return np.array([float((CM[m] * lca.inventory).sum()) for m in M]), float((CG * lca.inventory).sum())
U = {k: sc({a: 1.0}) for k, a in A.items()}
P = {k: v[0] for k, v in U.items()}; G = {k: v[1] for k, v in U.items()}

# --- SEBS from S-SBR: product butadiene mass share from the dataset's own monomer inputs
ex = {e.input['name']: e['amount'] for e in A['SSBR'].technosphere()}
bd_in, st_in = ex['market for butadiene'], ex['market for styrene']
w_bd = bd_in / (bd_in + st_in)
h2_per_kg_sbr = w_bd * 2.016 / 54.09            # full hydrogenation of C=C in butadiene units
sbr_per_kg_sebs = 1.0 / (1.0 + h2_per_kg_sbr)
h2_per_kg_sebs = h2_per_kg_sbr * sbr_per_kg_sebs
proc_inputs = {e.input: e['amount'] for e in A['SSBR'].technosphere()
               if not e.input['name'].startswith(('market for butadiene', 'market for styrene'))}
proc_pb, proc_g = sc(proc_inputs)                 # S-SBR process (solvent, steam, power, water, waste) - used for a hydrogenation sensitivity
SEBS = sbr_per_kg_sebs * P['SSBR'] + h2_per_kg_sebs * P['H2']
SEBSg = sbr_per_kg_sebs * G['SSBR'] + h2_per_kg_sebs * G['H2']
# --- additive-free mineral (white) oil proxy from the lubricating-oil dataset
ADDITIVES = ['market for n-olefins', 'market for synthetic rubber', 'market for alkylbenzene sulfonate, linear, petrochemical',
             'market for isobutanol', 'market for phenol', 'market for hydrogen sulfide', 'market for phosphorous chloride',
             'market for zinc oxide']
add = {e.input: e['amount'] for e in A['LUBE'].technosphere() if e.input['name'] in ADDITIVES}
assert len(add) == len(ADDITIVES)
add_mass = sum(add.values())
add_pb, add_g = sc(add)
WHITE = (P['LUBE'] - add_pb) / (1.0 - add_mass); WHITEg = (G['LUBE'] - add_g) / (1.0 - add_mass)

RECIPES = {'central (claim mid-points)': dict(SEBS=0.510, oil=0.375, PP=0.075, PDMS=0.040),
           'oil-rich (patent-described 50/5/3)': dict(SEBS=0.420, oil=0.500, PP=0.050, PDMS=0.030),
           'oil-lean (25/20/3)': dict(SEBS=0.520, oil=0.250, PP=0.200, PDMS=0.030)}
OIL = {'white-oil proxy (lubricating oil without additives)': (WHITE, WHITEg), 'lubricating oil incl. additives': (P['LUBE'], G['LUBE']),
       'paraffin': (P['PARAFFIN'], G['PARAFFIN'])}
def compound(recipe, oil='white-oil proxy (lubricating oil without additives)', compounding=True, hydrogenation_energy=0.0):
    r = RECIPES[recipe]; o, og = OIL[oil]
    v = r['SEBS'] * (SEBS + hydrogenation_energy * sbr_per_kg_sebs * proc_pb) + r['oil'] * o + r['PP'] * P['PP'] + r['PDMS'] * P['PDMS']
    g = r['SEBS'] * (SEBSg + hydrogenation_energy * sbr_per_kg_sebs * proc_g) + r['oil'] * og + r['PP'] * G['PP'] + r['PDMS'] * G['PDMS']
    if compounding:
        v = v + P['EXTR']; g = g + G['EXTR']
    return v, g
MAT = {'PU foam proxy (current)': (P['PU'], G['PU'])}
for f in (0.5, 0.75, 1.25, 1.5): MAT[f'PU foam proxy x{f:g}'] = (f * P['PU'], f * G['PU'])
MAT['SEBS compound - proposed central'] = compound('central (claim mid-points)')
MAT['  no compounding step'] = compound('central (claim mid-points)', compounding=False)
MAT['  + hydrogenation energy = S-SBR process inputs'] = compound('central (claim mid-points)', hydrogenation_energy=1.0)
MAT['  oil = lubricating oil incl. additives (v3 proxy)'] = compound('central (claim mid-points)', oil='lubricating oil incl. additives')
MAT['  oil = paraffin'] = compound('central (claim mid-points)', oil='paraffin')
MAT['  recipe oil-rich (50/5/3)'] = compound('oil-rich (patent-described 50/5/3)')
MAT['  recipe oil-lean (25/20/3)'] = compound('oil-lean (25/20/3)')
MAT['v3 proposal (S-SBR+H2 0.0268, lube oil, no compounding)'] = (
    0.51 * (P['SSBR'] + 0.02683527 * P['H2']) + 0.375 * P['LUBE'] + 0.075 * P['PP'] + 0.04 * P['PDMS'], None)

# component contribution table for the central compound
r = RECIPES['central (claim mid-points)']
parts = {'SEBS: S-SBR': r['SEBS'] * sbr_per_kg_sebs * P['SSBR'], 'SEBS: hydrogen (SMR)': r['SEBS'] * h2_per_kg_sebs * P['H2'],
         'white-oil proxy': r['oil'] * WHITE, 'polypropylene': r['PP'] * P['PP'], 'PDMS': r['PDMS'] * P['PDMS'],
         'compounding (extrusion proxy)': P['EXTR']}

# --- route factors: TPE routes (virgin 1.0 kg; recycling credit -0.567 kg) and Other mix (TPE share w)
def route_rows(pb_file, mat_vec, master):
    st = pd.read_excel(master, sheet_name='lca_stage_breakdown'); g = st[st.impact_category == 'gwp']
    amounts = {}
    for _, row in g[g.code == A['PU']['code']].iterrows():
        amounts.setdefault((row.optimisation_flow, row.pathway), 0.0)
        amounts[(row.optimisation_flow, row.pathway)] += row.impact_factor / G['PU']
    rf = pd.read_excel(master, sheet_name='route_factor_matrix')
    known = rf[(rf.source_module == 'sut_plastics') & (rf.material_or_service != 'Other')].drop_duplicates('material_or_service')
    w = float(known.loc[known.material_or_service == 'TPE', 'represented_quantity_per_batch'].iloc[0] / known.represented_quantity_per_batch.sum())
    for path in rf.loc[rf.optimisation_flow == 'sut_plastic__Other', 'pathway']:
        amounts[('sut_plastic__Other', path)] = w
    pb = pd.read_excel(pb_file, sheet_name='PB impacts').set_index(['Optimisation flow', 'Environmental pathway'])
    new = {k: pb.loc[k, CATS].to_numpy(float) + a * (mat_vec - P['PU']) for k, a in amounts.items()}
    old = {k: pb.loc[k, CATS].to_numpy(float) for k in amounts}
    return amounts, w, new, old

def write_test_workbook(src, dst, new):
    shutil.copyfile(src, dst)
    wb = load_workbook(dst); ws = wb['PB impacts']
    head = [c.value for c in ws[1]]
    ci = {c: head.index(c) + 1 for c in CATS}
    fi, pi = head.index('Optimisation flow') + 1, head.index('Environmental pathway') + 1
    hit = 0
    for row in ws.iter_rows(min_row=2):
        key = (row[fi - 1].value, row[pi - 1].value)
        if key in new:
            for c in CATS: ws.cell(row[0].row, ci[c]).value = float(new[key][CATS.index(c)])
            hit += 1
    assert hit == len(new), (hit, len(new))
    notes = wb['Method notes']; notes.append(['TEST ONLY', 'TPE and Other route factors replaced by the SEBS-compound test inventory (PB v4 investigation). Not for reporting.'])
    wb.save(dst)

central = MAT['SEBS compound - proposed central'][0]
out = dict(cats=CATS, datasets={k: dict(name=a['name'], location=a['location'], unit=a['unit'], code=a['code'],
                                        reference_product=a.get('reference product')) for k, a in A.items()},
           sbr_monomers=dict(butadiene_kg=bd_in, styrene_kg=st_in, butadiene_mass_share=w_bd),
           sebs=dict(sbr_kg_per_kg=sbr_per_kg_sebs, h2_kg_per_kg=h2_per_kg_sebs),
           white_oil=dict(additive_mass_kg_per_kg_lube=add_mass, additives=[a['name'] for a in add]),
           materials={k: dict(pb=v[0].tolist(), gwp=v[1]) for k, v in MAT.items()},
           central_parts={k: v.tolist() for k, v in parts.items()})
for tag, pbsrc, master, dst in (
        ('original_routes', W / 'local_inputs/PB_LCIA_perkg__original_routes_with_bev.xlsx',
         W / 'local_inputs/master_lca_route_factor_database_ecoinvent_3_12__original.xlsx',
         W / 'local_inputs/PB_LCIA_perkg__original_routes_with_bev__TPE_SEBS_test.xlsx'),
        ('residue', W / '2a_PB-LCIA/PB_LCIA_perkg.xlsx', W / '2_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx',
         W / 'local_inputs/PB_LCIA_perkg__residue_with_bev__TPE_SEBS_test.xlsx')):
    amounts, w, new, old = route_rows(pbsrc, central, master)
    write_test_workbook(pbsrc, dst, new)
    out[f'routes_{tag}'] = {f'{k[0]}||{k[1]}': dict(amount=a, old=old[k].tolist(), new=new[k].tolist()) for k, a in amounts.items()}
    out['w_tpe_other'] = w
(HERE / 'tpe_v4.json').write_text(json.dumps(out, indent=1, default=str))
ab = ['CC', 'OA', 'BII', 'P', 'AAL', 'FW', 'O3', 'LSC', 'N']
print('S-SBR butadiene share', w_bd, 'SBR/kg SEBS', sbr_per_kg_sebs, 'H2/kg SEBS', h2_per_kg_sebs, 'additive mass', add_mass)
print(' ' * 58 + ' '.join(f'{a:>9}' for a in ab) + '  GWP')
for k, (v, g) in MAT.items():
    print(f'{k[:58]:58s}', ' '.join(f'{x:9.2e}' for x in v), f'{g:.3f}' if g is not None else '')
print('\ncentral parts (% of central):')
for k, v in parts.items(): print(f'{k:32s}', ' '.join(f'{100*x/c:8.1f}' for x, c in zip(v, central)))
print('w_tpe', w)
