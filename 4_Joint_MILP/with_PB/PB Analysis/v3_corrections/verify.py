"""Quick reproduction check against the committed results (8 GAMS/CPLEX solves).

For S0_original (replicates PB v2) and HR_bev_grid_residue (corrected model) it re-solves BAU, the cost-only design
and Method B stage 1 under the SQ and GVA budgets, then compares cost, PB impacts and P* with runs_<scenario>.json.

    python verify.py [SCENARIO ...]
"""
from __future__ import annotations

import contextlib
import io
import json
import sys

import pb_corrections as pc

v2 = pc.v2
COST_RTOL, IMPACT_RTOL, PSTAR_RTOL = 1e-6, 1e-4, 5e-4   # P* tolerance covers the documented ~1.5e-4 GVA stage-1 noise


def rel(a, b):
    return abs(a - b) / max(abs(b), 1e-300)


def check(name):
    saved = {r['label']: r for r in json.loads((pc.HERE / f'runs_{name}.json').read_text())['runs']}
    pb_file, master, charging, payload, _ = pc.SCENARIOS[name]
    pc.configure(pb_file, master, charging, payload)
    with contextlib.redirect_stdout(io.StringIO()):
        v2.reconcile_inventory(pc.joint.load_joint_inputs(0.0))
    bau = v2.run_case(0.0, 'BAU', meta=dict(label='BAU p=0.0'))
    budgets = {'GVA': v2.gva_budgets(), 'SQ': {c: bau['impact'][c] / v2.U_SQ[c] for c in v2.CATS}}
    new = {'BAU p=0.0': bau, 'cost-only p=0.0': v2.run_case(0.0, 'joint', meta=dict(label='cost-only p=0.0'))}
    for m in ('SQ', 'GVA'):
        new[f'B1 {m} p=0.0'] = v2.run_case(0.0, 'joint', budgets[m], peak=True, meta=dict(label=f'B1 {m} p=0.0'))
    ok = True
    for label, r in new.items():
        s = saved[label]
        errs = [f"status {r['status']}"] if r['status'] != 'ok' else []
        if 'B1' not in label and rel(r['total_cost'], s['total_cost']) > COST_RTOL:
            errs.append(f"cost {r['total_cost']:,.2f} vs {s['total_cost']:,.2f}")
        if 'B1' in label:
            if rel(r['P_star'], s['P_star']) > PSTAR_RTOL or r['binding'] != s['binding']:
                errs.append(f"P* {r['P_star']:.6f} ({r['binding']}) vs {s['P_star']:.6f} ({s['binding']})")
        else:
            worst = max(v2.CATS, key=lambda c: rel(r['impact'][c], s['impact'][c]))
            if rel(r['impact'][worst], s['impact'][worst]) > IMPACT_RTOL:
                errs.append(f"{worst} {r['impact'][worst]:.6e} vs {s['impact'][worst]:.6e}")
        ok &= not errs
        print(f"[{name}] {label:18s} {'OK' if not errs else 'MISMATCH: ' + '; '.join(errs)}", flush=True)
    return ok


if __name__ == '__main__':
    names = sys.argv[1:] or ['S0_original', 'HR_bev_grid_residue']
    results = [check(n) for n in names]
    print('All checks passed.' if all(results) else 'Some checks FAILED.')
    sys.exit(0 if all(results) else 1)
