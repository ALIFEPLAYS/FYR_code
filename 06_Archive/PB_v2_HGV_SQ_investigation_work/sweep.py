import json, os, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
os.environ['HGV_BEV_FACTORS_JSON'] = str(HERE / 'bev_factor_rows.json')
os.environ['HGV_BEV_VARIANT'] = 'central_wind'
sys.path.insert(0, str(HERE.parent / 'repo/4_Joint_MILP/with_PB/PB Analysis/v2'))
import pb_analysis_v2 as v2
B = json.loads(Path('/Users/a/FYR/New Code/FYR(Code)/11_Collaboration/4_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json').read_text())['budgets']['SQ']
P = 1.078055152887208
a_max = 1.08053238104326
out = []
for a in np.linspace(a_max, P * 1.0001, 15):
    t0 = time.time()
    r = v2.run_case(0.0, 'joint', B, cap=float(a), meta=dict(label=f'A SQ p=0 a={a:.5f}', alpha=float(a)))
    r['seconds'] = time.time() - t0
    out.append(r)
    print(f"a={a:.5f} {r['status']} dZ={r.get('total_cost', float('nan')) - 479752294.02:,.2f} T_LSC={r.get('T',{}).get('Land-system Change',0):.5f} T_N={r.get('T',{}).get('Nitrogen Cycle',0):.5f} batches={r.get('batches')} PP_EfW_t={r.get('plastic_t',{}).get('PP|incineration_efw_heat_electricity',0):.1f} BEVj={sum(v for k,v in (r.get('journeys') or {}).items() if 'battery' in k)} cap={r.get('costs',{}).get('SC capital (annualised)',0):,.0f} ({r['seconds']:.0f}s)", flush=True)
(HERE / 'sweep_sq_central.json').write_text(json.dumps(out, default=str))
