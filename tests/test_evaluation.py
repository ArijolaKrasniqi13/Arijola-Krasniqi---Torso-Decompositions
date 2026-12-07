import unittest

from torso_decomposition.evaluation import Solution, evaluate_solution, torso_width
from torso_decomposition.graph import Graph


class EvaluationTests(unittest.TestCase):
    @staticmethod
    def reference_width(graph, ordering, t):
        """Version i thjeshtë me bashkësi për krahasim në graf të vogël."""
        position = {vertex: index for index, vertex in enumerate(ordering)}
        adjacency = [set(row) for row in graph.adjacency]
        for vertex in ordering:
            later = [neighbor for neighbor in adjacency[vertex] if position[neighbor] > position[vertex]]
            for index, left in enumerate(later):
                for right in later[index + 1 :]:
                    adjacency[left].add(right)
                    adjacency[right].add(left)
        return max(
            sum(position[neighbor] > position[vertex] for neighbor in adjacency[vertex])
            for vertex in ordering[t:]
        )

    def test_width_on_triangle_is_two(self):
        graph = Graph.from_edges([(0, 1), (1, 2), (0, 2)])
        self.assertEqual(torso_width(graph, (0, 1, 2), 0), 2)

    def test_fill_edges_complete_later_neighbors(self):
        # Eliminimi i kulmit 0 lidh kulmet 1 dhe 2; secili ka shkallë 1.
        graph = Graph.from_edges([(0, 1), (0, 2)])
        self.assertEqual(torso_width(graph, (0, 1, 2), 1), 1)

    def test_bitset_evaluator_matches_reference_across_orderings(self):
        graph = Graph.from_edges([(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (1, 4)])
        orderings = [(0, 1, 2, 3, 4), (4, 2, 0, 3, 1), (1, 3, 4, 0, 2)]
        for ordering in orderings:
            for threshold in range(graph.vertex_count):
                self.assertEqual(
                    torso_width(graph, ordering, threshold),
                    self.reference_width(graph, ordering, threshold),
                )

    def test_single_vertex_and_threshold_bounds(self):
        graph = Graph.from_edges([], vertex_count=1)
        self.assertEqual(torso_width(graph, (0,), 0), 0)
        with self.assertRaises(ValueError):
            torso_width(graph, (0,), 1)

    def test_esa_width_cap_applies_even_before_torso(self):
        # Kulmi i parë e kalon kufirin edhe kur pragu t e lë jashtë torzos.
        graph = Graph.from_edges(((0, vertex) for vertex in range(1, 502)), 502)
        self.assertEqual(torso_width(graph, tuple(range(502)), 501), 501)

    def test_width_exactly_500_is_not_capped(self):
        graph = Graph.from_edges(((0, vertex) for vertex in range(1, 501)), 501)
        self.assertEqual(torso_width(graph, tuple(range(501)), 0), 500)

    def test_objectives_and_invalid_solution(self):
        graph = Graph.from_edges([(0, 1), (1, 2)])
        self.assertEqual(evaluate_solution(graph, Solution((0, 1, 2), 1)), (1, 1))
        with self.assertRaises(ValueError):
            torso_width(graph, (0, 0, 2), 0)
        with self.assertRaises(ValueError):
            torso_width(graph, (0, 1, 2), True)
        with self.assertRaises(ValueError):
            torso_width(graph, (0, "1", 2), 0)


if __name__ == "__main__":
    unittest.main()
