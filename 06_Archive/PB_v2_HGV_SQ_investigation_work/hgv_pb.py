"""Experimental PB factors per vehicle-km for diesel and battery-electric 40 t HGVs.

Read-only use of the existing Brightway PB project (bw_ecoinvent_3_12_cutoff__lldpe_pb,
ecoinvent 3.12 cut-off + pbaesa methods). Nothing in the repository is modified.
Outputs JSON/CSV into this scratch folder.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import bw2data as bd
import bw2calc as bc

OUT = Path(__file__).resolve().parent
PROJECT = 'bw_ecoinvent_3_12_cutoff__lldpe_pb'
DB = 'ecoinvent-3.12-cutoff'
CATS = ['Climate Change', 'Ocean Acidification', 'Change in Biosphere Integrity', 'Phosphorus Cycle',
        'Nitrogen Cycle', 'Atmospheric Aerosol Loading', 'Freshwater Use',
        'Stratospheric Ozone Depletion', 'Land-system Change']
bd.projects.set_current(PROJECT)
METHODS = [('Planetary Boundaries', c) for c in CATS]
assert all(m in bd.methods for m in METHODS)

def node(code):
    return bd.get_node(database=DB, code=code)

C = dict(
    diesel='14ef57aa246952105aa2e6c5c5e32f36',
    lorry='6ef32683d04ca65bb1345468dc8dcba5',          # market for lorry, 40 metric ton RER
    maint='c703a8565570258b358d3227a0a597ce',          # market for maintenance, lorry 40 t GLO
    road='19e142d4a2a8fe8c57a3b03235a88c17',           # market for road GLO
    nmc811='48a7e74a49c740b445d3e09a6223df16',         # market for battery, Li-ion, NMC811 GLO
    lfp='e16937e8e2e59f1122bb7dfe056e8fef',            # market for battery, Li-ion, LFP GLO
    motor='80b0985ab6c8cad29172920deb894635',          # market for electric motor, vehicle GLO
    inverter='b5f440e4d6e75de33193659581e620e9',       # market for inverter, for electric passenger car
    used_li='809a4e0018b2e9537c1e60908266285d',        # market for used Li-ion battery GLO
    wind='da3a498dbb48d99f9c8051ae0d8a6f5f',           # electricity production, wind, 1-3MW, onshore GB
    grid_mv='ac973608f4fd662588ba3e6dc46f6efe',        # market for electricity, medium voltage GB
    grid_lv='a6987d486c45223c25143345e0a80f97',        # market for electricity, low voltage GB
)
acts = {k: node(v) for k, v in C.items()}
lca = bc.LCA({acts['diesel']: 1.0}, METHODS[0])
lca.lci(factorize=True)
CM = {}
for m in METHODS:
    lca.switch_method(m)
    CM[m] = lca.characterization_matrix.copy()

def score(demand):
    """demand: {activity node: amount}. Returns np.array of 9 PB scores."""
    lca.redo_lci({a.id: q for a, q in demand.items()})
    inv = lca.inventory
    return np.array([float((CM[m] * inv).sum()) for m in METHODS])

unit = {k: score({a: 1.0}) for k, a in acts.items()}
# sign of waste-treatment market reference production
used_sign = math.copysign(1.0, acts['used_li'].rp_exchange()['amount'])

# ------------------------------------------------------------------ diesel per vehicle-km
LOAD = 15.96
d = acts['diesel']
diesel_vkm = LOAD * unit['diesel']
saved = np.array([3.557037e-13, 8.037258e-14, 4.516343e-13, 1.026857e-13, 2.984124e-14,
                  8.030324e-15, 4.128421e-12, 9.358795e-15, 1.502520e-13])  # PB_LCIA_perkg.xlsx row 'Diesel articulated HGV' (reordered)
stage_map = {
    'market group for diesel, low-sulfur': 'Fuel production (well-to-tank)',
    'market for lorry, 40 metric ton': 'Vehicle manufacture + end-of-life',
    'market for maintenance, lorry 40 metric ton': 'Vehicle maintenance',
    'market for road': 'Road infrastructure',
    'market for road maintenance': 'Road infrastructure',
    'market for brake wear emissions, lorry': 'Tyre, brake, road wear',
    'market for road wear emissions, lorry': 'Tyre, brake, road wear',
    'market for tyre wear emissions, lorry': 'Tyre, brake, road wear',
}
stages = {}
tech_sum = np.zeros(9)
exch_rows = []
for e in d.technosphere():
    contrib = LOAD * e['amount'] * score({e.input: 1.0})
    st = stage_map[e.input['name']]
    stages[st] = stages.get(st, 0) + contrib
    tech_sum += contrib
    exch_rows.append(dict(input=e.input['name'], location=e.input['location'], amount_per_vkm=LOAD * e['amount'],
                          unit=e['unit'], **{c: float(v) for c, v in zip(CATS, contrib)}))
stages['Exhaust (direct emissions)'] = diesel_vkm - tech_sum

# ------------------------------------------------------------------ BEV per vehicle-km
lorry_per_vkm = sum(LOAD * e['amount'] for e in d.technosphere() if e.input['name'] == 'market for lorry, 40 metric ton')
maint_per_vkm = sum(LOAD * e['amount'] for e in d.technosphere() if e.input['name'].startswith('market for maintenance'))
LIFE_VKM = 1.0 / lorry_per_vkm
wear = stages['Tyre, brake, road wear']
road = stages['Road infrastructure']

def bev(kwh_per_vkm=1.8, elec='wind', battery_kwh=600.0, chem='nmc811', kwh_per_kg=None,
        replacements=0, motor_kg=250.0, inverter_kg=40.0, road_scale=None, wear_scale=1.0,
        glider=True, battery_eol=True):
    if kwh_per_kg is None:
        kwh_per_kg = 0.149 if chem == 'nmc811' else 23.5 / 203.0   # ecoinvent dataset pack bases
    batt_kg = battery_kwh / kwh_per_kg
    n_packs = 1 + replacements
    s = {}
    s['Traction electricity'] = kwh_per_vkm * unit[elec]
    s['Vehicle manufacture + end-of-life (40 t lorry incl. ICE)'] = (lorry_per_vkm * unit['lorry']) if glider else np.zeros(9)
    s['Battery manufacture'] = n_packs * batt_kg / LIFE_VKM * unit[chem]
    s['Battery end-of-life'] = (n_packs * batt_kg / LIFE_VKM * used_sign * unit['used_li']) if battery_eol else np.zeros(9)
    s['E-motor + inverter'] = (motor_kg * unit['motor'] + inverter_kg * unit['inverter']) / LIFE_VKM
    s['Vehicle maintenance'] = maint_per_vkm * unit['maint']
    gvw_ratio = (29.96 + batt_kg / 1000.0) / 29.96
    s['Road infrastructure'] = road * (gvw_ratio if road_scale == 'gvw' else 1.0)
    s['Tyre, brake, road wear'] = wear * wear_scale
    tot = sum(s.values())
    return tot, s, dict(battery_kg=batt_kg, packs=n_packs, gvw_ratio=gvw_ratio)

proxy = 1.8 * unit['wind']
variants = {
    'current_proxy (1.8 kWh x wind generation)': (proxy, None, None),
}
specs = {
    'BEV central (NMC811 600 kWh, wind)': dict(),
    'BEV LFP 600 kWh, wind': dict(chem='lfp'),
    'BEV NMC811 400 kWh, wind': dict(battery_kwh=400),
    'BEV NMC811 800 kWh + 1 replacement, wind, GVW road': dict(battery_kwh=800, replacements=1, road_scale='gvw'),
    'BEV central, GB grid MV': dict(elec='grid_mv'),
    'BEV central, GB grid LV': dict(elec='grid_lv'),
    'BEV central, wind, no glider (lower bound)': dict(glider=False),
}
for name, kw in specs.items():
    variants[name] = bev(**kw)

res = dict(
    cats=CATS, load_t=LOAD, lifetime_vkm=LIFE_VKM, lorry_units_per_vkm=lorry_per_vkm, maint_units_per_vkm=maint_per_vkm,
    used_li_sign=used_sign,
    unit_scores={k: unit[k].tolist() for k in unit},
    diesel_vkm=diesel_vkm.tolist(), diesel_saved=saved.tolist(),
    diesel_rel_diff_vs_saved=((diesel_vkm - saved) / saved).tolist(),
    diesel_stages={k: v.tolist() for k, v in stages.items()},
    diesel_exchanges=exch_rows,
    variants={k: dict(total=v[0].tolist(), stages=({s: x.tolist() for s, x in v[1].items()} if v[1] else None), meta=v[2])
              for k, v in variants.items()},
)
(OUT / 'hgv_pb_results.json').write_text(json.dumps(res, indent=1))

ab = ['CC', 'OA', 'BII', 'P', 'N', 'AAL', 'FW', 'O3', 'LSC']
print('lifetime vkm', LIFE_VKM, 'used_li sign', used_sign)
print('diesel rel diff vs saved', np.round((diesel_vkm - saved) / saved, 7))
fmt = lambda a: ' '.join(f'{x:10.3e}' for x in a)
print(' ' * 58 + ' '.join(f'{c:>10}' for c in ab))
print(f"{'Diesel (recomputed)':58s}", fmt(diesel_vkm))
for k, v in stages.items():
    print(f"   {k:55s}", fmt(v / diesel_vkm * 100), '%')
for k, v in variants.items():
    print(f"{k[:58]:58s}", fmt(v[0]), '| ratio to diesel', np.round(v[0] / diesel_vkm, 3).tolist())
    if v[1]:
        for s, x in v[1].items():
            print(f"   {s[:55]:55s}", fmt(x / v[0] * 100), '%')
