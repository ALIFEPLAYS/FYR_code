"""Isolated 2041–2050 central-case extension using the unchanged canonical MILP.

The stable polymer-market multiplier is held at its defined value of one.
This script writes CSV files to the directory supplied with --output.
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
import pandas as pd

ap=argparse.ArgumentParser()
ap.add_argument('--module', type=Path, required=True)
ap.add_argument('--output', type=Path, required=True)
ap.add_argument('--end', type=int, default=2050)
ap.add_argument('--objective', choices=('policy_cost','cost'), default='policy_cost')
ap.add_argument('--force', action='store_true', help='Re-solve all extension years after a model change')
args=ap.parse_args()
sys.path.insert(0,str((args.module/'code').resolve()))
import source_data
import run_transition as tr
import run_transition_roadmap as rm
source_data.YEARS=tuple(range(2026,2051))
tr.OUTPUT=args.output
args.output.mkdir(parents=True,exist_ok=True)
core=tr.load_core()
reporting=tr.load_reporting()
base=core.load_model_data()
baseline_model=core.build_linear_model(base)
rf=pd.read_excel(tr.LCA_FILE,sheet_name='route_factor_matrix')
annual=tr.source_inputs(base).sort_values('year')
if not (annual.year.tolist() == list(range(2026, 2051))):
    raise AssertionError('Validation failed at extend_central_to_2050.py:33')
annual.to_csv(args.output/'annual_inputs_2026_2050.csv',index=False)
settings=json.loads((tr.ROOT/'parameters'/'lca_parameters.json').read_text())
existing=args.output/('central_stable_2050_extension.csv' if args.objective=='policy_cost'
                      else 'central_stable_private_2050_extension.csv')
rows=pd.read_csv(existing).to_dict('records') if existing.exists() and not args.force else []
finished={int(r['year']) for r in rows}
for year in range(2041,args.end+1):
    if year in finished: continue
    a=annual.loc[annual.year.eq(year)].iloc[0]
    polymer=pd.Series({'LDPE_LLDPE_multiplier':1.0,'PP_multiplier':1.0,'TPE_multiplier':1.0})
    data,audit=tr.year_data(base,a,polymer,settings,year,'stable_market')
    model=core.build_linear_model(data)
    result=core.solve_model(model,f'CENTRAL_STABLE_{args.objective.upper()}_{year}',args.objective)
    if not result.success: raise RuntimeError((year,result.message))
    values,routes,sites,_=tr.case_outputs(core,reporting,model,result,baseline_model,rf)
    rows.append({'year':year,'scenario_id':'parity_stable_market','polymer_case':'stable_market',
                 'cppa_case':'parity_access','objective':args.objective,
                 'solver_status':result.message,'polymer_multiplier_rule':'stable market = canonical 2026 value (1.0)',
                 **values,**rm.summarise_routes(routes,sites)})
    pd.DataFrame(rows).sort_values('year').to_csv(existing,index=False)
    print(year,'optimal',values['cost_gbp2026_per_year'],values['gwp_kgco2e_per_year'],
          values['recovered_polymer_t_per_year'],flush=True)
print('Saved',existing,len(rows))
