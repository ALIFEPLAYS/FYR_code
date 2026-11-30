"""Update the master workbook with the sweep from BAU to zero.

Uses the shared project's Python dependencies plus IBM's cplex Python package.
Run this file to update only the PB reduction to zero sheet.
"""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "Cost minimisation"))
from scenario import METHODS, WORLD, one, joint, pyo


def solve_cplex(model, directory):
    solver = pyo.SolverFactory("cplex_direct")
    solver.options.update({"mip_tolerances_mipgap": 1e-9, "mip_tolerances_absmipgap": 0, "threads": 2})
    for tolerance in (1e-6, 1e-8):
        solver.options["mip_tolerances_integrality"] = tolerance
        solver.options["simplex_tolerances_feasibility"] = tolerance
        result = solver.solve(model, load_solutions=False, warmstart=getattr(model,"_pb_warm_start",False))
        term = result.solver.termination_condition
        if term == pyo.TerminationCondition.infeasibleOrUnbounded:
            solver.options["preprocessing_reduce"] = 1
            result = solver.solve(model, load_solutions=False)
            term = result.solver.termination_condition
        if term == pyo.TerminationCondition.infeasible:
            raise ValueError("Proven infeasible")
        if term != pyo.TerminationCondition.optimal:
            raise RuntimeError(f"CPLEX termination: {term}")
        model.solutions.load_from(result)
        for v in model.component_data_objects(pyo.Var):
            if v.is_integer() and v.value is not None:
                assert abs(v.value-round(v.value)) < 1e-5
                v.set_value(round(v.value))
        try:
            joint.validate_solution(model)
            if hasattr(model,"pb_limits"):
                for c in model.pb_limits.values():
                    assert pyo.value(c.body) <= pyo.value(c.upper)+1e-7
            break
        except (ValueError,AssertionError):
            if tolerance == 1e-8:
                raise
    hi, lo = result.problem.upper_bound, result.problem.lower_bound
    assert math.isclose(pyo.value(model.joint_objective),hi,rel_tol=1e-9,abs_tol=.01)
    gap = abs(hi-lo)/max(1,abs(hi))
    assert gap <= 1.001e-9
    return {"MODELSTAT": 1 if gap < 1e-14 else 8, "relative_gap": gap, "objective_lower_bound": lo}


def sweep(bau):
    # For any positive allocation A, I/A <= f * BAU/A iff I/BAU <= f.
    baseline = bau["impact"]
    if not all(math.isfinite(baseline[i]) and baseline[i] > 0 for i in WORLD):
        raise ValueError("A positive finite BAU impact is required for every boundary.")
    cases = []
    for b, name in enumerate(WORLD, 1):
        infeasible = False
        for step in range(11):
            fraction = (10-step)/10
            key = f"Z{b:02}-{step:02}"
            if infeasible:
                case = dict(id=key, target=name, status="Inferred infeasible")
            else:
                case = one(key, "relative", "BAU impact", {"BAU impact": baseline}, fraction, name, solve_cplex)
                infeasible = case["status"] == "Proven infeasible"
            case["fraction"] = fraction
            cases.append(case)
            print(key, name, fraction, case["status"], flush=True)
    return cases


def publish(package, book, scratch):
    from verify_reduction import verify
    new_book = scratch / "master.xlsx"
    subprocess.run([os.environ.get("PB_NODE","node"),str(ROOT/"BAU"/"workbook.mjs"),
                    str(package),str(new_book),str(book)],check=True)
    verify(new_book, book)
    try:
        new_book.replace(book)
        return book
    except PermissionError:
        destination = book.with_stem(book.stem + "_with_reduction")
        new_book.replace(destination)
        return destination


def main():
    from openpyxl import load_workbook
    book = ROOT.parent / "results" / "v1" / "BAU_vs_Cost_Minimisation.xlsx"
    wb = load_workbook(book, read_only=True, data_only=True)
    try:
        rows = list(wb["BAU"].values)[11:20]
        assert [r[0] for r in rows] == list(WORLD)
        allocations = {method:{r[0]:r[c] for r in rows} for method,c in zip(METHODS,(3,7,5))}
    finally:
        wb.close()
    bau = one("R1", "BAU", solver=solve_cplex)
    for row in rows:
        assert math.isclose(bau["impact"][row[0]], row[2], rel_tol=1e-10, abs_tol=0)
        assert math.isclose(bau["gva"][row[0]], row[3], rel_tol=1e-10)
    bau["impact"] = {r[0]:r[2] for r in rows}
    cases = sweep(bau)
    with TemporaryDirectory(dir=ROOT) as temp:
        scratch = Path(temp)
        package = scratch / "reduction.json"
        package.write_text(json.dumps(dict(records=[bau], reductions=cases, methods=METHODS,
                                           world=WORLD, alloc=allocations),allow_nan=False),encoding="utf8")
        print(publish(package, book, scratch))


if __name__ == "__main__":
    main()

