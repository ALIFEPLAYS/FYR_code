"""Re-solve key designs in the scratch copy (original BEV proxy) and dump the model's own
component-level PB contributions (non-expression scoring path of calculate_planetary_boundary_impacts)."""
import contextlib, io, json, os, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
os.environ.pop('HGV_BEV_VARIANT', None)
sys.path.insert(0, str(HERE.parent / 'repo/4_Joint_MILP/with_PB/PB Analysis/v2'))
import pb_analysis_v2 as v2  # noqa
import pyomo.environ as pyo

saved = json.loads(Path('/Users/a/FYR/New Code/FYR(Code)/11_Collaboration/4_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json').read_text())
B = saved['budgets']
cases = {
    'BAU': dict(p=0.0, kind='BAU'),
    'cost-only p=0': dict(p=0.0, kind='joint'),
    'B2 SQ p=0': dict(p=0.0, kind='joint', budgets=B['SQ'], cap=1.06271924028961 * 1.0001),
    'B2 SQ p=0.05': dict(p=0.05, kind='joint', budgets=B['SQ'], cap=1.06271924028961 * 1.0001),
}
frames = []
for name, c in cases.items():
    m, data, impact = v2.build(c['p'], c['kind'])
    if c.get('cap'):
        K = 1e3
        ratio = {k: impact[k] / c['budgets'][k] for k in v2.CATS}
        m.pb_cap = pyo.Constraint(v2.CATS, rule=lambda mm, k: K * ratio[k] <= K * c['cap'])
    status, msg = v2.solve(m)
    assert msg == 'ok', msg
    with contextlib.redirect_stdout(io.StringIO()):
        summary, detail, _ = v2.joint.calculate_planetary_boundary_impacts(
            m, data, v2.joint.extract_batch_inventory(v2.joint.SUPERPRO_REPORT_DIR), verify_source_sha=False)
    detail['case'] = name
    detail['total_cost'] = v2.V(m.total_cost_gbp)
    frames.append(detail)
    print(name, msg, f'{v2.V(m.total_cost_gbp):,.2f}', 'LSC', summary.set_index('Indicator').loc['Land-system Change', 'raw_impact'],
          'N', summary.set_index('Indicator').loc['Nitrogen Cycle', 'raw_impact'], flush=True)
    if name == 'BAU':
        print('per-batch electricity kWh', data.electricity, 'polymer kg/batch', data.polymer_kg,
              'wastewater m3/batch', data.wastewater, 'biomass kg/batch', data.biomass)
df = pd.concat(frames)
df.to_csv(HERE / 'model_contributions.csv', index=False)
