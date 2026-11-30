"""Evidence-constrained PB improvements; no changes to upstream models."""
from pathlib import Path
import json,math
import numpy as np
import pandas as pd
from core import audit_mapping,signature,allocate
# Chemical identity verified against NIST Chemistry WebBook. Same UUID, CAS,
# unit and both compartment levels must match; no fuzzy or fate extrapolation.
ALIASES={
 'Bromotrifluoromethane':('Methane, bromotrifluoro-, Halon 1301','75-63-8'),
 'Bromochlorodifluoromethane':('Methane, bromochlorodifluoro-, Halon 1211','353-59-3'),
 'Bromomethane':('Methane, bromo-, Halon 1001','74-83-9'),
 'Methyl isobutyl ketone':('4-Methyl-2-pentanone','108-10-1'),
}
def cas(value):return str(value).lstrip('0')
def improved_mapping(cf,flows):
 mapping,audit=audit_mapping(cf,flows)
 for f in flows:
  if f['id'] in mapping or f['name'] not in ALIASES:continue
  old,expected=ALIASES[f['name']];r=cf[cf.Code.eq(f['code'])]
  if len(r)!=1 or cas(f.get('CAS number',''))!=expected:continue
  r=r.iloc[0];cats=f['categories']
  if signature(old,cats[0],cats[1] if len(cats)>1 else '',f['unit'])!=signature(r.Name,r.Compartment,r['Sub-Compartment'],r.Unit):continue
  mapping[f['id']]=f['code'];mask=audit.id.eq(f['id'])
  audit.loc[mask,'cf_code']=f['code'];audit.loc[mask,'status']='verified_CAS_synonym_same_UUID'
 return mapping,audit
# Quantities are pure-component kg, matching the 'without water' reference products.
MATERIALS=[
 ('Sodium Chloride','8e9e8b96777e25cc19aa7c310f7f3104','sodium chloride, powder','GLO','additional_material'),
 ('Acetic-Acid','89ddfe4d99001c74fe5fdba00443ef30','acetic acid','GLO','additional_material'),
 ('Sodium Hydroxid','7525bc2877b280a42663999cd025cf0c','sodium hydroxide, without water, in 50% solution state','RER','additional_material'),
 ('Phosphoric Acid','f84cfa144416d3c33a7229be84b15702','phosphoric acid, industrial grade, without water, in 85% solution state','GLO','additional_material'),
 ('Nitrogen','5cadbbc7be2902db3cd056e1de3715a3','nitrogen, liquid','RER','optional_liquid_gas'),
 ('Oxygen','5690f69ad9431264a0772dd46b583c8a','oxygen, liquid','RER','optional_liquid_gas'),
]
def material_factors(bd,bc,methods,manufacture):
 rows=[]
 for component,code,product,location,group in MATERIALS:
  q=manufacture[manufacture.record_type.eq('overall_component_input')&manufacture.component.str.strip().eq(component)]
  if len(q)!=1 or q.iloc[0].unit_per_batch!='kg/batch':raise ValueError(f'Ambiguous mass for {component}')
  quantity=float(q.iloc[0].amount_per_batch)
  if not math.isfinite(quantity) or quantity<0:raise ValueError('Invalid material mass')
  a=bd.get_activity(('ecoinvent-3.12-cutoff',code))
  if (a['reference product'],a['unit'],a['location'])!=(product,'kilogram',location):raise ValueError(f'Activity metadata changed: {component}')
  for category,method in methods.items():
   lca=bc.LCA({a:1},method);lca.lci();lca.lcia()
   rows.append(dict(source_module=group,material_or_service=component,pathway='industrial_grade_proxy',life_cycle_stage='material_supply',stage_type='production',is_credit=False,impact_category=category,impact_factor=lca.score,represented_quantity_per_batch=quantity,optimisation_quantity_unit='kg',database=a.key[0],code=code,reference_product=product,location=location,quantity_basis='overall pure-component mass; no extra concentration multiplier'))
 return pd.DataFrame(rows)
def economic_share(config):
 """Require matching, sourced economic values; incomplete evidence returns no quota."""
 if config.get('status')!='verified_inputs':return None
 required=['network_value','pharma_value','chemicals_nec_value','year','currency','value_basis','network_source','pharma_source','chemicals_source','concordance_source']
 if any(config.get(k) in [None,''] for k in required):raise ValueError('Incomplete economic evidence')
 n,p,c=[float(config[k]) for k in required[:3]]
 if not all(math.isfinite(x) for x in [n,p,c]) or not 0<n<=p<=c:raise ValueError('Economic values must satisfy 0 < network <= pharma <= Chemicals nec')
 return (p/c)*(n/p)
def compare_and_allocate(totals,cats,sos,factors,base,out,units,config):
 share=economic_share(config);rows=[]
 for r in totals.itertuples():
  for choice,a in factors.items():
   if choice not in ['total final consumption expenditure','total gross value added']:continue
   budget,ratio=(float('nan'),float('nan')) if share is None else allocate(r.impact,sos[r.category],a,share)
   rows.append(dict(case_id=r.case_id,accounting=r.accounting,category=r.category,unit=units[r.category],impact=r.impact,allocation=choice,sector_budget=sos[r.category]*a,network_budget=budget,ratio=ratio,assumed_limit_exceeded=None if share is None else bool(ratio>1),required_sector_share=r.impact/(sos[r.category]*a),allocation_status='missing_matched_economic_values' if share is None else 'conditional_economic_disaggregation',scientific_status='INCOMPLETE_SCREENING'))
 pd.DataFrame(rows).to_csv(out/'network_results.csv',index=False)
 old=pd.read_csv(base/'results/network_results.csv');old=old[old.chain_share_of_chemicals.eq(.001)&old.allocation.eq('total final consumption expenditure')]
 comp=totals.merge(old[['case_id','accounting','category','impact','budget']],on=['case_id','accounting','category'],suffixes=('_improved','_original'))
 comp['relative_change_percent']=100*(comp.impact_improved/comp.impact_original-1)
 comp['ratio_under_original_assumption']=comp.impact_improved/comp.budget
 comp['budget_status']='original arbitrary budget retained ONLY for like-for-like comparison'
 comp.to_csv(out/'comparison_original.csv',index=False)

def diagnostic_methods(bd,cf,audit,base):
 """Separate diagnostic methods: repaired-factor contribution and unresolved mass.

 Mass methods are NOT PB characterisation factors. They track selected unresolved
 elementary flows through exactly the same selected annual foreground pathways.
 """
 methods={};repair=audit[audit.status.eq('verified_CAS_synonym_same_UUID')]
 for cat in cf.columns[5:]:
  name='REPAIR::'+cat;key=('FYR PB audit',name)
  factors=cf.set_index('Code')[cat]
  m=bd.Method(key);m.register(unit='published PB unit');m.write([(int(r.id),float(factors[r.cf_code])) for r in repair.itertuples()]);methods[name]=key
 prior=pd.read_csv(base/'results/active_unmatched_flows.csv')
 unresolved=audit[audit.status.isin(['unmatched','code_metadata_conflict'])]
 priority=prior[prior.code.isin(unresolved.code)].sort_values('max_abs_inventory_across_unit_demands',ascending=False).head(15).code.tolist()
 # Names with a nonzero published factor in a DIFFERENT compartment: investigate,
 # but never apply that factor across compartments without fate-model evidence.
 nonzero=cf[(cf.iloc[:,5:].abs().sum(axis=1)>0)]
 priority+=unresolved[unresolved.code.isin(prior.code)&unresolved.name.isin(nonzero.Name)].code.tolist()
 for code in dict.fromkeys(priority):
  row=unresolved[unresolved.code.eq(code)].iloc[0]
  if row.unit!='kilogram':continue
  name='UNRESOLVED_KG::'+code;key=('FYR PB audit',name)
  m=bd.Method(key);m.register(unit='kg elementary flow, diagnostic only');m.write([(int(row.id),1.)]);methods[name]=key
 return methods

def write_diagnostics(components,audit,cf,out):
 d=components.groupby(['case_id','accounting','category']).impact.sum().reset_index()
 repair=d[d.category.str.startswith('REPAIR::')].copy();repair['category']=repair.category.str.removeprefix('REPAIR::');repair.rename(columns={'impact':'impact_recovered_by_verified_synonyms'}).to_csv(out/'mapping_correction_impacts.csv',index=False)
 un=d[d.category.str.startswith('UNRESOLVED_KG::')].copy();un['code']=un.category.str.removeprefix('UNRESOLVED_KG::');un=un.merge(audit[['code','name','categories','unit','status']],on='code',validate='many_to_one');un.rename(columns={'impact':'annual_elementary_flow_kg'},inplace=True);un['interpretation']='uncharacterised mass, NOT impact or safety ranking';un.to_csv(out/'priority_unresolved_annual_inventory.csv',index=False)
 rows=[]
 for r in audit[audit.status.isin(['unmatched','code_metadata_conflict'])].itertuples():
  same=cf[cf.Name.eq(r.name)]
  nonzero=len(same)>0 and bool((same.iloc[:,5:].abs().sum(axis=1)>0).any())
  reason='different-compartment candidate with nonzero CF; requires fate-model review' if nonzero else ('only explicit-zero candidates; cannot infer zero in another compartment' if len(same) else 'no published same-name factor; identity/fate or expanded CF data needed')
  rows.append(dict(code=r.code,name=r.name,categories=r.categories,status=r.status,priority_reason=reason,published_same_name_rows=len(same)))
 pd.DataFrame(rows).to_csv(out/'unresolved_triage.csv',index=False)

def foreground_audit(root,out,factors):
 from LCA.lca_pipeline.config import load_settings
 from LCA.lca_pipeline.input_data import load_input_data
 from LCA.lca_pipeline.sut_inventory import build_sut_polymer_inventory
 settings=load_settings(root/'02_LCA');proc=root/'01_SuperPro/data/processed'
 settings['inputs']['superpro_workbook']=str(proc/'SP_master_dataset.xlsx');settings['inputs']['manufacturing_workbook']=str(proc/'manufacturing_footprint_inputs_and_costs_20261024.xlsx')
 inputs=load_input_data(root/'02_LCA',settings)
 detail,validation=build_sut_polymer_inventory(inputs['superpro_inventory'],inputs['sut_overall'],inputs['sut_composition'],settings)
 detail.to_csv(out/'private/sut_quantity_trace.csv',index=False)
 check=validation['composition_matrix_check'];check.to_csv(out/'private/composition_mass_check.csv',index=False)
 if not np.isfinite(check[['composition_gap_kg_per_item','subcomponent_kg_per_item']]).all().all():raise ValueError('Nonfinite SUT source composition')
 validation['composition_mass_balance_pass']=bool(np.allclose(check.composition_gap_kg_per_item,0,atol=1e-6))
 validation['composition_mass_balance_note']='Discrepancies retained in fixed saved-decision baseline; mass-normalised alternative reported separately, not asserted to be measured composition'
 normalisation=check.set_index(['flow_name_superpro','Category'])
 candidate=detail.copy()
 candidate['mass_normalisation_factor']=[float(normalisation.loc[(r.flow_name_superpro,r.sut_subcomponent),'subcomponent_kg_per_item']/normalisation.loc[(r.flow_name_superpro,r.sut_subcomponent),'polymer_sum_kg_per_item']) for r in candidate.itertuples()]
 candidate['normalised_polymer_kg_per_batch']=candidate.polymer_kg_per_batch*candidate.mass_normalisation_factor
 candidate.groupby('polymer')[['polymer_kg_per_batch','normalised_polymer_kg_per_batch']].sum().to_csv(out/'polymer_mass_balance_sensitivity.csv')
 totals=detail.groupby('polymer').polymer_kg_per_batch.sum()
 item=detail.groupby('flow_name_superpro').polymer_kg_per_batch.sum().reset_index();item.sort_values('polymer_kg_per_batch',ascending=False).to_csv(out/'sut_item_mass_per_batch.csv',index=False)
 sites=pd.read_csv(root/'05_Joint_MILP/results/site_decisions.csv');routes=pd.read_csv(root/'05_Joint_MILP/results/polymer_routing.csv')
 records=[]
 for case,sites_case in sites.groupby('case_id'):
  batches=sites_case.annual_batches.sum()
  for site in sites_case.itertuples():
   rt=routes[routes.case_id.eq(case)&routes.site.eq(site.site)]
   if set(rt.polymer)!=set(totals.index):raise ValueError('Network routing polymer coverage differs from source inventory')
   for r in rt.itertuples():
    expected=totals[r.polymer]*site.annual_batches
    if not np.isclose(expected,r.tonnes_per_year*1000,rtol=1e-8,atol=1e-5):raise ValueError('Annual polymer scaling mismatch')
  man=factors[factors.source_module.eq('manufacturing_footprint')]
  electricity=man[man.pathway.eq('electricity_grid_uk_bau')].represented_quantity_per_batch.unique()
  if len(electricity)!=1:raise ValueError('Ambiguous electricity demand')
  actual=(sites_case.grid_kwh+sites_case.wind_kwh).sum()
  if not np.isclose(actual,float(electricity[0])*batches,rtol=1e-8):raise ValueError('Annual electricity scaling mismatch')
  records.append(dict(case_id=case,annual_batches=batches,polymer_kg_per_batch=totals.sum(),annual_polymer_tonnes=totals.sum()*batches/1000,electricity_kwh_per_batch=electricity[0],annual_electricity_kwh=actual,mass_and_energy_arithmetic='PASS',physical_inventory_validation='UNVERIFIED supplier quantities and utility service boundaries'))
 pd.DataFrame(records).to_csv(out/'annual_scaling_validation.csv',index=False)
 # Published ONS row is context only; no unsupported EXIOBASE concordance.
 ons=pd.read_excel(out.parent/'data/ons/abssectionsas.xlsx',sheet_name='Section C',header=None)
 row=ons[ons[0].astype(str).eq('21') & pd.to_numeric(ons[2],errors='coerce').eq(2022)]
 if len(row)!=1:raise ValueError('ONS pharma row changed')
 r=row.iloc[0]
 if 'pharmaceutical' not in str(r[1]):raise ValueError('Wrong ONS sector')
 pd.DataFrame([dict(year=2022,country='UK',sic='21',sector=r[1],turnover_gbp_million=float(r[4]),approximate_gva_gbp_million=float(r[5]),status='verified ONS context; NOT EXIOBASE Chemicals nec denominator')]).to_csv(out/'uk_pharma_economic_context.csv',index=False)
 (out/'foreground_validation.json').write_text(json.dumps({k:v for k,v in validation.items() if not isinstance(v,pd.DataFrame)},indent=2))

def scenario_results(factors,components,totals,root,out):
 """Physical sensitivities, with no invented network economic entitlement."""
 sites=pd.read_csv(root/'05_Joint_MILP/results/site_decisions.csv')
 gas=factors[factors.source_module.eq('optional_liquid_gas')].copy()
 mass=pd.read_csv(out/'polymer_mass_balance_sensitivity.csv').set_index('polymer')
 rows=[]
 for r in totals.itertuples():
  base=dict(case_id=r.case_id,accounting=r.accounting,category=r.category)
  batch=sites[sites.case_id.eq(r.case_id)].annual_batches.sum()
  g=gas[gas.impact_category.eq(r.category)]
  extra=(g.impact_factor*g.represented_quantity_per_batch).sum()*batch
  rows.append(dict(**base,scenario='liquid_N2_O2_supply',impact=r.impact+extra,change_from_primary=extra,assumption='All reported N2/O2 supplied as liquid industrial gases; supply form UNVERIFIED'))
  c=components[components.case_id.eq(r.case_id)&components.accounting.eq(r.accounting)&components.category.eq(r.category)]
  cooling=c[c.component.eq('chilled_water')].impact.sum()
  delta_mass=0.
  for polymer,m in mass.iterrows():
   mask=c.component.isin(['polymer_'+polymer,'polymer_external_substitution_'+polymer])
   delta_mass+=c.loc[mask,'impact'].sum()*(m.normalised_polymer_kg_per_batch/m.polymer_kg_per_batch-1.)
  rows.append(dict(**base,scenario='assembly_mass_normalisation',impact=r.impact+delta_mass,change_from_primary=delta_mass,assumption='Scale polymer fractions to stated assembly totals; same routing proportions, no MILP reoptimisation; composition remains unverified'))
  for dt in [3.,10.]:
   delta=cooling*(dt/5.-1.)
   rows.append(dict(**base,scenario=f'chilled_water_deltaT_{dt:g}C',impact=r.impact+delta,change_from_primary=delta,assumption='Illustrative thermal-duty sensitivity around existing 5 C; -15 C cooling proxy remains unvalidated'))
 pd.DataFrame(rows).to_csv(out/'inventory_sensitivities.csv',index=False)
 # Identify uncertain proxy contributions, without pretending their removal is a
 # defensible complete footprint or that a guessed alternative polymer is known.
 proxy=components[components.component.isin(['polymer_TPE','polymer_EVOH','chilled_water'])].copy()
 proxy=proxy.merge(totals.rename(columns={'impact':'total_impact'}),on=['case_id','accounting','category'],validate='many_to_one')
 proxy['share_of_signed_total']=proxy.impact/proxy.total_impact
 proxy.to_csv(out/'uncertain_proxy_contributions.csv',index=False)
