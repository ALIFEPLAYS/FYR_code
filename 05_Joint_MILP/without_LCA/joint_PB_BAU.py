"""Solve the joint cost model with the IS pathways from Cian's evaluate_bau."""

import argparse
import json
from pathlib import Path

import pyomo.environ as pyo
import testjoint_PB as joint


def build_bau_model(data=None):
    model, data = joint.build_joint_model(data)
    block = model.is_block
    bau_transport = ("landfill_all", "diesel_articulated_hgv")
    for (_, _, route, mode), flow in block.x.items():
        if (route, mode) != bau_transport:
            flow.fix(0)
    for (_, route, mode), trips in block.n.items():
        if (route, mode) != bau_transport:
            trips.fix(0)

    # The balances in the joint model determine the remaining quantities from
    # optimised site production, including the gas route at each open site.
    for (_, source), energy in block.E.items():
        if source != "grid":
            energy.fix(0)
    for (_, route), selected in block.bio_y.items():
        if route != "ad_gas_supply":
            selected.fix(0)
    for treated_for_reuse in block.qREU.values():
        treated_for_reuse.fix(0)

    # A line can produce up to its existing batch capacity only when assigned.
    # This strengthens the relaxation of the original time-based formulation.
    model.line_batch_capacity = pyo.ConstraintList()
    for stage in ("u", "d", "g"):
        assigned = getattr(model, f"W_{stage}")
        for key, batches in getattr(model, f"B_{stage}").items():
            model.line_batch_capacity.add(batches <= batches.ub * assigned[key])
    return model, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=joint.CODE_DIR / "results_BAU")
    parser.add_argument("--gams-executable")
    parser.add_argument("--export-only", action="store_true")
    parser.add_argument("--pb-quantity-inputs", type=Path)
    args = parser.parse_args()
    pb_inputs = None
    if args.pb_quantity_inputs:
        pb_inputs = json.loads(args.pb_quantity_inputs.read_text(encoding="utf-8-sig"))
        joint.require(isinstance(pb_inputs, dict), "PB quantity inputs must be a JSON object.")
    model, data = build_bau_model()
    if args.export_only:
        path, _ = joint.export_gams(model, args.output_dir)
        print(f"GAMS input: {path}")
        return
    joint.solve_joint_model(model, args.output_dir, args.gams_executable)
    joint.write_joint_results(model, data, args.output_dir, pb_inputs)


if __name__ == "__main__":
    main()
