from run import setup,BASE
import pandas as pd
bd=setup();import bw2calc as bc
f=pd.read_csv(BASE/'results/private/stage_factors.csv');f=f[f.source_module.eq('additional_material')]
a=bd.get_activity(('ecoinvent-3.12-cutoff','8e9e8b96777e25cc19aa7c310f7f3104'))
l=bc.LCA({a:1});l.lci()
for r in f.itertuples():
 m=('Planetary Boundaries' if r.impact_category=='Nitrogen Cycle' else 'FYR PB screening',r.impact_category)
 l.switch_method(m);l.lcia();print(r.impact_category, r.impact_factor,l.score,flush=True)
