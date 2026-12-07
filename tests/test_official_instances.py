"""Teston integrimin me të tri grafet zyrtare të ESA SpOC3."""

import unittest
from pathlib import Path

from torso_decomposition.evaluation import evaluate_solution
from torso_decomposition.graph import read_edge_list
from torso_decomposition.nsga2 import dominates, run_nsga2


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "official"
CASES = {
    "easy.gr": (1357, 2280),
    "medium.gr": (1399, 13799),
    "hard.gr": (2426, 253895),
}


def reference_esa_width(graph, ordering, t):
    """Kontroll i pavarur me bashkësi sipas hapave të eliminimit zyrtar."""
    position = {vertex: index for index, vertex in enumerate(ordering)}
    adjacency = [set(row) for row in graph.adjacency]
    width = 0
    for step, vertex in enumerate(ordering):
        later_neighbors = [neighbor for neighbor in adjacency[vertex] if position[neighbor] > step]
        degree = len(later_neighbors)
        if degree > 500:
            return 501
        if step >= t:
            width = max(width, degree)
        for index, left in enumerate(later_neighbors):
            for right in later_neighbors[index + 1 :]:
                adjacency[left].add(right)
                adjacency[right].add(left)
    return width


class OfficialInstanceTests(unittest.TestCase):
    def test_all_official_graphs_load_and_have_expected_dimensions(self):
        for filename, (expected_vertices, expected_edges) in CASES.items():
            with self.subTest(graph=filename):
                graph = read_edge_list(DATA / filename)
                self.assertEqual(graph.vertex_count, expected_vertices)
                self.assertEqual(sum(map(len, graph.adjacency)) // 2, expected_edges)

    def test_nsga2_returns_valid_nondominated_solutions_for_each_official_graph(self):
        for index, filename in enumerate(CASES):
            with self.subTest(graph=filename):
                graph = read_edge_list(DATA / filename)
                results = run_nsga2(graph, population_size=4, generations=1, seed=8300 + index)
                self.assertTrue(results)
                objectives = []
                for individual in results:
                    solution = individual.solution
                    self.assertEqual(len(solution.ordering), graph.vertex_count)
                    self.assertEqual(set(solution.ordering), set(range(graph.vertex_count)))
                    self.assertIn(solution.t, range(graph.vertex_count))
                    self.assertEqual(evaluate_solution(graph, solution), individual.objectives)
                    self.assertEqual(
                        individual.objectives[1],
                        reference_esa_width(graph, solution.ordering, solution.t),
                    )
                    objectives.append(individual.objectives)
                for i, left in enumerate(objectives):
                    for j, right in enumerate(objectives):
                        if i != j:
                            self.assertFalse(dominates(left, right))


if __name__ == "__main__":
    unittest.main()
