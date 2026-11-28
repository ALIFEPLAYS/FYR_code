"""Minimise the sum of positive fractional overshoots of the nine local PB limits."""

import argparse
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import pyomo.environ as pyo

from jointMILP_PBconstrained import WORKBOOK, joint, load_limits


def build_overshoot_model(workbook=WORKBOOK, sheet=None):
    model, data = joint.build_joint_model()
    # The demand balance at each destination now requires sales to meet demand.
    model.Slack.fix(0)
    impacts = joint.calculate_planetary_boundary_impacts(model, data, as_expressions=True)
    limits = load_limits(workbook, sheet, impacts)
    model.Impact = pyo.Expression(impacts.keys(), initialize=impacts)
    model.PB_local = pyo.Param(impacts.keys(), initialize={n: limits[n][0] for n in impacts})
    model.impact_ratio = pyo.Expression(
        impacts.keys(), rule=lambda m, n: m.Impact[n] / m.PB_local[n])

    # Minimisation makes each nonnegative variable equal to max(0, ratio - 1).
    model.overshoot = pyo.Var(impacts.keys(), domain=pyo.NonNegativeReals)
    model.overshoot_floor = pyo.Constraint(
        impacts.keys(), rule=lambda m, n: m.overshoot[n] >= m.impact_ratio[n] - 1)
    model.joint_objective.set_value(sum(model.overshoot.values()))
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workbook", type=Path, default=WORKBOOK)
    parser.add_argument("--sheet", help="Worksheet containing D23:D31 (default: active sheet)")
    args = parser.parse_args()
    model = build_overshoot_model(args.workbook, args.sheet)
    with TemporaryDirectory(prefix="joint_pb_overmin_") as scratch:
        joint.solve_joint_model(model, scratch)

    print(f"{'Indicator':32} {'Impact':>13} {'Local limit':>13} {'Ratio':>10} {'Overshoot':>10}")
    for n in model.Impact:
        impact = pyo.value(model.Impact[n])
        limit = pyo.value(model.PB_local[n])
        ratio = impact / limit
        excess = pyo.value(model.overshoot[n])
        if not math.isclose(excess, max(0.0, ratio - 1), abs_tol=1e-7):
            raise ValueError(f"Overshoot does not match the solved impact for {n}.")
        print(f"{n:32} {impact:13.6g} {limit:13.6g} {ratio:10.5f} {excess:10.5f}")
    print(f"Total fractional overshoot: {pyo.value(model.joint_objective):.8g}")
    print(f"Annual supply: {sum(pyo.value(v) for v in model.Sales.values()):,.2f} kg")
    print(f"Total annual cost (2026 GBP): {pyo.value(model.total_cost_gbp):,.2f}")


if __name__ == "__main__":
    main()
