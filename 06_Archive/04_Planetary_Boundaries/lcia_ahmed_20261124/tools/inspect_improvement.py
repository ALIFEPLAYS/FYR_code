import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import setup,BASE,ROOT
bd=setup()
import pandas as pd
from LCA.lca_pipeline.config import load_settings
from LCA.lca_pipeline.input_data import load_input_data
from LCA.lca_pipeline.sut_inventory import build_sut_polymer_inventory
s=load_settings(ROOT/'02_LCA');p=ROOT/'01_SuperPro/data/processed';s['inputs']['superpro_workbook']=str(p/'SP_master_dataset.xlsx');s['inputs']['manufacturing_workbook']=str(p/'manufacturing_footprint_inputs_and_costs_20261024.xlsx')
i=load_input_data(ROOT/'02_LCA',s);d,v=build_sut_polymer_inventory(i['superpro_inventory'],i['sut_overall'],i['sut_composition'],s)
print(d.groupby('flow_name_superpro').polymer_kg_per_batch.sum().sort_values(ascending=False).head(10).to_string())
print('activity candidates')
for a in bd.Database('ecoinvent-3.12-cutoff'):
 name=a['name'];product=a.get('reference product','')
 if (name.startswith('market for ') and any(t in name for t in ['acetic acid','sodium hydroxide','phosphoric acid','nitrogen, liquid','oxygen, liquid','thermoplastic','ethylene vinyl alcohol'])) and a.get('location') in ['RER','GLO','Europe without Switzerland']:
  print(a.key[1],name,product,a.get('location'),a['unit'])
print('rename CAS')
for a in bd.Database('ecoinvent-3.12-biosphere'):
 if a['name'] in ['Bromomethane','Bromotrifluoromethane','Bromochlorodifluoromethane','Methyl isobutyl ketone']:print(a['name'],a.get('CAS number'),a['code'])
