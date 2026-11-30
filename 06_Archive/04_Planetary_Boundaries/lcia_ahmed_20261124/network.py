"""Account for saved operational decisions, without importing or solving the MILP."""
import pandas as pd
import numpy as np

def aggregate(factors,root):
 if factors.empty or not np.isfinite(factors.impact_factor).all():raise ValueError('Missing or nonfinite LCIA factors')
 expected_categories=set(factors.impact_category)
 sites=pd.read_csv(root/'Joint_MILP/results/site_decisions.csv')
 polymers=pd.read_csv(root/'Joint_MILP/results/polymer_routing.csv')
 if sites.duplicated(['case_id','site']).any():raise ValueError('Duplicate site decisions')
 physical=['annual_batches','grid_kwh','wind_kwh','fresh_utility_water_m3','wastewater_to_reuse_m3','effluent_discharged_m3','biomass_kg_per_year','biomass_useful_heat_mj_per_year']
 if not np.isfinite(sites[physical]).all().all() or (sites[physical]<0).any().any():raise ValueError('Invalid saved physical decisions')
 rows=[]
 def add(frame,quantity,site,label,external=False):
  if frame.empty:raise ValueError(f'Missing coefficient: {label}')
  if set(frame.impact_category)!=expected_categories:raise ValueError(f'Incomplete indicator coverage: {label}')
  if not np.isfinite(quantity) or quantity < -1e-8:raise ValueError(f'Invalid physical quantity: {label}')
  for r in frame.itertuples():
   for accounting in ['attributed','external_credit_sensitivity']:
    if external and accounting=='attributed':continue
    rows.append(dict(case_id=site.case_id,site=site.site,accounting=accounting,category=r.impact_category,component=label,stage=r.life_cycle_stage,quantity=quantity,coefficient=r.impact_factor,impact=quantity*r.impact_factor,external_credit=external))
 for site in sites.itertuples():
  extra=factors[factors.source_module.eq('additional_material')]
  for service,frame in extra.groupby('material_or_service'):
   add(frame,float(frame.represented_quantity_per_batch.iloc[0])*site.annual_batches,site,service+'_industrial_grade_proxy')
  man=factors[factors.source_module.eq('manufacturing_footprint')]
  for service in ['wfi','steam','chilled_water','cooling_water']:
   frame=man[man.material_or_service.eq(service)]
   qty=frame.represented_quantity_per_batch.unique()
   if len(qty)!=1:raise ValueError('Ambiguous manufacturing quantity')
   add(frame,float(qty[0])*site.annual_batches,site,service)
  for pathway,quantity in [('electricity_grid_uk_bau',site.grid_kwh),('electricity_renewable_onshore_wind',site.wind_kwh)]:
   add(man[man.pathway.eq(pathway)],quantity,site,pathway)
  # WFI retains its complete proxy. Add only fresh utility water, NOT fixed WFI mains water again.
  water=factors[factors.source_module.eq('utility_water_supply')]
  add(water,site.fresh_utility_water_m3,site,'fresh_utility_water')
  ww=factors[factors.source_module.eq('wastewater') & factors.pathway.eq('treatment_and_discharge') & ~factors.is_credit.fillna(False).astype(bool)]
  add(ww,site.wastewater_to_reuse_m3+site.effluent_discharged_m3,site,'wastewater_treatment_once')
  selected=polymers[polymers.case_id.eq(site.case_id)&polymers.site.eq(site.site)]
  if selected.polymer.duplicated().any():raise ValueError('Duplicate polymer allocation')
  for polymer in selected.itertuples():
   if not np.isclose(polymer.recovered_tonnes+polymer.residual_tonnes,polymer.tonnes_per_year,atol=1e-6):raise ValueError('Polymer mass imbalance')
   frame=factors[factors.source_module.eq('sut_plastics')&factors.material_or_service.eq(polymer.polymer)&factors.pathway.eq(polymer.lca_pathway)]
   # The manual GWP-only SUT proxy is not a PB inventory. Mark gap instead of claiming zero.
   frame=frame[~frame.life_cycle_stage.eq('sut_component_manufacturing')]
   add(frame[~frame.is_credit.fillna(False).astype(bool)],polymer.tonnes_per_year*1000,site,'polymer_'+polymer.polymer)
   credit=frame[frame.is_credit.fillna(False).astype(bool)]
   if len(credit):add(credit,polymer.tonnes_per_year*1000,site,'polymer_external_substitution_'+polymer.polymer,True)
  biomass=factors[factors.source_module.eq('biomass')]
  if site.biomass_route!='ad_external_steam':raise ValueError('This adapter currently supports saved ad_external_steam decisions only')
  add(biomass[biomass.life_cycle_stage.eq('anaerobic_digestion')],site.biomass_kg_per_year,site,'biomass_AD')
  add(biomass[biomass.life_cycle_stage.str.startswith('avoided_') & ~biomass.life_cycle_stage.eq('avoided_natural_gas')],site.biomass_kg_per_year,site,'digestate_external_substitution',True)
  # External steam: sensitivity uses existing steam supply LCI, exclusive of natural-gas/upgrading route.
  heat=man[man.material_or_service.eq('steam')].copy();heat['impact_factor']=-heat.impact_factor
  add(heat,site.biomass_useful_heat_mj_per_year,site,'exported_heat_steam_supply_proxy',True)
 gaps=[('media_buffers_chemicals','Physical inputs exist; composition/concentration/product mapping needs review'),('product_transport_cold_storage','No complete environmental inventory in existing model'),('waste_transport','Saved journeys exist; vehicle loads/distances need a verified PB activity adapter'),('SUT_fabrication','Existing 1.9 kg CO2e/kg proxy has no elementary-flow inventory; cannot characterise in PB units'),('reuse_polishing','Existing reuse and discharge use same treatment proxy; incremental reuse infrastructure/energy unverified'),('water_geography','Global consumption method; no basin safety conclusion'),('biomass_heat','External heat sensitivity uses existing steam supply proxy; combustion/CHP process inventory incomplete'),('allocation','No matching GB chemicals/biopharma/network economic-value disaggregation supplied'),('CF_coverage','See active_unmatched_flows.csv; unresolved flows are not assumed harmless')]
 return pd.DataFrame(rows),pd.DataFrame(gaps,columns=['gap','required_data_or_limitation'])
