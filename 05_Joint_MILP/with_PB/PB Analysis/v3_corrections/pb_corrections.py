"""PB v3 corrections: compare the original model with the battery-electric HGV and recycling-residue
corrections using the unchanged PB v2 methods (Method A/B, GVA and SQ budgets).

Each scenario names a PB factor workbook, a master route workbook, the BEV charging electricity and an
optional BEV payload. SQ budgets are recomputed from each scenario's own BAU; GVA budgets are the v2 constants.

    python pb_corrections.py SCENARIO [SCENARIO ...]      results -> runs_<SCENARIO>.json beside this file
"""
from __future__ import annotations

import functools
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path.insert(0, str(HERE.parent / 'v2'))
import pb_analysis_v2 as v2  # noqa: E402

joint = v2.joint
# Shareable PB coefficient workbooks (characterised per-unit results; committed).
PB_RESIDUE = REPO / '04_Planetary_Boundaries/PB_LCIA_perkg.xlsx'                           # corrected routes + BEV rows
PB_ORIG_ROUTES = HERE / 'inputs/PB_LCIA_perkg__original_routes_with_bev.xlsx'  # pre-residue routes + BEV rows
# Licensed master route-factor workbooks (ecoinvent-derived; never committed). Regenerate them with
# 02_LCA/run_lca_pipeline.py as described in README.md; the paths can be overridden with environment variables.
MASTER_RESIDUE = Path(os.environ.get('PB_V3_MASTER_RESIDUE',
                                     REPO / '02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx'))
MASTER_ORIG = Path(os.environ.get('PB_V3_MASTER_ORIGINAL',
                                  REPO / 'local_inputs/master_lca_route_factor_database_ecoinvent_3_12__original.xlsx'))

SCENARIOS = {
    # name: (PB workbook, master workbook, BEV charging, BEV payload t, main run set?)
    'S0_original': (PB_ORIG_ROUTES, MASTER_ORIG, 'legacy_wind_kwh_proxy', None, True),     # reproduces PB v2
    'H_bev_grid': (PB_ORIG_ROUTES, MASTER_ORIG, 'gb_grid_medium_voltage', None, True),
    'Hs_bev_wind': (PB_ORIG_ROUTES, MASTER_ORIG, 'onshore_wind', None, False),
    'Hp_bev_grid_18t': (PB_ORIG_ROUTES, MASTER_ORIG, 'gb_grid_medium_voltage', 18.0, False),
    'R_residue': (PB_RESIDUE, MASTER_RESIDUE, 'legacy_wind_kwh_proxy', None, True),
    'HR_bev_grid_residue': (PB_RESIDUE, MASTER_RESIDUE, 'gb_grid_medium_voltage', None, True),   # corrected model
    'HRs_bev_wind_residue': (PB_RESIDUE, MASTER_RESIDUE, 'onshore_wind', None, False),
    'HRp_bev_grid_18t_residue': (PB_RESIDUE, MASTER_RESIDUE, 'gb_grid_medium_voltage', 18.0, False),
}
N_SWEEP = 15


def configure(pb_file, master_file, charging, payload):
    for path in (pb_file, master_file):
        joint.require(Path(path).is_file(), f'Missing input workbook: {path}')
    joint.PB_FACTOR_FILE = Path(pb_file)
    joint.INPUT_FILES['lca'] = Path(master_file)
    if not hasattr(joint, '_load_joint_inputs_original'):
        joint._load_joint_inputs_original = joint.load_joint_inputs
    joint.load_joint_inputs = functools.partial(joint._load_joint_inputs_original,
                                                bev_charging=charging, bev_payload_t=payload)


def timed(fn, *args, **kwargs):
    t0 = time.time()
    r = fn(*args, **kwargs)
    r['seconds'] = round(time.time() - t0, 1)
    T = r.get('T', {})
    print(f"  {r.get('label')}: {r['status']} gap={r.get('gap')} cost={r.get('total_cost', float('nan')):,.2f} "
          f"P*={r.get('P_star')} bind={r.get('binding')} LSC={T.get('Land-system Change')} N={T.get('Nitrogen Cycle')} "
          f"CC={T.get('Climate Change')} ({r['seconds']} s)", flush=True)
    return r


def run(name):
    pb_file, master, charging, payload, main = SCENARIOS[name]
    configure(pb_file, master, charging, payload)
    print(f'[{name}] PB={pb_file.name} master={master.name} charging={charging} payload={payload}', flush=True)
    with v2.contextlib.redirect_stdout(v2.io.StringIO()):
        v2.reconcile_inventory(joint.load_joint_inputs(0.0))
    runs = []
    bau = timed(v2.run_case, 0.0, 'BAU', meta=dict(label='BAU p=0.0'))
    runs.append(bau)
    budgets = {'GVA': v2.gva_budgets(), 'SQ': {c: bau['impact'][c] / v2.U_SQ[c] for c in v2.CATS}}
    ps = (0.0, 0.05) if main else (0.0,)
    for p in ps:
        co = timed(v2.run_case, p, 'joint', meta=dict(label=f'cost-only p={p}', role='cost_only'))
        co['T_by_method'] = {m: {c: co['impact'][c] / budgets[m][c] for c in v2.CATS} for m in budgets}
        runs.append(co)
    for m in ('SQ', 'GVA'):
        B = budgets[m]
        s1 = timed(v2.run_case, 0.0, 'joint', B, peak=True, meta=dict(label=f'B1 {m} p=0.0', role='B_stage1', method=m))
        runs.append(s1)
        if s1['status'] != 'ok':
            continue
        P = s1['P_star']
        cap = max(1.0, P) * (1 + v2.REL_TOL)
        for p in ps:
            runs.append(timed(v2.run_case, p, 'joint', B, cap=cap,
                              meta=dict(label=f'B2 {m} p={p}', role='B_stage2', method=m, cap=cap, P_star=P)))
            runs.append(timed(v2.run_case, p, 'joint', B, cap=P * (1 + v2.REL_TOL),
                              meta=dict(label=f'A {m} p={p} a=min', role='A_min', method=m, alpha=P * (1 + v2.REL_TOL))))
        if main:   # SQ / GVA epsilon front at p = 0 (cost cliff characterisation)
            co0 = next(r for r in runs if r['label'] == 'cost-only p=0.0')
            a_max = max(co0['T_by_method'][m].values())
            for a in np.linspace(a_max, P * (1 + v2.REL_TOL), N_SWEEP)[1:-1]:
                runs.append(timed(v2.run_case, 0.0, 'joint', B, cap=float(a),
                                  meta=dict(label=f'A {m} p=0.0 a={a:.6f}', role='A', method=m, alpha=float(a))))
    rel = lambda q: Path(q).resolve().relative_to(REPO).as_posix() if Path(q).resolve().is_relative_to(REPO) else Path(q).name
    out = dict(scenario=name, pb_file=rel(pb_file), master=rel(master), bev_charging=charging, bev_payload_t=payload,
               budgets=budgets, runs=runs)
    (HERE / f'runs_{name}.json').write_text(json.dumps(out, indent=1, default=str), encoding='utf-8')


if __name__ == '__main__':
    for scenario in sys.argv[1:]:
        run(scenario)
