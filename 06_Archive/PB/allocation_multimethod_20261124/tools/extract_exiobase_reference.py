"""Extract the EXIOBASE 3.9.6 (2022, ixi) quantities used by the allocation review.

Run from the repository root (needs the local, unmodified EXIOBASE download):

    .venv/bin/python -B 07_PB/tools/extract_exiobase_reference.py \
        --exiobase /Users/a/Downloads/IOT_2022_ixi

Writes ``07_PB/data/exiobase_reference_2022.json``. The JSON is committed so that
``allocation_review.py`` and its tests run without the 1.3 GB EXIOBASE files. Each
input file is fingerprinted with SHA256 so a different download is detected.

What is extracted, and why:

* Gross output ``x`` and direct GVA ``V`` (the six components used by PBAESA) of the
  sectors in ``SECTORS``. Output is the denominator of the turnover/output share.
* The type-I GVA multiplier of GB Chemicals nec, m = (v L)_j / v_j, computed exactly as in
  PBAESA ``calculate_total_GVA_per_sector``. Hartmann's *total GVA* of the sector is
  m * V_j = (v L)_j * x_j. If (v L)_j = 1, total GVA equals gross output, which proves that
  the output (turnover) share is the matched disaggregation key for the total-GVA factor.
* Final consumption expenditure (households, NPISH, government) on GB Chemicals nec
  products, and total UK FCE, used by the product-level consumption-share sensitivity.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "exiobase_reference_2022.json"
GVA_COMPONENTS = [  # identical to vendor/pbaesa/pbaesa/allocation.py
    "Other net taxes on production",
    "Compensation of employees; wages, salaries, & employers' social contributions: Low-skilled",
    "Compensation of employees; wages, salaries, & employers' social contributions: Medium-skilled",
    "Compensation of employees; wages, salaries, & employers' social contributions: High-skilled",
    "Operating surplus: Consumption of fixed capital",
    "Operating surplus: Remaining net operating surplus",
]
FCE_PREFIX = "Final consumption expenditure"
TARGET = ("GB", "Chemicals nec")
SECTORS = [  # sector-classification sensitivity; first entry is the retained sector
    ("GB", "Chemicals nec"),
    ("GB", "Plastics, basic"),
    ("GB", "Manufacture of rubber and plastic products (25)"),
    ("GB", "Research and development (73)"),
    ("GB", "Health and social work (85)"),
    ("DE", "Chemicals nec"),
    ("FR", "Chemicals nec"),
    ("IE", "Chemicals nec"),
    ("US", "Chemicals nec"),
]


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--exiobase", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    d = args.exiobase
    files = {name: d / name for name in ("x.txt", "A.txt", "Y.txt", "factor_inputs/F.txt", "metadata.json")}
    for path in files.values():
        if not path.is_file():
            raise FileNotFoundError(path)

    x = pd.read_csv(files["x.txt"], sep="\t", index_col=[0, 1]).iloc[:, 0]
    F = pd.read_csv(files["factor_inputs/F.txt"], sep="\t", index_col=0, header=[0, 1])
    V = F.loc[GVA_COMPONENTS].sum(axis=0)
    if list(V.index) != list(x.index):
        raise ValueError("F and x sector order differ")
    Y = pd.read_csv(files["Y.txt"], sep="\t", index_col=[0, 1], header=[0, 1])
    A = pd.read_csv(files["A.txt"], sep="\t", index_col=[0, 1], header=[0, 1])
    if list(A.index) != list(x.index) or list(A.columns) != list(x.index):
        raise ValueError("A and x sector order differ")

    xv = x.to_numpy(dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.nan_to_num(V.to_numpy(dtype=float) / xv, nan=0.0, posinf=0.0, neginf=0.0)
    j = list(x.index).index(TARGET)
    unit = np.zeros(len(xv))
    unit[j] = 1.0
    leontief_column = np.linalg.solve(np.eye(len(xv)) - A.to_numpy(dtype=float), unit)
    vl = float(v @ leontief_column)
    multiplier = vl / v[j]

    fce_cols = [c for c in Y.columns if c[1].startswith(FCE_PREFIX)]
    if len(fce_cols) != 3 * Y.columns.get_level_values(0).nunique():
        raise ValueError("Expected three FCE columns per region")
    uk_cols = [c for c in fce_cols if c[0] == "GB"]

    sectors = []
    for key in SECTORS:
        sectors.append(dict(region=key[0], sector=key[1], gross_output=float(x.loc[key]),
                            direct_gva=float(V.loc[key])))

    record = dict(
        description="EXIOBASE quantities for the PB allocation review; units million EUR, current 2022 prices (basic prices).",
        exiobase=json.loads(files["metadata.json"].read_text()),
        source_sha256={k: sha256(p) for k, p in files.items()},
        unit="M.EUR",
        gva_components=GVA_COMPONENTS,
        target=dict(
            region=TARGET[0], sector=TARGET[1],
            gross_output=float(xv[j]),
            direct_gva=float(V.iloc[j]),
            gva_per_output=float(v[j]),
            value_added_multiplier_vL=vl,
            type_I_gva_multiplier=float(multiplier),
            total_gva_before_regional_split=float(multiplier * V.iloc[j]),
            fce_on_products_all_regions=float(Y.loc[TARGET, fce_cols].sum()),
            fce_on_products_by_UK=float(Y.loc[TARGET, uk_cols].sum()),
            all_final_demand_on_products=float(Y.loc[TARGET].sum()),
        ),
        uk_total_fce=float(Y[uk_cols].sum().sum()),
        sectors=sectors,
    )
    args.output.write_text(json.dumps(record, indent=1) + "\n")
    print(f"wrote {args.output}; (vL)_j = {vl:.10f}; total GVA {record['target']['total_gva_before_regional_split']:.2f} vs output {xv[j]:.2f}")


if __name__ == "__main__":
    main()
