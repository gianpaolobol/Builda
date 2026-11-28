from fractions import Fraction
import unittest

from builda.geometry import orientation, ring_orientation, validate_simple_ring


class GeometryTests(unittest.TestCase):
    def test_simple_concave_and_collinear_boundary(self):
        for ring in (
            [[0, 0], [2, 0], [2, 2], [1, 1], [0, 2], [0, 0]],
            [[0, 0], [1, 0], [2, 0], [2, 2], [0, 2], [0, 0]],
        ):
            self.assertGreater(validate_simple_ring(ring, 1000), 0)

    def test_crossings_overlaps_and_touches_are_rejected(self):
        rings = (
            [[0, 0], [3, 3], [0, 3], [2, 0], [0, 0]],
            [[0, 0], [3, 0], [1, 0], [3, 3], [0, 3], [0, 0]],
            [[0, 0], [3, 0], [3, 3], [1, 0], [0, 3], [0, 0]],
            [[0, 0], [3, 0], [3, 3], [0, 0], [0, 3], [0, 0]],
        )
        for ring in rings:
            with self.subTest(ring=ring), self.assertRaises(ValueError):
                validate_simple_ring(ring, 1000)

    def test_comparison_budget_exhaustion(self):
        with self.assertRaisesRegex(ValueError, "budget"):
            validate_simple_ring([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]], 0)

    def test_orientation_near_cancellation_matches_exact_float_geometry(self):
        a, b, c = (10.0, 44.0), (10.000001, 44.000001), (10.000002, 44.00000200000001)
        ax, ay = map(Fraction, a)
        bx, by = map(Fraction, b)
        cx, cy = map(Fraction, c)
        exact = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        self.assertEqual(orientation(a, b, c), (exact > 0) - (exact < 0))
    def test_underflow_area_uses_exact_predicate(self):
        ring = [[0.0, 0.0], [1e-200, 0.0], [0.0, 1e-200], [0.0, 0.0]]
        self.assertEqual(ring_orientation(ring), 1)
        self.assertEqual(ring_orientation(list(reversed(ring))), -1)
        self.assertGreater(validate_simple_ring(ring, 100), 0)
