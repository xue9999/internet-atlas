"""Reconstruct the original Atlas from the published groups and journey legs.

The digests below were computed directly from the 20 December 2026 HTML
(SHA-256 50bdc96cee981141cf56e9106fe5c05e5c89cea38e7d9c862ed24bafbd9b9fc8).
The test needs only the new HTML. Coordinates, enclosing diagram boxes, icon
stencils, wire geometry and array indices belong to the current layout.
"""
import hashlib
import json
from pathlib import Path
import unittest


HTML = Path(__file__).resolve().parents[1] / 'Internet-Atlas.html'
BASELINE = {
    'nodes': 'd36b72945175c15b3a4f90f44243795b64bdb9ade4a050b2c43e2d6a454f6eaa',
    'edges': '4214aabce578ad16db6cdf218855b4f28637557ed70f116dd91473ab51f00e26',
    'headers': '0d082d5e101ce2799939987b21dca247e40fdf1f09405bc7e76c5bda2b02df69',
    'paths': '5f7b9871adebf6fc5fa24c321d14ccee08e16ef27007b782cf492b6c7e96c941',
    'lib': 'b9c195b2b319bd95f0550992638a29b9ded137532e116187006ba9d8a70c5cbc',
}


def digest(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode()).hexdigest()


def original_node(item):
    node = {k: v for k, v in item.items() if k not in ('x', 'y', 'stencil', 'region')}
    if 'alias' in node:
        node['t'], node['u'] = node.pop('alias')
        # Some short labels move their original subtitle into the hover text.
        if node.get('model') == node['u']:
            del node['model']
    return node


def original_cases(wire):
    if 'cases' in wire:
        return wire['cases']
    case = {k: v for k, v in wire.items() if k != 'line'}
    if 'ends' in case:
        case['a'], case['b'] = case.pop('ends')
    return [case]


def connects(edge, start, end):
    pair = edge['a'], edge['b']
    return pair == (start, end) or (edge['both'] and pair == (end, start))


class Grouping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = HTML.read_text(encoding='utf-8')
        payload = source.split('<script id="data" type="application/json">')[1].split('</script>')[0]
        cls.data = json.loads(payload)
        cls.nodes = cls.data['nodes']
        cls.wires = cls.data['edges']
        cls.owners = {m['id']: key for key, n in cls.nodes.items() for m in n.get('members', [n])}

    def test_node_details_and_citations(self):
        records = {}
        for key, node in self.nodes.items():
            members = node.get('members', [node])
            self.assertEqual(node['id'], key)
            self.assertEqual(members[0]['id'], key)
            if 'members' in node:
                self.assertGreater(len(members), 1, key)
                details = members + node.get('internal', [])
                self.assertCountEqual(node['r'], {r for item in details for r in item['r']}, key)
            for item in members:
                self.assertNotIn(item['id'], records)
                records[item['id']] = original_node(item)
        self.assertEqual(len(records), 572)
        self.assertEqual(digest(records), BASELINE['nodes'])
        self.assertEqual(digest(self.data['lib']), BASELINE['lib'])

    def test_original_connections_and_packet_headers(self):
        records = {}
        for key, node in self.nodes.items():
            for edge in node.get('internal', []):
                self.assertNotIn(edge['id'], records)
                self.assertEqual((self.owners[edge['a']], self.owners[edge['b']]), (key, key), edge['id'])
                records[edge['id']] = edge
        for wire in self.wires:
            cases = original_cases(wire)
            self.assertNotEqual(wire['a'], wire['b'])
            self.assertIn(wire['id'], [case['id'] for case in cases])
            if 'cases' in wire:
                self.assertCountEqual(wire['r'], {r for item in cases for r in item['r']}, wire['id'])
            for case in cases:
                self.assertNotIn(case['id'], records)
                for field in ('k', 'both', 'e'):
                    self.assertEqual(wire[field], case[field], case['id'])
                self.assertTrue(connects(wire, self.owners[case['a']], self.owners[case['b']]), case['id'])
                records[case['id']] = case
        headers = {key: edge['headers'] for key, edge in records.items() if 'headers' in edge}
        self.assertEqual(len(records), 749)
        self.assertEqual(len(headers), 310)
        self.assertEqual(digest(headers), BASELINE['headers'])
        self.assertEqual(digest(records), BASELINE['edges'])

    def test_original_stops_and_selected_connections(self):
        journeys = []
        for path in self.data['paths']:
            steps = path.get('steps', path['p'])
            self.assertEqual(path['p'], [self.owners[step] for step in steps], path['t'])
            self.assertEqual(len(steps) - 1, len(path['links']), path['t'])
            self.assertEqual(len(path['links']), len(path['linkIds']), path['t'])
            for i, index in enumerate(path['links']):
                key = path['linkIds'][i]
                self.assertIn(index, range(len(self.wires)), key)
                wire = self.wires[index]
                self.assertEqual(wire['id'], key, path['t'])
                self.assertTrue(connects(wire, *path['p'][i:i+2]), key)
                # Several cases can join the same visible symbols. Select by
                # original link ID, including on the return leg of a lookup.
                selected = [c for c in original_cases(wire) if c['id'] == key]
                self.assertEqual(len(selected), 1, key)
                self.assertTrue(connects(selected[0], *steps[i:i+2]), (path['t'], i, key))
            original = {k: v for k, v in path.items() if k not in ('links', 'steps')}
            original['p'] = steps
            journeys.append(original)
        self.assertEqual(len(journeys), 122)
        self.assertEqual(sum(len(p['p']) for p in journeys), 911)
        self.assertEqual(digest(journeys), BASELINE['paths'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
