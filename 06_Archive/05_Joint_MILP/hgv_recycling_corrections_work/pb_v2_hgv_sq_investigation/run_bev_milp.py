"""Scratch MILP re-runs with revised battery-electric HGV PB factors.

Uses the isolated copy in ../repo (testjoint_PB.py patched only to read BEV rows from JSON).
Usage: python run_bev_milp.py VARIANT [VARIANT ...]   ('none' = original wind-kWh proxy code path)
Results are appended to bev_runs.jsonl in this folder.
"""
import json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
res = json.loads((HERE / 'hgv_pb_results.json').read_text())
NAMES = {
    'proxy_wind_kwh': 'current_proxy (1.8 kWh x wind generation)',
    'central_wind': 'BEV central (NMC811 600 kWh, wind)',
    'lfp_wind': 'BEV LFP 600 kWh, wind',
    'nmc400_wind': 'BEV NMC811 400 kWh, wind',
    'high_wind': 'BEV NMC811 800 kWh + 1 replacement, wind, GVW road',
    'central_grid_mv': 'BEV central, GB grid MV',
    'central_grid_lv': 'BEV central, GB grid LV',
    'noglider_wind': 'BEV central, wind, no glider (lower bound)',
}
rows = {k: dict(zip(res['cats'], res['variants'][v]['total'])) for k, v in NAMES.items()}
fjson = HERE / 'bev_factor_rows.json'
fjson.write_text(json.dumps(rows, indent=1))
os.environ['HGV_BEV_FACTORS_JSON'] = str(fjson)

sys.path.insert(0, str(HERE.parent / 'repo/4_Joint_MILP/with_PB/PB Analysis/v2'))
import pb_analysis_v2 as v2  # noqa: E402  (scratch copy; its RUNS_FILE is never written here)

assert 'scratchpad' in str(Path(v2.joint.__file__).resolve()), v2.joint.__file__
saved = json.loads((Path('/Users/a/FYR/New Code/FYR(Code)/11_Collaboration/4_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json')).read_text())
B = saved['budgets']   # original GVA and SQ budgets (diesel coefficient unchanged -> SQ budgets unchanged)
OUT = HERE / 'bev_runs.jsonl'


def emit(variant, r, t0):
    r['variant'] = variant
    r['seconds'] = round(time.time() - t0, 1)
    with OUT.open('a') as fh:
        fh.write(json.dumps(r, default=str) + '\n')
    print(f"[{variant}] {r.get('label')}: {r['status']} cost={r.get('total_cost', float('nan')):,.2f} "
          f"P*={r.get('P_star')} T_LSC={r.get('T', {}).get('Land-system Change')} "
          f"T_N={r.get('T', {}).get('Nitrogen Cycle')} journeys={ {k: v for k, v in (r.get('journeys') or {}).items() if v} } "
          f"({r['seconds']} s)", flush=True)
    return r


for variant in sys.argv[1:]:
    if variant == 'none':
        os.environ.pop('HGV_BEV_VARIANT', None)
    else:
        os.environ['HGV_BEV_VARIANT'] = variant
    if variant in ('none', 'bau'):
        t0 = time.time(); emit(variant, v2.run_case(0.0, 'BAU', meta=dict(label='BAU p=0.0')), t0)
        if variant == 'bau':
            continue
    for method in ('SQ', 'GVA'):
        t0 = time.time()
        s1 = emit(variant, v2.run_case(0.0, 'joint', B[method], peak=True,
                                       meta=dict(label=f'B1 {method} p=0.0', method=method)), t0)
        if s1['status'] != 'ok':
            continue
        P = s1['P_star']
        cap = max(1.0, P) * (1 + v2.REL_TOL)
        for p in (0.0, 0.05):
            t0 = time.time()
            emit(variant, v2.run_case(p, 'joint', B[method], cap=cap,
                                      meta=dict(label=f'B2 {method} p={p}', method=method, cap=cap, P_star=P)), t0)
        if method == 'GVA':   # tightest epsilon point alpha = P*(1+1e-4) (stage 2 cap is 1.0001 here)
            for p in (0.0, 0.05):
                t0 = time.time()
                a = P * (1 + v2.REL_TOL)
                emit(variant, v2.run_case(p, 'joint', B[method], cap=a,
                                          meta=dict(label=f'A {method} p={p} a=min', method=method, alpha=a)), t0)
