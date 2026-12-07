import random
import unittest

from torso_decomposition.evaluation import Solution, torso_width
from torso_decomposition.graph import Graph
from torso_decomposition.nsga2 import (
    Individual,
    assign_crowding_distance,
    crossover,
    dominates,
    mutate,
    non_dominated_sort,
    pareto_front,
    run_nsga2,
    tournament_selection,
    _minimum_degree_ordering,
)


class NSGA2Tests(unittest.TestCase):
    @staticmethod
    def _star_graph(vertex_count):
        return Graph.from_edges(
            [(0, leaf) for leaf in range(1, vertex_count)],
            vertex_count=vertex_count,
        )

    @staticmethod
    def _reference_minimum_degree(graph):
        fqinjte = [set(row) for row in graph.adjacency]
        te_mbeturat = set(range(graph.vertex_count))
        renditja = []
        while te_mbeturat:
            shkalla_minimale = min(
                len(fqinjte[kulmi] & te_mbeturat) for kulmi in te_mbeturat
            )
            kulmi = min(
                kulmi for kulmi in te_mbeturat
                if len(fqinjte[kulmi] & te_mbeturat) == shkalla_minimale
            )
            fqinjet = fqinjte[kulmi] & te_mbeturat
            fqinjet = list(fqinjet)
            for indeks, a in enumerate(fqinjet):
                for b in fqinjet[indeks + 1:]:
                    fqinjte[a].add(b)
                    fqinjte[b].add(a)
            renditja.append(kulmi)
            te_mbeturat.remove(kulmi)
        return tuple(renditja)

    def test_minimum_degree_ordering_is_valid_and_breaks_width_cap(self):
        # Me 501 gjethe, qendra e para kalon kufirin; Minimum Degree nis me gjethet.
        graph = self._star_graph(502)
        ordering = _minimum_degree_ordering(graph, random.Random(5), False)
        self.assertEqual(len(ordering), graph.vertex_count)
        self.assertEqual(set(ordering), set(range(graph.vertex_count)))
        self.assertEqual(torso_width(graph, ordering, 0), 1)
        self.assertEqual(torso_width(graph, (0, *range(1, 502)), 0), 501)

    def test_bitset_minimum_degree_matches_simple_reference(self):
        graph = Graph.from_edges(
            [(0, 1), (0, 2), (1, 3), (2, 3), (2, 4), (3, 5), (4, 5)]
        )
        self.assertEqual(
            _minimum_degree_ordering(graph, random.Random(8), False),
            self._reference_minimum_degree(graph),
        )

    def test_heuristic_initialization_produces_valid_solutions_and_breaks_cap(self):
        graph = self._star_graph(502)
        front = run_nsga2(
            graph, population_size=8, generations=0, mutation_rate=0.05,
            seed=11, heuristic_init=True,
        )
        self.assertTrue(front)
        for individual in front:
            ordering = individual.solution.ordering
            self.assertEqual(len(ordering), graph.vertex_count)
            self.assertEqual(set(ordering), set(range(graph.vertex_count)))
            self.assertIn(individual.solution.t, range(graph.vertex_count))
        self.assertTrue(any(width < 501 for _, width in (item.objectives for item in front)))

    def test_default_and_explicit_false_keep_standard_initialization(self):
        graph = Graph.from_edges([(0, 1), (1, 2), (2, 3), (3, 0)])
        default = run_nsga2(graph, population_size=10, generations=3, seed=17)
        explicit_false = run_nsga2(
            graph, population_size=10, generations=3, seed=17, heuristic_init=False
        )
        self.assertEqual(default, explicit_false)

    def test_heuristic_count_is_configurable_and_validated(self):
        graph = Graph.from_edges([(0, 1), (1, 2), (2, 3), (3, 0)])
        default = run_nsga2(
            graph, population_size=8, generations=0, seed=23, heuristic_init=True
        )
        explicit_default = run_nsga2(
            graph, population_size=8, generations=0, seed=23,
            heuristic_init=True, heuristic_count=2,
        )
        two_heuristics = run_nsga2(
            graph, population_size=8, generations=0, seed=23,
            heuristic_init=True, heuristic_count=4,
        )
        self.assertEqual(default, explicit_default)
        self.assertTrue(two_heuristics)
        for invalid_count in (0, 9, True, 2.5):
            with self.subTest(count=invalid_count), self.assertRaises(ValueError):
                run_nsga2(
                    graph, population_size=8, generations=0, seed=23,
                    heuristic_init=True, heuristic_count=invalid_count,
                )
        with self.assertRaises(ValueError):
            run_nsga2(graph, population_size=8, generations=0, heuristic_count=2)

    def test_dominance_and_front_ranks(self):
        self.assertTrue(dominates((1, 2), (2, 3)))
        self.assertFalse(dominates((1, 3), (2, 2)))
        population = [Individual(Solution((0,), 0), obj) for obj in [(1, 3), (2, 2), (3, 3)]]
        fronts = non_dominated_sort(population)
        self.assertEqual({item.objectives for item in fronts[0]}, {(1, 3), (2, 2)})
        self.assertEqual(population[2].rank, 1)

    def test_crowding_keeps_extremes_and_tournament_prefers_rank(self):
        front = [Individual(Solution((0,), 0), (i, 4 - i)) for i in range(4)]
        assign_crowding_distance(front)
        self.assertEqual(front[0].crowding_distance, float("inf"))
        self.assertEqual(front[-1].crowding_distance, float("inf"))
        self.assertTrue(all(item.crowding_distance > 0 for item in front[1:-1]))
        best = Individual(Solution((0,), 0), (0, 0), rank=0, crowding_distance=0)
        worse = Individual(Solution((1,), 0), (1, 1), rank=1, crowding_distance=100)
        self.assertIs(tournament_selection([best, worse], random.Random(1)), best)

    def test_crossover_and_mutation_preserve_permutation_and_t(self):
        one = Solution((0, 1, 2, 3), 1)
        two = Solution((3, 2, 1, 0), 3)
        for child in crossover(one, two, random.Random(2)):
            self.assertEqual(set(child.ordering), set(range(4)))
            self.assertIn(child.t, range(4))
        changed = mutate(one, random.Random(3), 1.0)
        self.assertEqual(set(changed.ordering), set(range(4)))
        self.assertIn(changed.t, range(4))

    def test_run_returns_unique_nondominated_solutions_deterministically(self):
        graph = Graph.from_edges([(0, 1), (0, 2), (1, 2), (1, 3), (2, 3)])
        first = run_nsga2(graph, population_size=12, generations=5, seed=12)
        second = run_nsga2(graph, population_size=12, generations=5, seed=12)
        self.assertEqual([item.objectives for item in first], [item.objectives for item in second])
        self.assertEqual(len({item.objectives for item in first}), len(first))
        self.assertEqual(first, pareto_front(first))

if __name__ == "__main__":
    unittest.main()
