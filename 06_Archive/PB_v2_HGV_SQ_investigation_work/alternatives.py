"""PB LSC/N (and CC) per unit for alternative electricity technologies and TPE proxies. Read-only."""
import json, re
from pathlib import Path
import bw2data as bd
import bw2calc as bc

HERE = Path(__file__).resolve().parent
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb')
D = bd.Database('ecoinvent-3.12-cutoff')
CATS = ['Climate Change', 'Land-system Change', 'Nitrogen Cycle']
M = [('Planetary Boundaries', c) for c in CATS]

elec = [a for a in D if a['location'] == 'GB' and a['unit'] == 'kilowatt hour' and a['name'].startswith('electricity production')
        and any(k in a['name'] for k in ['wind', 'photovoltaic', 'nuclear', 'hydro', 'solar'])]
poly_names = ['polyurethane production, flexible foam, TDI-based, low density', 'synthetic rubber production',
              'polypropylene production, granulate', 'polyethylene production, low density, granulate',
              'ethylene propylene diene monomer rubber', 'silicone product production', 'styrene-butadiene rubber',
              'polyvinylchloride production, suspension polymerisation', 'ethylene vinyl acetate copolymer production',
              'polystyrene production, general purpose', 'polyethylene terephthalate production, granulate, amorphous']
poly = [a for a in D if any(a['name'].startswith(n) for n in poly_names) and a['location'] in ('RER', 'GLO', 'RoW', 'Europe without Switzerland')]
lca = bc.LCA({elec[0]: 1.0}, M[0]); lca.lci(factorize=True)
out = []
for a in elec + poly:
    lca.redo_lci({a.id: 1.0})
    s = []
    for m in M:
        lca.switch_method(m); lca.lcia(); s.append(lca.score)
    out.append(dict(name=a['name'], location=a['location'], unit=a['unit'], code=a['code'], **dict(zip(CATS, s))))
for r in sorted(out, key=lambda r: (r['unit'], r['Land-system Change'])):
    print(f"{r['unit'][:9]:9s} CC {r['Climate Change']:.3e}  LSC {r['Land-system Change']:.3e}  N {r['Nitrogen Cycle']:.3e}  {r['name']} [{r['location']}]")
(HERE / 'alternatives.json').write_text(json.dumps(out, indent=1))
