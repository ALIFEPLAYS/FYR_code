import unittest,sys
from pathlib import Path
import pandas as pd,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import allocate,audit_mapping
class CoreTests(unittest.TestCase):
 def test_budget_has_no_second_population_multiplier(self):
  b,r=allocate([2,4],[100,200],0.1,0.5)
  np.testing.assert_allclose(b,[5,10]);np.testing.assert_allclose(r,[0.4,0.4])
 def test_linear_share_sensitivity(self):
  b,r=allocate(1,100,0.2,0.1);b2,r2=allocate(1,100,0.2,0.2)
  self.assertEqual(b2,2*b);self.assertEqual(r2,r/2)
 def test_invalid_shares(self):
  for share in [0,-1,1.1,float('nan')]:
   with self.assertRaises(ValueError):allocate(1,100,0.1,share)
 def test_invalid_factor(self):
  with self.assertRaises(ValueError):allocate(1,100,0,0.1)
 def test_missing_cf_is_not_zero(self):
  cf=pd.DataFrame([{'Code':'a','Name':'CO2','Compartment':'air','Sub-Compartment':'unspecified','Unit':'kg','Climate':0.}])
  flows=[dict(id=1,code='a',name='CO2',categories=('air',),unit='kilogram'),dict(id=2,code='b',name='X',categories=('air',),unit='kilogram')]
  m,a=audit_mapping(cf,flows);self.assertEqual(m,{1:'a'});self.assertEqual(a.iloc[1].status,'unmatched')
 def test_same_code_wrong_compartment_rejected(self):
  cf=pd.DataFrame([{'Code':'a','Name':'CO2','Compartment':'air','Sub-Compartment':'unspecified','Unit':'kg'}])
  m,a=audit_mapping(cf,[dict(id=1,code='a',name='CO2',categories=('water',),unit='kilogram')])
  self.assertFalse(m);self.assertEqual(a.iloc[0].status,'code_metadata_conflict')
 def test_exact_metadata_relink(self):
  cf=pd.DataFrame([{'Code':'old','Name':'CO2','Compartment':'air','Sub-Compartment':'unspecified','Unit':'kg'}])
  m,a=audit_mapping(cf,[dict(id=1,code='new',name='CO2',categories=('air',),unit='kilogram')]);self.assertEqual(m,{1:'old'})
if __name__=='__main__':unittest.main()
