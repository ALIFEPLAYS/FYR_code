"""Re-solve Method A points that failed (time limit) with a longer CPLEX limit; patch runs_v2.json."""
import json
import pb_analysis_v2 as v

v.RESLIM_S = 1800
out = json.loads(v.RUNS_FILE.read_text())
B = out['budgets']
for i, r in enumerate(out['runs']):
    if r.get('role') == 'A' and r['status'].startswith('failed'):
        meta = {k: r[k] for k in ('label', 'role', 'method', 'alpha', 'alpha_max', 'alpha_min')}
        new = v.run_case(r['p'], 'joint', B[r['method']], cap=r['alpha'], meta=meta)
        new['note'] = f"re-solved with reslim={v.RESLIM_S}s; first attempt: {r['status'][:120]}"
        print(r['label'], '->', new['status'], new.get('total_cost'))
        out['runs'][i] = new
v.RUNS_FILE.write_text(json.dumps(out, indent=1, allow_nan=True), encoding='utf-8')
