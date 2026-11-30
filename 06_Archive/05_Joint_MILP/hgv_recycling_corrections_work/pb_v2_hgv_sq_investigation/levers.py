"""Lever scenarios on the SQ B2 p=0 design: (i) original budgets fixed, (ii) SQ budgets recomputed
from a BAU that receives the same plant/data change. Linear rescaling of the model's own contributions."""
import json
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent
L, N = 'Land-system Change', 'Nitrogen Cycle'
U = {L: 1.6364, N: 2.6613}
d = pd.read_csv(HERE / 'model_contributions.csv')
cj = json.loads((HERE / 'compliance.json').read_text()); B0 = cj['BSQ']
alt = {(r['name'], r['location']): r for r in json.loads((HERE / 'alternatives.json').read_text())}
wind = alt[('electricity production, wind, 1-3MW turbine, onshore', 'GB')]
off = alt[('electricity production, wind, 1-3MW turbine, offshore', 'GB')]
nuc = alt[('electricity production, nuclear, pressure water reactor', 'GB')]
PU = alt[('polyurethane production, flexible foam, TDI-based, low density', 'RER')]
SIL = alt[('silicone product production', 'RER')]
CREDIT = 2.737443 / 4.827941   # kg virgin PU avoided per kg TPE recycled (stage GWP ratio, master workbook)

def comp(case, pred):
    s = d[(d.case == case) & d.component.apply(pred)]
    return {c: s[c].sum() for c in (L, N)}
tot = {c: {k: d[d.case == c][k].sum() for k in (L, N)} for c in ('BAU', 'B2 SQ p=0')}
elec = lambda c: c.startswith('electricity_')
plas = lambda c: c.startswith('plastic_')
tpe = lambda c: c.startswith('plastic_TPE')
chil = lambda c: c == 'chilled_water'
Ewind = d[(d.case == 'B2 SQ p=0') & (d.component == 'electricity_wind')].annual_quantity.sum()
tpe_kg = d[(d.case == 'B2 SQ p=0') & d.component.apply(tpe)].annual_quantity.sum()

def scale(pred, r, applies_bau=True):
    dd = {k: -r * comp('B2 SQ p=0', pred)[k] for k in (L, N)}
    db = {k: (-r * comp('BAU', pred)[k] if applies_bau else 0.0) for k in (L, N)}
    return dd, db

scen = []
def add(name, dd, db, kind):
    Id = {k: tot['B2 SQ p=0'][k] + dd[k] for k in (L, N)}
    Ib = {k: tot['BAU'][k] + db[k] for k in (L, N)}
    scen.append(dict(scenario=name, kind=kind,
                     T_LSC_fixedB=Id[L] / B0[L], T_N_fixedB=Id[N] / B0[N],
                     T_LSC_recompB=U[L] * Id[L] / Ib[L], T_N_recompB=U[N] * Id[N] / Ib[N]))
add('Status quo B2 SQ p=0 (reference)', {L: 0, N: 0}, {L: 0, N: 0}, 'reference')
for r in (0.0886, 0.25, 0.5, 1.0):
    add(f'Electricity per batch -{r:.1%}', *scale(elec, r), 'plant design (SuperPro)')
for r in (0.10, 0.25, 0.49):
    add(f'All SUP plastic mass -{r:.0%}', *scale(plas, r), 'plant design (SUP use)')
    add(f'TPE mass -{r:.0%}', *scale(tpe, r), 'plant design (SUP use)')
add('Chilled water -50%', *scale(chil, 0.5), 'plant design (utility)')
for name, a in (('offshore wind 1-3MW GB', off), ('nuclear PWR GB (illustrative)', nuc)):
    dd = {k: Ewind * (a[k] - wind[k]) for k in (L, N)}
    add(f'Site electricity = {name}', dd, {L: 0, N: 0}, 'new electricity technology (design only)')
# TPE virgin material proxy PU foam -> silicone (production and avoided-virgin credit both change)
dd = {k: tpe_kg * (SIL[k] - PU[k]) * (1 - CREDIT) for k in (L, N)}
db = {k: tpe_kg * (SIL[k] - PU[k]) for k in (L, N)}    # BAU landfills virgin TPE: production only
add('TPE material: PU-foam proxy -> silicone, as a design substitution', dd, {L: 0, N: 0}, 'material substitution (design only)')
add('TPE material: PU-foam proxy -> silicone, as a data correction', dd, db, 'inventory correction (BAU too)')
# combination: offshore wind + TPE silicone design substitution
dd2 = {k: dd[k] + Ewind * (off[k] - wind[k]) for k in (L, N)}
add('Offshore wind + TPE silicone (both design-only)', dd2, {L: 0, N: 0}, 'combination')
add('Offshore wind (design) + TPE silicone data correction', dd2, db, 'combination')
S = pd.DataFrame(scen)
pd.set_option('display.width', 250)
print(S.round(4).to_string(index=False))
S.to_csv(HERE / 'lever_scenarios.csv', index=False)
print('\nratio needed I/I_BAU: LSC', 1 / U[L], 'N', 1 / U[N], '| achieved B2:', tot['B2 SQ p=0'][L] / tot['BAU'][L], tot['B2 SQ p=0'][N] / tot['BAU'][N])
print('wind/grid per kWh LSC', wind[L] / 2.007214e-15, 'N', wind[N] / 2.118798e-15, 'TPE kg', tpe_kg, 'credit', CREDIT)
for k in (L, N):
    print(k, 'BAU elec share', comp('BAU', elec)[k] / tot['BAU'][k], 'B2 elec share', comp('B2 SQ p=0', elec)[k] / tot['B2 SQ p=0'][k])
