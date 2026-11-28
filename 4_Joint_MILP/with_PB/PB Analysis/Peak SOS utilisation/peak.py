"""Exact maximum with one selected boundary and signed, finite interval bounds."""
import math
import pyomo.environ as pyo
from pyomo.repn import generate_standard_repn


def install(model, data, usage):
    block = model.is_block
    for site in data.sites:
        batches = generate_standard_repn(model.site_batches[site])
        upper = sum(c * v.ub for c, v in zip(batches.linear_coefs, batches.linear_vars))
        # Each term is a nonnegative component of its respective water balance.
        for var in (block.qDIR, block.qREU, block.d):
            var[site].setub(upper * data.wastewater)
        for var in (block.f, block.u):
            var[site].setub(upper * data.utility_water)
    bounds = {}
    for name, expr in usage.items():
        rep = generate_standard_repn(expr)
        assert rep.is_linear()
        low = high = float(rep.constant)
        for c, v in zip(rep.linear_coefs, rep.linear_vars):
            a, b = c * v.lb, c * v.ub
            low += min(a, b)
            high += max(a, b)
        assert math.isfinite(low) and math.isfinite(high)
        bounds[name] = (low, high)
    model.z = pyo.Var(list(usage), within=pyo.Binary)
    model.w = pyo.Var(list(usage), bounds=lambda m, i: (min(0, bounds[i][0]), max(0, bounds[i][1])))
    model.peak = pyo.Var(bounds=(max(lo for lo, hi in bounds.values()),
                                 max(hi for lo, hi in bounds.values())))
    rows = model.peak_rules = pyo.ConstraintList()
    rows.add(sum(model.z.values()) == 1)
    rows.add(model.peak == sum(model.w.values()))
    for i, u in usage.items():
        low, high = bounds[i]
        z, w = model.z[i], model.w[i]
        rows.add(w >= low * z)
        rows.add(w <= high * z)
        rows.add(w >= u - high * (1 - z))
        rows.add(w <= u - low * (1 - z))
        rows.add(model.peak >= u)
    model.joint_objective.set_value(model.peak)
    return bounds


if __name__ == "__main__":
    from pathlib import Path
    import sys
    sheet = Path(__file__).resolve().parent
    sys.path.insert(0, str(sheet.parent / "BAU"))
    from run_analysis import run_sheet
    run_sheet(sheet.name)

