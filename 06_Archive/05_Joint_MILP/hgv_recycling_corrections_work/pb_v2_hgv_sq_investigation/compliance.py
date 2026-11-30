"""SQ LSC/N contribution breakdown, optimistic bound and lever requirements (experimental, scratch only)."""
import contextlib, io, json, os, sys
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
os.environ.pop('HGV_BEV_VARIANT', None)
sys.path.insert(0, str(HERE.parent / 'repo/4_Joint_MILP/with_PB/PB Analysis/v2'))
with contextlib.redirect_stdout(io.StringIO()):
    import pb_analysis_v2 as v2  # noqa
    data = v2.joint.load_joint_inputs(0.0)
saved = json.loads(Path('/Users/a/FYR/New Code/FYR(Code)/11_Collaboration/4_Joint_MILP/with_PB/PB Analysis/v2/runs_v2.json').read_text())
BSQ = saved['budgets']['SQ']
L, N = 'Land-system Change', 'Nitrogen Cycle'
NB = 861

d = pd.read_csv(HERE / 'model_contributions.csv')
SUPERPRO = {'acetic_acid', 'disodium_phosphate', 'phosphoric_acid', 'sodium_chloride', 'sodium_hydroxide',
            'trisodium_phosphate', 'cip_effluent', 'brine_cooling', 'vent_co2_fossil', 'vent_co2_nonfossil'}
UTIL = {'wfi': 'Utility: WFI', 'chilled_water': 'Utility: chilled water', 'cooling_water': 'Utility: cooling water', 'steam': 'Utility: steam'}

def group(c):
    if c in SUPERPRO: return ('Fixed (SuperPro)', 'Chemical: ' + c.replace('_', ' '))
    if c in UTIL: return ('Fixed (SuperPro)', UTIL[c])
    if c == 'electricity_grid': return ('Electricity (qty fixed, source optimisable)', 'Electricity: UK grid')
    if c == 'electricity_wind': return ('Electricity (qty fixed, source optimisable)', 'Electricity: onshore wind')
    if c.startswith('plastic_'):
        pol = c.split('_')[1]
        return ('Plastics (mass fixed, route optimisable)', f'Plastic: {pol} (route-net incl. virgin production)')
    if c.startswith('transport_'):
        return ('Waste transport (optimisable)', 'HGV: diesel' if 'diesel' in c else 'HGV: battery-electric (wind proxy)')
    if c in ('utility_water_before_embedded_reuse_credit', 'qDIR', 'qREU'):
        return ('Water (reuse optimisable)', 'Water: supply + treatment (net of reuse credit)')
    if c.startswith('ad_'): return ('Biomass (fixed mass)', 'Biomass AD (net)')
    raise ValueError(c)

d[['group', 'item']] = d.component.apply(lambda c: pd.Series(group(c)))
piv = d.groupby(['case', 'group', 'item'])[[L, N]].sum().reset_index()
cases = ['BAU', 'cost-only p=0', 'B2 SQ p=0']
tab = piv.pivot_table(index=['group', 'item'], columns='case', values=[L, N], aggfunc='sum').fillna(0.0)
tot = d.groupby('case')[[L, N]].sum()
rows = []
for (g, it), r in tab.iterrows():
    row = dict(group=g, item=it)
    for c in cases:
        for cat, ab in ((L, 'LSC'), (N, 'N')):
            v = r[(cat, c)]
            row[f'{c} {ab}'] = v
            row[f'{c} {ab} %'] = 100 * v / tot.loc[c, cat]
            row[f'{c} {ab} %B'] = 100 * v / BSQ[cat]
    rows.append(row)
T = pd.DataFrame(rows)
T.to_csv(HERE / 'sq_contribution_table.csv', index=False)
print('totals', tot.loc[cases].to_dict(), '\nT', {c: (tot.loc[c, L] / BSQ[L], tot.loc[c, N] / BSQ[N]) for c in cases})

# ---------------------------------------------------------------- optimistic lower bound (per category)
pb = pd.read_excel(v2.joint.PB_FACTOR_FILE, sheet_name='PB impacts').set_index(['Optimisation flow', 'Environmental pathway'])
inv = pd.read_excel(v2.joint.INPUT_FILES['lca'], sheet_name='route_factor_matrix').set_index(['optimisation_flow', 'pathway'])
bnd = {}
for cat in (L, N):
    b = d[(d.case == 'BAU') & (d.group == 'Fixed (SuperPro)')][cat].sum() / NB  # fixed per batch
    fixed = b
    e = data.electricity * min(pb.loc[('manufacturing__electricity', 'electricity_grid_uk_bau'), cat],
                               pb.loc[('manufacturing__electricity', 'electricity_renewable_onshore_wind'), cat])
    plast = 0.0; best = {}
    for p_, kg in data.polymer_kg.items():
        opts = {}
        for (pp, r) in data.eligible:
            if pp != p_: continue
            path = 'mechanical_recycling_main_residual_incineration' if r.startswith('mechanical') else r
            opts[r] = pb.loc[(f'sut_plastic__{p_}', path), cat]
        rbest = min(opts, key=opts.get); best[p_] = rbest
        plast += kg * opts[rbest]
    fw = pb.loc[('fresh_utility_water', 'fresh_utility_water_supply'), cat] * data.utility_water
    ww = data.wastewater * min(pb.loc[('plant_wastewater', 'treatment_and_discharge'), cat], pb.loc[('plant_wastewater', 'treatment_for_utility_reuse'), cat])
    bio = data.biomass * pb.loc[('residual_biomass', 'ad_biomethane_digestate'), cat]
    per = fixed + e + plast + fw + ww + bio
    bnd[cat] = dict(fixed=fixed * NB, electricity=e * NB, plastics=plast * NB, water=(fw + ww) * NB, biomass=bio * NB,
                    total=per * NB, T=per * NB / BSQ[cat], best_routes=best, per_batch=per)
print('\nOptimistic bound:', json.dumps({k: {kk: vv for kk, vv in v.items()} for k, v in bnd.items()}, indent=1, default=str))

# ---------------------------------------------------------------- levers at the B2 SQ p=0 design and at the bound
alt = {r['name'] + ' [' + r['location'] + ']': r for r in json.loads((HERE / 'alternatives.json').read_text())}
def lever_table(base_case):
    I = tot.loc[base_case]
    ex = {cat: I[cat] - BSQ[cat] for cat in (L, N)}
    sub = d[d.case == base_case].groupby('item')[[L, N]].sum()
    out = []
    for it, r in sub.iterrows():
        need = {cat: (ex[cat] / r[cat] if r[cat] > 0 else float('inf')) for cat in (L, N)}
        out.append(dict(item=it, LSC=r[L], N=r[N], cut_for_LSC=need[L], cut_for_N=need[N],
                        cut_for_both=max(need.values())))
    return pd.DataFrame(out).sort_values('cut_for_both'), ex
lv, ex = lever_table('B2 SQ p=0')
print('\nExcess at B2 SQ p=0 (abs):', ex, {k: v / BSQ[k] for k, v in ex.items()})
print(lv.to_string())
lv.to_csv(HERE / 'lever_table_B2SQ.csv', index=False)

# electricity-technology substitution in the B2 SQ p=0 design
E = d[(d.case == 'B2 SQ p=0') & (d.item == 'Electricity: onshore wind')]['annual_quantity'].sum()
Iw = {cat: d[(d.case == 'B2 SQ p=0') & (d.item == 'Electricity: onshore wind')][cat].sum() for cat in (L, N)}
print('\nwind kWh in B2 SQ p=0:', E)
res = []
for name, r in alt.items():
    if r['unit'] != 'kilowatt hour': continue
    TL = (tot.loc['B2 SQ p=0', L] - Iw[L] + E * r[L]) / BSQ[L]
    TN = (tot.loc['B2 SQ p=0', N] - Iw[N] + E * r[N]) / BSQ[N]
    res.append(dict(tech=name, LSC_per_kWh=r[L], N_per_kWh=r[N], T_LSC=TL, T_N=TN))
    print(f'  {name[:75]:75s} T_LSC {TL:.4f}  T_N {TN:.4f}')
pd.DataFrame(res).to_csv(HERE / 'elec_substitution.csv', index=False)
# max per-kWh factors allowed (B2 SQ design, all else fixed)
print('max LSC/kWh', (BSQ[L] - (tot.loc['B2 SQ p=0', L] - Iw[L])) / E, 'max N/kWh', (BSQ[N] - (tot.loc['B2 SQ p=0', N] - Iw[N])) / E)
json.dump(dict(bound=bnd, excess_B2=ex, E_wind=E, Iw=Iw, totals=tot.to_dict(), BSQ=BSQ), open(HERE / 'compliance.json', 'w'), indent=1, default=str)
