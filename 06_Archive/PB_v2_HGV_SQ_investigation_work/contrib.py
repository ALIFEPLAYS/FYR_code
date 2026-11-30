"""Process- and elementary-flow contributions for LSC and N (pbaesa) of key activities. Read-only."""
import json
from collections import defaultdict
from pathlib import Path
import numpy as np
import bw2data as bd
import bw2calc as bc

HERE = Path(__file__).resolve().parent
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb')
DB = 'ecoinvent-3.12-cutoff'
M = {'LSC': ('Planetary Boundaries', 'Land-system Change'), 'N': ('Planetary Boundaries', 'Nitrogen Cycle')}

# characterised flows in each method
for k, m in M.items():
    cfs = bd.Method(m).load()
    print(f'\n{k}: {len(cfs)} characterised flows; unit {bd.methods[m].get("unit")}')
    for key, cf in sorted(cfs, key=lambda x: -abs(x[1]))[:12]:
        f = bd.get_node(id=key) if isinstance(key, int) else bd.get_node(database=key[0], code=key[1])
        print(f'   {cf:.4e}  {f["name"]} {f.get("categories")}')

TARGETS = {
    'wind_GB_kWh': 'da3a498dbb48d99f9c8051ae0d8a6f5f',
    'grid_GB_MV_kWh': 'ac973608f4fd662588ba3e6dc46f6efe',
}
out = {}
lca = bc.LCA({bd.get_node(database=DB, code=TARGETS['wind_GB_kWh']): 1.0}, M['LSC'])
lca.lci(factorize=True)
rev_act = {v: k for k, v in lca.dicts.activity.items()}
rev_bio = {v: k for k, v in lca.dicts.biosphere.items()}
for tname, code in TARGETS.items():
    a = bd.get_node(database=DB, code=code)
    lca.redo_lci({a.id: 1.0})
    out[tname] = {}
    for k, m in M.items():
        lca.switch_method(m); lca.lcia()
        ci = lca.characterized_inventory.tocsr()
        tot = lca.score
        by_flow = np.asarray(ci.sum(axis=1)).ravel()
        by_proc = np.asarray(ci.sum(axis=0)).ravel()
        flows = sorted(range(len(by_flow)), key=lambda i: -abs(by_flow[i]))[:8]
        procs = sorted(range(len(by_proc)), key=lambda i: -abs(by_proc[i]))[:12]
        fl = [(bd.get_node(id=rev_bio[i])['name'], str(bd.get_node(id=rev_bio[i]).get('categories')), by_flow[i] / tot) for i in flows if by_flow[i]]
        pr = [(bd.get_node(id=rev_act[i])['name'], bd.get_node(id=rev_act[i])['location'], by_proc[i] / tot) for i in procs if by_proc[i]]
        # first-tier technosphere contribution of the target's direct inputs
        tier = []
        for e in a.technosphere():
            lca2_demand = {e.input.id: e['amount']}
            lca.redo_lci(lca2_demand); lca.lcia()
            tier.append((e.input['name'], e.input['location'], e['amount'], lca.score / tot))
        lca.redo_lci({a.id: 1.0}); lca.lcia()
        tier = sorted(tier, key=lambda x: -abs(x[3]))[:8]
        out[tname][k] = dict(total=tot, flows=fl, processes=pr, first_tier=tier)
        print(f'\n=== {tname} {k} total {tot:.4e}')
        print('  top flows:'); [print(f'     {s*100:6.2f}%  {n} {c}') for n, c, s in fl]
        print('  top direct-emitting processes:'); [print(f'     {s*100:6.2f}%  {n} [{l}]') for n, l, s in pr]
        print('  first-tier inputs:'); [print(f'     {s*100:6.2f}%  {amt:.4g} x {n} [{l}]') for n, l, amt, s in tier]
(HERE / 'contrib_results.json').write_text(json.dumps(out, indent=1, default=str))
