"""Approximate PB of the untreated recycling residue (1 - recovery) sent to EfW, per polymer, using workbook factors:
residual_EfW_net(p) = EfW route(p) - virgin production(p) [per kg], times residual share and routed mass."""
import json
import pandas as pd, numpy as np
import bw2data as bd, bw2calc as bc
REPO='/Users/a/FYR/New Code/FYR(Code)/11_Collaboration'
C=json.load(open('coefficients_v3.json')); CATS=C['cats']
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb')
st=pd.read_excel(REPO+'/2_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx',sheet_name='lca_stage_breakdown')
pb=pd.read_excel(REPO+'/2a_PB-LCIA/PB_LCIA_perkg.xlsx',sheet_name='PB impacts').set_index(['Optimisation flow','Environmental pathway'])
g=st[(st.impact_category=='gwp')&(st.life_cycle_stage=='virgin_polymer_production')&(st.pathway=='incineration_efw_heat_electricity')]
M=[('Planetary Boundaries',c) for c in CATS]
first=None; out={}
for p,rec in (('TPE',0.7),('PP',0.8),('LLDPE',0.8),('LDPE',0.8)):
    code=g[g.material_or_service==p].code.iloc[0]; a=bd.get_node(database='ecoinvent-3.12-cutoff',code=code)
    if first is None: lca=bc.LCA({a:1.0},M[0]); lca.lci(factorize=True); first=1
    lca.redo_lci({a.id:1.0}); s=[]
    for m in M: lca.switch_method(m); lca.lcia(); s.append(lca.score)
    efw=pb.loc[(f'sut_plastic__{p}','incineration_efw_heat_electricity'),CATS].to_numpy(float)
    net=efw-np.array(s)
    out[p]=dict(residual=1-rec, virgin=a['name'], efw_treatment_net_per_kg=net.tolist(), per_kg_routed=((1-rec)*net).tolist())
    print(p, a['name'], 'residual',round(1-rec,2), 'per kg routed: CC %.3e LSC %.3e N %.3e'%((1-rec)*net[0],(1-rec)*net[7],(1-rec)*net[8]))
json.dump(out,open('residual_gap.json','w'),indent=1)
