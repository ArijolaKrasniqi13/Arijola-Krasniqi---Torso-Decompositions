import unittest

from torso_decomposition.scoring import esa_score, hypervolume_2d


class ScoringTests(unittest.TestCase):
    def test_hypervolume_of_one_rectangle(self):
        self.assertEqual(hypervolume_2d([(2, 3)], (10, 10)), 56)

    def test_empty_points_and_reference_boundary(self):
        self.assertEqual(hypervolume_2d([], (10, 10)), 0)
        self.assertEqual(hypervolume_2d([(10, 10)], (10, 10)), 0)
        self.assertEqual(hypervolume_2d([(0, 0)], (1, 1)), 1)

    def test_overlapping_and_dominated_points_are_counted_once(self):
        points = [(2, 2), (3, 3), (2, 2)]
        self.assertEqual(hypervolume_2d(points, (5, 5)), 9)

    def test_known_esa_scores_for_official_graph_fronts(self):
        self.assertEqual(esa_score([(2, 56), (1233, 18)], 1357), -1_767_567)
        self.assertEqual(esa_score([(1, 501)], 1399), -1_255_404)
        self.assertEqual(esa_score([(116, 501)], 2426), -4_446_750)

    def test_invalid_points_and_objectives_are_rejected(self):
        with self.assertRaises(ValueError):
            hypervolume_2d([(11, 2)], (10, 10))
        with self.assertRaises(ValueError):
            hypervolume_2d([(1, 2, 3)], (10, 10))
        with self.assertRaises(ValueError):
            esa_score([(-1, 2)], 10)
        with self.assertRaises(ValueError):
            esa_score([(1, 2)], 0)


if __name__ == "__main__":
    unittest.main()
