"""Alternative PB allocation principles for the mAb network (19 November 2026).

Two steps, both run from the repository root:

1. Extract (needs the local EXIOBASE 3.9.6 2022 ixi files; ~10 s):

       .venv/bin/python -B 07_PB/tools/alternative_allocations.py extract --exiobase /Users/a/Downloads/IOT_2022_ixi

   Writes ``07_PB/data/exiobase_alternatives_2022.json``: the regional terms of the Hartmann
   total-GVA and total-FCE factors for GB Chemicals nec, population / ability-to-pay /
   grandfathering weights, and an all-sector reproduction test of the published factors.

2. Calculate (no EXIOBASE needed):

       .venv/bin/python -B 07_PB/tools/alternative_allocations.py

   Writes ``07_PB/results_allocation_review/alternatives/``.

Key finding encoded here. Hartmann et al. (2026) Eq. 7 defines total GVA with the type-I GVA
multiplier m_j = (v L)_j / v_j. In PBAESA ``calculate_total_GVA_per_sector`` the line
``np.divide(V, total_output_array)`` divides a 1-D (n,) array by an (n, 1) array, broadcasting to
an n x n matrix; ``.iloc[:, 0]`` then uses V_0/x_i instead of V_i/x_i. The multiplier actually
computed is x_j * sum_i(L_ij / x_i). The extract step shows that this reproduces every published
total-GVA factor, whereas Eq. 7 does not. Separately, ``calculate_total_FCE_allocation_factor``
scales row j of S_marginal by FR_j although its comment states the share is "based on the overall
final demand for sector i"; the reinterpretation sum_i S_marg[j, i] FR[i, r] is reported as a
lower-confidence correction.
"""
import argparse
import ast
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
DATA = ROOT / "data/exiobase_alternatives_2022.json"
OUTPUT = ROOT / "results_allocation_review/alternatives"
TARGET = ("GB", "Chemicals nec")
# AR5 GWP100 without climate-carbon feedback (as in EXIOBASE's own GHG characterisation).
GWP = {"CO2": 1.0, "CH4": 28.0, "N2O": 265.0, "SF6": 23500.0}
# Bounds on the network's direct GVA when output is valued at production cost (no operating
# surplus). SuperPro ICR 'SUMMARY PER COST ITEM', USD2019/year for one 121-batch plant.
SUPERPRO_PLANT = dict(labour=6_064_825, lab_qc_qa=1_516_206, facility=27_666_688, batches=121)

_spec = importlib.util.spec_from_file_location("allocation_review", ROOT / "tools/allocation_review.py")
review = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(review)


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def population_weights():
    """GB etc. 2022 population shares exactly as hard-coded in vendor PBAESA."""
    src = (ROOT / "vendor/pbaesa/pbaesa/allocation.py").read_text()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "get_population_weights")
    return ast.literal_eval(next(n for n in ast.walk(fn) if isinstance(n, ast.Dict)))


def ghg_kg_co2e(frame):
    """Sum AR5 GWP100-weighted greenhouse-gas rows of an EXIOBASE air-emission F or F_Y table."""
    total = 0
    for name in frame.index:
        gas = name.split(" - ")[0]
        if gas in ("HFC", "PFC"):  # already kg CO2-eq
            total = total + frame.loc[name]
        elif gas in GWP and "biogenic" not in name:
            total = total + GWP[gas] * frame.loc[name]
    return total


# --------------------------------------------------------------------------- extraction
def extract(exio_dir, output=DATA):
    import numpy as np
    import pandas as pd

    d = Path(exio_dir)
    files = {k: d / k for k in ("x.txt", "A.txt", "Y.txt", "factor_inputs/F.txt",
                                "air_emissions/F.txt", "air_emissions/F_Y.txt", "metadata.json")}
    x = pd.read_csv(files["x.txt"], sep="\t", index_col=[0, 1]).iloc[:, 0]
    F = pd.read_csv(files["factor_inputs/F.txt"], sep="\t", index_col=0, header=[0, 1])
    comps = ["Other net taxes on production"] + [c for c in F.index if c.startswith("Compensation")] + \
            ["Operating surplus: Consumption of fixed capital", "Operating surplus: Remaining net operating surplus"]
    V = F.loc[comps].sum(axis=0)
    A = pd.read_csv(files["A.txt"], sep="\t", index_col=[0, 1], header=[0, 1])
    Y = pd.read_csv(files["Y.txt"], sep="\t", index_col=[0, 1], header=[0, 1])
    for frame in (V, A):
        if list(frame.index if frame is V else frame.columns) != list(x.index):
            raise ValueError("sector order mismatch")
    regions = sorted(x.index.get_level_values(0).unique())
    pop = pd.Series(population_weights()).reindex(regions)
    if pop.isna().any():
        raise ValueError("population weight missing for a region")
    gva_r = V.groupby(level=0).sum().reindex(regions)

    n = len(x)
    xv, Vv = x.to_numpy(float), V.to_numpy(float)
    pos = xv > 0
    v = np.where(pos, Vv / np.where(pos, xv, 1), 0.0)
    invx = np.where(pos, 1 / np.where(pos, xv, 1), 0.0)
    L = np.linalg.inv(np.eye(n) - A.to_numpy(float))

    # --- total GVA: published (implemented) vs Eq. 7 for every sector ---------------------
    # PBAESA Eq. 8-9: shares of total inputs (intermediate inputs + own-region GVA) by region of origin
    alpha = A.groupby(level=0).sum().reindex(regions).to_numpy(float)       # regions x sectors
    reg_of = np.array([regions.index(r) for r in x.index.get_level_values(0)])
    alpha[reg_of, np.arange(n)] += v                      # own-region primary inputs
    col = alpha.sum(axis=0)
    alpha = np.divide(alpha, col, out=np.zeros_like(alpha), where=col > 0)
    m_eq7 = np.where(v > 0, (v @ L) / np.where(v > 0, v, 1), 0.0)
    m_impl = xv * (invx @ L)
    if not np.all(np.isfinite(m_impl)):
        raise ValueError("non-finite implemented multiplier")
    popw = pop.to_numpy(float) / gva_r.to_numpy(float)    # pop_r / GVA_r
    af_tgva_impl = (alpha * popw[:, None]).sum(axis=0) * m_impl * Vv
    af_tgva_eq7 = (alpha * popw[:, None]).sum(axis=0) * m_eq7 * Vv

    # --- total FCE: implemented (FR_j) vs comment-consistent (FR_i) ----------------------
    fce_cols = [c for c in Y.columns if c[1].startswith("Final consumption expenditure")]
    fce = Y[fce_cols].T.groupby(level=0).sum().T[regions]
    FR = (fce / fce.sum()).to_numpy(float)
    cs = L.sum(axis=0)
    Ld = np.diag(L).copy()
    f = (cs - Ld) / Ld
    rowsum = 1.0 + ((L * (1 + f)[:, None]) / cs[None, :]).sum(axis=1)
    tfce_impl_r = FR * rowsum[:, None]
    tfce_alt_r = FR + (1 + f)[:, None] * (L @ (FR / cs[:, None]))
    af_tfce_impl = tfce_impl_r @ pop.to_numpy(float)

    af = pd.read_excel(ROOT / "data/Allocation Factors_2022.xlsx")
    af.columns = ["region", "sector", "dFCE", "tFCE", "dGVA", "tGVA"]
    af = af.set_index(["region", "sector"]).reindex(x.index)
    pub_tgva, pub_tfce = af["tGVA"].to_numpy(float), af["tFCE"].to_numpy(float)

    def max_rel(model, published):
        mask = published > 0
        return float(np.max(np.abs(model[mask] / published[mask] - 1)))

    def worst(model, published, k=5):
        mask = np.where(published > 0)[0]
        err = np.abs(model[mask] / published[mask] - 1)
        order = mask[np.argsort(-err)[:k]]
        return [dict(region=x.index[i][0], sector=x.index[i][1], published=float(published[i]),
                     model=float(model[i]), gross_output=float(xv[i])) for i in order]

    zero_dfce_with_output = int(np.sum((af["dFCE"].to_numpy() == 0) & (xv > 0)))
    zero_tfce_impl_but_alt_positive = int(np.sum((pub_tfce == 0) & (tfce_alt_r @ pop.to_numpy(float) > 1e-15)))

    # --- greenhouse-gas weights (production-based, industries + households) --------------
    air = pd.read_csv(files["air_emissions/F.txt"], sep="\t", index_col=0, header=[0, 1])
    air_y = pd.read_csv(files["air_emissions/F_Y.txt"], sep="\t", index_col=0, header=[0, 1])
    ghg_r = (ghg_kg_co2e(air).groupby(level=0).sum() + ghg_kg_co2e(air_y).groupby(level=0).sum()).reindex(regions)

    j = list(x.index).index(TARGET)
    record = dict(
        description="Regional terms of the Hartmann total factors for GB Chemicals nec and alternative regional weights.",
        exiobase=json.loads(files["metadata.json"].read_text()),
        source_sha256={k: sha256(p) for k, p in files.items()},
        regions=regions,
        population_weight=pop.tolist(),
        gva_by_region_eur_m=gva_r.tolist(),
        ghg_by_region_kg_co2e_ar5=ghg_r.tolist(),
        target=dict(
            region=TARGET[0], sector=TARGET[1], gross_output=float(xv[j]), direct_gva=float(Vv[j]),
            alpha_by_region=alpha[:, j].tolist(),
            m_eq7=float(m_eq7[j]), m_implemented=float(m_impl[j]),
            tgva_published=float(pub_tgva[j]), tgva_implemented=float(af_tgva_impl[j]), tgva_eq7=float(af_tgva_eq7[j]),
            tfce_published=float(pub_tfce[j]),
            tfce_implemented_by_region=tfce_impl_r[j].tolist(),
            tfce_alternative_by_region=tfce_alt_r[j].tolist(),
        ),
        all_sector_checks=dict(
            tgva_implemented_vs_published_max_rel_error=max_rel(af_tgva_impl, pub_tgva),
            tgva_eq7_vs_published_max_rel_error=max_rel(af_tgva_eq7, pub_tgva),
            tgva_implemented_worst=worst(af_tgva_impl, pub_tgva),
            tgva_eq7_over_published_median=float(np.median(af_tgva_eq7[pub_tgva > 0] / pub_tgva[pub_tgva > 0])),
            tfce_implemented_vs_published_max_rel_error=max_rel(af_tfce_impl, pub_tfce),
            sectors_with_output_but_zero_direct_FCE=zero_dfce_with_output,
            sectors_zero_published_tFCE_but_positive_alternative=zero_tfce_impl_but_alt_positive,
            sum_tgva_published=float(np.nansum(pub_tgva)), sum_tgva_eq7=float(af_tgva_eq7.sum()),
            world_output_over_gva=float(xv.sum() / Vv.sum()),
            sum_tfce_published=float(np.nansum(pub_tfce)),
            sum_tfce_alternative=float((tfce_alt_r @ pop.to_numpy(float)).sum()),
        ),
    )
    Path(output).write_text(json.dumps(record, indent=1) + "\n")
    return record


# -------------------------------------------------------------------------- calculation
def weighted(terms, weights):
    return sum(t * w for t, w in zip(terms, weights))


def normalise(values):
    total = sum(values)
    return [v / total for v in values]


def build(data, base_methods, context):
    """Return alternative methods as dicts with per-category SOS fractions (None = not assessed)."""
    t = data["target"]
    pop = data["population_weight"]
    gva = data["gva_by_region_eur_m"]
    ghg = data["ghg_by_region_kg_co2e_ar5"]
    x_j = t["gross_output"]
    eq7_terms = [a * x_j / g for a, g in zip(t["alpha_by_region"], gva)]       # total GVA_j,r / GVA_r
    impl_terms = [a * t["m_implemented"] * t["direct_gva"] / g for a, g in zip(t["alpha_by_region"], gva)]
    atp = normalise([p * p / g for p, g in zip(pop, gva)])                     # Hjalsted Eq. 5 with alpha
    gf = normalise(ghg)                                                         # grandfathering (current share)
    cats = list(review.SOS)
    v_cost = context["values"]["superpro_unit_production_cost"]["eur_m"]
    v_price = context["values"]["inherited_selling_price"]["eur_m"]
    s_cost, s_price = v_cost / x_j, v_price / x_j
    factors = dict(
        tgva_published=weighted(impl_terms, pop), tgva_eq7=weighted(eq7_terms, pop),
        tfce_published=weighted(t["tfce_implemented_by_region"], pop),
        tfce_alternative=weighted(t["tfce_alternative_by_region"], pop),
        tgva_eq7_atp=weighted(eq7_terms, atp), tfce_alternative_atp=weighted(t["tfce_alternative_by_region"], atp),
        tgva_eq7_gf=weighted(eq7_terms, gf),
    )
    plant_scale = context["mass_kg"] / (4.65 * SUPERPRO_PLANT["batches"])       # 7.1157 plant-equivalents
    usd = lambda v: v * plant_scale * context["multiplier"] / 1e6               # USD2019/plant -> M EUR2022 network
    gva_low = usd(SUPERPRO_PLANT["labour"] + SUPERPRO_PLANT["lab_qc_qa"])
    gva_high = usd(SUPERPRO_PLANT["labour"] + SUPERPRO_PLANT["lab_qc_qa"] + SUPERPRO_PLANT["facility"])

    def m(mid, label, family, status, fraction, share, key, note, cats_assessed=None):
        assessed = cats_assessed or cats
        return dict(method_id=mid, label=label, family=family, status=status, network_share=share,
                    sos_fraction={c: (fraction if c in assessed else None) for c in cats},
                    economic_key=key, note=note)

    out = [
        m("A_published", "Current primary: published total GVA x output share (cost)", "baseline",
          "PUBLISHED FACTOR (implementation error)", factors["tgva_published"] * s_cost, s_cost, "output at cost",
          "Hartmann workbook value; reproduced exactly only with the broadcasting error."),
        m("A_eq7", "Corrected total GVA (paper Eq. 7) x output share (cost)", "factor correction",
          "RECOMMENDED PRIMARY (pending author confirmation)", factors["tgva_eq7"] * s_cost, s_cost, "output at cost",
          "Type-I GVA multiplier as defined in the paper; total GVA_j = (vL)_j x_j = gross output."),
        m("A_eq7_price200", "Corrected total GVA x output share ($200/g)", "factor correction",
          "CONDITIONAL (unsourced price)", factors["tgva_eq7"] * s_price, s_price, "output at $200/g", ""),
        m("B_alt", "Corrected total FCE (FR_i reading) x output share (cost)", "factor correction",
          "COMPANION, lower confidence", factors["tfce_alternative"] * s_cost, s_cost, "output at cost",
          "Weights downstream final demand of sector i, as the code comment and paper text describe."),
        m("GVA1_valuechain", "Network value-chain GVA key (bottom-up) x corrected total GVA", "network GVA",
          "EQUIVALENT TO A_eq7", factors["tgva_eq7"] * s_cost, s_cost, "value-chain GVA = output",
          "With (vL)=1 the network's direct + upstream GVA equals its output value, so the key is unchanged."),
        m("GVA2_direct_low", "Network direct-GVA share (low) x corrected total GVA", "network GVA",
          "INVALID (key/factor mismatch)", factors["tgva_eq7"] * gva_low / t["direct_gva"], gva_low / t["direct_gva"],
          f"direct GVA {gva_low:.0f} M EUR", "Assumes the network has the sector's multiplier 2.76; it does not."),
        m("GVA2_direct_high", "Network direct-GVA share (high) x corrected total GVA", "network GVA",
          "INVALID (key/factor mismatch)", factors["tgva_eq7"] * gva_high / t["direct_gva"], gva_high / t["direct_gva"],
          f"direct GVA {gva_high:.0f} M EUR", "As above."),
        m("AtP_gva", "Ability to pay (Hjalsted Eq. 5) x corrected total GVA x output share", "established principle",
          "SENSITIVITY (normative)", factors["tgva_eq7_atp"] * s_cost, s_cost, "output at cost",
          "Regions weighted by population x (world GDP/cap / regional GDP/cap), normalised."),
        m("AtP_fce", "Ability to pay x corrected total FCE x output share", "established principle",
          "SENSITIVITY (normative)", factors["tfce_alternative_atp"] * s_cost, s_cost, "output at cost", ""),
        m("GF_climate", "Grandfathering (current GHG shares) x corrected total GVA x output share", "established principle",
          "SENSITIVITY (normative; climate only)", factors["tgva_eq7_gf"] * s_cost, s_cost, "output at cost",
          "Regions weighted by current production-based GHG emissions (AR5 GWP100).", ["Climate Change"]),
    ]
    return out, factors, dict(gva_low=gva_low, gva_high=gva_high, plant_scale=plant_scale,
                              atp_weight_GB=atp[data["regions"].index("GB")],
                              gf_weight_GB=gf[data["regions"].index("GB")],
                              pop_weight_GB=pop[data["regions"].index("GB")],
                              atp_alpha=1 / sum(pp * pp * (sum(gva) / sum(pop)) / g for pp, g in zip(pop, gva)))


def rows_for(methods, impacts):
    rows = []
    for meth in methods:
        for cat, sos in review.SOS.items():
            frac = meth["sos_fraction"][cat]
            budget = None if frac is None else sos * frac
            pct = None if budget is None else review.utilisation(impacts[cat]["value"], budget)[1]
            rows.append(dict(method_id=meth["method_id"], status=meth["status"], category=cat,
                             unit=impacts[cat]["unit"], annual_impact=impacts[cat]["value"],
                             allocated_budget=budget, utilisation_percent=pct,
                             budget_exceeded=None if pct is None else ("YES" if pct > 100 else "no")))
    return rows


def epsilon_equivalents(methods, reference="A_eq7"):
    ref = next(m for m in methods if m["method_id"] == reference)["sos_fraction"]
    out = []
    for meth in methods:
        for cat in review.SOS:
            if meth["sos_fraction"][cat] is not None:
                out.append(dict(method_id=meth["method_id"], category=cat,
                                epsilon_on_reference_utilisation=meth["sos_fraction"][cat] / ref[cat]))
    return out


def validate(data, factors, base_af):
    checks = []
    c = data["all_sector_checks"]
    t = data["target"]

    def check(name, ok, detail):
        checks.append(dict(check=name, passed=bool(ok), detail=detail))

    check("published_tgva_reproduced_by_implementation", c["tgva_implemented_vs_published_max_rel_error"] < 1e-8,
          f"all sectors, max rel error {c['tgva_implemented_vs_published_max_rel_error']:.2e}")
    check("published_tgva_not_eq7", c["tgva_eq7_vs_published_max_rel_error"] > 0.1,
          f"Eq. 7 differs from published by up to {c['tgva_eq7_vs_published_max_rel_error']:.2f} (relative); "
          f"median Eq.7/published {c['tgva_eq7_over_published_median']:.3f}")
    check("published_tfce_reproduced_by_implementation", c["tfce_implemented_vs_published_max_rel_error"] < 1e-8,
          f"max rel error {c['tfce_implemented_vs_published_max_rel_error']:.2e}")
    check("target_factor_matches_workbook", math.isclose(factors["tgva_published"], base_af["total GVA"], rel_tol=1e-9)
          and math.isclose(factors["tfce_published"], base_af["total FCE"], rel_tol=1e-9),
          "regional reconstruction of GB Chemicals nec equals Allocation Factors_2022.xlsx")
    check("eq7_total_gva_equals_output", math.isclose(t["m_eq7"] * t["direct_gva"], t["gross_output"], rel_tol=1e-6),
          f"m_eq7 x GVA = {t['m_eq7'] * t['direct_gva']:.2f} vs output {t['gross_output']:.2f}")
    check("alpha_sums_to_one", math.isclose(sum(t["alpha_by_region"]), 1, rel_tol=1e-9), "input-origin shares")
    check("eq7_factor_sum_equals_output_to_gva", abs(c["sum_tgva_eq7"] / c["world_output_over_gva"] - 1) < 0.05,
          f"sum of Eq.7 factors {c['sum_tgva_eq7']:.3f} vs world output/GVA {c['world_output_over_gva']:.3f}")
    for name, w in (("population", data["population_weight"]),):
        check(f"{name}_weights_sum_to_one", abs(sum(w) - 1) < 1e-3, f"sum {sum(w):.6f}")
    failed = [x for x in checks if not x["passed"]]
    if failed:
        raise AssertionError("; ".join(f"{x['check']}: {x['detail']}" for x in failed))
    return checks


def export(output=OUTPUT, data_path=DATA):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    data = json.loads(Path(data_path).read_text())
    inputs = json.loads(review.INPUTS.read_text())
    exio = json.loads(review.EXIO.read_text())
    factors_wb, _ = review.load_factors([TARGET])
    base_methods, context = review.build_methods(inputs, exio, factors_wb)
    impacts = review.load_impacts()
    methods, factors, extra = build(data, base_methods, context)
    checks = validate(data, factors, factors_wb[TARGET])
    rows = rows_for(methods, impacts)
    review.write_csv(output / "alternative_methods.csv", [
        dict(method_id=m["method_id"], label=m["label"], family=m["family"], status=m["status"],
             network_share=m["network_share"], economic_key=m["economic_key"],
             sos_fraction_climate=m["sos_fraction"]["Climate Change"],
             sos_fraction_other=m["sos_fraction"]["Ocean Acidification"], note=m["note"]) for m in methods])
    review.write_csv(output / "alternative_utilisation_long.csv", rows)
    review.write_csv(output / "epsilon_equivalents.csv", epsilon_equivalents(methods))
    review.write_csv(output / "factor_corrections.csv", [
        dict(factor=k, value=v, relative_to_published_tgva=v / factors["tgva_published"]) for k, v in factors.items()])
    (output / "validation.json").write_text(json.dumps(dict(passed=True, checks=checks, extra=extra,
                                                            all_sector_checks=data["all_sector_checks"]), indent=1) + "\n")
    draw(output / "alternative_climate.svg", methods, rows)
    sources = [data_path, review.INPUTS, review.EXIO, review.FACTORS, review.IMPACTS, Path(__file__),
               ROOT / "tools/allocation_review.py"]
    produced = sorted(p for p in output.iterdir() if p.name != "provenance.json")
    (output / "provenance.json").write_text(json.dumps(dict(
        inputs={str(Path(p).resolve().relative_to(REPO)): sha256(p) for p in sources},
        outputs={p.name: sha256(p) for p in produced}), indent=1) + "\n")
    return methods, rows, checks, factors, extra


SHORT_LABELS = {
    "A_published": "Published total GVA, cost (previous primary)",
    "A_eq7": "Corrected total GVA (Eq. 7), cost",
    "A_eq7_price200": "Corrected total GVA (Eq. 7), $200/g",
    "B_alt": "Corrected total FCE, cost",
    "GVA2_direct_low": "Network direct-GVA key, low",
    "GVA2_direct_high": "Network direct-GVA key, high",
    "AtP_gva": "Ability to pay, total GVA, cost",
    "AtP_fce": "Ability to pay, total FCE, cost",
    "GF_climate": "Grandfathering (GHG), total GVA, cost",
}


def draw(path, methods, rows):
    """Horizontal bars of climate utilisation, linear scale from zero; 100% reference line."""
    keep = [m for m in methods if m["method_id"] not in ("GVA1_valuechain",)]
    pct = {r["method_id"]: r["utilisation_percent"] for r in rows if r["category"] == "Climate Change"}
    colour = {"baseline": ("#8a8984", "#9b9a95"), "factor correction": ("#2a78d6", "#3987e5"),
              "network GVA": ("#eb6834", "#d95926"), "established principle": ("#1baf7a", "#199e70")}
    left, right, top, bar_h, gap = 290, 800, 96, 22, 12
    width, height = 900, top + len(keep) * (bar_h + gap) + 70
    vmax = 200.0
    X = lambda v: left + min(v, vmax) / vmax * (right - left)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
         'font-family="Helvetica, Arial, sans-serif" role="img" aria-labelledby="t d">',
         "<style>.bg{fill:#fcfcfb}.t1{fill:#0b0b0b}.t2{fill:#52514e}.grid{stroke:#e4e3df}.ref{stroke:#0b0b0b}"
         + "".join(f".c{i}{{fill:{c[0]}}}" for i, c in enumerate(colour.values()))
         + "@media (prefers-color-scheme: dark){.bg{fill:#1a1a19}.t1{fill:#f0efec}.t2{fill:#c3c2b7}.grid{stroke:#34332f}.ref{stroke:#f0efec}"
         + "".join(f".c{i}{{fill:{c[1]}}}" for i, c in enumerate(colour.values())) + "}</style>",
         f'<rect class="bg" width="{width}" height="{height}"/>',
         '<title id="t">Climate utilisation under alternative allocation methods</title>',
         '<desc id="d">Bar length is climate budget utilisation in percent, cost-floor valuation unless stated. '
         'Values in alternative_utilisation_long.csv.</desc>',
         '<text class="t1" x="20" y="30" font-size="17" font-weight="600">Climate utilisation under alternative allocation methods</text>',
         '<text class="t2" x="20" y="50" font-size="12">Saved two-stage network, incomplete characterised subtotal; 100% = allocated budget. '
         'Bars capped at 200%.</text>']
    for i, (fam, _) in enumerate(colour.items()):
        lx = 20 + i * 215
        p.append(f'<rect class="c{i}" x="{lx}" y="64" width="12" height="12" rx="2"/>'
                 f'<text class="t1" x="{lx + 18}" y="74" font-size="12">{fam}</text>')
    axis_y = top + len(keep) * (bar_h + gap)
    for tick in (0, 50, 100, 150, 200):
        p.append(f'<line class="grid" x1="{X(tick):.1f}" y1="{top - 6}" x2="{X(tick):.1f}" y2="{axis_y}"/>'
                 f'<text class="t2" x="{X(tick):.1f}" y="{axis_y + 16}" font-size="11" text-anchor="middle">{tick}%</text>')
    fam_index = {f: i for i, f in enumerate(colour)}
    for k, meth in enumerate(keep):
        y = top + k * (bar_h + gap)
        v = pct[meth["method_id"]]
        label = SHORT_LABELS.get(meth["method_id"], meth["label"])
        p.append(f'<text class="t1" x="{left - 10}" y="{y + bar_h / 2 + 4:.1f}" font-size="11.5" text-anchor="end">{label}</text>')
        p.append(f'<g><title>{meth["label"]}: {v:.1f}% ({meth["status"]})</title>'
                 f'<rect class="c{fam_index[meth["family"]]}" x="{left}" y="{y}" width="{max(X(v) - left, 1):.1f}" height="{bar_h}" rx="4"/></g>')
        tag = f"{v:.1f}%" + (" ▸" if v > vmax else "")
        p.append(f'<text class="t1" x="{min(X(v), right - 40) + 6:.1f}" y="{y + bar_h / 2 + 4:.1f}" font-size="11">{tag}'
                 f'<tspan class="t2"> {meth["status"].split(" (")[0]}</tspan></text>')
    p.append(f'<line class="ref" x1="{X(100):.1f}" y1="{top - 10}" x2="{X(100):.1f}" y2="{axis_y}" stroke-width="2" stroke-dasharray="5 3"/>')
    p.append(f'<text class="t2" x="20" y="{axis_y + 44}" font-size="11">INVALID rows are shown only to document why they are rejected. '
             'Grandfathering covers climate only.</text></svg>')
    Path(path).write_text("\n".join(p) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Alternative PB allocation principles")
    sub = parser.add_subparsers(dest="cmd")
    ex = sub.add_parser("extract")
    ex.add_argument("--exiobase", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    if args.cmd == "extract":
        rec = extract(args.exiobase)
        print(json.dumps(rec["all_sector_checks"], indent=1))
        return
    methods, rows, checks, factors, extra = export(args.output)
    print(f"{len(checks)} checks passed; {json.dumps({k: round(v, 4) for k, v in extra.items()})}")
    for r in rows:
        if r["category"] == "Climate Change":
            print(f"  {r['method_id']:<18} climate {r['utilisation_percent']:8.2f}%  {r['status']}")


if __name__ == "__main__":
    main()
