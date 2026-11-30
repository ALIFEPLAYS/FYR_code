"""Read the two supplied official pathways without changing the core model."""

from __future__ import annotations

import math
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pandas as pd

YEARS = tuple(range(2026, 2041))
_TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
_OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"


def _ods_rows(path: Path, sheet_name: str):
    """Read values and repeated cells from a small ODS sheet using the standard library."""
    with zipfile.ZipFile(path) as archive:
        root = ET.fromstring(archive.read("content.xml"))
    sheets = [
        table for table in root.iter(f"{{{_TABLE}}}table")
        if table.get(f"{{{_TABLE}}}name") == sheet_name
    ]
    if len(sheets) != 1:
        raise ValueError(f"Expected one ODS sheet {sheet_name!r}; found {len(sheets)}")
    for row in sheets[0].findall(f"{{{_TABLE}}}table-row"):
        values = []
        for cell in row:
            if cell.tag not in (f"{{{_TABLE}}}table-cell", f"{{{_TABLE}}}covered-table-cell"):
                continue
            value = cell.get(f"{{{_OFFICE}}}value")
            if value is None:
                value = "".join(cell.itertext()).strip()
            repeat = int(cell.get(f"{{{_TABLE}}}number-columns-repeated", "1"))
            values.extend([value] * min(repeat, 100))
        yield values


def desnz_wholesale(path: Path) -> pd.DataFrame:
    rows = list(_ods_rows(path, "Reference"))
    headers = next(row for row in rows if row[:5] == ["metric", "coverage", "fuel", "units", "note"])
    candidates = [
        row for row in rows
        if len(row) >= len(headers)
        and row[0] == "Price - Wholesale"
        and row[2] == "Electricity (volume weighted)"
        and row[3] == "p/kWh (2024 prices)"
    ]
    if len(candidates) != 1:
        raise ValueError(f"Expected one DESNZ Reference volume-weighted electricity row; found {len(candidates)}")
    price = dict(zip(headers, candidates[0]))
    deflator_rows = [row for row in rows if row and row[0] == "GDP deflator" and row[3] == "Annual growth"]
    if len(deflator_rows) != 1:
        raise ValueError("DESNZ Reference GDP deflator annual-growth row is missing or ambiguous")
    deflator = dict(zip(headers, deflator_rows[0]))
    # Annex M wholesale prices are constant 2024 pounds; all model money is held
    # in constant 2026 pounds. This one-time conversion is not an annual escalation.
    multiplier = (1 + float(deflator["2025"])) * (1 + float(deflator["2026"]))
    if multiplier <= 0 or not math.isfinite(multiplier):
        raise ValueError("Invalid 2024-to-2026 GDP-deflator conversion")
    result = pd.DataFrame({
        "year": YEARS,
        "wholesale_gbp2024_per_mwh": [float(price[str(y)]) * 10 for y in YEARS],
    })
    result["wholesale_gbp2026_per_mwh"] = result["wholesale_gbp2024_per_mwh"] * multiplier
    result["price_base_multiplier_2024_to_2026"] = multiplier
    return result


def neso_generation(path: Path, pathway: str) -> pd.DataFrame:
    frame = pd.read_csv(path)
    required = {"Connection", "Pathway", "Variable", "Type", "SubType", *(str(y) for y in YEARS)}
    missing = required - set(frame)
    if missing:
        raise ValueError(f"NESO ES1 missing columns: {sorted(missing)}")
    if pathway not in set(frame["Pathway"].dropna()):
        raise ValueError(f"NESO ES1 pathway {pathway!r} not present")
    generation = frame.loc[frame["Variable"].eq("Generation (TWh)") & frame["Pathway"].eq(pathway)].copy()
    # Storage discharge is secondary electricity; including it alongside the
    # primary generator that charged it would double count generation.
    generation = generation.loc[~generation["Type"].isin(["Battery", "Long Duration Energy Storage", "Interconnectors"])]
    long = generation.melt(
        id_vars=["Connection", "Type", "SubType"],
        value_vars=[str(y) for y in YEARS],
        var_name="year", value_name="generation_twh",
    )
    long["year"] = long["year"].astype(int)
    long["generation_twh"] = pd.to_numeric(long["generation_twh"], errors="raise")
    if long["generation_twh"].isna().any() or (long["generation_twh"] < 0).any():
        raise ValueError("NESO primary-generation pathway contains missing or negative TWh")
    totals = long.groupby("year")["generation_twh"].transform("sum")
    if (totals <= 0).any():
        raise ValueError("NESO primary-generation total is zero")
    long["share"] = long["generation_twh"] / totals
    return long
