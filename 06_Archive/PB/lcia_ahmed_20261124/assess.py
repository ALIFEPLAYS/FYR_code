"""Standalone PB assessment. All Brightway writes confined to a disposable snapshot."""
from pathlib import Path
import os,sys,json,hashlib,ast,contextlib,importlib.util,argparse
import numpy as np
import pandas as pd
BASE=Path(__file__).resolve().parent;ROOT=BASE.parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(BASE))
from core import audit_mapping,allocate
from improvements import improved_mapping,material_factors,compare_and_allocate,diagnostic_methods,write_diagnostics,foreground_audit,scenario_results
from prepare import digest
PROJECT='bw_ecoinvent_3_12_cutoff';BIO='ecoinvent-3.12-biosphere'
def source_module(name,file):
 spec=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def setup():
 runtime=BASE/'.runtime/brightway'
 if not runtime.is_dir():raise RuntimeError('Run PB/prepare.py first')
 if 'bw2data' in sys.modules:raise RuntimeError('Run in a fresh Python process to guarantee isolation')
 os.environ['BRIGHTWAY2_DIR']=str(runtime)
 import bw2data as bd
 bd.projects.set_current(PROJECT)
 if not bd.projects.dir.resolve().is_relative_to(runtime.resolve()):raise RuntimeError('Unsafe database location')
 return bd

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--allow-incomplete',action='store_true');parser.add_argument('--reuse-factors',action='store_true');args=parser.parse_args()
 out=BASE/'results_v2';out.mkdir(exist_ok=True);private=out/'private';private.mkdir(exist_ok=True)
 bd=setup();import bw2calc as bc
 vendor=BASE/'vendor/pbaesa/pbaesa'
 cfpath=vendor/'data/Characterization factors_for_eco3101.xlsx'
 raw=pd.read_excel(cfpath);units=raw.iloc[0,5:].to_dict();cf=raw.iloc[1:].copy();cats=list(raw.columns[5:]);cf[cats]=cf[cats].astype(float)
 if cf.Code.duplicated().any() or not np.isfinite(cf[cats]).all().all():raise ValueError('Invalid published CF table')
 flows=[dict(a.as_dict(),id=a.id) for a in bd.Database(BIO)]
 mappings,audit=improved_mapping(cf,flows)
 audit.loc[audit.code.eq('N_supply'),'status']='published_nitrogen_extension'
 characterized_ids=set(mappings)|set(audit.loc[audit.code.eq('N_supply'),'id'])
 audit.to_csv(out/'flow_mapping_audit.csv',index=False)
 # Install audited factors only. Unresolved flows remain visible and block strict reporting.
 methods={}
 for cat in cats:
  key=('FYR PB improved',cat);factors=cf.set_index('Code')[cat]
  data=[(int(fid),float(factors[code])) for fid,code in mappings.items()]
  method=bd.Method(key);method.register(unit=units[cat]);method.write(data);methods[cat]=key
 # Execute the pinned upstream nitrogen implementation ONLY in the isolated project.
 upstream=source_module('pb_upstream_lcia',vendor/'lcia.py')
 if not (BASE/'.runtime/nitrogen_complete').exists():
  with (private/'nitrogen_setup.log').open('w') as log,contextlib.redirect_stdout(log):upstream.create_n_cycle_method(bd.Database(BIO))
  (BASE/'.runtime/nitrogen_complete').touch()
 methods['Nitrogen Cycle']=('Planetary Boundaries','Nitrogen Cycle');units['Nitrogen Cycle']='Tg N/year';cats.append('Nitrogen Cycle')
 # Use the published SOS normalisation function directly, without importing optional IO dependencies.
 tree=ast.parse((vendor/'utils.py').read_text())
 functions=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='calculate_exploitation_of_SOS']
 namespace={};exec(compile(ast.Module(body=functions,type_ignores=[]),str(vendor/'utils.py'),'exec'),namespace)
 import types
 utils=types.SimpleNamespace(**namespace)
 sos={cat:1/utils.calculate_exploitation_of_SOS({(("Planetary Boundaries",cat),):1})[(("Planetary Boundaries",cat),)] for cat in cats}
 inputs=[ROOT/'parameters/lca_parameters.json',ROOT/'Joint_MILP/results/site_decisions.csv',ROOT/'Joint_MILP/results/polymer_routing.csv']
 inputs+=sorted((ROOT/'LCA/lca_pipeline').glob('*.py'))
 inputs+=list((ROOT/'SuperPro_Reports_Data_Extraction/data/processed').glob('*20261024*'))
 inputs+=[ROOT/'SuperPro_Reports_Data_Extraction/data/processed/SP_master_dataset.xlsx']
 inputs+=sorted(BASE.glob('*.py'))
 inputs+=[BASE/'data/economic_allocation.json',BASE/'data/ons/abssectionsas.xlsx',vendor/'lcia.py',vendor/'utils.py']
 fingerprint={str(p.relative_to(ROOT)):digest(p) for p in inputs+[cfpath,BASE/'data/Allocation Factors_2022.xlsx']}
 state=private/'factor_state.json'
 diagnostics=diagnostic_methods(bd,cf,audit,BASE)
 all_methods=dict(methods,**diagnostics)
 if args.reuse_factors:
  if not state.exists() or json.loads(state.read_text())!=fingerprint:raise ValueError('Cached factors do not match current inputs')
  long=pd.read_csv(private/'stage_factors.csv');active=pd.read_csv(out/'active_unmatched_flows.csv')
 else:
  from LCA.lca_pipeline import plastics_lca,wastewater_lca,manufacturing_lca,biomass_lca
  from LCA.lca_pipeline.lcia_methods import core_lcia_methods
  from LCA.lca_pipeline.pipeline import run_pipeline
  extended=dict(core_lcia_methods(),**all_methods)
  for module in [plastics_lca,wastewater_lca,manufacturing_lca,biomass_lca]:module.core_lcia_methods=lambda:dict(extended)
  original=bc.LCA;pool={};seen={}
  class ReusedLCA:
   def __init__(self,demand,method=None,**kw):self.demand={k if isinstance(k,int) else (k.id if hasattr(k,'id') else bd.get_activity(k).id):v for k,v in demand.items()};self.method=method
   def lci(self,*a,**kw):
    if pool.get('demand')==self.demand:
     self.inner=pool['lca'];return
    if 'lca' not in pool:
     pool['lca']=original(self.demand,self.method);pool['lca'].lci(factorize=True)
    else:pool['lca'].redo_lci(self.demand)
    self.inner=pool['lca'];pool['demand']=dict(self.demand)
    inv=np.asarray(abs(self.inner.inventory).sum(axis=1)).ravel()
    for idx in np.flatnonzero(inv):
     fid=self.inner.dicts.biosphere.reversed[int(idx)]
     seen[fid]=max(seen.get(fid,0),float(inv[idx]))
   def lcia(self,*a,**kw):self.inner.switch_method(self.method);self.inner.lcia()
   def __getattr__(self,key):return getattr(self.inner,key)
  bc.LCA=ReusedLCA
  proc=ROOT/'SuperPro_Reports_Data_Extraction/data/processed'
  overrides=['inputs.superpro_workbook='+json.dumps(str(proc/'SP_master_dataset.xlsx')),'inputs.manufacturing_workbook='+json.dumps(str(proc/'manufacturing_footprint_inputs_and_costs_20261024.xlsx'))]
  with (private/'pipeline.log').open('w') as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
   result=run_pipeline(ROOT/'LCA',overrides=overrides,write_output=False,progress=lambda message:print(message,file=sys.__stdout__,flush=True))
  long=result.tables['combined']['route_factor_long']
  # SuperPro overall component balance gives pure-component mass; no stream-detail duplicate.
  manufacture=pd.read_csv(proc/'manufacturing_inputs_20261024.csv')
  try:
   additions=material_factors(bd,bc,all_methods,manufacture)
  finally:
   bc.LCA=original
  long=pd.concat([long,additions],ignore_index=True)
  errors=[]
  for code,frame in additions.groupby('code'):
   activity=bd.get_activity(('ecoinvent-3.12-cutoff',code))
   independent=original({activity:1},methods[cats[0]]);independent.lci()
   for row in frame[frame.impact_category.isin(cats)].itertuples():
    independent.switch_method(methods[row.impact_category]);independent.lcia()
    error=abs(independent.score-row.impact_factor)/max(abs(row.impact_factor),1e-30);errors.append(error)
    if not np.isclose(independent.score,row.impact_factor,rtol=1e-6,atol=1e-25):raise AssertionError('Reused LCA differs from independent solve')
  (out/'numerical_validation.json').write_text(json.dumps({'independent_material_LCA_max_relative_error':max(errors),'activity_category_pairs_checked':len(errors),'relative_tolerance':1e-6,'explanation':'Independent sparse solves versus reused factorisation; numerical agreement, not scientific completeness'},indent=2))
  long.to_csv(private/'stage_factors.csv',index=False)
  for module in ['manufacturing','plastics','wastewater','biomass']:
   for name,table in result.tables[module].items():
    if isinstance(table,pd.DataFrame):table.to_csv(private/f'{module}_{name}.csv',index=False)
  active=audit[audit.id.isin(seen) & ~audit.id.isin(characterized_ids)].copy();active['max_abs_inventory_across_unit_demands']=active.id.map(seen);active.to_csv(out/'active_unmatched_flows.csv',index=False)
  state.write_text(json.dumps(fingerprint,indent=2))
 from network import aggregate
 diagnostic_components,_=aggregate(long[long.impact_category.isin(diagnostics)],ROOT)
 write_diagnostics(diagnostic_components,audit,cf,out)
 long=long[long.impact_category.isin(cats)].copy()
 long.to_csv(private/'pb_stage_factors.csv',index=False)
 print('PB stage rows:',len(long),'active unresolved flows:',len(active),flush=True)
 # Allocation follows published sector factors; whitespace-normalised header adapter only.
 allocation=pd.read_excel(BASE/'data/Allocation Factors_2022.xlsx');allocation.columns=[' '.join(c.split()) for c in allocation.columns]
 geo,sector=allocation.columns[:2];selected=allocation[allocation[geo].eq('GB') & allocation[sector].eq('Chemicals nec')]
 if len(selected)!=1:raise ValueError('GB Chemicals nec allocation must be unique')
 selected.to_csv(out/'uk_sector_allocation.csv',index=False)
 factors={col.split('via ')[1]:float(selected.iloc[0][col]) for col in allocation.columns[2:]}
 budgets=[dict(category=k,unit=units[k],allocation=choice,sector='GB Chemicals nec (includes pharmaceuticals; not pharma-only)',global_sos=sos[k],sector_factor=a,sector_budget=sos[k]*a) for k in cats for choice,a in factors.items()]
 pd.DataFrame(budgets).to_csv(out/'sector_budgets.csv',index=False)
 # Export all native PB route coefficients; aggregate current saved decisions separately.
 from network import aggregate
 components,gaps=aggregate(long,ROOT)
 components.to_csv(out/'network_components.csv',index=False)
 totals=components.groupby(['case_id','accounting','category']).impact.sum().reset_index()
 foreground_audit(ROOT,out,long)
 config=json.loads((BASE/'data/economic_allocation.json').read_text())
 compare_and_allocate(totals,cats,sos,factors,BASE,out,units,config)
 scenario_results(long,components,totals,ROOT,out)
 gaps=pd.concat([gaps,pd.DataFrame([
  ('TPE_EVOH_proxies','HIGH: TPE uses flexible polyurethane foam; EVOH uses EVA. Supplier resin/composition and replacement LCIs needed; contributions quantified.'),
  ('SUT_source_quantities','HIGH: filter configuration and actual item counts require confirmation; three small consumables omitted; seven composition rows fail exact mass closure. See foreground_validation.json.'),
  ('utilities_service_boundary','HIGH: 73,285.9 kWh/batch reconciles to saved purchases but scope versus WFI/cooling proxies unverified; -15 C cooling is not ordinary chilled water; wind high-voltage delivery losses not verified.'),
  ('industrial_chemical_grade','Added acetic acid, NaOH and phosphoric acid use industrial-grade backgrounds; pharmaceutical purification/packaging remains missing.'),
  ('industrial_gases','Large N2/O2 masses quantified only in liquid-supply sensitivity; actual supply form unknown.')],columns=gaps.columns)],ignore_index=True)
 gaps.to_csv(out/'inventory_gaps.csv',index=False)
 sourcehash=json.loads((BASE/'.runtime/source_hashes.json').read_text());originalroot=Path.home()/'Library/Application Support/Brightway3'
 unchanged=all(digest(originalroot/p)==h for p,h in sourcehash.items())
 validation=dict(original_databases_unchanged=unchanged,pbaesa_commit='d9329215521feba86005caac65bfa7d0404efb5a',mapped_flows=len(mappings),unresolved_active_flows=len(active),strict_pass=False,scope='existing model activities with disclosed omissions',input_hashes=fingerprint,allocation_factors=factors,disaggregation='no default network quota; sourced economic-value disaggregation required')
 (out/'validation.json').write_text(json.dumps(validation,indent=2))
 if not unchanged:raise RuntimeError('Source databases changed during assessment')
 if not args.allow_incomplete:raise SystemExit('Strict assessment refused: unresolved CFs/inventory gaps. Screening outputs written with explicit status; --allow-incomplete acknowledges these gaps.')
 print('Completed INCOMPLETE_SCREENING; see results_v2/validation.json',flush=True)
if __name__=='__main__':main()
