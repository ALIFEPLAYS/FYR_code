"""Accounting tests with invented fixtures, independent of licensed databases."""
import unittest,tempfile,sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from network import aggregate
class AccountingTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);d=self.root/'Joint_MILP/results';d.mkdir(parents=True)
  pd.DataFrame([dict(case_id='joint',site='s',annual_batches=2,grid_kwh=10,wind_kwh=0,fresh_utility_water_m3=3,wastewater_to_reuse_m3=4,effluent_discharged_m3=1,biomass_kg_per_year=2,biomass_useful_heat_mj_per_year=5,biomass_route='ad_external_steam')]).to_csv(d/'site_decisions.csv',index=False)
  pd.DataFrame([dict(case_id='joint',site='s',polymer='A',lca_pathway='landfill_all',tonnes_per_year=1,recovered_tonnes=.6,residual_tonnes=.4)]).to_csv(d/'polymer_routing.csv',index=False)
  rows=[]
  def add(module,service,path,stage,credit=False):
   for cat in ['Climate','Water']:rows.append(dict(source_module=module,material_or_service=service,pathway=path,life_cycle_stage=stage,is_credit=credit,impact_category=cat,impact_factor=-2 if credit else 2,represented_quantity_per_batch=10))
  for service in ['wfi','steam','chilled_water','cooling_water']:add('manufacturing_footprint',service,service,'supply')
  for path in ['electricity_grid_uk_bau','electricity_renewable_onshore_wind']:add('manufacturing_footprint','electricity',path,'supply')
  add('utility_water_supply','water','water','supply');add('wastewater','water','treatment_and_discharge','treatment');add('wastewater','water','treatment_and_discharge','avoided_utility_water_supply',True)
  add('sut_plastics','A','landfill_all','production');add('sut_plastics','A','landfill_all','avoided_resin',True)
  add('biomass','biomass','AD','anaerobic_digestion');add('biomass','biomass','AD','avoided_nitrogen_fertiliser',True);add('biomass','biomass','AD','avoided_natural_gas',True)
  self.f=pd.DataFrame(rows)
 def tearDown(self):self.tmp.cleanup()
 def test_physical_savings_not_credited_twice(self):
  c,_=aggregate(self.f,self.root);a=c[c.accounting.eq('attributed')&c.category.eq('Climate')]
  q=a.groupby('component').quantity.sum()
  self.assertEqual(q.wfi,20);self.assertEqual(q.fresh_utility_water,3);self.assertEqual(q.wastewater_treatment_once,5)
  self.assertFalse(a.external_credit.any());self.assertFalse(c.stage.isin(['avoided_utility_water_supply','avoided_natural_gas']).any())
 def test_missing_indicator_rejected(self):
  bad=self.f[~(self.f.material_or_service.eq('wfi')&self.f.impact_category.eq('Water'))]
  with self.assertRaisesRegex(ValueError,'Incomplete indicator'):aggregate(bad,self.root)
 def test_nonfinite_coefficient_rejected(self):
  self.f.loc[0,'impact_factor']=float('nan')
  with self.assertRaises(ValueError):aggregate(self.f,self.root)
 def test_negative_or_nan_physical_input_rejected(self):
  p=self.root/'Joint_MILP/results/site_decisions.csv';d=pd.read_csv(p)
  for value in [-1,float('nan')]:
   d.loc[0,'grid_kwh']=value;d.to_csv(p,index=False)
   with self.assertRaises(ValueError):aggregate(self.f,self.root)
 def test_polymer_mass_imbalance_rejected(self):
  p=self.root/'Joint_MILP/results/polymer_routing.csv';d=pd.read_csv(p);d.loc[0,'residual_tonnes']=.5;d.to_csv(p,index=False)
  with self.assertRaisesRegex(ValueError,'mass imbalance'):aggregate(self.f,self.root)
