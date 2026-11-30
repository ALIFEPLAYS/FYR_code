"""Small synthetic checks; these do not use or alter an ecoinvent database."""
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from openpyxl import load_workbook
from scipy.sparse import csr_matrix

import hh


class Node(dict):
    @property
    def key(self):
        return self['database'], self['code']

    @property
    def id(self):
        return self['id']


class Mapping(dict):
    @property
    def reversed(self):
        return {value: key for key, value in self.items()}


class ExportTests(unittest.TestCase):
    def test_pb_scoring_and_scaling_use_integer_demand_ids(self):
        activity = Node(database='synthetic', code='landfill', id=10, unit='kilogram')
        production = Node(amount=-1)
        production.input = activity
        activity.production = lambda: [production]
        activity.biosphere = lambda: []
        flows = [Node(database='bio', code=f'f{i}', id=20+i, name=f'Flow {i}',
                      unit='kilogram', categories=('air',)) for i in range(2)]
        method = ('Planetary Boundaries', 'Example')
        lca = SimpleNamespace(inventory=csr_matrix([[2.], [3.]]), supply_array=np.array([1.]),
            characterization_matrix=csr_matrix([[5., 0.], [0., 0.]]),
            dicts=SimpleNamespace(activity=Mapping({10: 0}), biosphere=Mapping({20: 0, 21: 1})),
            lci=lambda: None, switch_method=lambda method: None)
        def characterize():
            lca.score = float((lca.characterization_matrix @ lca.inventory).sum())
        def redo(demand):
            self.assertEqual(demand, {10: -2.})
            lca.inventory = lca.inventory * 2
        lca.lcia, lca.redo_lci = characterize, redo
        def get_node(**kwargs):
            return next(f for f in flows if f.id == kwargs.get('id') or f['code'] == kwargs.get('code'))
        with patch.object(hh.bc, 'LCA', return_value=lca), \
                patch.object(hh.bd, 'get_node', side_effect=get_node), \
                patch.object(hh.bd, 'methods', {method: {'unit': 'example unit'}}), \
                patch.object(hh.bd, 'Method', return_value=SimpleNamespace(
                    load=lambda: [(('bio', 'f0'), 5.), (('bio', 'f1'), 0.)])):
            Node.__hash__ = lambda self: hash(self.key)
            *_, scores, coverage = hh.calculate_inventory(activity, [method])
        self.assertEqual(scores[0][1], 10.)
        self.assertEqual(scores[0][4:6], [2, 0])  # Explicit zero is not missing.
        self.assertEqual(coverage, [])
        self.assertTrue(scores[0][-1].startswith('Passed'))

    def test_waste_sign_and_cancelled_inventory_rows(self):
        activity = Node(database='synthetic', code='landfill', id=10, unit='kilogram')
        production = Node(amount=-2)
        production.input = activity
        flow = Node(database='bio', code='f', id=20, name='Example', unit='kilogram', categories=('air',))
        exchange = Node(amount=4)
        exchange.input = flow
        activity.production = lambda: [production]
        activity.biosphere = lambda: [exchange]
        lca = SimpleNamespace(
            inventory=csr_matrix([[2., -2.]]), supply_array=np.array([0.5, 1.]),
            dicts=SimpleNamespace(activity=Mapping({10: 0}), biosphere=Mapping({20: 0})),
            lci=lambda: None,
        )
        with patch.object(hh.bc, 'LCA', return_value=lca) as constructor, \
                patch.object(hh.bd, 'get_node', return_value=flow):
            # Real Brightway nodes are hashable dictionary keys.
            Node.__hash__ = lambda self: hash(self.key)
            rows, direct, reference, demand, scores, coverage = hh.calculate_inventory(activity)
        self.assertEqual(reference, -2)
        self.assertEqual(demand, -1)
        self.assertEqual(list(constructor.call_args.args[0].values()), [-1])
        self.assertEqual(len(rows), 1)  # Cancellation does not drop the flow.
        self.assertEqual(rows[0][-2:], [0., 2.])
        self.assertEqual(direct[0][-3:], [4., 2., 2.])

    def test_available_region_and_missing_regions_in_workbook(self):
        activity = Node(database='synthetic-3.12-cutoff', code='row-landfill',
                        name=hh.ACTIVITY_NAME, location='RoW',
                        unit='kilogram', **{'reference product': hh.REFERENCE_PRODUCT})
        flow = ['Example', 'air', '', 'kilogram', 'bio', 'flow-code']
        buffer = io.BytesIO()
        original_save = hh.Workbook.save
        with patch.object(hh, 'calculate_inventory',
                          return_value=([flow + [1e-15, 1e-16]], [flow + [1., 1., 1.]], -1., -1., [], [])), \
                patch.object(hh.Workbook, 'save', lambda book, path: original_save(book, buffer)), \
                patch.object(hh.Path, 'replace'):
            complete = hh.export_workbook(Path(__file__).with_name('not-written.xlsx'),
                                          'synthetic', 'synthetic-3.12-cutoff', [activity])
        self.assertFalse(complete)
        buffer.seek(0)
        book = load_workbook(buffer, data_only=True)
        self.assertEqual(book['Locations']['B2'].value, 'Unavailable: no exact dataset')
        self.assertEqual(book['Locations']['B3'].value, 'Calculated')
        self.assertEqual(book['Locations']['B4'].value, 'Unavailable: no exact dataset')
        self.assertEqual(book['Elementary flows']['I2'].value, 1e-15)
        self.assertEqual(book['Elementary flows'].freeze_panes, 'B2')

    def test_pb_sheet_keeps_missing_regions_blank(self):
        activity = Node(database='synthetic-3.12-cutoff', code='row', name=hh.ACTIVITY_NAME,
                        location='RoW', unit='kilogram', **{'reference product': hh.REFERENCE_PRODUCT})
        method = ('Planetary Boundaries', 'Climate Change')
        score = ['Climate Change', 2e-15, 'W/m2', 'Planetary Boundaries / Climate Change',
                 1, 0, 2e-15, 'Passed']
        buffer = io.BytesIO()
        original_save = hh.Workbook.save
        with patch.object(hh, 'calculate_inventory', return_value=([], [], -1., -1., [score], [])), \
                patch.object(hh.bd, 'methods', {method: {'unit': 'W/m2'}}), \
                patch.object(hh.Workbook, 'save', lambda book, path: original_save(book, buffer)), \
                patch.object(hh.Path, 'replace'):
            hh.export_workbook(Path(__file__).with_name('not-written.xlsx'), 'synthetic',
                               'synthetic-3.12-cutoff', [activity], [method], [],
                               {'pbaesa_version': 'test', 'factor_sha256': 'test', 'source_project': 'test'})
        buffer.seek(0)
        book = load_workbook(buffer, data_only=True)
        self.assertIsNone(book['PB indicators']['C2'].value)
        self.assertEqual(book['PB indicators']['C3'].value, 2e-15)
        self.assertIsNone(book['PB indicators']['C4'].value)
        self.assertEqual(book['PB indicators']['I3'].value, 2e-15)

    def test_version_detection_requires_312(self):
        self.assertIsNotNone(hh.VERSION.search('ecoinvent-3.12-cutoff'))
        self.assertIsNone(hh.VERSION.search('ecoinvent-3.10.1-cutoff'))
        self.assertIsNone(hh.VERSION.search('ecoinvent-3.120-cutoff'))


if __name__ == '__main__':
    unittest.main()
