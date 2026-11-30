"""Tests for tools/alternative_allocations.py (alternative PB allocation principles)."""
import copy
import importlib.util
import json
import math
import tempfile
from pathlib import Path
import unittest

PATH = Path(__file__).resolve().parents[1] / "tools/alternative_allocations.py"
SPEC = importlib.util.spec_from_file_location("alternative_allocations", PATH)
alt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(alt)


class HelperTests(unittest.TestCase):
    def test_normalise(self):
        self.assertEqual(alt.normalise([1, 3]), [0.25, 0.75])

    def test_ability_to_pay_matches_hjalsted_eq5(self):
        # Two regions: pop shares 0.5/0.5, GDP 1 and 3 -> GDP/cap world = 2.
        pop, gdp = [0.5, 0.5], [1.0, 3.0]
        w = alt.normalise([p * p / g for p, g in zip(pop, gdp)])
        world = sum(gdp) / sum(pop)
        alpha = 1 / sum(p * world / (g / p) for p, g in zip(pop, gdp))
        hjalsted = [p * world / (g / p) * alpha for p, g in zip(pop, gdp)]
        for a, b in zip(w, hjalsted):
            self.assertAlmostEqual(a, b)
        self.assertGreater(w[0], w[1])  # poorer region receives more

    def test_ghg_weighting_excludes_biogenic(self):
        import pandas as pd
        frame = pd.Series({"CO2 - combustion - air": 1.0, "CO2_bio - combustion - air": 100.0,
                           "CO2 - waste - biogenic - air": 100.0, "CH4 - agriculture - air": 1.0,
                           "N2O - agriculture - air": 1.0, "HFC - air": 5.0, "NOx - combustion - air": 9.0})
        self.assertAlmostEqual(alt.ghg_kg_co2e(frame), 1 + 28 + 265 + 5)


class SavedDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not alt.DATA.is_file():
            raise unittest.SkipTest("exiobase_alternatives_2022.json unavailable")
        cls.methods, cls.rows, cls.checks, cls.factors, cls.extra = alt.export(Path(tempfile.mkdtemp()))
        cls.climate = {r["method_id"]: r["utilisation_percent"] for r in cls.rows if r["category"] == "Climate Change"}

    def test_checks_pass(self):
        self.assertTrue(all(c["passed"] for c in self.checks))
        self.assertGreaterEqual(len(self.checks), 8)

    def test_published_factor_error_magnitude(self):
        ratio = self.factors["tgva_published"] / self.factors["tgva_eq7"]
        self.assertAlmostEqual(ratio, 2.10925, places=4)
        self.assertAlmostEqual(self.climate["A_published"], 30.7686, places=3)
        self.assertAlmostEqual(self.climate["A_eq7"], 30.7686 * ratio, places=2)

    def test_value_chain_gva_key_equals_output_key(self):
        self.assertEqual(self.climate["GVA1_valuechain"], self.climate["A_eq7"])

    def test_invalid_and_normative_labels(self):
        status = {m["method_id"]: m["status"] for m in self.methods}
        self.assertTrue(status["GVA2_direct_low"].startswith("INVALID"))
        self.assertTrue(status["GVA2_direct_high"].startswith("INVALID"))
        for k in ("AtP_gva", "AtP_fce", "GF_climate"):
            self.assertTrue(status[k].startswith("SENSITIVITY"))

    def test_grandfathering_only_climate(self):
        gf = [r for r in self.rows if r["method_id"] == "GF_climate"]
        self.assertEqual([r["category"] for r in gf if r["utilisation_percent"] is not None], ["Climate Change"])

    def test_ability_to_pay_reduces_uk_weight(self):
        self.assertLess(self.extra["atp_weight_GB"], self.extra["pop_weight_GB"])
        self.assertGreater(self.climate["AtP_gva"], self.climate["A_eq7"])

    def test_uniform_methods_scale_all_indicators_equally(self):
        eps = {}
        for r in alt.epsilon_equivalents(self.methods):
            eps.setdefault(r["method_id"], set()).add(round(r["epsilon_on_reference_utilisation"], 12))
        for mid in ("A_published", "B_alt", "AtP_gva"):
            self.assertEqual(len(eps[mid]), 1, mid)

    def test_validation_rejects_tampered_extract(self):
        data = json.loads(alt.DATA.read_text())
        bad = copy.deepcopy(data)
        bad["all_sector_checks"]["tgva_implemented_vs_published_max_rel_error"] = 0.5
        with self.assertRaises(AssertionError):
            alt.validate(bad, self.factors, {"total GVA": self.factors["tgva_published"],
                                             "total FCE": self.factors["tfce_published"]})

    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            alt.export(Path(a))
            alt.export(Path(b))
            self.assertEqual(json.loads((Path(a) / "provenance.json").read_text())["outputs"],
                             json.loads((Path(b) / "provenance.json").read_text())["outputs"])


if __name__ == "__main__":
    unittest.main()
