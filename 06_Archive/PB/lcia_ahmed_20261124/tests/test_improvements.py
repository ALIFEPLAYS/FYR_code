import unittest,sys,tempfile,json
from pathlib import Path
from types import SimpleNamespace
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from improvements import improved_mapping,economic_share,material_factors,MATERIALS
class ImprovementTests(unittest.TestCase):
 def fixture(self):
  cf=pd.DataFrame([dict(Code='x',Name='Methane, bromo-, Halon 1001',Compartment='air',**{'Sub-Compartment':'unspecified'},Unit='kg',Ozone=3.)])
  flow=dict(id=1,code='x',name='Bromomethane',categories=('air',),unit='kilogram',**{'CAS number':'000074-83-9'})
  return cf,flow
 def test_verified_alias_preserves_published_factor(self):
  cf,f=self.fixture();m,a=improved_mapping(cf,[f]);self.assertEqual(m,{1:'x'});self.assertEqual(cf.Ozone.iloc[0],3.);self.assertEqual(a.status.iloc[0],'verified_CAS_synonym_same_UUID')
 def test_alias_rejects_wrong_cas_compartment_unit_and_uuid(self):
  for patch in [{'CAS number':'different'},{'categories':('water',)},{'categories':('air','urban air close to ground')},{'unit':'gram'},{'code':'other'}]:
   cf,f=self.fixture();f.update(patch);m,_=improved_mapping(cf,[f]);self.assertFalse(m)
 def test_no_arbitrary_quota(self):
  self.assertIsNone(economic_share({'status':'incomplete_evidence','pharma_value':27335000000}))
 def evidence(self):
  return dict(status='verified_inputs',network_value=2.,pharma_value=10.,chemicals_nec_value=100.,year=2022,currency='GBP',value_basis='turnover',network_source='contract',pharma_source='ONS',chemicals_source='EXIOBASE-concordance',concordance_source='reviewed bridge')
 def test_two_step_economic_share(self):self.assertAlmostEqual(economic_share(self.evidence()),.02)
 def test_incomplete_or_inconsistent_evidence_fails(self):
  for patch in [{'network_source':None},{'network_value':11.},{'pharma_value':101.},{'chemicals_nec_value':float('nan')}]:
   c=self.evidence();c.update(patch)
   with self.assertRaises(ValueError):economic_share(c)
 def test_dry_component_mass_not_divided_by_concentration(self):
  # Synthetic activities allow this test without a licensed Brightway database.
  activities={code:{'reference product':product,'unit':'kilogram','location':loc} for _,code,product,loc,_ in MATERIALS}
  class Activity(dict):
   def __hash__(self):return hash(self.key)
  def get(key):
   a=Activity(activities[key[1]]);a.key=key;return a
  class LCA:
   def __init__(self,demand,method):self.score=2.
   def lci(self):pass
   def lcia(self):pass
  source=pd.DataFrame([dict(record_type='overall_component_input',component=c,amount_per_batch=10.,unit_per_batch='kg/batch') for c,*_ in MATERIALS])
  result=material_factors(SimpleNamespace(get_activity=get),SimpleNamespace(LCA=LCA),{'Climate':'method'},source)
  self.assertTrue(result.represented_quantity_per_batch.eq(10.).all())
  self.assertEqual(len(result[result.source_module.eq('additional_material')]),4)
  duplicate=pd.concat([source,source.iloc[:1]])
  with self.assertRaises(ValueError):material_factors(SimpleNamespace(get_activity=get),SimpleNamespace(LCA=LCA),{'Climate':'method'},duplicate)
if __name__=='__main__':unittest.main()
