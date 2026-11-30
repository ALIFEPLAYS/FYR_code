import os
import sys
from pathlib import Path
p=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(p))
os.environ['BRIGHTWAY2_DIR']=str(p/'.runtime/brightway')
import bw2data as bd,pandas as pd
bd.projects.set_current('bw_ecoinvent_3_12_cutoff')
print(list(bd.databases))
f=pd.read_excel(p/'vendor/pbaesa/pbaesa/data/Characterization factors_for_eco3101.xlsx').iloc[1:]
print(f.Unit.unique())
from core import audit_mapping
flows=[dict(a.as_dict(),id=a.id) for a in bd.Database('ecoinvent-3.12-biosphere')]
m,a=audit_mapping(f,flows);print(a.status.value_counts());print(a[a.status.eq('code_metadata_conflict')].head(10).to_string(index=False))
a.to_csv(p/'results/flow_mapping_audit.csv',index=False)
