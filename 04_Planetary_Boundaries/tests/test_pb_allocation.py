"""Validation tests for pb_allocation.py (total GVA; ability to pay and FCE archived 24 Nov 2026).

The tests check the equations on small synthetic economies, the vendored PBAESA code itself, the
committed data extracts, and the exported MILP budgets. None needs EXIOBASE or Brightway.
"""
import hashlib
import importlib.util
import json
import math
import sys
import types
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pb_allocation as pa  # noqa: E402

def synthetic_economy():
    """Two regions x two sectors with balanced accounts: column sums of A plus v equal one."""
    names = ["AA_s1", "AA_s2", "BB_s1", "BB_s2"]
    A = np.array([[0.10, 0.20, 0.05, 0.00],
                  [0.05, 0.10, 0.10, 0.05],
                  [0.02, 0.05, 0.20, 0.10],
                  [0.03, 0.05, 0.05, 0.15]])
    x = np.array([100.0, 50.0, 400.0, 20.0])
    v = 1 - A.sum(axis=0)
    return names, A, x, v * x


class Equation7Tests(unittest.TestCase):
    def test_total_gva_equals_gross_output_when_accounts_balance(self):
        _, A, x, V = synthetic_economy()
        L = np.linalg.inv(np.eye(4) - A)
        v = V / x
        m = (v @ L) / v                        # type-I GVA multiplier (Hartmann Eq. 7, Kecek et al.)
        np.testing.assert_allclose(v @ L, np.ones(4), rtol=1e-12)
        np.testing.assert_allclose(m * V, x, rtol=1e-12)

    def test_vendored_pbaesa_function_contains_the_broadcasting_error(self):
        """Run the actual PBAESA calculate_total_GVA_per_sector on synthetic inputs."""
        names, A, x, V = synthetic_economy()
        L = np.linalg.inv(np.eye(4) - A)
        sys.modules.setdefault("pymrio", types.ModuleType("pymrio"))
        spec = importlib.util.spec_from_file_location("pbaesa_allocation_under_test",
                                                      ROOT / "vendor/pbaesa/pbaesa/allocation.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        L_df = pd.DataFrame(L, index=names, columns=names)
        x_df = pd.DataFrame({"indout": x}, index=pd.MultiIndex.from_tuples([tuple(n.split("_")) for n in names]))
        mod.calculate_GVA_per_sector = lambda year, exiobase_storage_path=None: pd.Series(V, index=names)
        mod.prepare_L_matrix = lambda year, exiobase_storage_path=None: L_df
        mod.get_index = lambda year: L_df.index
        mod.load_satellites = lambda year, **kw: x_df.copy()
        got = mod.calculate_total_GVA_per_sector(2022).iloc[:, 0].to_numpy()
        buggy = x * ((1 / x) @ L) * V           # m_j = x_j sum_i L_ij / x_i: independent of value added
        eq7 = (V / x) @ L / (V / x) * V          # = x
        np.testing.assert_allclose(got, buggy, rtol=1e-12)
        self.assertGreater(np.max(np.abs(got / eq7 - 1)), 0.1)
        # The code uses V_0/x_i in place of V_i/x_i, so it agrees with Eq. 7 only if every sector has the
        # same absolute GVA (V_i = V_0). Confirm that this is the only thing the error depends on:
        V_equal = np.full(4, 30.0)
        mod.calculate_GVA_per_sector = lambda year, exiobase_storage_path=None: pd.Series(V_equal, index=names)
        np.testing.assert_allclose(mod.calculate_total_GVA_per_sector(2022).iloc[:, 0].to_numpy(),
                                   (V_equal / x) @ L / (V_equal / x) * V_equal, rtol=1e-12)

    def test_two_independent_routes_give_the_same_eq7_factor(self):
        v = json.loads((ROOT / "data/total_gva_verification_2022.json").read_text())["target"]
        self.assertTrue(math.isclose(pa.allocate("total_gva").sector_factor, v["af_eq7"], rel_tol=1e-9))
        self.assertTrue(math.isclose(v["af_pbaesa_formula"], v["af_published"], rel_tol=1e-6))
        self.assertAlmostEqual(v["vL"], 1.0, places=6)

    def test_legacy_factor_reproduces_published_workbook(self):
        wb = pd.read_excel(ROOT / "data/Allocation Factors_2022.xlsx")
        wb.columns = ["region", "sector", "dFCE", "tFCE", "dGVA", "tGVA"]
        row = wb[(wb.region == "GB") & (wb.sector == "Chemicals nec")].iloc[0]
        published = pa.sector_factor(pa.total_gva_terms("published"), pa.population_weights())
        self.assertTrue(math.isclose(published, row.tGVA, rel_tol=1e-9))


class PopulationTests(unittest.TestCase):
    def test_country_mapping_matches_pbaesa_population_weights(self):
        wb = pa.geographical_weights("worldbank_hartmann")
        pb = pa.population_weights()
        self.assertEqual(set(wb), set(pb))
        self.assertLess(abs(wb["GB"] / pb["GB"] - 1), 0.01)
        self.assertLess(max(abs(wb[r] / pb[r] - 1) for r in pb), 0.07)


class NetworkShareTests(unittest.TestCase):
    def test_currency_multiplier(self):
        self.assertTrue(math.isclose(pa.usd2019_to_eur2022(), 1.0261850479108974, rel_tol=1e-12))

    def test_network_value_and_share(self):
        self.assertAlmostEqual(pa.annual_mass_kg(), 4003.65, places=6)
        v = 4003.65 * 92.09802 / 1000 * 1.0261850479108974
        self.assertTrue(math.isclose(pa.network_value_eur_m(), v, rel_tol=1e-12))
        self.assertTrue(math.isclose(pa.network_share(), v / 44744.2686398, rel_tol=1e-9))

    def test_value_bases_are_ordered(self):
        vals = {b: pa.network_value_eur_m(b) for b in pa.VALUE_BASES}
        self.assertLess(vals["cost_no_inflation"], vals["cost"])
        self.assertLess(vals["cost"], vals["cost_plus_margin_SIC21.1"])
        self.assertLess(vals["cost_plus_margin_SIC21.1"], vals["cost_plus_margin_SIC21"])

    def test_ons_margin(self):
        m = pa.ons_gross_operating_margin("21.1")
        self.assertEqual((m["turnover_gbp_m"], m["agva_gbp_m"], m["employment_gbp_m"]), (2834.0, 971.0, 557.0))
        self.assertAlmostEqual(m["margin"], (971 - 557) / 2834)


class InputOriginTests(unittest.TestCase):
    def test_shares_sum_to_one_and_are_non_negative(self):
        for origin in pa.INPUT_ORIGINS:
            s = pa.input_shares(origin)
            self.assertAlmostEqual(sum(s.values()), 1.0, places=12, msg=origin)
            self.assertGreaterEqual(min(s.values()), 0.0, msg=origin)

    def test_network_cost_structure(self):
        c = json.loads(pa.NETWORK_COSTS.read_text())
        self.assertAlmostEqual(c["total_usd2019_per_year"], 51_848_755)
        self.assertAlmostEqual(c["domestic_share"] + c["purchased_goods_share"], 1.0, places=12)
        self.assertAlmostEqual(c["purchased_goods_share"], (3_767_171 + 11_675_193) / 51_848_755, places=9)

    def test_scenario_definitions(self):
        sector = pa.input_shares("sector_average")
        t = pa.exiobase_terms()["target"]
        ratio = (1 - sector["GB"]) / (1 - t["direct_gva"] / t["gross_output"])
        goods = json.loads(pa.NETWORK_COSTS.read_text())["purchased_goods_share"]
        self.assertAlmostEqual(1 - pa.input_shares("network_costs")["GB"], goods * ratio, places=12)
        self.assertAlmostEqual(1 - pa.input_shares("network_costs_all_purchases_imported")["GB"], goods, places=12)
        self.assertEqual(pa.input_shares("domestic_only")["GB"], 1.0)
        income = json.loads(pa.WORLDBANK_WEIGHTS.read_text())["region_income_group"]
        hi = pa.input_shares("network_costs_high_income_suppliers")
        self.assertTrue(all(v == 0 for r, v in hi.items() if r != "GB" and income[r] != "High income"))
        # Within the imported part, the sector's regional mix is preserved.
        net = pa.input_shares("network_costs")
        self.assertAlmostEqual(net["CN"] / net["US"], sector["CN"] / sector["US"], places=12)

    def test_conclusions_hold_when_input_origin_alone_changes(self):
        imp = pa.load_impacts()["Climate Change"]["value"]
        for origin in pa.INPUT_ORIGINS:
            g = imp / pa.budget_vector("total_gva", input_origin=origin)["Climate Change"]
            self.assertLess(g, 1.0, origin)

    def test_full_supply_chain_shares(self):
        s = pa.input_shares("full_supply_chain")
        self.assertAlmostEqual(sum(s.values()), 1.0, places=12)
        self.assertAlmostEqual(s["GB"], 0.6841, places=4)

    def test_combined_assumption_envelope(self):
        """Assumptions compound multiplicatively; the min/max combinations are pinned."""
        g_lo, g_hi = pa.envelope()
        self.assertAlmostEqual(100 * g_lo["utilisation"], 28.185, places=2)
        self.assertAlmostEqual(100 * g_hi["utilisation"], 65.110, places=2)
        self.assertEqual((g_hi["value_basis"], g_hi["input_origin"]),
                         ("cost_ppi_C212", "network_costs_high_income_suppliers"))

class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.impacts = pa.load_impacts()

    def test_budget_is_sos_times_factor_times_share(self):
        a = pa.allocate()
        for c, sos in pa.SOS.items():
            self.assertTrue(math.isclose(a.budgets[c], sos * a.sector_factor * a.network_share, rel_tol=1e-14))

    def test_hand_calculation_of_primary_climate_budget(self):
        budget = 1.0 * 1.972932187632152e-4 * (4003.65 * 92.09802 / 1000 * 1.0261850479108974) / 44744.2686398
        self.assertTrue(math.isclose(pa.budget_vector()["Climate Change"], budget, rel_tol=1e-9))
        self.assertTrue(math.isclose(self.impacts["Climate Change"]["value"] / budget, 0.395317, rel_tol=1e-5))

    def test_reference_results(self):
        got = 100 * pa.utilisation(self.impacts, pa.budget_vector())["Climate Change"]
        self.assertAlmostEqual(got, 39.5317, places=3)

    def test_no_boundary_exceeded(self):
        self.assertEqual({c for c, u in pa.utilisation(self.impacts, pa.budget_vector()).items() if u > 1}, set())

    def test_archived_methods_are_rejected(self):
        for m in ("ability_to_pay", "total_fce", "total_fce_oosterhoff", "total_gva_published"):
            with self.assertRaises(KeyError):
                pa.allocate(m)

    def test_regional_contributions_sum_to_one(self):
        self.assertAlmostEqual(sum(pa.regional_contributions().values()), 1.0, places=12)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(KeyError):
            pa.allocate("grandfathering")
        with self.assertRaises(KeyError):
            pa.network_value_eur_m("market_price")
        with self.assertRaises(ValueError):
            pa.sector_factor({"GB": 1.0}, {"FR": 1.0})
        with self.assertRaises(ValueError):
            pa.utilisation(self.impacts, dict(pa.budget_vector(), **{"Climate Change": 0.0}))

    def test_impacts_file_unchanged(self):
        digest = hashlib.sha256(pa.IMPACTS.read_bytes()).hexdigest()
        self.assertEqual(digest, "4105bad8512fb919e2c079c6c5dc27a962d4f92ba9712d36cbf557f8144c4cd5")


class RawAuditTests(unittest.TestCase):
    """Compare with tools/audit_from_raw.py, which rebuilds every result from raw sources."""

    def setUp(self):
        path = ROOT / "data/audit_from_raw_2022.json"
        if not path.exists():
            self.skipTest("run tools/audit_from_raw.py with local EXIOBASE first")
        self.audit = json.loads(path.read_text())

    def test_all_central_results_reproduced_from_raw_sources(self):
        imp = pa.load_impacts()
        mine = pa.utilisation(imp, pa.budget_vector())
        for c, pct in self.audit["utilisation_pct"]["total_gva_eq7"].items():
            self.assertTrue(math.isclose(100 * mine[c], pct, rel_tol=1e-9), c)

    def test_published_factors_reproduced_by_pbaesa_formulas(self):
        c = self.audit["checks"]
        self.assertLess(abs(c["pbaesa_tgva_formula_vs_workbook"]), 1e-9)

    def test_sos_values(self):
        for cat, (code, workbook) in self.audit["checks"]["sos_code_vs_workbook"].items():
            self.assertEqual(pa.SOS[cat], code)
            if workbook is not None:
                self.assertEqual(code, workbook)


class ExportTests(unittest.TestCase):
    def test_milp_budget_file_matches_module(self):
        path = ROOT / "results_allocation_final/milp_budgets.json"
        if not path.exists():
            self.skipTest("run tools/finalise_allocation.py first")
        rec = json.loads(path.read_text())
        self.assertEqual(rec["default_method"], "total_gva")
        self.assertEqual(set(rec["methods"]), {"total_gva"})
        self.assertEqual(set(rec["methods"]["total_gva"]["budgets"]), set(pa.CATEGORIES))
        for c, b in pa.budget_vector().items():
            self.assertTrue(math.isclose(rec["methods"]["total_gva"]["budgets"][c], b, rel_tol=1e-12))


class FinalisationSensitivityTests(unittest.TestCase):
    def test_pharmaceutical_output_valuation(self):
        self.assertAlmostEqual(pa.network_value_eur_m("cost_ppi_C211"), 346.57, places=2)
        self.assertAlmostEqual(pa.network_value_eur_m("cost_ppi_C212"), 330.39, places=2)

    def test_population_scenarios_are_normalised(self):
        for case in pa.POPULATION_CASES[1:]:
            weights = pa.geographical_weights(case)
            self.assertAlmostEqual(sum(weights.values()), 1.0, places=12)

    def test_crossed_scenarios_reproduce_the_reference_and_extremes(self):
        import csv
        out = ROOT / "results_allocation_final"
        with (out / "crossed_climate_sensitivity.csv").open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        references = [r for r in rows if (r["weight_case"], r["value_basis"], r["input_origin"], r["inventory_case"]) ==
                      ("hartmann_reference", "cost", "sector_average", "reference")]
        self.assertEqual(len(references), 1)
        self.assertAlmostEqual(float(references[0]["budget_W_m2"]) / pa.budget_vector()["Climate Change"], 1.0, places=12)
        with (out / "crossed_climate_extrema.csv").open(newline="") as stream:
            extrema = list(csv.DictReader(stream))
        for row, expected in zip(extrema, (28.1849, 65.5423), strict=True):
            self.assertAlmostEqual(float(row["climate_pct"]), expected, places=3)


if __name__ == "__main__":
    unittest.main()
