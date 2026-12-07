"""Krahason inicializimin Minimum Degree me 10 seed-e për secilin graf zyrtar."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
import json
import os
from pathlib import Path
import statistics
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from torso_decomposition.exporter import ESA_MAX_SOLUTIONS, select_top_solutions
from torso_decomposition.graph import read_edge_list
from torso_decomposition.nsga2 import run_nsga2
from torso_decomposition.scoring import esa_score


OFFICIAL_GRAPHS = ("easy.gr", "medium.gr", "hard.gr")
POPULATION_SIZE = 32
GENERATIONS = 20
MUTATION_RATE = 0.05
SEEDS = range(10)
CSV_FIELDS = (
    "graph", "configuration", "population_size", "generations", "mutation_rate",
    "heuristic_init", "seed", "esa_score", "hypervolume", "runtime_seconds",
    "pareto_points", "status", "error",
)


def _run_one(data_directory: str, graph_name: str, seed: int) -> dict[str, str]:
    started = time.perf_counter()
    try:
        graph = read_edge_list(Path(data_directory) / graph_name)
        front = run_nsga2(
            graph,
            population_size=POPULATION_SIZE,
            generations=GENERATIONS,
            mutation_rate=MUTATION_RATE,
            seed=seed,
            heuristic_init=True,
        )
        elapsed = time.perf_counter() - started
        if not front:
            raise ValueError("NSGA-II returned an empty Pareto front")
        zgjidhjet = select_top_solutions(
            [ind.solution for ind in front], max_count=ESA_MAX_SOLUTIONS
        )
        objektivat = {ind.solution: ind.objectives for ind in front}
        pikat = [objektivat[zgjidhja] for zgjidhja in zgjidhjet]
        score = esa_score(pikat, graph.vertex_count)
        return {
            "graph": graph_name,
            "configuration": "pop32_gen20_heuristic",
            "population_size": str(POPULATION_SIZE),
            "generations": str(GENERATIONS),
            "mutation_rate": str(MUTATION_RATE),
            "heuristic_init": "true",
            "seed": str(seed),
            "esa_score": str(score),
            "hypervolume": str(-score),
            "runtime_seconds": f"{elapsed:.6f}",
            "pareto_points": json.dumps(pikat, separators=(",", ":")),
            "status": "ok",
            "error": "",
        }
    except Exception as error:
        return {
            "graph": graph_name,
            "configuration": "pop32_gen20_heuristic",
            "population_size": str(POPULATION_SIZE),
            "generations": str(GENERATIONS),
            "mutation_rate": str(MUTATION_RATE),
            "heuristic_init": "true",
            "seed": str(seed),
            "esa_score": "",
            "hypervolume": "",
            "runtime_seconds": f"{time.perf_counter() - started:.6f}",
            "pareto_points": "[]",
            "status": "error",
            "error": f"{type(error).__name__}: {error}",
        }


def _print_summary(rows: list[dict[str, str]]) -> None:
    print("\nPërmbledhje (ESA score negativ: vlera më e ulët është më e mirë)")
    print("Grafi | Best score | Seed | Mesatarja | Mediana | Koha mes. (s) | width < 501")
    for graph_name in OFFICIAL_GRAPHS:
        group = [r for r in rows if r["graph"] == graph_name and r["status"] == "ok"]
        if not group:
            print(f"{graph_name} | pa rezultate të suksesshme")
            continue
        best = min(group, key=lambda r: int(r["esa_score"]))
        scores = [int(r["esa_score"]) for r in group]
        times = [float(r["runtime_seconds"]) for r in group]
        points = json.loads(best["pareto_points"])
        has_below_cap = any(width < 501 for _, width in points)
        print(
            f"{graph_name} | {best['esa_score']} | {best['seed']} | "
            f"{statistics.mean(scores):.2f} | {statistics.median(scores):.2f} | "
            f"{statistics.mean(times):.3f} | {has_below_cap}"
        )
        print(f"  Fronti më i mirë (t, width): {points}")


def run_experiments(data_directory: Path, output_path: Path, workers: int) -> list[dict[str, str]]:
    if workers < 1:
        raise ValueError("workers must be at least 1")
    data_directory = data_directory.resolve()
    output_path = output_path.resolve()
    if output_path in {
        (PROJECT_ROOT / "results" / "official_benchmark.csv").resolve(),
        (PROJECT_ROOT / "benchmarks" / "mutation_experiments.csv").resolve(),
        (PROJECT_ROOT / "benchmarks" / "pop_gen_experiments.csv").resolve(),
    }:
        raise ValueError("Output path would overwrite an existing benchmark")
    missing = [name for name in OFFICIAL_GRAPHS if not (data_directory / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing official graphs: {', '.join(missing)}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows_by_run: dict[tuple[str, int], dict[str, str]] = {}
    if output_path.exists() and output_path.stat().st_size:
        with output_path.open("r", newline="", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            if tuple(reader.fieldnames or ()) != CSV_FIELDS:
                raise ValueError(f"CSV-ja ekzistuese ka fusha të papritura: {output_path}")
            for row in reader:
                key = (row["graph"], int(row["seed"]))
                rows_by_run[key] = row

    tasks = [
        (str(data_directory), name, seed)
        for name in OFFICIAL_GRAPHS
        for seed in SEEDS
        if rows_by_run.get((name, seed), {}).get("status") != "ok"
    ]
    needs_header = not output_path.exists() or output_path.stat().st_size == 0
    with output_path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_FIELDS)
        if needs_header:
            writer.writeheader()
            csv_file.flush()
            os.fsync(csv_file.fileno())
        with ProcessPoolExecutor(max_workers=workers) as executor:
            future_tasks = {executor.submit(_run_one, *task): task for task in tasks}
            for future in as_completed(future_tasks):
                row = future.result()
                writer.writerow(row)
                csv_file.flush()
                os.fsync(csv_file.fileno())
                rows_by_run[(row["graph"], int(row["seed"]))] = row
                print(
                    f"{row['graph']} seed={row['seed']} status={row['status']} "
                    f"score={row['esa_score']} runtime={row['runtime_seconds']}s",
                    flush=True,
                )
    rows = [rows_by_run[key] for key in sorted(rows_by_run)]
    _print_summary(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PROJECT_ROOT / "data" / "official")
    parser.add_argument(
        "--output", type=Path,
        default=Path(__file__).resolve().parent / "heuristic_init_experiments.csv",
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    rows = run_experiments(args.data, args.output, args.workers)
    print(f"\nRezultatet u ruajtën te {args.output}")
    if len(rows) != 30 or any(row["status"] != "ok" for row in rows):
        raise SystemExit("Expected 30 successful runs; inspect the CSV for errors")


if __name__ == "__main__":
    main()
