"""Active biosphere flows in the network's route inventories that have no PB factor (Alfie's UUID matching)."""
import sys, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
REPO = Path(sys.argv[1]); sys.path.insert(0, str(REPO / "04_Planetary_Boundaries/lcia"))
import numpy as np, pandas as pd, bw2data as bd, bw2calc as bc
import PB_LCIA
routes, stages = PB_LCIA.read_source(REPO / "02_LCA/outputs/master_lca_route_factor_database_ecoinvent_3_12.xlsx")
bd.projects.set_current("bw_ecoinvent_3_12_cutoff__lldpe_pb")
dbs = [d for d in bd.databases if "biosphere" not in d.lower()]
db = [d for d in dbs if any(r["database"] == d for r in stages)][0]
acts = sorted({r["code"] for r in stages if r["database"] == db})
nodes = [bd.get_node(database=db, code=c) for c in acts]
lca = bc.LCA({nodes[0]: 1.0}); lca.lci(factorize=True)
seen = {}
for n in nodes:
    lca.redo_lci({n.id: 1.0})
    inv = np.asarray(abs(lca.inventory).sum(axis=1)).ravel()
    for i in np.flatnonzero(inv):
        fid = lca.dicts.biosphere.reversed[int(i)]; seen[fid] = max(seen.get(fid, 0), float(inv[i]))
methods = [m for m in bd.methods if m[0] == "Planetary Boundaries"]
cf_flows = {m[1]: {bd.get_node(id=k).id if isinstance(k, (int, np.integer)) else bd.get_node(database=k[0], code=k[1]).id
                   for k, *_ in bd.Method(m).load()} for m in methods}
table = set().union(*(v for k, v in cf_flows.items() if k != "Nitrogen Cycle"))
rows = []
for fid, amt in seen.items():
    f = bd.get_node(id=fid)
    rows.append(dict(code=f["code"], name=f["name"], categories=" / ".join(f.get("categories", ())), unit=f.get("unit"),
                     in_cf_table=fid in table, max_abs_per_unit_activity=amt,
                     **{f"has_{k}": fid in v for k, v in cf_flows.items()}))
df = pd.DataFrame(rows).sort_values("max_abs_per_unit_activity", ascending=False)
out = REPO / "04_Planetary_Boundaries/lcia/results/unmatched_flows.csv"
df[~df.in_cf_table].to_csv(out, index=False)
print("activities", len(nodes), "| active biosphere flows", len(df), "| with a PB factor", int(df.in_cf_table.sum()),
      "| UNMATCHED", int((~df.in_cf_table).sum()))
print("factors installed per method:", {k: len(v) for k, v in cf_flows.items()})
print("active flows without factor, per method:", {k: int((~df[f'has_{k}']).sum()) for k in cf_flows})
print(df[~df.in_cf_table].head(15)[["name", "categories", "unit", "max_abs_per_unit_activity"]].to_string(index=False))
