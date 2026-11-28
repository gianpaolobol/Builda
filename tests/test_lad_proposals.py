import unittest

from benchmarks.bologna_candidates import _integer_median, generate_candidates
from builda.contracts import Case
from builda.program import Program


class LADProposalTests(unittest.TestCase):
    def test_coordinate_minimum_matches_exhaustive_integer_search(self):
        for column in ([1, 1, 1], [-2, 1, 3], [0, 0, 0], [1e-320, 1, -1]):
            residuals = [3.5, -7, 4]
            coefficient = _integer_median(column, residuals, 0)
            objective = lambda value: sum(abs(y - value * x) for x, y in zip(column, residuals))
            self.assertLessEqual(
                objective(coefficient), min(objective(value) for value in range(-100, 101)) + 1e-12
            )

    def test_affine_recovery_and_replay(self):
        rows = tuple(Case((x,), 1.5 * x + 0.7) for x in range(-8, 9))
        first = generate_candidates(rows)
        self.assertEqual(first, generate_candidates(rows))
        self.assertIn(Program((15,), 7), first)
        self.assertLessEqual(len(first), 32)

    def test_constant_is_robust_to_isolated_label_outlier(self):
        rows = tuple(Case((0,), y) for y in (1, 1, 1, 1, 9999))
        self.assertIn(Program((0,), 10), generate_candidates(rows))
        with self.assertRaises(ValueError):
            generate_candidates((Case((0,), float("nan")),))
