"""Teaching example: invented impact and disaggregation, actual published sector factor."""
from pathlib import Path
import pandas as pd
from core import allocate
p=Path(__file__).resolve().parent
f=pd.read_excel(p/'data/Allocation Factors_2022.xlsx')
r=f[f.iloc[:,0].eq('GB')&f.iloc[:,1].eq('Chemicals nec')].iloc[0]
factor=float(r.iloc[3])
budget,ratio=allocate(1e-7,1.0,factor,0.001)
print(f'Published UK Chemicals nec total FCE factor: {factor:.9g}')
print('Illustrative share: 0.1%; invented climate burden: 1e-7 W/m²')
print(f'Budget: {budget:.9g} W/m²; impact/budget: {ratio:.6g}')
print('This example is arithmetic, not a measured mAb assessment.')
