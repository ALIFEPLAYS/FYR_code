import json, os, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
rs = [json.loads(l) for l in open(HERE / 'runs_v3.jsonl')]
bud = next(r for r in rs if r['scenario'] == 'ALL' and r['label'] == 'budgets')
os.environ.update(bud['env'])
sys.path.insert(0, str(HERE / 'repo/4_Joint_MILP/with_PB/PB Analysis/v2'))
import pb_analysis_v2 as v2
B = bud['budgets']['SQ']
co = next(r for r in rs if r['scenario'] == 'ALL' and r['label'] == 'cost-only p=0.0')
P = next(r for r in rs if r['scenario'] == 'ALL' and r['label'] == 'B1 SQ p=0.0')['P_star']
out = []
for a in list(np.linspace(max(co['T_SQ'].values()), P * 1.0001, 14)) + [P * 1.00001]:
    t0 = time.time()
    r = v2.run_case(0.0, 'joint', B, cap=float(a), meta=dict(label=f'A SQ a={a:.6f}', alpha=float(a)))
    out.append(r)
    print(f"a={a:.6f} {r['status']} gap={r.get('gap')} dZ={r.get('total_cost', 0) - co['total_cost']:,.0f} T_LSC={r.get('T', {}).get('Land-system Change', 0):.5f} T_N={r.get('T', {}).get('Nitrogen Cycle', 0):.4f} b={list((r.get('batches') or {}).values())} PP_EfW={r.get('plastic_t', {}).get('PP|incineration_efw_heat_electricity', 0):.0f} ({time.time() - t0:.0f}s)", flush=True)
(HERE / 'sweep_ALL_sq.json').write_text(json.dumps(out, default=str))
