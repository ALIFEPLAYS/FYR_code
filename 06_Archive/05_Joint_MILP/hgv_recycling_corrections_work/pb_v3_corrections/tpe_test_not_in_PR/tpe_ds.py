import bw2data as bd, bw2calc as bc, re
bd.projects.set_current('bw_ecoinvent_3_12_cutoff__lldpe_pb')
D='ecoinvent-3.12-cutoff'
for code in ['25de786ff7fab46695b3ddfe90803994','8e1fdcfcf3570a863d6e96d77047b0c8','79184823b791e67618ba35475d96228b','0518790ef5d66a43ab0d307504f9db89']:
    a=bd.get_node(database=D,code=code); print('\n####',a['name'],a['location'],a['unit'],'| ref:',a.get('reference product'))
    print('  ',(a.get('comment') or '').replace('\n',' ')[:1500])
    for e in sorted(a.technosphere(),key=lambda e:-abs(e['amount']))[:14]: print('   T',f"{e['amount']:.4g}",e['unit'],'|',e.input['name'],e.input['location'])
names=sorted({(a['name'],a['location'],a['unit'],a['code']) for a in bd.Database(D) if re.search(r'^extrusion|compounding|^market for extrusion',a['name'],re.I) and a['location'] in ('RER','GLO','RoW')})
for n in names: print(n)
