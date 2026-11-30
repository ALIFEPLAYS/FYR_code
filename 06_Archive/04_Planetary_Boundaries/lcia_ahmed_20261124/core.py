"""Pure validation and allocation functions; no Brightway database writes."""
import math
import numpy as np
import pandas as pd
UNIT={'kg':'kilogram','m2*year':'square meter-year','m2':'square meter','m3':'cubic meter','kBq':'kilo Becquerel','MJ':'megajoule','Sm3':'standard cubic meter','m3*year':'cubic meter-year'}
def signature(name,compartment,sub,unit):
 sub='' if pd.isna(sub) or sub=='unspecified' else str(sub)
 return (str(name),str(compartment),sub,UNIT.get(unit,unit))
def audit_mapping(cf,flows):
 bycode={str(r.Code):r for r in cf.itertuples(index=False)}
 lookup={}
 for _,r in cf.iterrows():
  key=signature(r['Name'],r['Compartment'],r['Sub-Compartment'],r['Unit'])
  lookup.setdefault(key,[]).append(r['Code'])
 mappings={};audit=[]
 for flow in flows:
  cats=flow.get('categories',());key=signature(flow['name'],cats[0] if cats else '',cats[1] if len(cats)>1 else '',flow['unit'])
  code=flow['code'];match=None;status='unmatched'
  if code in bycode:
   r=cf.loc[cf.Code.eq(code)].iloc[0]
   if key==signature(r['Name'],r['Compartment'],r['Sub-Compartment'],r['Unit']):match=code;status='code_and_metadata'
   else:status='code_metadata_conflict'
  elif len(lookup.get(key,[]))==1:match=lookup[key][0];status='exact_metadata'
  if match is not None:mappings[flow['id']]=match
  audit.append(dict(id=flow['id'],code=code,name=flow['name'],categories=str(cats),unit=flow['unit'],cf_code=match,status=status))
 return mappings,pd.DataFrame(audit)
def allocate(impacts,sos,factor,share):
 if not math.isfinite(factor) or factor<=0:raise ValueError('Positive finite allocation factor required')
 if not math.isfinite(share) or not 0<share<=1:raise ValueError('Disaggregation share must be in (0,1]')
 impacts=np.asarray(impacts,float);sos=np.asarray(sos,float)
 if not np.isfinite(impacts).all() or not np.isfinite(sos).all() or (sos<=0).any():raise ValueError('Nonfinite impacts or invalid SOS')
 budgets=sos*factor*share
 return budgets,impacts/budgets
