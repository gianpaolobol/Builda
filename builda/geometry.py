"""Bounded planar ring and polygon checks on validated finite coordinates."""

from fractions import Fraction
import heapq
from math import fsum

MAX_TOPOLOGY_COMPARISONS = 100_000


def orientation(a, b, c) -> int:
    left = (b[0] - a[0]) * (c[1] - a[1])
    right = (b[1] - a[1]) * (c[0] - a[0])
    determinant = left - right
    # Use exact arithmetic near cancellation for the supplied binary floats.
    if abs(determinant) <= 1e-12 * (abs(left) + abs(right)):
        ax, ay = map(Fraction, a)
        bx, by = map(Fraction, b)
        cx, cy = map(Fraction, c)
        determinant = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    return (determinant > 0) - (determinant < 0)

def ring_orientation(ring) -> int:
    ox, oy = ring[0]
    products = [
        ((a[0] - ox) * (b[1] - oy), (b[0] - ox) * (a[1] - oy))
        for a, b in zip(ring, ring[1:])
    ]
    area = fsum(left - right for left, right in products)
    if abs(area) <= 1e-12 * fsum(abs(left) + abs(right) for left, right in products):
        ox, oy = map(Fraction, ring[0])
        area = sum(
            (Fraction(a[0]) - ox) * (Fraction(b[1]) - oy)
            - (Fraction(b[0]) - ox) * (Fraction(a[1]) - oy)
            for a, b in zip(ring, ring[1:])
        )
    return (area > 0) - (area < 0)


def on_segment(a, b, point) -> bool:
    return (
        min(a[0], b[0]) <= point[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= point[1] <= max(a[1], b[1])
    )


def intersects(a, b, c, d) -> bool:
    first, second = orientation(a, b, c), orientation(a, b, d)
    third, fourth = orientation(c, d, a), orientation(c, d, b)
    return (
        (first == 0 and on_segment(a, b, c))
        or (second == 0 and on_segment(a, b, d))
        or (third == 0 and on_segment(c, d, a))
        or (fourth == 0 and on_segment(c, d, b))
        or (first * second < 0 and third * fourth < 0)
    )


def validate_simple_ring(ring: list[list[float]], max_comparisons: int) -> int:
    """Validate one planar closed exterior ring, returning comparisons used.

    Call after structural, finite-number and coordinate bounds validation.
    Nonadjacent contacts and adjacent overlaps are rejected. The caller shares
    the comparison budget across every ring in the tile.
    """
    points = ring[:-1]
    count = len(points)
    if len({tuple(point) for point in points}) != count:
        raise ValueError("Natural ring repeats an interior vertex.")
    for index, b in enumerate(points):
        a, c = points[index - 1], points[(index + 1) % count]
        if orientation(a, b, c) == 0 and (on_segment(a, b, c) or on_segment(b, c, a)):
            raise ValueError("Adjacent polygon edges overlap.")
    segments = sorted(
        (min(a[0], b[0]), max(a[0], b[0]), index, a, b)
        for index, (a, b) in enumerate(zip(ring, ring[1:]))
    )
    active = {}
    expirations = []
    comparisons = 0
    for left, right, index, a, b in segments:
        while expirations and expirations[0][0] < left:
            _, expired = heapq.heappop(expirations)
            active.pop(expired)
        for other, (c, d) in active.items():
            comparisons += 1
            if comparisons > max_comparisons:
                raise ValueError("Natural topology comparison budget exceeded.")
            if (index - other) % count in (1, count - 1):
                continue
            if max(a[1], b[1]) < min(c[1], d[1]) or max(c[1], d[1]) < min(a[1], b[1]):
                continue
            if intersects(a, b, c, d):
                raise ValueError("Natural polygon has crossing or touching edges.")
        active[index] = (a, b)
        heapq.heappush(expirations, (right, index))
    return comparisons


def validate_polygon_rings(outers, inners, max_comparisons):
    """Validate disjoint planar outer rings and strictly contained holes.

    Input rings must already have finite bounded coordinates and be closed.
    Returns (polygons, comparisons); polygons preserve input ring objects.
    Every segment comparison and point-location edge spends the shared budget.
    Cross-feature topology is deliberately outside this function's scope.
    """
    rings = outers + inners
    used = 0

    def spend():
        nonlocal used
        used += 1
        if used > max_comparisons:
            raise ValueError("Natural topology comparison budget exceeded.")

    for ring in rings:
        used += validate_simple_ring(ring, max_comparisons - used)
        if ring_orientation(ring) == 0:
            raise ValueError("Natural polygon has zero signed area.")
    if not outers:
        raise ValueError("Multipolygon requires an outer ring.")
    # Ring simplicity was checked above. Here check only pairs of distinct rings.
    if len(rings) > 1:
        segments = sorted(
            (min(a[0], b[0]), max(a[0], b[0]), r, i, a, b)
            for r, ring in enumerate(rings)
            for i, (a, b) in enumerate(zip(ring, ring[1:]))
        )
        active, expirations = {}, []
        for left, right, r, i, a, b in segments:
            while expirations and expirations[0][0] < left:
                _, key = heapq.heappop(expirations)
                active.pop(key)
            for (other, _), (c, d) in active.items():
                if other == r:
                    continue
                spend()
                if max(a[1], b[1]) < min(c[1], d[1]) or max(c[1], d[1]) < min(a[1], b[1]):
                    continue
                if intersects(a, b, c, d):
                    raise ValueError("Multipolygon rings cross or touch.")
            key = (r, i)
            active[key] = (a, b)
            heapq.heappush(expirations, (right, key))

    def inside(point, ring):
        winding = 0
        for a, b in zip(ring, ring[1:]):
            spend()
            turn = orientation(a, b, point)
            if turn == 0 and on_segment(a, b, point):
                raise ValueError("Multipolygon rings touch.")
            if a[1] <= point[1] < b[1] and turn > 0:
                winding += 1
            elif b[1] <= point[1] < a[1] and turn < 0:
                winding -= 1
        return winding != 0

    for index, group in enumerate((outers, inners)):
        for i, ring in enumerate(group):
            for other in group[:i]:
                if inside(ring[0], other) or inside(other[0], ring):
                    label = "Outer" if index == 0 else "Inner"
                    raise ValueError(f"{label} rings overlap or nest.")
    polygons = [[outer] for outer in outers]
    for hole in inners:
        containers = [i for i, outer in enumerate(outers) if inside(hole[0], outer)]
        if len(containers) != 1:
            raise ValueError("Each hole must lie strictly inside one outer ring.")
        polygons[containers[0]].append(hole)
    return polygons, used
