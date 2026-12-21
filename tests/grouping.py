"""Check which map symbol or wire owns each published detail."""
import sys
import unittest

from atlas_data import ROOT, runtime_data

sys.path.insert(0, str(ROOT / 'src'))
from consolidation import GROUPS


class Grouping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = runtime_data()
        cls.nodes = data['nodes']
        cls.wires = data['edges']
        cls.sections = {s['key'] for s in data['sections']}
        cls.refs = range(len(data['lib']))
        cls.owners = {m['id']: key for key, n in cls.nodes.items() for m in n.get('members', [n])}

    def check_detail(self, item):
        self.assertTrue(item['t'] and item['d'], item['id'])
        self.assertIn(item['e'], {'fact', 'standard', 'observed', 'example'}, item['id'])
        self.assertTrue(item['r'] and all(i in self.refs for i in item['r']), item['id'])

    def test_node_details_and_citations(self):
        declared = {ids.split()[0]: ids.split() for ids in GROUPS}
        published = {}
        records = set()
        for key, node in self.nodes.items():
            members = node.get('members', [node])
            self.assertEqual(node['id'], key)
            self.assertEqual(members[0]['id'], key)
            if 'members' in node:
                self.assertGreater(len(members), 1, key)
                published[key] = [m['id'] for m in members]
                for field in ('g', 'icon', 'e'):
                    self.assertEqual(node[field], members[0][field], key)
                details = members + node.get('internal', [])
                self.assertCountEqual(node['r'], {r for item in details for r in item['r']}, key)
            for item in members:
                self.assertNotIn(item['id'], records)
                records.add(item['id'])
                self.assertIn(item['g'], self.sections, item['id'])
                self.check_detail(item)
        self.assertEqual(published, declared)
        self.assertEqual(len(records), 576)

    def test_wire_endpoints_and_packet_headers(self):
        records = {}

        def register(case):
            self.assertNotIn(case['id'], records)
            self.check_detail(case)
            records[case['id']] = case
            if 'headers' in case:
                self.assertEqual(len(case['headers']), 4, case['id'])
                self.assertTrue(all(h.strip() for h in case['headers']), case['id'])

        for key, node in self.nodes.items():
            for edge in node.get('internal', []):
                self.assertNotEqual(edge['a'], edge['b'], edge['id'])
                self.assertEqual((self.owners[edge['a']], self.owners[edge['b']]), (key, key), edge['id'])
                register(edge)
        self.assertEqual(len(records), 38)

        for wire in self.wires:
            cases = wire.get('cases', [wire])
            self.assertNotEqual(wire['a'], wire['b'])
            self.assertIn(wire['id'], [case['id'] for case in cases])
            if 'cases' in wire:
                self.assertGreater(len(cases), 1, wire['id'])
                self.assertCountEqual(wire['r'], {r for item in cases for r in item['r']}, wire['id'])
            for case in cases:
                register(case)
                for field in ('k', 'both', 'e'):
                    self.assertEqual(wire[field], case[field], case['id'])
                # A single wire can retain its two member IDs in ends. Bundles
                # carry a separate pair on each case, including any reverse leg.
                a, b = case.get('ends', (case['a'], case['b']))
                pair = (self.owners[a], self.owners[b])
                visible = (wire['a'], wire['b'])
                self.assertTrue(pair == visible or wire['both'] and pair == visible[::-1], case['id'])
        self.assertEqual(len(records), 755)
        self.assertEqual(sum('headers' in edge for edge in records.values()), 310)


if __name__ == '__main__':
    unittest.main(verbosity=2)
