"""Read-only audit of local waste activity signs and explicit credit candidates."""
from pathlib import Path
import sys,json
import pandas as pd
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE))
from run import setup
bd=setup()
mapping=pd.read_csv(BASE/'results_v2/private/plastics_polymer_route_mapping.csv')
rows=[]
for key,group in mapping.groupby(['database','code']):
 activity=bd.get_activity(key)
 production=[float(e['amount']) for e in activity.production() if e.input.key==activity.key]
 if len(production)!=1 or production[0]==0:raise ValueError('Ambiguous reference production')
 demands=group.activity_demand_amount.unique().tolist()
 if any(x/production[0]<0 for x in demands):raise ValueError('Wrong waste-treatment demand orientation')
 negative=[];energy=[]
 for e in activity.technosphere():
  if e['amount']<0:
   entry=dict(input=e.input.get('name'),amount=float(e['amount']),unit=e.input.get('unit'),reference_product=e.input.get('reference product'))
   negative.append(entry)
   if e.input.get('unit') in ['kilowatt hour','megajoule']:energy.append(entry)
 rows.append(dict(code=key[1],name=activity['name'],reference_product=activity['reference product'],reference_production_amounts=production,demands=demands,negative_technosphere_exchanges=negative,negative_energy_exchange_candidates=energy,comment='Negative waste exchanges are treatment demands, not automatically avoided-production credits'))
out=BASE/'results_v2/private/waste_activity_exchange_audit.json';out.write_text(json.dumps(rows,indent=2))
print(f'Checked reference-flow signs for {len(rows)} local waste activities; negative energy candidates: {sum(len(r["negative_energy_exchange_candidates"]) for r in rows)}. See {out}')
