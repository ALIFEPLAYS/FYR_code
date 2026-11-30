#!/usr/bin/env python3
"""Run the journal submission's numerical workflow in dependency order."""

from __future__ import annotations

import argparse
import importlib.util
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent
EXTRACTION = ROOT / "01_SuperPro"
PROCESSED = EXTRACTION / "data" / "processed"
LCA_OUTPUT = ROOT / "02_LCA" / "outputs" / "master_lca_route_factor_database_ecoinvent_3_12.xlsx"
SUPPLY_OUTPUT = ROOT / "03_Sequential_Modelling/Supply_Chain" / "results" / "mab_supply_chain_superpro_v2_results.csv"
SUPPLY_SUPPLIED = ROOT / "03_Sequential_Modelling/Supply_Chain" / "mab_supply_chain_superpro_v2_results.csv"


def required_inputs(args: argparse.Namespace) -> list[Path]:
    paths = [
        PROCESSED / "SP_master_dataset.xlsx",  # curated input; neither notebook builds it
        ROOT / "03_Sequential_Modelling/Industrial_Symbiosis" / "inputs" / "polymer_route_eligibility_20260722.xlsx",
        ROOT / "03_Sequential_Modelling/parameters" / "MILP_central_params.json",
        ROOT / "03_Sequential_Modelling/parameters" / "MILP_scenarios.json",
        ROOT / "03_Sequential_Modelling/parameters" / "MILP_stochastic_optimisation_parameters.json",
        ROOT / "03_Sequential_Modelling/parameters" / "MILP_OAT_sensitivity_analysis_parameters.json",
        ROOT / "02_LCA" / "lca_parameters.json",
        SUPPLY_SUPPLIED,  # the reviewed high/high/low allocation used by the downstream MILP
    ]
    if args.skip_extraction:
        paths.append(PROCESSED / "manufacturing_footprint_inputs_and_costs_20260703.xlsx")
    else:
        paths.extend([
            EXTRACTION / "notebooks" / "SR_ICR_final.ipynb",
            EXTRACTION / "notebooks" / "extract_manufacturing_footprint_and_costs.ipynb",
        ])
        for report in ("SR", "ICR"):
            if not list((EXTRACTION / "rawSP_reports").glob(f"*{report}*.xls*")):
                paths.append(EXTRACTION / "rawSP_reports" / f"*{report}*.xls[x]")
    if args.electricity:
        paths.extend([
            ROOT / "05_Joint_MILP/electricity_scenarios/Annex_M_assumptions_growth_price.ods",
            ROOT / "02_LCA/Electricity" / "input_data" / "fes2025_es1_v006.csv",
            ROOT / "05_Joint_MILP/electricity_scenarios/polymer_value_scenarios.csv",
            ROOT / "02_LCA/Electricity" / "inputs" / "technology_mapping.csv",
        ])
    return paths


def preflight(args: argparse.Namespace) -> list[str]:
    missing = [str(path.relative_to(ROOT)) for path in required_inputs(args) if not path.exists()]
    modules = ["numpy", "pandas", "scipy", "openpyxl", "pyomo", "bw2data", "bw2calc", "bw2io"]
    if not args.skip_extraction:
        modules.extend(["nbformat", "nbclient", "ipykernel", "xlrd"])
    for module in modules:
        if importlib.util.find_spec(module) is None:
            missing.append(f"Python package {module} (install requirements.txt)")
    if not args.skip_supply_chain and importlib.util.find_spec("highspy") is None:
        missing.append("Python package highspy (supply-chain HiGHS solver; install requirements.txt)")
    return missing


def run_command(name: str, command: list[str], cwd: Path, log_dir: Path, env: dict[str, str]) -> None:
    log_path = log_dir / f"{name}.log"
    print(f"\n▶ {name}: {' '.join(command)}", flush=True)
    with log_path.open("w", encoding="utf-8") as log:
        process = subprocess.Popen(
            command, cwd=cwd, env=env, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True, bufsize=1,
        )
        assert process.stdout is not None
        try:
            for line in process.stdout:
                log.write(line)
                log.flush()
                print(f"[{name}] {line}", end="", flush=True)
            status = process.wait()
        except BaseException:
            process.terminate()
            process.wait()
            raise
    if status != 0:
        raise RuntimeError(f"{name} failed with exit code {status}; see {log_path}")
    print(f"✓ {name}", flush=True)


def run_notebook(name: str, notebook: Path, log_dir: Path) -> None:
    try:
        import nbformat
        from nbclient import NotebookClient
    except ImportError as exc:
        raise RuntimeError("Notebook execution needs nbformat, nbclient, ipykernel, and xlrd; install requirements.txt") from exc

    log_path = log_dir / f"{name}.log"
    print(f"\n▶ {name}: {notebook.relative_to(ROOT)}", flush=True)
    with log_path.open("w", encoding="utf-8") as log:
        nb = nbformat.read(notebook, as_version=4)
        client = NotebookClient(
            nb, timeout=None, kernel_name="python3",
            resources={"metadata": {"path": str(EXTRACTION / "notebooks")}},
        )
        try:
            client.execute()
        finally:
            for index, cell in enumerate(nb.cells):
                for output in cell.get("outputs", []):
                    value = output.get("text") or output.get("data", {}).get("text/plain")
                    if value:
                        log.write(f"[cell {index}] {value}\n")
    print(f"✓ {name} (output: {log_path})", flush=True)


def require_output(path: Path, stage: str) -> None:
    if not path.is_file():
        raise RuntimeError(f"{stage} completed without its expected output: {path}")


def verify_curated_superpro_master(extracted: Path, log_dir: Path) -> None:
    """Stop if a fresh SuperPro extraction no longer matches the curated LCA input."""
    import pandas as pd

    curated_path = PROCESSED / "SP_master_dataset.xlsx"
    extracted_frame = pd.read_excel(extracted, sheet_name="final_output_inventory")
    curated = pd.read_excel(curated_path, sheet_name="Superpro_SR_ICR_processed")
    if curated.inventory_id.duplicated().any() or extracted_frame.inventory_id.duplicated().any():
        raise ValueError("SuperPro inventory IDs are not unique")
    ids = set(curated.inventory_id.astype(str))
    fresh_ids = set(extracted_frame.inventory_id.astype(str))
    missing = sorted(ids - fresh_ids)
    extras = extracted_frame.loc[~extracted_frame.inventory_id.astype(str).isin(ids)]
    unexpected = extras.loc[extras.include_in_is_inventory.ne("no_reconciliation_only")]
    if missing or not unexpected.empty or not set(curated.columns).issubset(extracted_frame.columns):
        raise ValueError("Curated SuperPro master does not match fresh extraction inventory IDs/columns")
    lhs = curated.set_index("inventory_id").sort_index()
    rhs = extracted_frame.set_index("inventory_id").loc[lhs.index, lhs.columns]
    differences = []
    for column in lhs.columns:
        for inventory_id in lhs.index:
            a, b = lhs.at[inventory_id, column], rhs.at[inventory_id, column]
            if pd.isna(a) and pd.isna(b):
                continue
            if str(a).strip() == str(b).strip():
                continue
            try:
                if abs(float(a) - float(b)) <= 1e-9:
                    continue
            except (TypeError, ValueError):
                pass
            differences.append(f"{inventory_id}:{column}: curated={a!r}; extracted={b!r}")
    report = (f"Curated rows: {len(lhs)}\nFresh rows: {len(extracted_frame)}\n"
              f"Excluded reconciliation-only rows: {len(extras)}\nDifferences: {len(differences)}\n"
              + "\n".join(differences[:30]) + "\n")
    (log_dir / "superpro_master_comparison.txt").write_text(report, encoding="utf-8")
    print(report, end="", flush=True)
    if differences:
        raise ValueError("Curated SP_master_dataset.xlsx differs from fresh extraction; see superpro_master_comparison.txt")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="Show the plan and missing prerequisites without running")
    parser.add_argument("--skip-extraction", action="store_true", help="Use the supplied processed manufacturing workbook")
    parser.add_argument("--skip-supply-chain", action="store_true", help="Use the supplied supply-chain CSV")
    parser.add_argument("--backend", choices=("gams", "scipy"), default="scipy", help="Downstream MILP solver backend")
    parser.add_argument("--quick", action="store_true", help="Use quick OAT and stochastic sample settings")
    parser.add_argument("--skip-electricity", action="store_false", dest="electricity", help="Omit the prospective electricity workflow")
    parser.add_argument("--with-electricity", action="store_true", dest="electricity", help=argparse.SUPPRESS)
    args = parser.parse_args()

    # The notebook kernelspec invokes `python`; make it resolve to this runner's interpreter.
    os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")

    date_tag = datetime.now().strftime("%Y%m%d")
    manufacturing = PROCESSED / (
        "manufacturing_footprint_inputs_and_costs_20260703.xlsx" if args.skip_extraction
        else f"manufacturing_footprint_inputs_and_costs_{date_tag}.xlsx"
    )
    supply = SUPPLY_SUPPLIED if args.skip_supply_chain else SUPPLY_OUTPUT
    print("Run order: extraction → (LCA validation + LCA ∥ supply chain) → central MILP → routing → Pareto")
    if args.electricity:
        print("           → electricity → OAT → Sobol-QMC uncertainty → scenarios → figure data")
    else:
        print("           → OAT → Sobol-QMC uncertainty → scenarios → figure data")
    print(f"Manufacturing input: {manufacturing.relative_to(ROOT)}")
    print(f"MILP supply-chain input: {supply.relative_to(ROOT)}")
    if not args.skip_supply_chain:
        print(f"Reference allocation for validation: {SUPPLY_SUPPLIED.relative_to(ROOT)}")
    missing = preflight(args)
    if missing:
        print("\nMissing prerequisites:")
        for item in missing:
            print(f"  - {item}")
    if args.dry_run:
        return 0 if not missing else 2
    if missing:
        return 2

    log_dir = ROOT / "06_Archive/Run_Logs" / datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_dir.mkdir(parents=True, exist_ok=False)
    print(f"Logs: {log_dir}")
    env = os.environ.copy()
    env["IS_MILP_BACKEND"] = args.backend
    env["IS_SUPPLY_CHAIN_FILE"] = str(supply)
    env["IS_MAIN_RESULT_DIR"] = str(ROOT / "03_Sequential_Modelling/Industrial_Symbiosis/results/ecosystem_master_20261015")
    env["IS_ROUTING_OUTPUT_DIR"] = str(ROOT / "03_Sequential_Modelling/Industrial_Symbiosis/results/ecosystem_routing_20261015")
    env["IS_SCENARIO_RUN_TAG"] = "20260729"
    py = sys.executable

    def command(name: str, relative_script: str, *extra: str) -> None:
        run_command(name, [py, str(ROOT / relative_script), *extra], ROOT, log_dir, env)

    try:
        if not args.skip_extraction:
            for name, filename in (
                ("extract_sr_icr", "SR_ICR_final.ipynb"),
                ("extract_manufacturing", "extract_manufacturing_footprint_and_costs.ipynb"),
            ):
                run_notebook(name, EXTRACTION / "notebooks" / filename, log_dir)
            require_output(manufacturing, "manufacturing extraction")
            extracted_inventory = PROCESSED / f"superpro_output_inventory_master_{date_tag}.xlsx"
            require_output(extracted_inventory, "SuperPro extraction")
            verify_curated_superpro_master(extracted_inventory, log_dir)

        lca_args = (
            "--superpro-workbook", str(PROCESSED / "SP_master_dataset.xlsx"),
            "--manufacturing-workbook", str(manufacturing),
        )

        def lca_work() -> None:
            command("lca_validate", "02_LCA/run_lca_pipeline.py", "--validate-inputs", *lca_args)
            command("lca", "02_LCA/run_lca_pipeline.py", *lca_args)
            require_output(LCA_OUTPUT, "LCA")

        def supply_work() -> None:
            if not args.skip_supply_chain:
                command("supply_chain", "03_Sequential_Modelling/Supply_Chain/mAb_SupplyChain_v1.py")
                require_output(SUPPLY_OUTPUT, "fresh supply-chain solve")
            require_output(SUPPLY_SUPPLIED, "canonical supply-chain allocation")

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(lca_work), pool.submit(supply_work)]
            errors = [str(exc) for future in futures if (exc := future.exception())]
        if errors:
            raise RuntimeError("Parallel stage failed:\n" + "\n".join(errors))

        if not args.skip_supply_chain:
            import pandas as pd
            def allocation(path: Path) -> dict[str, dict[str, int]]:
                frame = pd.read_csv(path).set_index("manufacturing_site")
                return {
                    str(site): {
                        "site_open": int(round(row["site_open"])),
                        "mab_batches_per_year": int(round(row["mab_batches_per_year"])),
                    }
                    for site, row in frame.iterrows()
                }
            canonical, fresh = allocation(SUPPLY_SUPPLIED), allocation(SUPPLY_OUTPUT)
            report = (f"Canonical downstream allocation: {canonical}\n"
                      f"Fresh supply-chain allocation: {fresh}\n"
                      f"Match: {canonical == fresh}\n")
            (log_dir / "supply_allocation_comparison.txt").write_text(report, encoding="utf-8")
            print(report, end="", flush=True)
            if canonical != fresh:
                raise RuntimeError(
                    "Fresh supply-chain allocation differs from the supplied canonical allocation; "
                    "see supply_allocation_comparison.txt. The central MILP was not started."
                )

        command("milp_central", "03_Sequential_Modelling/Industrial_Symbiosis/code/run_master_MILP.py")
        require_output(ROOT / "03_Sequential_Modelling/Industrial_Symbiosis/results/ecosystem_master_20261015/case_summary.csv", "central MILP")
        command("milp_routing", "03_Sequential_Modelling/Industrial_Symbiosis/code/routing_comparison.py")
        command("milp_pareto", "03_Sequential_Modelling/Industrial_Symbiosis/code/run_epsilon_constraint_pareto.py")

        if args.electricity:
            for name, script, extra in (
                ("electricity_grid_lca", "grid_lca.py", ("--project-root", str(ROOT))),
                ("electricity_transition", "run_transition.py", ()),
                ("electricity_refinement", "run_publication_refinement.py", ()),
                ("electricity_roadmap", "run_transition_roadmap.py", ()),
                ("electricity_extend_policy", "extend_central_to_2050.py", (
                    "--module", str(ROOT / "02_LCA/Electricity"), "--output", str(ROOT / "02_LCA/Electricity/outputs"), "--force",
                )),
                ("electricity_extend_private", "extend_central_to_2050.py", (
                    "--module", str(ROOT / "02_LCA/Electricity"), "--output", str(ROOT / "02_LCA/Electricity/outputs"),
                    "--objective", "cost", "--force",
                )),
                ("electricity_export_efw", "export_efw_2050.py", (
                    "--module", str(ROOT / "02_LCA/Electricity"), "--output", str(ROOT / "02_LCA/Electricity/outputs"),
                )),
                ("electricity_validate_results", "validate_results.py", ()),
                ("electricity_validate_roadmap", "validate_roadmap.py", ()),
            ):
                command(name, f"02_LCA/Electricity/code/{script}", *extra)

        quick = ("--quick",) if args.quick else ()
        command("milp_oat", "03_Sequential_Modelling/Industrial_Symbiosis/code/run_oat_decision_boundaries.py", "--backend", args.backend, *quick)
        command("milp_sobol_qmc", "03_Sequential_Modelling/Industrial_Symbiosis/code/run_stochastic_optimisation.py", "--backend", args.backend, *quick)
        command("milp_scenarios", "03_Sequential_Modelling/Industrial_Symbiosis/code/run_scenario_MILP.py")
        command("milp_figure_data", "03_Sequential_Modelling/Industrial_Symbiosis/code/export_figure_data.py")
    except (Exception, KeyboardInterrupt) as exc:
        print(f"\nRun stopped: {exc}\nLogs: {log_dir}", file=sys.stderr)
        return 1

    print(f"\nAll selected stages completed. Logs: {log_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
