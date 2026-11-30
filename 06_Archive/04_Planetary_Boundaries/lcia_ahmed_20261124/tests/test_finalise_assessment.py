"""Budget comparability and missing-evidence regressions for the final export."""
import copy
import importlib.util
import math
from pathlib import Path
import unittest

PATH=Path(__file__).resolve().parents[1]/'tools/finalise_assessment.py'
SPEC=importlib.util.spec_from_file_location('finalise_assessment',PATH)
assessment=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(assessment)


class BudgetArithmeticTests(unittest.TestCase):
    def test_missing_budget_cannot_be_classified_within(self):
        result=assessment.metrics(12,None)
        self.assertIsNone(result['ratio'])
        self.assertIsNone(result['percent_used'])
        self.assertEqual(result['limit_status'],'UNAVAILABLE')

    def test_percent_deviation_and_ratio_are_distinct(self):
        result=assessment.metrics(3,2)
        self.assertEqual(result['ratio'],1.5)
        self.assertEqual(result['percent_used'],150)
        self.assertEqual(result['percent_above_or_below'],50)
        self.assertEqual(result['above_or_below'],'above')
        self.assertEqual(assessment.metrics(.2,2)['percent_above_or_below'],-90)

    def test_nonfinite_or_nonpositive_values_rejected(self):
        for value in (0,-1,math.nan,math.inf):
            with self.subTest(budget=value),self.assertRaises(ValueError):
                assessment.metrics(1,value)
        with self.assertRaises(ValueError):
            assessment.metrics(math.nan,1)


class SavedEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.paths,cls.impacts,cls.sectors,cls.allocation=assessment.load_sources()
        except FileNotFoundError as error:
            raise unittest.SkipTest(f'Local saved assessment unavailable: {error}')
        cls.index=assessment.validate_sources(cls.impacts,cls.sectors)
        cls.climate=next(r for r in assessment.reference(cls.impacts)
                         if r['case_id']=='two_stage' and r['category']=='Climate Change')

    def choose(self,name,method):
        return next(r for r in assessment.scenarios(self.allocation)
                    if r['allocation_scenario']==name and r['allocation_method']==method)

    def test_climate_over_100_under_legacy_share(self):
        scenario=self.choose('legacy_0.1_percent','total final consumption expenditure')
        result=assessment.comparison(self.climate,self.index,scenario)
        self.assertAlmostEqual(result['annual_impact'],1.0827868784809166e-6,places=17)
        self.assertAlmostEqual(result['percent_used'],126.8910907873,places=6)
        self.assertGreater(result['ratio'],1)
        self.assertEqual(result['limit_status'],'EXCEEDS_CONDITIONAL_LIMIT')
        self.assertIn('ILLUSTRATIVE',result['allocation_status'])

    def test_economic_share_is_one_disaggregation_not_nested_multipliers(self):
        scenario=self.choose('conditional_turnover','total final consumption expenditure')
        result=assessment.comparison(self.climate,self.index,scenario)
        sector=float(self.index['Climate Change',scenario['allocation_method']]['sector_budget'])
        self.assertAlmostEqual(result['allocated_budget'],sector*self.allocation['network_sector_shares']['turnover'])
        self.assertAlmostEqual(result['allocated_budget'],1.5670621588910983e-5,places=16)
        self.assertAlmostEqual(result['percent_used'],6.9096613,places=6)

    def test_gva_disaggregation_uses_matching_value_perspective(self):
        options=assessment.scenarios(self.allocation)
        gva=[r for r in options if r['allocation_scenario'].startswith('conditional_gva')]
        self.assertTrue(gva)
        self.assertTrue(all('gross value added' in r['allocation_method'] for r in gva))
        for option in options:
            if option['allocation_method'].startswith('direct'):
                self.assertIn('SCOPE_MISMATCH',option['scope_status'])

    def test_unit_mismatch_and_missing_indicators_fail(self):
        bad=copy.deepcopy(self.impacts)
        bad[0]['unit']='kg CO2e'
        with self.assertRaises(ValueError):assessment.validate_sources(bad,self.sectors)
        with self.assertRaises(ValueError):assessment.validate_sources(self.impacts[1:],self.sectors)

    def test_updated_hotspots_close_to_reference(self):
        hotspots=assessment.replay_hotspots(self.paths,assessment.reference(self.impacts))
        rows=[r for r in hotspots if r['case_id']=='two_stage' and r['category']=='Climate Change']
        self.assertAlmostEqual(sum(r['percent_of_characterised_subtotal'] for r in rows),100,places=6)
        largest=max(rows,key=lambda r:r['annual_impact'])
        self.assertEqual(largest['component'],'TPE resin and waste route')


if __name__=='__main__':
    unittest.main()
