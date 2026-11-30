"""v3 scenario runs on the isolated model copy. Each scenario recomputes its own BAU and SQ budgets
(B_SQ = I_BAU / U); GVA budgets are the unchanged v2 constants. Results -> runs_v3.jsonl.
Usage: python run_v3.py SCEN [SCEN ...]   (see SCENARIOS)
"""
import json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
C = json.loads((HERE / 'coefficients_v3.json').read_text())
CATS_WB = C['cats']
sys.path.insert(0, str(HERE / 'repo/4_Joint_MILP/with_PB/PB Analysis/v2'))
import pb_analysis_v2 as v2  # noqa: E402
assert 'scratchpad/v3' in str(Path(v2.joint.__file__).resolve())

BEV_ROW = lambda name: {'battery_electric_articulated_hgv||' + name: dict(zip(CATS_WB, C['bev'][name]))}
TPE_ROWS = lambda mat: C['tpe_route_factors'][mat]
CHW_ROW = {'manufacturing__chilled_water||baseline_supply': dict(zip(CATS_WB, C['chilled_water']['non_electric_factor']))}
CHW_KWH = {k: v['kwh_per_batch'] for k, v in C['chilled_water']['scenarios'].items()}
BEV_GRID, BEV_WIND = 'BEV central, GB grid MV', 'BEV central (NMC811 600 kWh, wind)'
TPE_C = 'SEBS compound, claim mid-points (central)'

def scen(bev=None, payload=None, tpe=None, chw=None):
    rows, env = {}, {}
    if bev: rows.update(BEV_ROW(bev)); env['V3_BEV_PATHWAY'] = bev
    if payload: env['V3_BEV_PAYLOAD_T'] = str(payload)
    if tpe: rows.update(TPE_ROWS(tpe))
    if chw: rows.update(CHW_ROW); env['V3_CHILLER_KWH_PER_BATCH'] = repr(CHW_KWH[chw])
    return rows, env

SCENARIOS = {
    'S0_original': scen(),
    'H1_bev_grid': scen(bev=BEV_GRID),
    'H1s_bev_wind': scen(bev=BEV_WIND),
    'H1p_bev_grid_payload18': scen(bev=BEV_GRID, payload=18),
    'T1_tpe_sebs': scen(tpe=TPE_C),
    'C1_chw_cop4.5': scen(chw='COP 4.5 (central)'),
    'ALL': scen(bev=BEV_GRID, tpe=TPE_C, chw='COP 4.5 (central)'),
    'ALLp_payload18': scen(bev=BEV_GRID, payload=18, tpe=TPE_C, chw='COP 4.5 (central)'),
    # sensitivities (reduced run set)
    'Ts_pu_x0.5': scen(tpe='PU foam proxy x0.5'), 'Ts_pu_x0.75': scen(tpe='PU foam proxy x0.75'),
    'Ts_pu_x1.25': scen(tpe='PU foam proxy x1.25'), 'Ts_pu_x1.5': scen(tpe='PU foam proxy x1.5'),
    'Ts_sebs_patent': scen(tpe='SEBS compound, patent-described (oil 50/PP 5/PDMS 3)'),
    'Ts_sebs_pprich': scen(tpe='SEBS compound, oil-lean/PP-rich (oil 25/PP 20/PDMS 3)'),
    'Ts_sebs_paraffin': scen(tpe='SEBS compound, claim mid-points (central) [oil=paraffin]'),
    'Cs_cop_carnot': scen(chw='COP Carnot-scaled'), 'Cs_cop_1.41': scen(chw='COP ecoinvent -15C'),
    'Cs_cop_6': scen(chw='COP 6.0'),
}
MAIN = {'S0_original', 'H1_bev_grid', 'H1s_bev_wind', 'H1p_bev_grid_payload18', 'T1_tpe_sebs', 'C1_chw_cop4.5', 'ALL', 'ALLp_payload18'}
GVA = json.loads(Path('/Users/a/FYR/New Code/FYR(Code)/11_Collaboration/4_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json').read_text())['budgets']['GVA']
OUT = HERE / 'runs_v3.jsonl'
KEYS = ['V3_BEV_PATHWAY', 'V3_BEV_PAYLOAD_T', 'V3_CHILLER_KWH_PER_BATCH', 'V3_FACTOR_JSON']


def emit(sc, r, t0, extra=None):
    r.update(scenario=sc, seconds=round(time.time() - t0, 1), **(extra or {}))
    with OUT.open('a') as fh:
        fh.write(json.dumps(r, default=str) + '\n')
    T = r.get('T', {})
    print(f"[{sc}] {r.get('label')}: {r['status']} gap={r.get('gap')} cost={r.get('total_cost', float('nan')):,.2f} "
          f"P*={r.get('P_star')} bind={r.get('binding')} T_LSC={T.get('Land-system Change')} T_N={T.get('Nitrogen Cycle')} "
          f"T_CC={T.get('Climate Change')} BEVj={sum(v for k, v in (r.get('journeys') or {}).items() if 'battery' in k)} "
          f"({r['seconds']} s)", flush=True)
    return r


for sc in sys.argv[1:]:
    rows, env = SCENARIOS[sc]
    for k in KEYS: os.environ.pop(k, None)
    if rows:
        fj = HERE / f'factors_{sc}.json'; fj.write_text(json.dumps(rows, indent=1)); env = dict(env, V3_FACTOR_JSON=str(fj))
    os.environ.update(env)
    t0 = time.time()
    bau = emit(sc, v2.run_case(0.0, 'BAU', meta=dict(label='BAU p=0.0')), t0)
    SQ = {c: bau['impact'][c] / v2.U_SQ[c] for c in v2.CATS}
    B = {'SQ': SQ, 'GVA': GVA}
    with OUT.open('a') as fh:
        fh.write(json.dumps(dict(scenario=sc, label='budgets', budgets=B, env=env)) + '\n')
    ps = (0.0, 0.05) if sc in MAIN else (0.0,)
    for p in ps:
        t0 = time.time()
        co = v2.run_case(p, 'joint', meta=dict(label=f'cost-only p={p}'))
        co['T_SQ'] = {c: co['impact'][c] / SQ[c] for c in v2.CATS}
        co['T_GVA'] = {c: co['impact'][c] / GVA[c] for c in v2.CATS}
        emit(sc, co, t0)
    for m in ('SQ', 'GVA'):
        t0 = time.time()
        s1 = emit(sc, v2.run_case(0.0, 'joint', B[m], peak=True, meta=dict(label=f'B1 {m} p=0.0', method=m)), t0)
        if s1['status'] != 'ok':
            continue
        cap = max(1.0, s1['P_star']) * (1 + v2.REL_TOL)
        for p in ps:
            t0 = time.time()
            emit(sc, v2.run_case(p, 'joint', B[m], cap=cap, meta=dict(label=f'B2 {m} p={p}', method=m, cap=cap,
                                                                     P_star=s1['P_star'])), t0)
        if m == 'GVA' and sc in MAIN:
            for p in ps:
                t0 = time.time()
                a = s1['P_star'] * (1 + v2.REL_TOL)
                emit(sc, v2.run_case(p, 'joint', B[m], cap=a, meta=dict(label=f'A GVA p={p} a=min', method=m, alpha=a)), t0)
