import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from torso_decomposition import main as main_module
from torso_decomposition.evaluation import Solution
from torso_decomposition.nsga2 import Individual


class MainCliTests(unittest.TestCase):
    def test_official_problem_id_is_inferred_for_all_official_graphs(self):
        data_directory = Path(__file__).resolve().parents[1] / "data" / "official"
        expected_ids = {
            "easy.gr": "small-graph",
            "medium.gr": "medium-graph",
            "hard.gr": "large-graph",
        }
        for filename, problem_id in expected_ids.items():
            with self.subTest(graph=filename):
                cli_args = [
                    "torso-main", str(data_directory / filename), "--population", "2",
                    "--generations", "0", "--export-json", "unused.json",
                    "--submission-name", "Prove", "--submission-description", "Test",
                ]
                with patch.object(sys, "argv", cli_args):
                    with patch.object(main_module, "run_nsga2", return_value=[]):
                        with patch.object(main_module, "export_to_esa_json") as export_json:
                            main_module.main()
                self.assertEqual(export_json.call_args.args[0], problem_id)
                self.assertEqual(export_json.call_args.kwargs["name"], "Prove")
                self.assertEqual(export_json.call_args.kwargs["description"], "Test")

    def test_mutation_rate_flag_is_forwarded_to_nsga2(self):
        graph_path = Path(__file__).resolve().parents[1] / "examples" / "small_graph.txt"
        cli_args = [
            "torso-main",
            str(graph_path),
            "--population", "2",
            "--generations", "0",
            "--mutation-rate", "0.25",
        ]
        with patch.object(sys, "argv", cli_args):
            with patch.object(main_module, "run_nsga2", return_value=[]) as run_search:
                main_module.main()

        self.assertEqual(run_search.call_args.args[1:3], (2, 0))
        self.assertEqual(run_search.call_args.kwargs["mutation_rate"], 0.25)
        self.assertEqual(run_search.call_args.kwargs["seed"], 7)

    def test_heuristic_init_flag_is_forwarded(self):
        graph_path = Path(__file__).resolve().parents[1] / "examples" / "small_graph.txt"
        cli_args = ["torso-main", str(graph_path), "--population", "2", "--generations", "0", "--heuristic-init"]
        with patch.object(sys, "argv", cli_args):
            with patch.object(main_module, "run_nsga2", return_value=[]) as run_search:
                main_module.main()
        self.assertTrue(run_search.call_args.kwargs["heuristic_init"])

    def test_heuristic_count_flag_is_forwarded(self):
        graph_path = Path(__file__).resolve().parents[1] / "examples" / "small_graph.txt"
        cli_args = [
            "torso-main", str(graph_path), "--population", "8", "--generations", "0",
            "--heuristic-init", "--heuristic-count", "4",
        ]
        with patch.object(sys, "argv", cli_args):
            with patch.object(main_module, "run_nsga2", return_value=[]) as run_search:
                main_module.main()
        self.assertEqual(run_search.call_args.kwargs["heuristic_count"], 4)

    def test_cli_prints_evaluator_score(self):
        graph_path = Path(__file__).resolve().parents[1] / "examples" / "small_graph.txt"
        individual = Individual(Solution(tuple(range(6)), 1), (1, 2))
        cli_args = ["torso-main", str(graph_path), "--population", "2", "--generations", "0"]
        output = StringIO()
        with patch.object(sys, "argv", cli_args):
            with patch.object(main_module, "run_nsga2", return_value=[individual]):
                with redirect_stdout(output):
                    main_module.main()
        self.assertIn("Pikët ESA (hypervolume negativ): -20", output.getvalue())


if __name__ == "__main__":
    unittest.main()
