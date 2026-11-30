"""Isolated PB v2 replays; originals are imported read-only, never exported over.

Run with project .venv Python. Experimental outputs live beside this script.
"""
from __future__ import annotations
import argparse
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import math
from pathlib import Path
import sys
import tempfile
import time

import pandas as pd
import pyomo.environ as pyo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]  # repository root
# The review replays the original v2 checkout (pb-analysis-v2 worktree, now archived).
SOURCE = ROOT / '06_Archive/Collaboration_v2/4_Joint_MILP/with_PB/PB Analysis/v2'
spec = importlib.util.spec_from_file_location('original_pb_v2_review', SOURCE/'pb_analysis_v2.py')
v2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v2)
ARCHIVE = json.loads((SOURCE/'runs_v2.json').read_text())
UNITS = pd.read_excel(v2.joint.PB_BUDGET_FILE,sheet_name='PB budgets',header=6,nrows=9,usecols='A:B').set_index('Indicator')['Indicator unit'].to_dict()
PROTECTED = [SOURCE/'pb_analysis_v2.py',SOURCE/'runs_v2.json',v2.joint.PB_FACTOR_FILE,v2.joint.PB_BUDGET_FILE,
             Path(v2.joint.__file__),*v2.joint.INPUT_FILES.values()]


def hashes():
    return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in PROTECTED}


def value(x):
    return float(pyo.value(x))


def build(p=0.0,kind='joint',coefficients=None):
    m,data,impact=v2.build(p,kind)
    if coefficients:
        original=original_coefficients()
        b=m.is_block
        for c in v2.CATS:
            for j in data.sites:
                for route in b.ROUTES:
                    for mode in data.modes:
                        key='diesel' if mode=='diesel_articulated_hgv' else 'electric'
                        delta=coefficients[key][c]-original[key][c]
                        impact[c] += delta*2.0*data.distance[j,route]*b.n[j,route,mode]
    return m,data,impact


def original_coefficients():
    f=pd.read_excel(v2.joint.PB_FACTOR_FILE,sheet_name='PB impacts').set_index(['Optimisation flow','Environmental pathway'])
    diesel=f.loc['diesel_articulated_hgv','transport, freight, lorry, >32 metric ton, diesel, EURO 6']
    wind=f.loc['manufacturing__electricity','electricity_renewable_onshore_wind']
    return {'diesel':{c:float(diesel[c]) for c in v2.CATS},'electric':{c:1.8*float(wind[c]) for c in v2.CATS}}


def solve(m):
    start=time.time()
    # The original solver/exporter writes exclusively into this new temporary directory.
    with tempfile.TemporaryDirectory(prefix='v2_review_',dir=HERE) as tmp, contextlib.redirect_stdout(io.StringIO()):
        try:
            result=v2.joint.solve_joint_model(m,Path(tmp))
            return {'status':'optimal','solver':result,'elapsed_s':time.time()-start}
        except ValueError as exc:
            return {'status':'infeasible' if 'infeasible' in str(exc).lower() else 'failed',
                    'message':str(exc),'elapsed_s':time.time()-start}


def run(label,*,kind='joint',budgets=None,mode='cost',cap=None,category=None,coefficients=None,p=0.0):
    print('START',label,flush=True)
    m,data,impact=build(p,kind,coefficients)
    if budgets is None:budgets=ARCHIVE['budgets']['SQ']
    K=1e3
    if mode=='peak':
        m.peak=pyo.Var(domain=pyo.NonNegativeReals)
        m.peak_rows=pyo.Constraint(v2.CATS,rule=lambda mm,c: K*impact[c]/budgets[c]<=K*mm.peak)
        m.joint_objective.set_value(m.peak)
    elif mode=='individual':
        m.joint_objective.set_value(impact[category]/budgets[category])
    elif mode=='cap':
        m.review_cap=pyo.Constraint(v2.CATS,rule=lambda mm,c:K*impact[c]/budgets[c]<=K*cap)
    result=solve(m)
    result.update(label=label,kind=kind,mode=mode,category=category,p=p,budgets=budgets)
    if result['status']=='optimal':
        b=m.is_block
        result.update(cost=value(m.total_cost_gbp),objective=value(m.joint_objective),
                      tiebreak=value(m.tiebreak_penalty_gbp),
                      impact={c:value(impact[c]) for c in v2.CATS},
                      T={c:value(impact[c])/budgets[c] for c in v2.CATS},
                      batches={j:value(m.site_batches[j]) for j in data.sites},
                      grid_kwh=sum(value(b.E[j,'grid']) for j in data.sites),
                      wind_kwh=sum(value(b.E[j,'wind']) for j in data.sites))
        result['peak']=value(m.peak) if mode=='peak' else max(result['T'].values())
        result['variables']={v.name:value(v) for v in m.component_data_objects(pyo.Var) if v.value is not None}
        result['journey_details']=[dict(site=j,route=r,mode=l,journeys=value(b.n[j,r,l]),one_way_distance_km=data.distance[j,r],
                                        annual_vehicle_km=2*data.distance[j,r]*value(b.n[j,r,l]))
                                   for j in data.sites for r in b.ROUTES for l in data.modes]
        with contextlib.redirect_stdout(io.StringIO()):
            summary,detail,notes=v2.joint.calculate_planetary_boundary_impacts(m,data,verify_source_sha=False)
        if coefficients:
            original=original_coefficients()
            for i,row in detail.iterrows():
                if row.component.startswith('transport_'):
                    key='electric' if 'battery_electric' in row.component else 'diesel'
                    vkm=row.annual_quantity/1.8 if key=='electric' else row.annual_quantity
                    for c in v2.CATS:detail.at[i,c]=vkm*coefficients[key][c]
                    detail.at[i,'quantity_unit']='vehicle-km'
                    detail.at[i,'annual_quantity']=vkm
        for c in v2.CATS:
            assert math.isclose(detail[c].sum(),result['impact'][c],rel_tol=1e-7,abs_tol=1e-20),(label,c,detail[c].sum(),result['impact'][c])
        detail.to_csv(HERE/(label+'_contributions.csv'),index=False)
    (HERE/(label+'.json')).write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('DONE',label,result['status'],result.get('cost'),result.get('peak'),flush=True)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--coefficients',type=Path)
    parser.add_argument('--label',default='original')
    parser.add_argument('--original',action='store_true')
    args=parser.parse_args()
    before=hashes(); results=[]
    original=original_coefficients()
    (HERE/'original_coefficients.json').write_text(json.dumps(dict(units=UNITS,coefficients=original),indent=2)+'\n')
    if args.original:
        results.append(run('original_bau',kind='BAU'))
        results.append(run('original_cost'))
        peak=run('original_peak',mode='peak');results.append(peak)
        results.append(run('original_stage2',mode='cap',cap=max(1,peak['peak'])*(1+1e-4)))
        for category in ['Land-system Change','Nitrogen Cycle']:
            label='original_min_'+('land' if category=='Land-system Change' else 'nitrogen')
            results.append(run(label,mode='individual',category=category))
        results.append(run('original_hard_one',mode='cap',cap=1))
    if args.coefficients:
        coefficients=json.loads(args.coefficients.read_text())['coefficients']
        name=args.label
        bau=run(name+'_bau',kind='BAU',coefficients=coefficients);results.append(bau)
        results.append(run(name+'_cost',coefficients=coefficients))
        changed_diesel=any(not math.isclose(coefficients['diesel'][c],original['diesel'][c],rel_tol=1e-10,abs_tol=1e-30) for c in v2.CATS)
        variants={'fixed':ARCHIVE['budgets']['SQ']}
        if changed_diesel:
            variants['rebased']={c:bau['impact'][c]/ARCHIVE['U'][c] for c in v2.CATS}
        for budget_mode,budgets in variants.items():
            peak=run(name+'_'+budget_mode+'_peak',mode='peak',budgets=budgets,coefficients=coefficients);results.append(peak)
            if peak['status']=='optimal':
                results.append(run(name+'_'+budget_mode+'_stage2',mode='cap',cap=max(1,peak['peak'])*(1+1e-4),budgets=budgets,coefficients=coefficients))
                results.append(run(name+'_'+budget_mode+'_hard_one',mode='cap',cap=1,budgets=budgets,coefficients=coefficients))
    after=hashes();assert before==after,'Original source changed during replay'
    proof={'protected_hashes_before':before,'protected_hashes_after':after,'originals_unchanged':True,
           'original_model_modified':False,'new_experimental_expressions_only':True,
           'runs':[{'label':r['label'],'status':r['status']} for r in results]}
    (HERE/(args.label+'_preservation.json')).write_text(json.dumps(proof,indent=2)+'\n')


if __name__=='__main__':main()
