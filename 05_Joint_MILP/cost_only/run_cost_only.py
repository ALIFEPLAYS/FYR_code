"""Launch the cost-only joint model (testjoint_PB.py), which defines its own project input paths."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_model_module():
    spec = importlib.util.spec_from_file_location('alfie_joint_cost', HERE / 'testjoint_PB.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


if __name__ == '__main__':
    load_model_module().main()
