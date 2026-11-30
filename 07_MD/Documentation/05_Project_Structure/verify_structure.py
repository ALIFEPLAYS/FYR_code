"""Read-only path/import checks. Never runs an LCA or optimisation."""
from __future__ import annotations

import ast
import hashlib
import importlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    sys.path.insert(0, str(ROOT))
    # PB entry points historically use sibling imports (core, network).
    sys.path.insert(0, str(ROOT / "07_PB"))
    mapping = json.loads((Path(__file__).parent / "folder_map.json").read_text())
    aliases = dict(mapping["legacy_to_numbered"])
    aliases.update({
        "outputs": "07_PB/exports",
        "07_PB/inspect_snapshot.py": "07_PB/tools/inspect_snapshot.py",
        "07_PB/inspect_improvement.py": "07_PB/tools/inspect_improvement.py",
    })
    for old, new in aliases.items():
        assert (ROOT / old).is_symlink(), f"Missing compatibility link: {old}"
        assert (ROOT / old).resolve() == (ROOT / new).resolve(), (old, new)
        assert (ROOT / new).exists(), f"Missing canonical target: {new}"

    parsed = []
    for module in sorted(ROOT.iterdir()):
        if not module.name[:2].isdigit() or module.name == "11_Collaboration":
            continue
        for path in sorted(module.rglob("*.py")):
            if path.is_symlink() or any(x in path.parts for x in ("vendor", ".runtime")):
                continue
            ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            parsed.append(str(path.relative_to(ROOT)))
    for path in (ROOT / "run_all.py",):
        ast.parse(path.read_text(), filename=str(path))
        parsed.append(str(path.relative_to(ROOT)))

    imports = [
        "LCA.lca_pipeline.config", "LCA.lca_pipeline.input_data",
        "mAb_SupplyChain_model.mAb_SupplyChain_v1",
        "MILP.code.run_master_MILP", "Joint_MILP.run_joint_milp",
        "PB.core", "PB.network", "PB.improvements",
    ]
    for name in imports:
        importlib.import_module(name)

    from LCA.lca_pipeline.config import load_settings, resolve_project_path
    settings = load_settings(ROOT / "02_LCA")
    workbook_paths = {}
    for key in ("superpro_workbook", "manufacturing_workbook"):
        path = resolve_project_path(ROOT / "02_LCA", settings["inputs"][key])
        assert path.is_file(), path
        workbook_paths[key] = str(path.relative_to(ROOT))

    # Compare JSON content against HEAD after removing the two path-only edits.
    original = json.loads(subprocess.check_output(
        ["git", "show", "HEAD:08_Parameters/lca_parameters.json"], cwd=ROOT, text=True))
    current = json.loads((ROOT / "08_Parameters/lca_parameters.json").read_text())
    for key in workbook_paths:
        current["inputs"][key] = original["inputs"][key]
    assert current == original, "Unexpected scientific parameter edit"

    # All important moved artifacts remain identical. Only these five Python
    # helpers were edited to resolve their repository root after moving.
    edited = {
        "07_PB/tools/inspect_snapshot.py", "07_PB/tools/inspect_improvement.py",
        "07_PB/exports/pb_comparison_20261116/prepare_data.py",
        "07_PB/exports/pb_comparison_20261116/validate.py",
        "07_PB/exports/fyr_economic_allocation_20261116/verify_saved.py",
    }
    cleanup = json.loads((Path(__file__).parent / "cleanup_20261119.json").read_text())
    unchanged = []
    for move in cleanup["moves"]:
        for name, expected in move["hashes"].items():
            path = ROOT / move["to"]
            if name != ".":
                path /= name
            relative = str(path.relative_to(ROOT))
            if relative in edited:
                continue
            assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, relative
            unchanged.append(relative)
    protected_models = [
        "03_mAb_Supply_Chain/mAb_SupplyChain_v1.py",
        "04_Industrial_Symbiosis_MILP/code/run_master_MILP.py",
        "05_Joint_MILP/run_joint_milp.py",
    ]
    for name in protected_models:
        original_bytes = subprocess.check_output(["git", "show", f"HEAD:{name}"], cwd=ROOT)
        assert original_bytes == (ROOT / name).read_bytes(), f"Model changed: {name}"

    report = {
        "date": "2026-11-19", "compatibility_links_checked": len(aliases),
        "python_files_parsed": len(parsed), "imports_checked": imports,
        "default_input_paths": workbook_paths,
        "scientific_parameters_unchanged_except_input_paths": True,
        "moved_artifacts_hash_preserved": len(unchanged),
        "helpers_updated_for_new_locations": sorted(edited),
        "model_sources_identical_to_HEAD": protected_models,
        "full_lca_or_milp_executed": False,
    }
    target = Path(__file__).parent / "verification_20261119.json"
    target.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
