"""Run the complete PB workbook or run one worksheet from the command line."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT.parent / "results" / "v1"  # saved v1 workbooks and decision CSVs
sys.path.insert(0, str(ROOT / "Cost minimisation"))
sys.path.insert(0, str(ROOT / "PB reduction to zero"))
from scenario import METHODS, WORLD, joint, one

SHEETS = ["BAU", "Cost minimisation", "SOS constrained", "SOS cap sweep", *WORLD,
          "Minimum transgression", "Peak SOS utilisation", "PB reduction to zero"]


def calibration(bau):
    gva = bau["gva"]
    anchor = max(WORLD, key=lambda i: bau["impact"][i] / gva[i])
    scale = bau["impact"][anchor] / gva[anchor] / WORLD[anchor]
    allocations = {"GVA": gva, "GVA/SQ": {i: v * scale for i, v in gva.items()},
                   "SQ": {i: bau["impact"][i] / WORLD[i] for i in WORLD}}
    if not all(v > 0 for method in allocations.values() for v in method.values()):
        raise ValueError("SOS allocations must be strictly positive.")
    return anchor, scale, allocations


def decreasing_caps(start):
    if start < 1 - 1e-10:
        return
    if start <= 1 + 1e-10:
        yield 1.0
        return
    yield start
    for n in range(1, math.ceil((start - 1) * 10 - 1e-9)):
        yield start - n / 10
    yield 1.0


def increasing_caps(endpoint):
    if endpoint > 1 + 1e-10:
        for tenth in range(11, math.ceil(10 * endpoint)):
            if tenth / 10 < endpoint - 1e-10:
                yield tenth / 10
        yield endpoint


def compare_historical(run, folder, same_baseline=True):
    reference = joint.CODE_DIR / folder / "joint_cost_summary.csv"
    if reference.exists():
        with reference.open() as src:
            old = next(float(row["GBP_per_year"]) for row in csv.DictReader(src)
                       if row["metric"] == "total_cost_gbp")
        run["reference_cost"] = old
        if same_baseline and run["id"] == "R1" and not math.isclose(run["cost"], old, abs_tol=1, rel_tol=1e-9):
            raise ValueError("Fixed-choice BAU differs from the trusted cost reference.")


def execute(work, sheet=None, bau_wind=False):
    records = []
    allocations = {}
    endpoints = {}
    solver = None
    if bau_wind:
        from reduction import solve_cplex
        solver = solve_cplex

    def solve(key, kind, method=None, cap=None, target=None):
        file = work / (key + ".json")
        if file.exists():
            case = json.loads(file.read_text(encoding="utf8"))
        else:
            start = None
            lower_bound = None
            if bau_wind and cap is not None:
                feasible = (r for r in records if "impact" in r and all(
                    r["impact"][i]/allocations[method][i] <= cap+1e-10 for i in ([target] if target else WORLD)))
                start = min(feasible,key=lambda r:r["cost"], default={}).get("decisions")
                free = next((r for r in records if r["id"] == "R2"), None)
                if free and "objective_lower_bound" in free:
                    # Adding a PB cap only restricts the free cost model. Its dual bound remains valid.
                    lower_bound = free["objective_lower_bound"] - 0.0001
            case = one(key, kind, method, allocations, cap, target, solver=solver, bau_wind=bau_wind,
                       start_decisions=start, cost_lower_bound=lower_bound)
            temporary = file.with_suffix(".partial")
            temporary.write_text(json.dumps(case, allow_nan=False), encoding="utf8")
            temporary.replace(file)
        print(key, case["status"], flush=True)
        records.append(case)
        return case

    def wants(*names):
        return sheet is None or sheet in names

    bau = solve("R1", "BAU")
    compare_historical(bau, "results_BAU", same_baseline=not bau_wind)
    anchor, scale, allocations = calibration(bau)
    if wants("Cost minimisation", "SOS cap sweep"):
        costs = solve("R2", "Cost minimisation")
        compare_historical(costs, "results")
        assert costs["cost"] <= bau["cost"] + .51
    constrained = {}
    if wants("SOS constrained", "SOS cap sweep"):
        for k, method in enumerate(METHODS, 3):
            constrained[method] = solve(f"R{k}", "SOS constrained", method, 1.0)

    if wants("SOS cap sweep"):
        for k, method in enumerate(METHODS, 1):
            ratios = {i: costs["impact"][i] / allocations[method][i] for i in WORLD}
            limiting = max(ratios, key=ratios.get)
            end = ratios[limiting]
            endpoints[method] = [limiting, end]
            previous_cost = constrained[method].get("cost", math.inf)
            for j, cap in enumerate(increasing_caps(end), 1):
                case = solve(f"A{k}-{j:03}", "SOS cap sweep", method, cap)
                if "cost" not in case:
                    continue
                current = case["cost"]
                if current > previous_cost + max(.01, abs(previous_cost) * joint.MIP_REL_GAP):
                    case["audit"] = f"Cost increased by GBP {current-previous_cost:.6f} from the preceding feasible cap."
                if cap == end and not math.isclose(current, costs["cost"], abs_tol=.01, rel_tol=joint.MIP_REL_GAP):
                    case["audit"] = f"Endpoint differs from Run 2 by GBP {current-costs['cost']:.6f}."
                previous_cost = current

    for b, indicator in enumerate(WORLD, 1):
        if not wants(indicator):
            continue
        for k, method in enumerate(METHODS, 1):
            start = bau["impact"][indicator] / allocations[method][indicator]
            if sheet and start < 1 - 1e-10:
                print(method, f"BAU {start:.4%} – already below 100%")
            infeasible = False
            for j, cap in enumerate(decreasing_caps(start), 1):
                key = f"B{b:02}-{k}-{j:03}"
                if infeasible:
                    records.append(dict(id=key, method=method, cap=cap, target=indicator,
                                        kind="single", status="Inferred infeasible"))
                else:
                    case = solve(key, "single", method, cap, indicator)
                    infeasible = case["status"] == "Proven infeasible"

    for kind, name in [("transgression", "Minimum transgression"), ("peak", "Peak SOS utilisation")]:
        if wants(name):
            for k, method in enumerate(METHODS, 1):
                solve(f"{kind[0].upper()}{k}", kind, method)
    reductions = []
    if not bau_wind and wants("PB reduction to zero"):
        from reduction import sweep
        reductions = sweep(bau)
    return dict(records=records, reductions=None if bau_wind else reductions, bau_wind=bau_wind, world=WORLD, alloc=allocations, anchor=anchor, scale=scale,
                endpoints=endpoints, methods=METHODS)


def write_results(data, work):
    package = work / "cases.json"
    package.write_text(json.dumps(data, allow_nan=False), encoding="utf8")
    with (work / "decisions.csv").open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(["run_id", "method", "cap_ratio", "decision", "indices", "value", "unit"])
        for case in data["records"]:
            if case["kind"] in ("SOS constrained", "SOS cap sweep"):
                for row in case.get("decisions", []):
                    writer.writerow([case["id"], case["method"], case["cap"], *row])
    node = os.environ.get("PB_NODE", "node")
    subprocess.run([node, str(ROOT / "BAU" / "workbook.mjs"), str(package), str(work / "master.xlsx")], check=True)
    from verify_workbook import verify
    verify(work / "master.xlsx", work / "decisions.csv")
    workbook = "PBanalysis_BAUchoosewind.xlsx" if data["bau_wind"] else "BAU_vs_Cost_Minimisation.xlsx"
    decisions = "PBanalysis_BAUchoosewind_decisions.csv" if data["bau_wind"] else "SOS_cap_sweep_decisions.csv"
    (work / "master.xlsx").replace(RESULTS / workbook)
    (work / "decisions.csv").replace(RESULTS / decisions)


def run_sheet(sheet):
    """Run only the selected worksheet and its prerequisites, and print its results."""
    if sheet == "PB reduction to zero":
        from reduction import main as update_reduction_sheet
        update_reduction_sheet()
        return
    with TemporaryDirectory(dir=ROOT) as scratch:
        data = execute(Path(scratch), sheet)
        for case in data["records"]:
            print(case["id"], case["status"], case.get("method") or "", "GBP/year", case.get("cost"),
                  "objective", case.get("obj"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true", help="Reuse completed solves with identical inputs.")
    parser.add_argument("--bau-wind", action="store_true", help="Run the 15-sheet wind BAU brief in a separate workbook.")
    parser.add_argument("--sheet", choices=SHEETS, help="Run one worksheet and print results.")
    args = parser.parse_args()
    if args.sheet and args.bau_wind:
        parser.error("--bau-wind writes the complete forced-wind workbook")
    if args.sheet:
        run_sheet(args.sheet)
        return
    files = [*joint.INPUT_FILES.values(), joint.PB_FACTOR_FILE, joint.PB_BUDGET_FILE,
             Path(joint.__file__), joint.CODE_DIR / "joint_PB_BAU.py", joint.CODE_DIR / "superpro_pb_inventory.py",
             *joint.SUPERPRO_REPORT_DIR.glob("*.xls"), *ROOT.glob("*/*.py")]
    digest = hashlib.sha256()
    for file in sorted(files):
        digest.update(Path(file).read_bytes())
    work = ROOT / (".run-bau-wind" if args.bau_wind else ".run")
    work.mkdir(exist_ok=True)
    stamp = work / "fingerprint"
    if stamp.exists() and (not args.resume or stamp.read_text() != digest.hexdigest()):
        raise SystemExit("Existing checkpoints have a different run or input fingerprint. Move .run aside to start fresh, or use --resume for identical inputs.")
    stamp.write_text(digest.hexdigest())
    data = execute(work, bau_wind=args.bau_wind)
    write_results(data, work)
    for case in data["records"]:
        (work / (case["id"] + ".json")).unlink(missing_ok=True)
    for name in ("cases.json", "master.xlsx.inspect.ndjson", "fingerprint"):
        (work / name).unlink(missing_ok=True)
    if not any(work.iterdir()):
        work.rmdir()


if __name__ == "__main__":
    main()

