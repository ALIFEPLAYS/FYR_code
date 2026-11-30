"""Run the Change in Biosphere Integrity worksheet from the shared full-demand model."""
from pathlib import Path
import sys


if __name__ == "__main__":
    sheet = Path(__file__).resolve().parent
    sys.path.insert(0, str(sheet.parent / "BAU"))
    from run_analysis import run_sheet

    run_sheet(sheet.name)
