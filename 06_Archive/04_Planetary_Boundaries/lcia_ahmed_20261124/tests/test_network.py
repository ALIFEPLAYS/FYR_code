import sys,unittest
from pathlib import Path
import pandas as pd,numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'PB'))
from network import aggregate
@unittest.skipUnless((ROOT/'LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx').exists(), 'Optional integration test: local licensed LCA outputs required')
class NetworkTests(unittest.TestCase):
 def setUp(self):
  # Original non-PB stages are sufficient to test physical accounting independently.
  self.f=pd.read_excel(ROOT/'LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx',sheet_name='lca_stage_breakdown')
  self.f=self.f[self.f.impact_category.eq('gwp')]
 def test_water_credit_not_added_to_reduced_purchase(self):
  c,_=aggregate(self.f,ROOT)
  self.assertFalse(c.stage.eq('avoided_utility_water_supply').any())
  self.assertTrue(np.allclose(c[c.component.eq('fresh_utility_water')].quantity,0))
 def test_wfi_scaled_by_network_batches_once(self):
  c,_=aggregate(self.f,ROOT);c=c[c.case_id.eq('joint')&c.accounting.eq('attributed')&c.component.eq('wfi')]
  self.assertAlmostEqual(c.quantity.sum(),861*11005.18,places=4)
 def test_external_credit_separation(self):
  c,_=aggregate(self.f,ROOT)
  self.assertFalse(c[c.accounting.eq('attributed')].external_credit.any())
  self.assertTrue(c[c.accounting.eq('external_credit_sensitivity')].external_credit.any())
 def test_no_gas_credit_in_heat_route(self):
  c,_=aggregate(self.f,ROOT)
  self.assertFalse(c.stage.eq('avoided_natural_gas').any())
 def test_missing_manufacturing_mapping_fails(self):
  with self.assertRaises(ValueError):aggregate(self.f[~self.f.material_or_service.eq('wfi')],ROOT)
if __name__=='__main__':unittest.main()
