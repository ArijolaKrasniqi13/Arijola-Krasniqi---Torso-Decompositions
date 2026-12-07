import unittest
from pathlib import Path

from benchmarks.run_benchmarks import run_benchmarks


class BenchmarkSafetyTests(unittest.TestCase):
    def test_benchmark_refuses_to_overwrite_an_input_graph(self):
        root = Path(__file__).resolve().parents[1]
        data_directory = root / "data" / "official"
        graph_path = data_directory / "easy.gr"
        original_contents = graph_path.read_bytes()

        with self.assertRaises(ValueError):
            run_benchmarks(data_directory, graph_path, 2, 0, 7)

        self.assertEqual(graph_path.read_bytes(), original_contents)

    def test_benchmark_output_must_be_csv(self):
        root = Path(__file__).resolve().parents[1]
        with self.assertRaises(ValueError):
            run_benchmarks(
                root / "data" / "official",
                root / "results" / "my_submission.json",
                2,
                0,
                7,
            )


if __name__ == "__main__":
    unittest.main()
