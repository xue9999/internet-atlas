"""Lay out SVG links on a compressed orthogonal grid.

Each card provides candidate attachment points on all four sides. Weighted
A* picks two ports and a path in one search. Card and heading interiors are
always blocked, while bends, crossings and following a boundary cost extra.
"""
from bisect import bisect_left, bisect_right
from heapq import heappop, heappush


_HALF_W, _HALF_H = 128, 59
_CLEAR = 9
_TURN, _CROSS, _BORDER = 110, 260, 1000000


def _axis(centers, half, offsets, lo, hi):
    """Use a fine grid in the gutters and fewer tracks through the card rows."""
    centers = sorted(set(centers))
    positions = {x + off for x in centers for off in offsets}
    # Leave space for a curve or an arrowhead at the card perimeter.
    gap = half + (14 if half == _HALF_W else 12)
    # Keep exterior trunk routes clear of both the region and section borders.
    if half == _HALF_W:
        ranges = [(centers[0]-219, centers[0]-gap), (centers[-1]+gap, centers[-1]+219)]
    else:
        ranges = [(lo-25, centers[0]-gap), (centers[-1]+gap, centers[-1]+148)]
    ranges += [(a + gap, b - gap) for a, b in zip(centers, centers[1:])]
    for a, b in ranges:
        if b < a:
            continue
        divisions = max(1, round((b - a) / 11))
        positions.update(round(a + (b - a) * j / divisions, 1)
                         for j in range(divisions + 1))
    # Match the group and section outlines in design.py. Only perimeter
    # columns/rows have a section border in addition to the local group.
    borders = set()
    for i, center in enumerate(centers):
        if half == _HALF_W:
            borders.update((center - 165, center + 165))
            if not i or center - centers[i-1] > 354:
                borders.add(center - 172)
            if i+1 == len(centers) or centers[i+1] - center > 354:
                borders.add(center + 172)
        else:
            borders.update((center - 120, center + 90))
            if not i or center - centers[i-1] > 240:
                borders.add(center - 214)
            if i+1 == len(centers) or centers[i+1] - center > 240:
                borders.add(center + 105)
    return sorted(positions), {p for p in positions if any(abs(p-b) <= 7 for b in borders)}


def _simplify(points):
    out = []
    for p in points:
        if out and p == out[-1]:
            continue
        if len(out) >= 2 and (p[0] == out[-1][0] == out[-2][0] or
                              p[1] == out[-1][1] == out[-2][1]):
            out.pop()
        out.append(p)
    return out


class _Grid:
    def __init__(self, nodes, obstacles):
        w, h = _HALF_W, _HALF_H
        rects = [(x-w, y-h, x+w, y+h) for x, y in nodes.values()]
        rects.extend((x, y, x + width, y + height) for x, y, width, height in obstacles)
        xs, xborder = _axis((x for x, y in nodes.values()), w, range(-24,25,12),
                            min(r[0] for r in rects), max(r[2] for r in rects))
        ys, yborder = _axis((y for x, y in nodes.values()), h, range(-42,7,12),
                            min(r[1] for r in rects), max(r[3] for r in rects))
        # A thin obstacle can fall between lanes. Insert a sample point so
        # that no graph step can jump across it.
        for x1, y1, x2, y2 in rects:
            for axis, low, high in ((xs, x1, x2), (ys, y1, y2)):
                index = bisect_left(axis, low - _CLEAR)
                if index == len(axis) or axis[index] > high + _CLEAR:
                    axis.insert(index, (low + high) / 2)
        self.xs, self.ys = xs, ys
        stride = len(xs)
        size = len(ys) * stride
        blocked = bytearray(size)
        for x1, y1, x2, y2 in rects:
            left = bisect_left(xs, x1 - _CLEAR)
            right = bisect_right(xs, x2 + _CLEAR)
            for row in range(bisect_left(ys, y1 - _CLEAR), bisect_right(ys, y2 + _CLEAR)):
                blocked[row * stride + left : row * stride + right] = b'\1' * (right - left)
        # Each state is (index of grid point << 1) plus the incoming axis.
        # The axis lets a wire cross another wire without merging into it.
        self.neighbours = adj = [None] * size
        self.xy = xy = [None] * size
        for row, y in enumerate(ys):
            for col, x in enumerate(xs):
                i = row * stride + col
                if blocked[i]:
                    continue
                xy[i] = (x, y)
                steps = []
                if col and not blocked[i-1]:
                    steps.append(((i-1)*2, x - xs[col-1]))
                if col+1 < stride and not blocked[i+1]:
                    steps.append(((i+1)*2, xs[col+1] - x))
                if row and not blocked[i-stride]:
                    steps.append(((i-stride)*2+1, y - ys[row-1]))
                if row+1 < len(ys) and not blocked[i+stride]:
                    steps.append(((i+stride)*2+1, ys[row+1] - y))
                adj[i] = steps
        # A bend in the middle of a gutter leaves room for end markers and
        # makes parallel runs easier to read. Crowded gutters can use all lanes.
        def near(distance):
            return 0 if distance < 0 else max(0, 42-distance)
        xcenters = set(x for x, y in nodes.values())
        ycenters = set(y for x, y in nodes.values())
        bx = [(_BORDER if x in xborder else 0) + near(min(abs(x-u) for u in xcenters) - w) for x in xs]
        by = [(_BORDER if y in yborder else 0) + near(min(abs(y-u) for u in ycenters) - h) for y in ys]
        self.bend = [_TURN + (x+y)*1.19 for y in by for x in bx]
        self.used = bytearray(size)
        self.ports = {k: self._ports(x, y) for k, (x, y) in nodes.items()}

    def _ports(self, x, y):
        """Map first exterior grid points to exact card attachment coordinates."""
        xs, ys = self.xs, self.ys
        stride = len(xs)
        w, h = _HALF_W, _HALF_H
        ports = {}
        for direction in (-1, 1):
            x0 = x + w * direction
            i = (bisect_right(xs, x0 + _CLEAR) if direction > 0 else
                 bisect_left(xs, x0 - _CLEAR) - 1)
            for j in range(bisect_left(ys, y-31), bisect_right(ys, y-5)):
                point = stride * j + i
                if self.xy[point]:
                    ports[2*point] = ((x0, ys[j]), abs(xs[i]-x0) + abs(ys[j]-y+18)*1.8)
            y0 = y + h * direction
            j = (bisect_right(ys, y0 + _CLEAR) if direction > 0 else
                 bisect_left(ys, y0 - _CLEAR) - 1)
            for i in range(bisect_left(xs, x-108), bisect_right(xs, x+108)):
                point = stride * j + i
                if self.xy[point]:
                    ports[2*point+1] = ((xs[i], y0), abs(ys[j]-y0) + abs(xs[i]-x)*1.65)
        return ports

    def wire(self, src, dst, target, allow_overlap=False):
        starts, ends = self.ports[src], self.ports[dst]
        occupied = self.used
        xy, neighbours = self.xy, self.neighbours
        tx, ty = target
        # A modest weight prevents long diagonal links from exhaustively
        # exploring every equivalent route around unrelated groups.
        def estimate(vertex):
            x, y = xy[vertex >> 1]
            dx = max(0, abs(x - tx) - _HALF_W)
            dy = max(0, abs(y - ty) - _HALF_H)
            return 1.065 * (dx + dy) + (_TURN if (dx if vertex & 1 else dy) else 0)

        queue, dist, prev = [], {}, {}
        # A congested future diagram can retry with a finite track-sharing
        # penalty. This never permits going through cards or headings.
        penalty = 4000 if allow_overlap else float('inf')
        inf = float('inf')
        for s, (_, cost) in starts.items():
            existing = occupied[s >> 1]
            if existing:
                cost += penalty if existing & (1 << (s & 1)) else _CROSS
            if cost < inf:
                heappush(queue, (cost + estimate(s), cost, s))
                dist[s] = cost
                prev[s] = None
        best, finish, end = inf, None, None
        while queue:
            estimate_total, cost, v = heappop(queue)
            if estimate_total >= best:
                break
            if cost > dist[v]:
                continue
            p, axis = v >> 1, v & 1
            existing = occupied[p]
            for u in (v, v ^ 1):
                if u not in ends:
                    continue
                total = cost + ends[u][1]
                if u != v:
                    total += self.bend[p] + (penalty if existing else 0)
                if total < best:
                    best, finish, end = total, v, u
            for u, length in neighbours[p]:
                alt = cost + length
                if (u & 1) != axis:
                    alt += self.bend[p] + (penalty if existing else 0)
                if alt >= dist.get(u, inf):
                    continue
                crossing = occupied[u >> 1]
                if crossing:
                    alt += penalty if crossing & (1 << (u & 1)) else _CROSS
                if alt < dist.get(u, inf) and alt < best:
                    dist[u] = alt
                    prev[u] = v
                    heappush(queue, (alt + estimate(u), alt, u))
        if finish is None:
            if not allow_overlap:
                return self.wire(src, dst, target, True)
            raise ValueError(f'No free route between {src} and {dst}. Check the card and label bounds.')
        # Reserve each point on both the arriving and departing axes.
        # Crossings then remain perpendicular, away from elbows.
        points = [ends[end][0]]
        v = finish
        while v is not None:
            occupied[v >> 1] |= (1 << (v & 1)) | (1 << (end & 1))
            points.append(xy[v >> 1])
            end, v = v, prev[v]
        points.append(starts[end][0])
        return _simplify(reversed(points))


def route(nodes, edges, obstacles):
    """Return one orthogonal point list per edge, preserving order and direction."""
    if not edges:
        return []
    grid = _Grid(nodes, obstacles)
    def rank(edge):
        a, b = edge[:2]
        x1, y1 = nodes[a]
        x2, y2 = nodes[b]
        return abs(x1-x2) + abs(y1-y2)
    result = [None] * len(edges)
    # Adjacent edges get the most legible ports before we lay the longer trunks.
    for i in sorted(range(len(edges)), key=lambda i: rank(edges[i])):
        src, dst = edges[i][:2]
        result[i] = grid.wire(src, dst, nodes[dst])
    return result
