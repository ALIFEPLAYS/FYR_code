"""Unit, regression and reproducibility tests for tools/allocation_review.py."""
import copy
import importlib.util
import json
import math
import tempfile
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "tools/allocation_review.py"
SPEC = importlib.util.spec_from_file_location("allocation_review", PATH)
review = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(review)


class ArithmeticTests(unittest.TestCase):
    def test_unit_conversion_kg_times_usd_per_g(self):
        # 1000 kg x $1/g = $1 million; multiplier 1 keeps currency unchanged.
        self.assertAlmostEqual(review.network_value_eur2022_million(1000, 1, 1.0), 1.0)
        self.assertAlmostEqual(review.network_value_eur2022_million(4003.65, 200, 1.0), 800.73)

    def test_currency_multiplier_formula(self):
        conv = {"USD_per_GBP_2019": {"value": 2.0}, "UK_GDP_deflator_2019": {"value": 100},
                "UK_GDP_deflator_2022": {"value": 110}, "GBP_per_EUR_2022": {"value": 0.5}}
        # $1 -> £0.5 -> £0.55 (2022) -> €1.10
        self.assertAlmostEqual(review.usd2019_to_eur2022_multiplier(conv), 1.1)

    def test_utilisation_rejects_invalid_inputs(self):
        self.assertEqual(review.utilisation(3, 2), (1.5, 150.0))
        for budget in (0, -1, math.nan, math.inf):
            with self.subTest(budget=budget), self.assertRaises(ValueError):
                review.utilisation(1, budget)
        for impact in (-1, math.nan):
            with self.subTest(impact=impact), self.assertRaises(ValueError):
                review.utilisation(impact, 1)


class SavedDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        needed = [review.INPUTS, review.EXIO, review.FACTORS, review.CF_WORKBOOK, review.IMPACTS]
        missing = [str(p) for p in needed if not p.is_file()]
        if missing:
            raise unittest.SkipTest(f"saved inputs unavailable: {missing}")
        cls.inputs = json.loads(review.INPUTS.read_text())
        cls.exio = json.loads(review.EXIO.read_text())
        keys = [(s["region"], s["sector"]) for s in cls.exio["sectors"]]
        cls.factors, cls.sums = review.load_factors(keys)
        cls.impacts = review.load_impacts()
        cls.methods, cls.context = review.build_methods(cls.inputs, cls.exio, cls.factors)
        cls.rows = review.budget_rows(cls.methods, cls.impacts)
        cls.pct = {(r["category"], r["method_id"]): r["utilisation_percent"] for r in cls.rows}

    def test_all_validation_checks_pass(self):
        checks = review.validate(self.inputs, self.exio, self.factors, self.sums, self.methods, self.context, self.impacts)
        self.assertGreaterEqual(len(checks), 12)
        self.assertTrue(all(c["passed"] for c in checks))

    def test_reproduces_previous_climate_range(self):
        self.assertAlmostEqual(self.pct[("Climate Change", "output_price200_totalFCE")], 6.909661319670499, places=9)
        self.assertAlmostEqual(self.pct[("Climate Change", "legacy_0.1pct_totalFCE")], 126.89109041276592, places=9)
        self.assertAlmostEqual(self.pct[("Climate Change", "legacy_0.1pct_totalGVA")], 260.1968925489232, places=9)

    def test_climate_spread_is_explained_by_two_multipliers(self):
        # 260.20 / 6.91 = (0.018364 / 0.001) x (total FCE / total GVA factor): no hidden error.
        af = self.context["af"]
        expected = (self.context["values"]["inherited_selling_price"]["eur_m"] / self.context["x_sector"] / 0.001) \
            * (af["total FCE"] / af["total GVA"])
        observed = self.pct[("Climate Change", "legacy_0.1pct_totalGVA")] / self.pct[("Climate Change", "output_price200_totalFCE")]
        self.assertAlmostEqual(observed, expected, places=9)

    def test_cost_floor_primary_value(self):
        self.assertAlmostEqual(self.pct[("Climate Change", "output_cost_totalGVA")], 30.7686, places=3)
        cost = self.context["values"]["superpro_unit_production_cost"]
        # SuperPro ICR: 51,848,755 $/year over its 'Unit Production Ref. Rate' of 562.97 kg MP/year.
        # The report prints the rate to 2 dp (exact 562.974), so compare to 1e-5 relative.
        self.assertTrue(math.isclose(cost["usd_per_g"] * 562.97 * 1000, 51_848_755, rel_tol=1e-5))

    def test_utilisation_inverse_to_price(self):
        ratio = self.pct[("Climate Change", "output_cost_totalGVA")] / self.pct[("Climate Change", "output_price200_totalGVA")]
        self.assertAlmostEqual(ratio, 200 / 92.09802, places=9)

    def test_budget_scales_with_sos_and_shares_one_unit(self):
        for r in self.rows:
            self.assertAlmostEqual(r["allocated_budget"], r["global_sos"] * r["sos_fraction"], delta=1e-18)
            self.assertEqual(r["budget_exceeded"], "YES" if r["ratio"] > 1 else "no")

    def test_retired_gva_key_flagged_and_not_primary(self):
        retired = [m for m in self.methods if m["method_id"].startswith("retired")]
        self.assertEqual(len(retired), 2)
        self.assertTrue(all(m["role"].startswith("RETIRED") for m in retired))
        primary = [m for m in self.methods if m["role"].startswith("PRIMARY")]
        self.assertEqual({m["sector_factor_type"] for m in primary}, {"total GVA", "total FCE"})
        self.assertTrue(all(m["evidence_status"] == "verified_model_output" for m in primary))

    def test_no_direct_factor_used_for_whole_chain_footprint(self):
        self.assertFalse(any(m["sector_factor_type"].startswith("direct") for m in self.methods))

    def test_validation_detects_broken_identity(self):
        bad = copy.deepcopy(self.exio)
        bad["target"]["value_added_multiplier_vL"] = 0.5
        bad["target"]["total_gva_before_regional_split"] = 0.5 * bad["target"]["gross_output"]
        with self.assertRaises(AssertionError):
            review.validate(self.inputs, bad, self.factors, self.sums, self.methods, self.context, self.impacts)

    def test_validation_detects_changed_price_basis(self):
        bad = copy.deepcopy(self.inputs)
        bad["unit_value_scenarios_USD2019_per_g"]["inherited_selling_price"]["value"] = 210
        methods, context = review.build_methods(bad, self.exio, self.factors)
        with self.assertRaises(AssertionError):
            review.validate(bad, self.exio, self.factors, self.sums, methods, context, self.impacts)

    def test_every_share_is_a_proper_fraction(self):
        for m in self.methods:
            self.assertGreater(m["network_share"], 0)
            self.assertLess(m["network_share"], 1)

    def test_export_is_deterministic(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            review.export(Path(a))
            review.export(Path(b))
            pa = json.loads((Path(a) / "provenance.json").read_text())["outputs"]
            pb = json.loads((Path(b) / "provenance.json").read_text())["outputs"]
            self.assertEqual(pa, pb)
            self.assertIn("utilisation_comparison.svg", pa)


if __name__ == "__main__":
    unittest.main()
