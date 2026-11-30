import pyomo.environ as pyo


def install(model, usage):
    model.excess_pp = pyo.Var(list(usage), domain=pyo.NonNegativeReals)
    model.excess_floor = pyo.Constraint(
        list(usage), rule=lambda m, i: m.excess_pp[i] >= 100 * (usage[i] - 1))
    model.joint_objective.set_value(sum(model.excess_pp.values()))


if __name__ == "__main__":
    from pathlib import Path
    import sys
    sheet = Path(__file__).resolve().parent
    sys.path.insert(0, str(sheet.parent / "BAU"))
    from run_analysis import run_sheet
    run_sheet(sheet.name)

