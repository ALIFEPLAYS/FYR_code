"""PB analysis v2: GVA and SQ budgets, epsilon-constraint sweep (Method A) and
two-stage peak transgression (Method B) for several wind-price premiums.

Run from anywhere:  python pb_analysis_v2.py            (solve everything)
                    python pb_analysis_v2.py --report   (rebuild xlsx/figures from runs_v2.json)

Model: ../../cost_only/testjoint_PB.py (joint supply-chain + IS MILP, GAMS/CPLEX),
with the grid tie-break, waste-transport PB term and wind price = (1 + p) x grid.
Unmet-demand slack is fixed to zero in every run.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import pyomo.environ as pyo

HERE = Path(__file__).resolve().parent
PB_ANALYSIS = HERE.parent  # 05_Joint_MILP/planetary_boundaries
sys.path.insert(0, str(PB_ANALYSIS.parent / 'cost_only'))
import testjoint_PB as joint  # noqa: E402
import joint_PB_BAU  # noqa: E402

RUNS_FILE = PB_ANALYSIS / 'results' / 'v2' / 'runs_v2.json'
RESULTS_XLSX = PB_ANALYSIS / 'results' / 'v2' / 'results_v2.xlsx'
FIG_DIR = PB_ANALYSIS / 'figures' / 'v2'

CATS = ['Climate Change', 'Ocean Acidification', 'Change in Biosphere Integrity', 'Phosphorus Cycle',
        'Nitrogen Cycle', 'Atmospheric Aerosol Loading', 'Freshwater Use',
        'Stratospheric Ozone Depletion', 'Land-system Change']
ABBR = {'Climate Change': 'CC', 'Ocean Acidification': 'OA', 'Change in Biosphere Integrity': 'BII',
        'Phosphorus Cycle': 'P', 'Nitrogen Cycle': 'N', 'Atmospheric Aerosol Loading': 'AAL',
        'Freshwater Use': 'FW', 'Stratospheric Ozone Depletion': 'O3', 'Land-system Change': 'LSC'}
# Global safe operating space, pbaesa 0.1.1 (Hartmann et al.), pbaesa/utils.py,
# calculate_exploitation_of_SOS.safe_operating_space. Units as the PB factors.
SOS = {'Climate Change': 1.0, 'Ocean Acidification': 0.688, 'Change in Biosphere Integrity': 10.0,
       'Phosphorus Cycle': 10.0, 'Nitrogen Cycle': 62.0, 'Atmospheric Aerosol Loading': 0.11,
       'Freshwater Use': 4000.0, 'Stratospheric Ozone Depletion': 14.5, 'Land-system Change': 85.1}
AF_GVA = 1.97e-4      # sector allocation factor
S_GVA = 0.0085        # network share of sector
# Status-quo transgression levels U_c (world, current state / boundary).
U_SQ = {'Climate Change': 3.10, 'Ocean Acidification': 1.0141, 'Change in Biosphere Integrity': 2.30,
        'Phosphorus Cycle': 0.40, 'Nitrogen Cycle': 2.6613, 'Atmospheric Aerosol Loading': 0.50,
        'Freshwater Use': 0.65, 'Stratospheric Ozone Depletion': 0.42, 'Land-system Change': 1.6364}
METHODS = ['GVA', 'SQ']
MAIN_P = [0.0, 0.05]
SWEEP_P = [0.0, 0.05, 0.10, 0.15, 0.25]
N_EPS = 15
REL_TOL = 1e-4
ALFIE_CC_BAU = 3.18e-6
AHMED_CC = 6.60e-7
OLD_COST_ONLY = 479_752_294.0


# --------------------------------------------------------------------------- inputs

def reconcile_inventory(data):
    """Check per-batch quantities against the PB workbook's 'Fixed choice impacts' sheet.

    The workbook's recorded source SHA belongs to a differently saved copy of the
    (git-ignored) route workbook, so the SHA check is replaced by this quantity check.
    """
    sheet = pd.read_excel(joint.PB_FACTOR_FILE, sheet_name='Fixed choice impacts', header=None)
    q = dict(zip(sheet[0].astype(str).str.strip(), sheet[1]))
    inv = pd.read_excel(joint.INPUT_FILES['lca'], sheet_name='route_factor_matrix').set_index(
        ['optimisation_flow', 'pathway'])['represented_quantity_per_batch']
    pairs = [('UK grid', data.electricity), ('Discharge + fresh mains supply', data.wastewater),
             ('Water for injection', inv[('manufacturing__wfi', 'baseline_supply')]),
             ('Chilled water', inv[('manufacturing__chilled_water', 'baseline_supply')]),
             ('Cooling water', inv[('manufacturing__cooling_water', 'baseline_supply')]),
             ('Steam', inv[('manufacturing__steam', 'baseline_supply')])]
    for label, value in pairs:
        joint.require(math.isclose(float(q[label]), float(value), rel_tol=1e-6),
                      f'Per-batch quantity mismatch for {label}: {q[label]} vs {value}')
    landfill = [float(val) for key, val in zip(sheet[0], sheet[1]) if str(key).strip() == 'Landfill']
    joint.require(sorted(np.round(landfill, 5)) == sorted(np.round(list(data.polymer_kg.values()), 5)),
                  'Per-batch polymer quantities differ from the PB workbook.')


def gva_budgets():
    return {c: SOS[c] * AF_GVA * S_GVA for c in CATS}


def old_budgets():
    raw = pd.read_excel(joint.PB_BUDGET_FILE, sheet_name='PB budgets', header=6, nrows=9, usecols='A:G')
    col = next(c for c in raw.columns if 'high' in str(c))
    return raw.set_index('Indicator')[col].to_dict()


# --------------------------------------------------------------------------- model

def build(p, kind):
    with contextlib.redirect_stdout(io.StringIO()):
        data = joint.load_joint_inputs(wind_premium=p)
        data.verify_source_sha = False
        if kind == 'BAU':
            m, data = joint_PB_BAU.build_bau_model(data)  # includes line_batch_capacity
        else:
            m, data = joint.build_joint_model(data)
            # Valid strengthening (same as joint_PB_BAU): W=0 forces B=0.
            m.line_batch_capacity = pyo.ConstraintList()
            for stage in ('u', 'd', 'g'):
                assigned = getattr(m, 'W_' + stage)
                for key, batches in getattr(m, 'B_' + stage).items():
                    m.line_batch_capacity.add(batches <= batches.ub * assigned[key])
        m.Slack.fix(0)
        inv = joint.extract_batch_inventory(joint.SUPERPRO_REPORT_DIR)
        impact = joint.calculate_planetary_boundary_impacts(
            m, data, inv, as_expressions=True, verify_source_sha=False)
    joint.require(set(impact) == set(CATS), 'Unexpected PB indicator set.')
    return m, data, impact


RESLIM_S = 300  # CPLEX time limit per solve; a strict-tolerance retry was tried and hung for >45 min.


def solve(m):
    """Solve with GAMS/CPLEX. Returns (status dict | None, message)."""
    original = m.write

    def write(*args, **kwargs):
        kwargs['io_options']['add_options'].append(f'option reslim={RESLIM_S};')
        return original(*args, **kwargs)
    m.write = write
    with TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
        try:
            return joint.solve_joint_model(m, tmp), 'ok'
        except ValueError as exc:
            return None, ('infeasible' if 'infeasible' in str(exc) else
                          'failed: ' + str(exc).split(' See ')[0][:300])


def V(x):
    return float(pyo.value(x))


def record(m, data, impact, budgets, status, msg, **meta):
    r = dict(meta, status=msg)
    if status is None:
        return r
    b = m.is_block
    r['modelstat'] = status.get('MODELSTAT')
    r['gap'] = status.get('relative_gap')
    r['total_cost'] = V(m.total_cost_gbp)
    r['objective'] = V(m.joint_objective)
    r['tiebreak'] = V(m.tiebreak_penalty_gbp)
    r['slack_total'] = sum(V(v) for v in m.Slack.values())
    r['unmet_demand_kg'] = sum(max(0.0, V(m.demand[t, l, i]) - V(m.Sales[t, l, i, s]))
                               for (t, l, i, s) in m.Sales)
    r['impact'] = {c: V(impact[c]) for c in CATS}
    if budgets:
        r['T'] = {c: r['impact'][c] / budgets[c] for c in CATS}
        r['binding'] = max(r['T'], key=r['T'].get)
    sites = data.sites
    r['batches'] = {j: round(V(m.site_batches[j])) for j in sites}
    r['open'] = {j: round(V(m.Y_j[1, j])) for j in sites}
    r['lines'] = {j: [round(sum(V(getattr(m, 'M_' + s)[1, j, 'L', n, 'mAb']) for n in (1, 2, 3, 4)))
                      for s in ('u', 'd', 'g')] for j in sites}
    r['grid_kwh'] = {j: V(b.E[j, 'grid']) for j in sites}
    r['wind_kwh'] = {j: V(b.E[j, 'wind']) for j in sites}
    r['wind_share'] = {j: (r['wind_kwh'][j] / (r['wind_kwh'][j] + r['grid_kwh'][j])
                           if r['wind_kwh'][j] + r['grid_kwh'][j] > 1e-6 else None) for j in sites}
    tot = sum(r['wind_kwh'].values()) + sum(r['grid_kwh'].values())
    r['wind_share_total'] = sum(r['wind_kwh'].values()) / tot if tot > 0 else None
    r['plastic_t'] = {f'{p}|{rt}': sum(V(b.x[j, p, rt, l]) for j in sites for l in data.modes)
                      for p, rt in data.eligible}
    r['journeys'] = {f'{rt}|{l}': sum(round(V(b.n[j, rt, l])) for j in sites)
                     for rt in b.ROUTES for l in data.modes}
    r['reuse_m3'] = {j: V(b.u[j]) for j in sites}
    r['qREU_share'] = {j: (V(b.qREU[j]) / (data.wastewater * r['batches'][j]) if r['batches'][j] else None)
                       for j in sites}
    r['biomass_route'] = {j: next((rt for rt in data.biomass_routes if V(b.bio_y[j, rt]) > .5), None)
                          for j in sites}
    usd = data.usd_to_gbp
    r['costs'] = {
        'SC capital (annualised)': usd * V(m.capital_risk['S1', 'mAb']),
        'SC manufacturing operating': usd * V(m.manufacturing_cost['S1', 'mAb']),
        'SC product freight': usd * V(m.transport_cost['S1']),
        'SC storage handling': usd * V(m.storage_cost['S1']),
        'SC site activation': usd * 100 * sum(V(m.Y_j[1, j]) for j in sites),
        'SC embedded electricity deduction': -V(m.embedded_electricity_deduction_gbp),
        'IS plastic management': V(m.is_plastics_cost),
        'IS waste transport': V(m.is_transport_cost),
        'IS electricity': V(m.is_electricity_cost),
        'IS water': V(m.is_water_cost),
        'IS biomass': V(m.is_biomass_cost),
        'Tie-break (solver only)': r['tiebreak'],
    }
    sc = sum(v for k, v in r['costs'].items() if k.startswith('SC'))
    joint.require(math.isclose(sc, V(m.supply_cost_gbp), rel_tol=1e-9, abs_tol=1),
                  'Supply-chain cost breakdown does not reconcile.')
    # Independent scoring of the solved point (non-expression path).
    with contextlib.redirect_stdout(io.StringIO()):
        summary, _, _ = joint.calculate_planetary_boundary_impacts(
            m, data, joint.extract_batch_inventory(joint.SUPERPRO_REPORT_DIR), verify_source_sha=False)
    raw = summary.set_index('Indicator')['raw_impact']
    for c in CATS:
        joint.require(math.isclose(raw[c], r['impact'][c], rel_tol=1e-7, abs_tol=1e-20),
                      f'Impact expression and post-solve scoring differ for {c}.')
    return r


# PB rows are written as ROW_SCALE * I_c/B_c <= ROW_SCALE * alpha. Unscaled (O(1)) rows
# gave CPLEX false 'integer unbounded' stops and non-monotone 'optimal' costs near P*;
# x1e3 gave consistent results in testing. A failed solve is retried at x1e6.
ROW_SCALES = (1e3, 1e6)


def run_case(p, kind, budgets=None, cap=None, peak=False, meta=None):
    tries = []
    for scale in ROW_SCALES if budgets is not None and (cap is not None or peak) else (1.0,):
        r = run_case_scaled(p, kind, budgets, cap, peak, meta, scale)
        tries.append(f"x{scale:g}: {r['status']}")
        if r['status'] == 'ok':
            break
    r['row_scale_attempts'] = '; '.join(tries)
    if r['status'] != 'ok' and all('infeasible' in t for t in tries):
        r['status'] = 'infeasible'
    return r


def run_case_scaled(p, kind, budgets, cap, peak, meta, K):
    m, data, impact = build(p, kind)
    meta = dict(meta or {}, p=p, kind=kind)
    if budgets is not None and (cap is not None or peak):
        ratio = {c: impact[c] / budgets[c] for c in CATS}  # dimensionless, O(1) rows
        if peak:
            m.t_peak = pyo.Var(domain=pyo.NonNegativeReals)
            m.peak_rows = pyo.Constraint(CATS, rule=lambda mm, c: K * mm.t_peak >= K * ratio[c])
            # Stage 1 objective is the peak ratio only (plain epigraph, no selector binaries).
            m.joint_objective.set_value(m.t_peak)
        else:
            m.pb_cap = pyo.Constraint(CATS, rule=lambda mm, c: K * ratio[c] <= K * cap)
    status, msg = solve(m)
    r = record(m, data, impact, budgets, status, msg, **meta)
    if peak and status is not None:
        r['P_star'] = V(m.t_peak)
    return r


# --------------------------------------------------------------------------- driver

def main_solve():
    runs = []
    log = lambda r: print(f"{r.get('label', '')}: {r['status']}  cost={r.get('total_cost', float('nan')):,.2f}",
                          flush=True)
    data0 = joint.load_joint_inputs(0.0)
    reconcile_inventory(data0)
    gva = gva_budgets()
    bau = {}
    for p in MAIN_P:
        r = run_case(p, 'BAU', meta=dict(label=f'BAU p={p}'))
        log(r)
        runs.append(r)
        bau[p] = r
    joint.require(bau[0.0]['status'] == 'ok', 'BAU failed; cannot form SQ budgets.')
    sq = {c: bau[0.0]['impact'][c] / U_SQ[c] for c in CATS}
    budgets = {'GVA': gva, 'SQ': sq}
    for p in SWEEP_P:
        base = run_case(p, 'joint', meta=dict(label=f'cost-only p={p}', role='cost_only'))
        log(base)
        runs.append(base)
        if base['status'] != 'ok':
            continue
        for method in METHODS:
            B = budgets[method]
            T0 = {c: base['impact'][c] / B[c] for c in CATS}
            s1 = run_case(p, 'joint', B, peak=True,
                          meta=dict(label=f'B1 {method} p={p}', role='B_stage1', method=method))
            log(s1)
            runs.append(s1)
            if s1['status'] != 'ok':
                continue
            P = s1['P_star']
            if p in MAIN_P:
                s2 = run_case(p, 'joint', B, cap=max(1.0, P) * (1 + REL_TOL),
                              meta=dict(label=f'B2 {method} p={p}', role='B_stage2', method=method,
                                        cap=max(1.0, P) * (1 + REL_TOL), P_star=P))
                log(s2)
                runs.append(s2)
            a_max, a_min = max(T0.values()), P * (1 + REL_TOL)
            alphas = list(np.linspace(a_max, a_min, N_EPS))
            if a_min <= 1.0 <= a_max:
                alphas.append(1.0)
            for a in sorted(alphas, reverse=True):
                r = run_case(p, 'joint', B, cap=a, meta=dict(label=f'A {method} p={p} a={a:.4f}', role='A',
                                                             method=method, alpha=a, alpha_max=a_max,
                                                             alpha_min=a_min))
                log(r)
                runs.append(r)
    out = dict(budgets=budgets, gva_params=dict(AF=AF_GVA, s=S_GVA), U=U_SQ, SOS=SOS,
               old_budgets=old_budgets(), runs=runs)
    RUNS_FILE.write_text(json.dumps(out, indent=1, allow_nan=True), encoding='utf-8')
    return out


# --------------------------------------------------------------------------- reporting

def flat(r, Z0=None):
    row = {k: r.get(k) for k in ('label', 'role', 'method', 'p', 'alpha', 'cap', 'P_star', 'status',
                                 'modelstat', 'gap', 'total_cost', 'objective', 'tiebreak',
                                 'slack_total', 'unmet_demand_kg', 'binding', 'wind_share_total', 'row_scale_attempts')}
    if Z0 is not None and r.get('total_cost') is not None:
        row['Z_minus_Z0'] = r['total_cost'] - Z0
    for c in CATS:
        if 'T' in r:
            row[f'T_{ABBR[c]}'] = r['T'][c]
    for c in CATS:
        if 'impact' in r:
            row[f'I_{ABBR[c]}'] = r['impact'][c]
    for key in ('batches', 'open', 'wind_share', 'reuse_m3', 'qREU_share', 'biomass_route'):
        for j, v in (r.get(key) or {}).items():
            row[f'{key}_{j}'] = v
    for j, v in (r.get('lines') or {}).items():
        row[f'lines_usp/dsp/ff_{j}'] = '/'.join(map(str, v))
    for k, v in (r.get('plastic_t') or {}).items():
        row[f't/yr {k}'] = v
    for k, v in (r.get('journeys') or {}).items():
        row[f'journeys {k}'] = v
    if r.get('plastic_t'):
        routes = {}
        for k, v in r['plastic_t'].items():
            pol, rt = k.split('|')
            if v > 1e-6:
                routes.setdefault(pol, []).append(rt.replace('mechanical_recycling_', 'recyc_')
                                                  .replace('incineration_efw_heat_electricity', 'EfW')
                                                  .replace('landfill_all', 'landfill'))
        row['plastic_routes'] = '; '.join(f'{p}:{"+".join(v)}' for p, v in sorted(routes.items()))
    return row


def design_key(r):
    return json.dumps([r.get('batches'), r.get('lines'), r.get('wind_share'),
                       {k: round(v, 3) for k, v in (r.get('plastic_t') or {}).items()},
                       {k: round(v, 1) for k, v in (r.get('reuse_m3') or {}).items()},
                       r.get('biomass_route')], sort_keys=True, default=str)


def checks(out):
    runs, notes = out['runs'], []
    co = {r['p']: r for r in runs if r.get('role') == 'cost_only' and 'total_cost' in r}
    if 0.0 in co:
        d = co[0.0]['total_cost'] - OLD_COST_ONLY
        notes.append(f"Cost-only p=0: GBP {co[0.0]['total_cost']:,.2f}/yr vs earlier GBP {OLD_COST_ONLY:,.0f} "
                     f"(diff {d:+,.2f}); tie-break term GBP {co[0.0]['tiebreak']:,.4f} (excluded from cost).")
    for r in runs:
        if r.get('slack_total', 0) > 1e-9 or r.get('unmet_demand_kg', 0) > 1e-6:
            notes.append(f"UNMET DEMAND in {r['label']}")
        if r['status'] != 'ok':
            notes.append(f"{r['label']}: {r['status']}")
        if r.get('gap') is not None and r['gap'] > 1e-9:
            notes.append(f"{r['label']}: gap {r['gap']:.2e}")
    for p in SWEEP_P:
        for m in METHODS:
            pts = [r for r in runs if r.get('role') == 'A' and r['p'] == p and r['method'] == m
                   and 'total_cost' in r]
            pts.sort(key=lambda r: -r['alpha'])
            for a, b in zip(pts, pts[1:]):
                tol = max(1.0, 1e-9 * abs(a['total_cost']))
                if b['objective'] < a['objective'] - tol:
                    notes.append(f"NON-MONOTONE objective {m} p={p}: a={a['alpha']:.4f}->{b['alpha']:.4f} "
                                 f"{a['objective']:,.2f}->{b['objective']:,.2f}")
                if b['total_cost'] < a['total_cost'] - tol:
                    notes.append(f"Cost (excl. tie-break) decreases {m} p={p}: a={a['alpha']:.4f}->{b['alpha']:.4f} "
                                 f"by GBP {a['total_cost'] - b['total_cost']:,.2f} (tie-break {a['tiebreak']:,.2f}"
                                 f"->{b['tiebreak']:,.2f})")
            if pts and p in co and abs(pts[0]['total_cost'] - co[p]['total_cost']) > 1.0:
                notes.append(f"{m} p={p}: alpha_max point cost differs from cost-only by "
                             f"GBP {pts[0]['total_cost'] - co[p]['total_cost']:,.2f}")
            s2 = next((r for r in runs if r.get('role') == 'B_stage2' and r['p'] == p and r['method'] == m
                       and 'total_cost' in r), None)
            if pts and s2:
                tight = pts[-1]
                d = tight['total_cost'] - s2['total_cost']
                same_cap = math.isclose(tight['alpha'], s2['cap'], rel_tol=1e-12)
                notes.append(f"{m} p={p}: tightest eps point (a={tight['alpha']:.5f}) GBP {tight['total_cost']:,.2f} vs "
                             f"Method B stage 2 (cap={s2['cap']:.5f}) GBP {s2['total_cost']:,.2f}; diff {d:+,.2f}"
                             + ('' if same_cap else ' [caps differ because P*<1: stage 2 uses cap 1.0001]'))
            infeas = [r for r in runs if r.get('role') == 'A' and r['p'] == p and r['method'] == m
                      and r['status'] == 'infeasible']
            if infeas:
                notes.append(f"{m} p={p}: {len(infeas)} infeasible eps point(s)")
            binds = {r['binding'] for r in pts}
            never = [ABBR[c] for c in CATS if c not in binds]
            notes.append(f"{m} p={p}: binding categories over sweep = {sorted(ABBR[c] for c in binds)}; "
                         f"never binding = {never}")
    for m in METHODS:
        s2 = [r for r in runs if r.get('role') == 'B_stage2' and r['method'] == m and 'batches' in r]
        if len(s2) == 2 and design_key(s2[0]) == design_key(s2[1]):
            notes.append(f"{m}: Method B stage-2 designs identical at p=0 and p=0.05")
    if 0.0 in co and 0.05 in co and design_key(co[0.0]) == design_key(co[0.05]):
        notes.append('Cost-only designs identical at p=0 and p=0.05')
    bau = next(r for r in runs if r['kind'] == 'BAU' and r['p'] == 0.0)
    cc = bau['impact']['Climate Change']
    notes.append(f"BAU climate impact (v2, Alfie's PB-LCIA factors, incl. waste transport): {cc:.4e} W/m2; "
                 f"ratio to 3.18e-6 = {cc / ALFIE_CC_BAU:.3f}")
    return notes


def write_xlsx(out, notes):
    runs, budgets = out['runs'], out['budgets']
    co = {r['p']: r for r in runs if r.get('role') == 'cost_only' and 'total_cost' in r}
    with pd.ExcelWriter(RESULTS_XLSX) as xw:
        bt = pd.DataFrame({'Indicator': CATS, 'abbr': [ABBR[c] for c in CATS],
                           'SOS (pbaesa)': [SOS[c] for c in CATS],
                           'B_GVA = SOS*AF*s': [budgets['GVA'][c] for c in CATS],
                           'old GVA high (workbook)': [out['old_budgets'][c] for c in CATS],
                           'new/old GVA': [budgets['GVA'][c] / out['old_budgets'][c] for c in CATS],
                           'U_c': [U_SQ[c] for c in CATS],
                           'I_BAU (v2)': [next(r for r in runs if r['kind'] == 'BAU')['impact'][c] for c in CATS],
                           'B_SQ = I_BAU/U': [budgets['SQ'][c] for c in CATS]})
        bt.to_excel(xw, sheet_name='budgets', index=False)
        pd.DataFrame([flat(r) for r in runs if r['kind'] == 'BAU' or r.get('role') == 'cost_only']).to_excel(
            xw, sheet_name='BAU_and_cost_only', index=False)
        for r in [r for r in runs if r.get('role') == 'cost_only' and 'impact' in r]:
            pass
        co_T = []
        for p, r in co.items():
            for m in METHODS:
                co_T.append({'p': p, 'method': m, 'Z0': r['total_cost'],
                             **{f'T_{ABBR[c]}': r['impact'][c] / budgets[m][c] for c in CATS},
                             'alpha_max': max(r['impact'][c] / budgets[m][c] for c in CATS)})
        pd.DataFrame(co_T).to_excel(xw, sheet_name='cost_only_T', index=False)
        for p in SWEEP_P:
            for m in METHODS:
                rows = [flat(r, co.get(p, {}).get('total_cost')) for r in runs
                        if r.get('role') == 'A' and r['p'] == p and r['method'] == m]
                if rows:
                    pd.DataFrame(rows).to_excel(xw, sheet_name=f'A_{m}_p{p:.2f}', index=False)
        rows = [flat(r, co.get(r['p'], {}).get('total_cost')) for r in runs
                if r.get('role') in ('B_stage1', 'B_stage2')]
        pd.DataFrame(rows).to_excel(xw, sheet_name='B_two_stage', index=False)
        cb = []
        for r in runs:
            if 'costs' in r and (r['kind'] == 'BAU' or r.get('role') in ('cost_only', 'B_stage2')) \
                    and r['p'] in MAIN_P:
                total = r['total_cost']
                is_total = sum(v for k, v in r['costs'].items() if k.startswith('IS'))
                for k, v in r['costs'].items():
                    cb.append({'run': r['label'], 'term': k, 'GBP_per_year': v,
                               'share_of_total_%': 100 * v / total})
                cb.append({'run': r['label'], 'term': 'IS total', 'GBP_per_year': is_total,
                           'share_of_total_%': 100 * is_total / total})
                cb.append({'run': r['label'], 'term': 'TOTAL (excl. tie-break)', 'GBP_per_year': total,
                           'share_of_total_%': 100.0})
        pd.DataFrame(cb).to_excel(xw, sheet_name='cost_breakdown', index=False)
        pd.DataFrame({'check': notes}).to_excel(xw, sheet_name='checks', index=False)


def figures(out):
    import matplotlib
    import matplotlib.ticker
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.size': 8, 'axes.labelsize': 8, 'xtick.labelsize': 7, 'ytick.labelsize': 7,
                         'legend.fontsize': 7, 'font.family': 'sans-serif', 'axes.spines.top': False,
                         'axes.spines.right': False, 'axes.linewidth': .6, 'lines.linewidth': 1.4,
                         'pdf.fonttype': 42})
    # Okabe-Ito (colour-blind safe); markers + line styles as secondary encoding.
    col = {0.0: '#0072B2', 0.05: '#E69F00', 0.10: '#009E73', 0.15: '#CC79A7', 0.25: '#56B4E9'}
    mk = {0.0: 'o', 0.05: 's', 0.10: '^', 0.15: 'D', 0.25: 'v'}
    ls = {0.0: '-', 0.05: '--', 0.10: '-.', 0.15: ':', 0.25: (0, (5, 1, 1, 1))}
    runs = out['runs']
    co = {r['p']: r for r in runs if r.get('role') == 'cost_only' and 'total_cost' in r}
    FIG_DIR.mkdir(parents=True, exist_ok=True)

    def pts(p, m):
        return sorted([r for r in runs if r.get('role') == 'A' and r['p'] == p and r['method'] == m],
                      key=lambda r: r['alpha'])

    def save(fig, name):
        fig.savefig(FIG_DIR / f'{name}.pdf', bbox_inches='tight')
        fig.savefig(FIG_DIR / f'{name}.png', dpi=300, bbox_inches='tight')
        plt.close(fig)

    def pareto(ps, name, height, inset=True):
        fig, axes = plt.subplots(2, 1, figsize=(3.4, height), sharex=False)
        for ax, m in zip(axes, METHODS):
            for p in ps:
                P = pts(p, m)
                ok = [r for r in P if 'total_cost' in r]
                # Only solver-proven infeasibility is marked; unsolved (time-limit) points are omitted.
                bad = [r for r in P if r['status'] == 'infeasible']
                ax.plot([r['alpha'] for r in ok], [(r['total_cost'] - co[p]['total_cost']) / 1e3 for r in ok],
                        color=col[p], ls=ls[p], marker=mk[p], ms=3, label=f'p = {p:.2f}')
                if bad:
                    ax.plot([r['alpha'] for r in bad], [0] * len(bad), ls='none', marker='x', color=col[p],
                            ms=5, label=f'infeasible (p = {p:.2f})')
            ax.axvline(1.0, color='0.4', ls='--', lw=.8)
            # p = 0 spans a very short alpha range at near-zero cost: show it in a zoomed inset.
            z = [r for r in pts(0.0, m) if 'total_cost' in r] if inset and 0.0 in ps else []
            if z:
                ins = ax.inset_axes([0.64, 0.50, 0.32, 0.22])
                ins.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(2))
                ins.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3))
                ins.plot([r['alpha'] for r in z], [(r['total_cost'] - co[0.0]['total_cost']) / 1e3 for r in z],
                         color=col[0.0], ls=ls[0.0], marker=mk[0.0], ms=2, lw=1)
                ins.set_title(r'p = 0.00 (zoom, x = $\alpha$)', fontsize=6, pad=2)
                ins.tick_params(labelsize=5.5, length=2)
                ins.set_ylabel('£k/yr', fontsize=6, labelpad=1)
                ins.grid(color='0.9', lw=.4)
            ax.set_ylabel(r'$Z - Z_0$ (£k/yr)')
            ax.text(0.02, 0.95, f'{m} budgets', transform=ax.transAxes, va='top', fontsize=8)
            ax.grid(color='0.9', lw=.5)
            ax.set_xlabel(r'Maximum allowed transgression level $\alpha$ (–)')
            if inset:
                ax.legend(frameon=False, loc='lower center', bbox_to_anchor=(0.5, 0.0))
        if not inset:  # many series: one shared legend below the panels
            handles, labels = axes[0].get_legend_handles_labels()
            fig.tight_layout(rect=(0, 0.07, 1, 1))
            fig.legend(handles, labels, frameon=False, loc='lower center', ncol=3)
        else:
            fig.tight_layout()
        save(fig, name)

    pareto(MAIN_P, 'fig1_pareto_main', 4.2)
    pareto(SWEEP_P, 'fig2_pareto_sensitivity', 4.8, inset=False)

    fig, axes = plt.subplots(2, 1, figsize=(3.4, 4.2))
    for ax, m in zip(axes, METHODS):
        for p in SWEEP_P:
            ok = [r for r in pts(p, m) if 'total_cost' in r]
            ax.plot([r['alpha'] for r in ok], [100 * r['wind_share_total'] for r in ok], color=col[p],
                    ls=ls[p], marker=mk[p], ms=3, label=f'p = {p:.2f}')
        ax.axvline(1.0, color='0.4', ls='--', lw=.8)
        ax.set_ylim(-5, 105)
        ax.set_ylabel('Wind share of electricity (%)')
        ax.set_xlabel(r'Maximum allowed transgression level $\alpha$ (–)')
        ax.text(0.02, 0.5, f'{m} budgets', transform=ax.transAxes, va='center', fontsize=8)
        ax.grid(color='0.9', lw=.5)
        ax.legend(frameon=False, loc='center right')
    fig.tight_layout()
    save(fig, 'fig3_wind_share')

    s2 = {(r['method'], r['p']): r for r in runs if r.get('role') == 'B_stage2' and 'T' in r}
    fig, axes = plt.subplots(1, 2, figsize=(3.4, 3.0), sharey=True)
    y = np.arange(len(CATS))
    h = 0.38
    for ax, m in zip(axes, METHODS):
        for k, p in enumerate(MAIN_P):
            r = s2.get((m, p))
            if not r:
                continue
            ax.barh(y + (k - .5) * h, [r['T'][c] for c in CATS], height=h * .9, color=col[p],
                    hatch=None if k == 0 else '////', edgecolor='white', lw=.3,
                    label=f"p={p:.2f}: P*={r['P_star']:.3f}, ΔZ=£{(r['total_cost'] - co[p]['total_cost']) / 1e3:,.0f}k")
        ax.axvline(1.0, color='0.2', ls='--', lw=.8)
        ax.set_title(m, fontsize=8)
        ax.set_xlabel(r'$T_c = I_c / B_c$ (–)')
        ax.grid(axis='x', color='0.9', lw=.5)
        ax.legend(frameon=False, loc='upper center', bbox_to_anchor=(.5, -0.2), fontsize=6)
    axes[0].set_yticks(y, [ABBR[c] for c in CATS])
    axes[0].invert_yaxis()
    fig.tight_layout()
    save(fig, 'fig4_methodB_transgression')


def report(out):
    notes = checks(out)
    write_xlsx(out, notes)
    figures(out)
    for n in notes:
        print('-', n)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--report', action='store_true', help='Rebuild outputs from runs_v2.json only.')
    args = ap.parse_args()
    out = json.loads(RUNS_FILE.read_text()) if args.report else main_solve()
    if args.report:  # JSON turns float dict keys into strings; nothing keyed by p here
        pass
    report(out)
