"""Regression checks for the original polylines, before SVG corner rounding.

Run `python3 tests/geometry.py` after rebuilding Internet-Atlas.html. Reads
the embedded JSON directly and checks it against a fresh routing run.
"""
import json
import sys
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'src'))

import design
import connections
import consolidation
import wiring


# Independent of the router's constants. These are the rendered card bounds
# in app.js, with transparent corner arc areas treated as part of the card.
W, H = 128, 59
MIN_SPACING = 10
BORDER_CLEARANCE = 6


def outline(rect):
    x, y, w, h = rect[:4]
    return [(0, y, x, x+w), (0, y+h, x, x+w),
            (1, x, y, y+h), (1, x+w, y, y+h)]


def segment(p, q):
    """Return varying axis, fixed coordinate, lower and upper bounds."""
    if (p[0] == q[0]) == (p[1] == q[1]):
        raise AssertionError(f'Diagonal or zero-length segment {p} to {q}')
    axis = int(p[0] == q[0])
    return axis, p[1-axis], min(p[axis], q[axis]), max(p[axis], q[axis])


class Geometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw,locations,_ = design.grid()
        edges,_ = connections.build(design.edges(raw),locations,list)
        cls.sections, cls.nodes, cls.masks = design.grid(compact=True)
        cls.edges = [[a,b] for a,b,*_ in consolidation.wire_groups(edges) if a!=b]
        original = wiring._Grid.wire

        def strict(grid, src, dst, target, allow_overlap=False):
            if allow_overlap:
                raise AssertionError(f'Fallback to shared tracks for {src} to {dst}')
            return original(grid, src, dst, target)

        with patch.object(wiring._Grid, 'wire', strict):
            cls.paths = wiring.route(cls.nodes, cls.edges, cls.masks)
        cls.segments = [(index, j, *segment(p, q))
                        for index, line in enumerate(cls.paths)
                        for j, (p, q) in enumerate(zip(line, line[1:]))]
        print(f'{len(cls.sections)} sections, {len(cls.nodes)} cards, {len(cls.edges)} links')
        print('Bend counts', dict(sorted(Counter(len(p)-2 for p in cls.paths).items())))

    def test_published_geometry(self):
        html = (ROOT / 'Internet-Atlas.html').read_text(encoding='utf-8')
        tag = '<script id="data" type="application/json">'
        self.assertIn(tag, html, 'Missing atlas JSON')
        bundle = json.loads(html.split(tag, 1)[1].split('</script>', 1)[0])
        self.assertEqual(self.sections.keys(), design.layout.keys())
        self.assertEqual((bundle['w'], bundle['h']), (design.W, design.H))
        self.assertEqual({k: (v['x'], v['y']) for k, v in bundle['nodes'].items()}, self.nodes)
        self.assertEqual(len(bundle['sections']), len(self.sections))
        for section in bundle['sections']:
            for key in ('rect', 'regions'):
                self.assertEqual(section[key], self.sections[section['key']][key])
        self.assertEqual(len(bundle['edges']), len(self.edges))
        for item, e, path in zip(bundle['edges'], self.edges, self.paths):
            self.assertEqual([item['a'], item['b']], e[:2])
            self.assertEqual(item['line'], list(map(list, path)), e[:2])

    def test_group_membership(self):
        for name,section in self.sections.items():
            covered=set()
            for x,y,w,h,title,_ in section['boxes']:
                group={k for k,c,r,*_ in section['nodes'] if x<=c<x+w and y<=r<y+h}
                self.assertTrue(group,(name,title))
                self.assertFalse(covered & group,(name,title,covered & group))
                covered.update(group)
            if name in ('orange','records'):
                self.assertEqual(covered,{n[0] for n in section['nodes']})

    def test_endpoints(self):
        self.assertEqual(len(self.paths), len(self.edges))
        self.assertEqual(len(set(self.nodes.values())), len(self.nodes))
        for edge, line in zip(self.edges, self.paths):
            self.assertGreaterEqual(len(line), 2)
            for x, y in line:
                self.assertTrue(3 < x < design.W-3 and 3 < y < design.H-3, edge[:2])
            for name, point, adjacent in ((edge[0], line[0], line[1]),
                                          (edge[1], line[-1], line[-2])):
                axis = segment(point, adjacent)[0]
                offset = point[axis] - self.nodes[name][axis]
                self.assertEqual(abs(offset), (W, H)[axis], name)
                self.assertLess(abs(point[1-axis] - self.nodes[name][1-axis]), (H, W)[axis], name)
                self.assertGreater(offset * (adjacent[axis] - point[axis]), 0, name)

    def test_obstacles_and_boundaries(self):
        masks = [(x-W, y-H, 2*W, 2*H) for x, y in self.nodes.values()] + self.masks
        borders = [side for section in self.sections.values()
                   for rect in [section['rect'], *section['regions']] for side in outline(rect)]
        for idx, _, axis, fixed, lo, hi in self.segments:
            for rect in masks:
                if (rect[1-axis] < fixed < rect[1-axis]+rect[3-axis] and
                        lo < rect[axis]+rect[axis+2] and hi > rect[axis]):
                    self.fail(f'{self.edges[idx][:2]} intersects card or heading {rect}')
            for other, coord, start, end in borders:
                if (axis == other and abs(fixed-coord) <= BORDER_CLEARANCE
                        and lo < end and hi > start):
                    self.fail(f'{self.edges[idx][:2]} follows a boundary at {coord}')

    def test_independent_lanes(self):
        crossings = 0
        closest = float('inf')
        for left, right in combinations(self.segments, 2):
            i, a, axis, c, lo, hi = left
            j, b, other, d, start, end = right
            if axis == other:
                if lo < end and hi > start:
                    gap = abs(c-d)
                    closest = min(closest, gap)
                    if gap < MIN_SPACING:
                        self.fail(f'Parallel overlap or insufficient spacing {left} vs {right}')
            elif lo <= d <= hi and start <= c <= end:
                if i == j and b == a+1:
                    continue
                self.assertNotEqual(i, j, f'Self-intersecting link {i}')
                self.assertGreaterEqual(min(d-lo, hi-d, c-start, end-c), MIN_SPACING,
                                        f'Crossing too close to bend or end {left} vs {right}')
                crossings += 1
        print(f'{crossings} perpendicular crossings, closest parallel tracks {closest:.1f} px')


if __name__ == '__main__':
    unittest.main(verbosity=2)
