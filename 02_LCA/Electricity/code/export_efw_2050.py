"""Export local EfW-vs-landfill coefficients and physical credit to 2050.

Reconstructs the existing route_margins formula with both objective columns;
no optimiser call or model change occurs. Writes CSV files to the supplied output directory.
"""
from __future__ import annotations
import argparse, json, math, sys
from pathlib import Path
import pandas as pd
ap=argparse.ArgumentParser();ap.add_argument('--module',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
args=ap.parse_args();sys.path.insert(0,str((args.module/'code').resolve()))
import source_data
import run_transition as tr
source_data.YEARS=tuple(range(2026,2051));tr.OUTPUT=args.output
core=tr.load_core();base=core.load_model_data()
annual=pd.read_csv(args.output/'annual_inputs_2026_2050.csv').sort_values('year')
settings=json.loads((tr.ROOT/'parameters'/'lca_parameters.json').read_text())
rows=[]
for a in annual.itertuples(index=False):
    year=int(a.year)
    p=pd.Series({'LDPE_LLDPE_multiplier':1.0,'PP_multiplier':1.0,'TPE_multiplier':1.0})
    data,_=tr.year_data(base,a,p,settings,year,'stable_market')
    for polymer in ('EVOH','Other'):
        for site in data.sites:
            def per_tonne(route):
                vals=[]
                for mode in data.transport_modes:
                    if not data.eligibility[polymer,route]:continue
                    distance=data.roundtrip_multiplier[site,route,mode]*data.distance_km[site,route]
                    transport_cost=distance*data.transport_cost_gbp_per_km[mode]/data.payload_t[mode]
                    transport_gwp=distance*data.transport_gwp_kg_per_km[mode]/data.payload_t[mode]
                    private=(data.route_cost_gbp_per_t[polymer,route]
                             +data.autoclave_required[polymer,route]*data.autoclave_cost_gbp_per_t[site]
                             -data.value_capture[polymer,route]*data.recovered_value_gbp_per_t[polymer,route]*data.recovery_yield[polymer,route]
                             +transport_cost)
                    policy=private+data.lifecycle_carbon_value_gbp_per_t*(data.plastic_gwp_kg_per_kg[polymer,route]+transport_gwp/1000)
                    vals.append((private,policy))
                return min(x[0] for x in vals),min(x[1] for x in vals)
            efw=per_tonne(tr.EFW);landfill=per_tonne('landfill_all')
            rows.append({'year':year,'polymer':polymer,'site':site,
                         'efw_minus_landfill_private_gbp2026_per_t':efw[0]-landfill[0],
                         'efw_minus_landfill_policy_gbp2026_per_t':efw[1]-landfill[1],
                         'sign_convention':'positive favours landfill',
                         'method':'canonical route coefficients; best eligible mode for each route; full-payload transport approximation'})
new=pd.DataFrame(rows)
old=pd.read_csv(args.module/'outputs'/'route_margins.csv')
old=old[(old.margin_type=='EfW_minus_landfill_objective')&(old.scenario=='stable_market')
        &(old.polymer.isin(('EVOH','Other')))&(old.year<=2040)]
check=new[new.year.le(2040)].merge(old,on=['year','polymer','site'],validate='one_to_one')
err=(check.efw_minus_landfill_policy_gbp2026_per_t-check.gbp2026_per_t).abs().max()
if not (len(check) == len(old) and err < 1e-07):
    raise AssertionError((len(check), len(old), err))
new.to_csv(args.output/'efw_route_margins_2026_2050.csv',index=False)
old_path=pd.read_csv(args.module/'outputs'/'publication_efw_pathway.csv')
ref=old_path[old_path.polymer.eq('LDPE')].iloc[0]
gross=float(ref.gross_before_energy_credits_kgco2e_per_kg)
heat=float(ref.avoided_heat_gwp_kgco2e_per_kg)
electricity_export=float(ref.electricity_export_kwh_per_kg)
e=annual[['year','grid_gwp_kgco2e_per_kwh']].copy()
e['polymer']='LDPE';e['gross_before_energy_credits_kgco2e_per_kg']=gross
e['avoided_electricity_gwp_kgco2e_per_kg']=electricity_export*e.grid_gwp_kgco2e_per_kwh
e['avoided_heat_gwp_kgco2e_per_kg']=heat
e['net_efw_gwp_kgco2e_per_kg']=gross-e.avoided_electricity_gwp_kgco2e_per_kg-heat
joined=e[e.year.le(2040)].merge(old_path[old_path.polymer.eq('LDPE')],on=['year','polymer'],suffixes=('_new','_old'))
err2=(joined.net_efw_gwp_kgco2e_per_kg_new-joined.net_efw_gwp_kgco2e_per_kg_old).abs().max()
if not (err2 < 1e-10):
    raise AssertionError(err2)
e.to_csv(args.output/'efw_pathway_2026_2050.csv',index=False)
print('Validated 2026–2040 policy route margin and physical EfW pathway; max differences',err,err2)
print(new[new.polymer.eq('EVOH')].groupby('year')[['efw_minus_landfill_private_gbp2026_per_t','efw_minus_landfill_policy_gbp2026_per_t']].median().loc[[2026,2035,2040,2050]].round(2))
