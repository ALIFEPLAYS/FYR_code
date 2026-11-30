"""Compatibility shim: Alfie renamed hh.py to LLDPE-example.py upstream, but PB_LCIA.py still
does ``from hh import ...``. A hyphenated file name cannot be imported, so this loads it by path
and re-exports its contents. It keeps PB_LCIA.py and LLDPE-example.py byte-identical to
ALIFEPLAYS/FYR_code origin/main 8ee8be5. Delete this file if upstream fixes the import.
"""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "lldpe_example", Path(__file__).resolve().with_name("LLDPE-example.py"))
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
globals().update({k: v for k, v in vars(_module).items() if not k.startswith("__")})
