"""Build, solve and independently score one case using the existing joint MILP."""
import contextlib
import io
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import pandas as pd
import pyomo.environ as pyo

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT.parent.parent / "without_LCA"), str(ROOT / "Peak SOS utilisation"),
                str(ROOT / "Minimum transgression")]
import testjoint_PB as joint
import joint_PB_BAU
import peak
import transgression

TOL = 1e-5
METHODS = ["GVA", "GVA/SQ", "SQ"]
WORLD = {"Climate Change": 3.10, "Atmospheric Aerosol Loading": .50,
         "Ocean Acidification": 1.0141, "Change in Biosphere Integrity": 2.30,
         "Phosphorus Cycle": .40, "Freshwater Use": .65, "Stratospheric Ozone Depletion": .42,
         "Land-system Change": 1.6364, "Nitrogen Cycle": 2.6613}
UNITS = dict(x="t/year", n="journeys/year", E="kWh/year", bio_y="binary", bio_q="kg/year",
             qDIR="m³/year", qREU="m³/year", u="m³/year", f="m³/year", d="m³/year",
             Sales="kg/year", Slack="kg/year", Q_jk="batch equivalents", Q_kl="batch equivalents",
             S_l="batch equivalents", transport_jk="kg/year", transport_kl="kg/year")
for stage in ("u","d","g"):
    UNITS.update({f"B_{stage}":"batches/year", f"T_{stage}":"days/year",
                  f"P_{stage}":"kg/year",f"I_{stage}":"batch equivalents"})
UNITS.update(I_l="batch equivalents", I_k="batch equivalents")


def decisions(model):
    out = []
    for var in model.component_objects(pyo.Var):
        if var.local_name in {"z", "w", "peak", "excess_pp"}:
            continue
        for k, v in var.items():
            if v.value is None or not (v.is_binary() or var.local_name in UNITS):
                continue
            unit = "binary" if v.is_binary() else UNITS[var.local_name]
            out.append([var.name, ",".join(map(str,k if isinstance(k,tuple) else [k])),
                        round(v.value) if v.is_integer() else v.value, unit])
    for j,v in model.site_batches.items():
        out.append(["site_batches",j,round(pyo.value(v)),"batches/year"])
    return out


def infeasibility_status(directory):
    # Only a normal solver completion can justify skipping a tighter cap.
    lines = (Path(directory) / "joint_solutionstat.dat").read_text().splitlines()[1:]
    stats = dict(line.split() for line in lines if len(line.split()) == 2)
    return "Proven infeasible" if float(stats["SOLVESTAT"]) == 1 else "No validated solution"


def one(run_id, kind, method=None, allocations=None, cap=None, target=None, solver=None, bau_wind=False,
        start_decisions=None, cost_lower_bound=None):
    r = dict(id=run_id, kind=kind, method=method, cap=cap, target=target)
    with TemporaryDirectory(dir=ROOT) as tmp, contextlib.redirect_stdout(io.StringIO()):
        m,data = joint_PB_BAU.build_bau_model() if kind=="BAU" else joint.build_joint_model()
        if kind == "BAU" and bau_wind:
            for site in data.sites:
                m.is_block.E[site,"wind"].unfix()
                m.is_block.E[site,"grid"].fix(0)
        m.Slack.fix(0)
        if kind != "BAU":
            m.joint_objective.set_value(m.total_cost_gbp)
        if cost_lower_bound is not None:
            m.certified_free_cost_lower_bound = pyo.Constraint(expr=m.total_cost_gbp >= cost_lower_bound)
        inventory = joint.extract_batch_inventory(joint.SUPERPRO_REPORT_DIR)
        impact = joint.calculate_planetary_boundary_impacts(m,data,inventory,as_expressions=True)
        peak_scale = 1.0
        if method:
            use = {i:impact[i]/allocations[method][i] for i in WORLD}
            # Same valid relaxation strengthening used by the shared BAU builder.
            # W=0 forces T=B=0; when W=1 the inequality is the original batch bound.
            m.line_batch_capacity = pyo.ConstraintList()
            for stage in ("u", "d", "g"):
                assigned = getattr(m, "W_"+stage)
                for key, batches in getattr(m, "B_"+stage).items():
                    m.line_batch_capacity.add(batches <= batches.ub * assigned[key])
            if cap is not None:
                m.pb_limits=pyo.Constraint([target] if target else list(WORLD),
                                          rule=lambda m,i:use[i]<=cap)
            elif kind=="transgression":
                transgression.install(m,use)
            elif kind=="peak":
                if bau_wind and method == "GVA":
                    # Uniform scaling leaves the selector and physical optimum unchanged.
                    # Work in the same units as the paired GVA/SQ model, then convert back.
                    anchor = next(iter(WORLD))
                    peak_scale = allocations["GVA/SQ"][anchor]/allocations["GVA"][anchor]
                    assert all(math.isclose(allocations["GVA/SQ"][i]/allocations["GVA"][i],
                                            peak_scale, rel_tol=1e-12) for i in WORLD)
                    use = {i:impact[i]/allocations["GVA/SQ"][i] for i in WORLD}
                bounds = peak.install(m,data,use)
                r["bounds"] = {i:[v*peak_scale for v in interval] for i,interval in bounds.items()}
        assert len(list(m.component_data_objects(pyo.Objective,active=True)))==1
        assert m.joint_objective.is_minimizing()
        if kind!="BAU":
            for decision in (m.is_block.x, m.is_block.n, m.is_block.E, m.is_block.bio_y, m.is_block.qREU):
                assert all(not v.fixed for v in decision.values())
        if start_decisions:
            initial = {(name,key):value for name,key,value,unit in start_decisions}
            for comp in m.component_objects(pyo.Var):
                for idx,var in comp.items():
                    key = ",".join(map(str, idx if isinstance(idx,tuple) else [idx]))
                    value = initial.get((comp.name,key))
                    if value is not None and not var.fixed:
                        var.set_value(value,skip_validation=True)
            m._pb_warm_start = True
        try:
            status=(solver or joint.solve_joint_model)(m,tmp)
        except ValueError as exc:
            if solver is not None:
                if str(exc) == "Proven infeasible":
                    return dict(r, status="Proven infeasible")
                raise
            if "infeasible:" in str(exc):
                return dict(r,status=infeasibility_status(tmp))
            # Retry with stricter numerical tolerances for CPLEX integer/row residuals.
            if joint.GAMS_SOLVER!="cplex":
                raise
            original=m.write
            def strict_write(*args,**kwargs):
                kwargs["io_options"]["add_options"].append("GAMS_MODEL.optfile=1;")
                return original(*args,**kwargs)
            m.write=strict_write
            (Path(tmp)/"cplex.opt").write_text("epint 0\neprhs 1e-9\nnumericalemphasis 1\n")
            try:
                status=joint.solve_joint_model(m,tmp)
            except ValueError as retry:
                if "infeasible:" in str(retry):
                    return dict(r,status=infeasibility_status(tmp))
                return dict(r,status="No validated solution",reason=str(retry).split(" See joint_solver.lst")[0])
        joint.write_joint_results(m,data,tmp)
        summary=pd.read_csv(Path(tmp)/"joint_planetary_boundary_impacts.csv").set_index("Indicator")
        actual=summary.raw_impact.to_dict()
        for i in WORLD:
            assert math.isclose(actual[i],pyo.value(impact[i]),rel_tol=1e-7,abs_tol=1e-18)
        sales={k[1]:pyo.value(v) for k,v in m.Sales.items()}
        for (t, location, product, s), delivered in m.Sales.items():
            assert pyo.value(delivered) >= pyo.value(m.demand[t, location, product])-TOL
        assert len(sales)==5 and min(sales.values())>=800-TOL
        cost=pyo.value(m.total_cost_gbp)
        objective=pyo.value(m.joint_objective)*peak_scale
        if cap is not None:
            assert all(actual[i]/allocations[method][i]<=cap+1e-7 for i in ([target] if target else WORLD))
        if kind=="transgression":
            assert abs(objective-sum(100*max(0, actual[i]/allocations[method][i]-1) for i in WORLD))<TOL
        elif kind=="peak":
            ratios={i:actual[i]/allocations[method][i] for i in WORLD}
            selected=[i for i in WORLD if pyo.value(m.z[i])>.5]
            assert len(selected)==1 and abs(max(ratios.values())-objective)<1e-7
            assert abs(ratios[selected[0]]-objective)<1e-7
            r.update(selected=selected[0],ties=[i for i,v in ratios.items() if abs(v-objective)<=1e-7])
        else:
            assert math.isclose(cost,objective,abs_tol=.01)
        if "objective_lower_bound" in status:
            r["objective_lower_bound"] = status["objective_lower_bound"]
        if kind=="BAU":
            block=m.is_block
            for (j,p,route,mode),v in block.x.items():
                if (route,mode)!=("landfill_all","diesel_articulated_hgv"):
                    assert abs(v.value)<TOL
            for j in data.sites:
                excluded_source = "grid" if bau_wind else "wind"
                assert abs(block.E[j,excluded_source].value)+abs(block.qREU[j].value)+abs(block.bio_q[j,"ad_external_steam"].value)<TOL
        r.update(status="Optimal" if status["MODELSTAT"]==1 else "Optimal within MIP gap",
                 gap=status["relative_gap"],impact=actual,cost=cost,obj=objective,sales=sales,
                 decisions=decisions(m))
        if kind=="BAU":
            col=next(c for c in summary if c.startswith("budget:") and "high Total GVA" in c)
            r.update(gva=summary[col].to_dict(),units=summary["Indicator unit"].to_dict())
        return r


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "BAU"))
    from run_analysis import run_sheet
    run_sheet("Cost minimisation")

