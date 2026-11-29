"""Worked example (needs a licensed ecoinvent 3.12 Brightway project): PB end-of-life stages for 100 kg TPE and
100 kg PP, before and after the recycling-residue correction. Writes worked_example.json beside this script."""
from pathlib import Path
import json, numpy as np, bw2data as bd, bw2calc as bc
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb'); D='ecoinvent-3.12-cutoff'
CATS=['Climate Change','Ocean Acidification','Change in Biosphere Integrity','Phosphorus Cycle','Atmospheric Aerosol Loading','Freshwater Use','Stratospheric Ozone Depletion','Land-system Change','Nitrogen Cycle']
M=[('Planetary Boundaries',c) for c in CATS]
n=lambda c: bd.get_node(database=D,code=c)
mv=n('ac973608f4fd662588ba3e6dc46f6efe'); mg=n('6260d213d2ebf93961d0bb53748656ed')
rec={'TPE':n('6960ecbe92ab9e1e0d711c8dfe546b18'),'PP':n('444df76f6a91bfd5e500e4f74552bde9')}
vir={'TPE':n('c894ccbacdc341ba12f7b0fa220fa4fe'),'PP':n('36eb30872d033e2374211584c468917f')}
lca=bc.LCA({mv:1},M[0]); lca.lci(factorize=True)
def s(a,q):
    lca.redo_lci({a.id:q}); out=[]
    for m in M: lca.switch_method(m); lca.lcia(); out.append(lca.score)
    return np.array(out)
res={}
for p,R,rin in (('TPE',0.7,1.1408),('PP',0.8,1.2056)):
    r_in=sum(e['amount'] for e in rec[p].technosphere() if 'for recycling' in str(e.input.get('reference product','')))
    gap=1-R*r_in
    st={'autoclave (0.8 kWh/kg, GB MV)':s(mv,80.0),
        f'recycling activity ({100*R:.0f} kg output; consumes {100*R*r_in:.2f} kg waste, treats its own losses)':s(rec[p],100*R),
        f'residue not covered ({100*gap:.2f} kg -> market group waste plastic, mixture RER) [NEW]':s(mg,-100*gap),
        f'avoided virgin credit ({100*R*0.81:.1f} kg {vir[p]["name"][:30]})':s(vir[p],-100*R*0.81)}
    res[p]=dict(r_in=r_in,gap=gap,stages={k:v.tolist() for k,v in st.items()})
    print(f'\n{p}: r_in={r_in:.4f} covered={100*R*r_in:.2f} kg residue={100*gap:.2f} kg')
    for k,v in st.items(): print(f'   {k[:95]:95s} CC {v[0]:.3e} LSC {v[7]:.3e} N {v[8]:.3e}')
    tot_old=sum(v for k,v in st.items() if 'NEW' not in k); tot=sum(st.values())
    print('   EoL total v2 CC %.3e -> corrected %.3e (%+.1f%%); LSC %.3e -> %.3e; N %.3e -> %.3e'%(tot_old[0],tot[0],100*(tot[0]/tot_old[0]-1) if tot_old[0] else 0,tot_old[7],tot[7],tot_old[8],tot[8]))
json.dump(res,open(Path(__file__).resolve().parent/'worked_example.json','w'),indent=1)
