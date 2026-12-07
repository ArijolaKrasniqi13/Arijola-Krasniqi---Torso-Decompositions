import json
import tempfile
import unittest
from pathlib import Path

from torso_decomposition.evaluation import Solution
from torso_decomposition.exporter import (
    ESA_CHALLENGE_ID,
    export_solutions_json,
    export_to_esa_json,
    select_top_solutions,
)


class ExporterTests(unittest.TestCase):
    def test_exports_official_and_project_json_formats(self):
        solutions = [Solution((2, 0, 1), 0), Solution((0, 2, 1), 1)]
        with tempfile.TemporaryDirectory() as directory:
            official_path = Path(directory) / "esa.json"
            project_path = Path(directory) / "project.json"
            export_to_esa_json(
                "small-graph", solutions, official_path,
                name="Test local", description="Shembull i vlefshëm",
            )
            export_solutions_json("small-graph", solutions, project_path)
            official = json.loads(official_path.read_text(encoding="utf-8"))
            project = json.loads(project_path.read_text(encoding="utf-8"))

        self.assertEqual(official[0]["challenge"], ESA_CHALLENGE_ID)
        self.assertEqual(official[0]["problem"], "small-graph")
        self.assertEqual(official[0]["name"], "Test local")
        self.assertEqual(official[0]["description"], "Shembull i vlefshëm")
        self.assertEqual(
            set(official[0]),
            {"decisionVector", "problem", "challenge", "name", "description"},
        )
        self.assertEqual(official[0]["decisionVector"], [[2, 0, 1, 0], [0, 2, 1, 1]])
        self.assertEqual(project["problem"], "small-graph")
        self.assertEqual(project["solutions"], [
            {"permutation": [2, 0, 1], "t": 0},
            {"permutation": [0, 2, 1], "t": 1},
        ])

    def test_cap_selects_spread_and_removes_exact_duplicates(self):
        solutions = [
            Solution(tuple((vertex + shift) % 30 for vertex in range(30)), shift)
            for shift in range(30)
        ]
        solutions.append(solutions[0])
        selected = select_top_solutions(solutions, max_count=20)

        self.assertEqual(len(selected), 20)
        self.assertEqual(selected[0].t, 0)
        self.assertEqual(selected[-1].t, 29)
        self.assertEqual(len({(solution.ordering, solution.t) for solution in selected}), 20)
        gaps = [right.t - left.t for left, right in zip(selected, selected[1:])]
        self.assertLessEqual(max(gaps) - min(gaps), 1)

    def test_invalid_permutations_thresholds_and_limits_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            output_path = Path(directory) / "invalid.json"
            with self.assertRaises(ValueError):
                export_to_esa_json("small-graph", [Solution((0, 0), 0)], output_path)
            with self.assertRaises(ValueError):
                export_to_esa_json("small-graph", [Solution((0, 1), -1)], output_path)
            with self.assertRaises(ValueError):
                export_to_esa_json("small-graph", [Solution((0, 1), 0)], output_path, max_count=21)
            with self.assertRaises(ValueError):
                export_to_esa_json("small-graph", [Solution((0, 1), 0)], output_path, name=7)
            with self.assertRaises(ValueError):
                export_to_esa_json("small-graph", [Solution((0.0, 1), 0)], output_path)
            self.assertFalse(output_path.exists())


if __name__ == "__main__":
    unittest.main()
