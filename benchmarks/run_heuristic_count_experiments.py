"""Krahason numra të ndryshëm renditjesh Minimum Degree me të njëjtat seed-e."""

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


GRAPHS = ("easy.gr", "medium.gr", "hard.gr")
HEURISTIC_COUNTS = (2, 4, 8)
SEEDS = range(10)
POPULATION_SIZE = 32
GENERATIONS = 20
MUTATION_RATE = 0.05
CSV_FIELDS = (
    "graph", "heuristic_count", "population_size", "generations",
    "mutation_rate", "seed", "esa_score", "hypervolume",
    "runtime_seconds", "pareto_count", "pareto_points", "status", "error",
)


def _run_one(data_directory: str, graph_name: str, heuristic_count: int, seed: int) -> dict[str, str]:
    """Ekzekuton një run dhe ruan score-in për një front me deri në 20 pika."""
    started = time.perf_counter()
    row = {
        "graph": graph_name,
        "heuristic_count": str(heuristic_count),
        "population_size": str(POPULATION_SIZE),
        "generations": str(GENERATIONS),
        "mutation_rate": str(MUTATION_RATE),
        "seed": str(seed),
    }
    try:
        graph = read_edge_list(Path(data_directory) / graph_name)
        front = run_nsga2(
            graph,
            population_size=POPULATION_SIZE,
            generations=GENERATIONS,
            mutation_rate=MUTATION_RATE,
            seed=seed,
            heuristic_init=True,
            heuristic_count=heuristic_count,
        )
        if not front:
            raise ValueError("NSGA-II returned an empty Pareto front")
        points_by_solution = {item.solution: item.objectives for item in front}
        selected = select_top_solutions(
            [item.solution for item in front], max_count=ESA_MAX_SOLUTIONS
        )
        points = [points_by_solution[solution] for solution in selected]
        score = esa_score(points, graph.vertex_count)
        row.update(
            esa_score=str(score),
            hypervolume=str(-score),
            runtime_seconds=f"{time.perf_counter() - started:.6f}",
            pareto_count=str(len(front)),
            pareto_points=json.dumps(points, separators=(",", ":")),
            status="ok",
            error="",
        )
    except Exception as error:
        row.update(
            esa_score="",
            hypervolume="",
            runtime_seconds=f"{time.perf_counter() - started:.6f}",
            pareto_count="0",
            pareto_points="[]",
            status="error",
            error=f"{type(error).__name__}: {error}",
        )
    return row


def _run_key(row: dict[str, str]) -> tuple[str, int, int]:
    return row["graph"], int(row["heuristic_count"]), int(row["seed"])


def _print_summary(rows: dict[tuple[str, int, int], dict[str, str]]) -> None:
    print("\nPërmbledhje: score më negativ dhe HV më i madh janë më të mirë")
    print("Grafi | Heuristika | Suksesshme | Best HV(seed) | Mesatarja HV | Mediana HV | Koha mes.(s)")
    for graph_name in GRAPHS:
        for count in HEURISTIC_COUNTS:
            group = [
                row for (graph, number, _), row in rows.items()
                if graph == graph_name and number == count and row["status"] == "ok"
            ]
            if not group:
                print(f"{graph_name} | {count} | 0 | pa rezultate")
                continue
            best = max(group, key=lambda row: int(row["hypervolume"]))
            values = [int(row["hypervolume"]) for row in group]
            runtimes = [float(row["runtime_seconds"]) for row in group]
            print(
                f"{graph_name} | {count} | {len(group)}/10 | "
                f"{best['hypervolume']} (seed {best['seed']}) | "
                f"{statistics.mean(values):.1f} | {statistics.median(values):.1f} | "
                f"{statistics.mean(runtimes):.2f}"
            )


def _load_existing_count_eight_runs() -> list[dict[str, str]]:
    """Përdor rezultatet ekzistuese për count 8 pa i ekzekutuar përsëri."""
    source_path = PROJECT_ROOT / "benchmarks" / "heuristic_init_experiments.csv"
    if not source_path.is_file():
        return []
    imported = []
    with source_path.open("r", newline="", encoding="utf-8-sig") as source:
        for old in csv.DictReader(source):
            if (
                old.get("status") != "ok"
                or old.get("heuristic_init", "").lower() != "true"
                or int(old.get("population_size", 0)) != POPULATION_SIZE
                or int(old.get("generations", 0)) != GENERATIONS
                or float(old.get("mutation_rate", -1)) != MUTATION_RATE
                or old.get("graph") not in GRAPHS
                or int(old.get("seed", -1)) not in SEEDS
            ):
                continue
            imported.append({
                "graph": old["graph"],
                "heuristic_count": "8",
                "population_size": str(POPULATION_SIZE),
                "generations": str(GENERATIONS),
                "mutation_rate": str(MUTATION_RATE),
                "seed": old["seed"],
                "esa_score": old["esa_score"],
                "hypervolume": old["hypervolume"],
                "runtime_seconds": old["runtime_seconds"],
                "pareto_count": "",
                "pareto_points": old["pareto_points"],
                "status": "ok",
                "error": "",
            })
    return imported


def run_experiments(data_directory: Path, output_path: Path, workers: int = 4):
    """Ekzekuton run-et dhe ruan secilin rezultat menjëherë në CSV."""
    if workers < 1:
        raise ValueError("workers must be at least 1")
    data_directory = data_directory.resolve()
    output_path = output_path.resolve()
    protected = {
        (PROJECT_ROOT / "results" / "official_benchmark.csv").resolve(),
        (PROJECT_ROOT / "benchmarks" / "mutation_experiments.csv").resolve(),
        (PROJECT_ROOT / "benchmarks" / "pop_gen_experiments.csv").resolve(),
        (PROJECT_ROOT / "benchmarks" / "heuristic_init_experiments.csv").resolve(),
    }
    if output_path in protected:
        raise ValueError("Choose a new output file; existing experiment results are protected")
    if output_path.suffix.lower() != ".csv":
        raise ValueError("output path must end in .csv")
    missing = [name for name in GRAPHS if not (data_directory / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing official graphs: {', '.join(missing)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    rows = {}
    if output_path.exists() and output_path.stat().st_size:
        with output_path.open("r", newline="", encoding="utf-8") as source:
            reader = csv.DictReader(source)
            if tuple(reader.fieldnames or ()) != CSV_FIELDS:
                raise ValueError("Existing experiment CSV has unexpected columns")
            rows = {_run_key(row): row for row in reader}

    imported = []
    for row in _load_existing_count_eight_runs():
        key = _run_key(row)
        if key not in rows:
            rows[key] = row
            imported.append(row)

    tasks = [
        (str(data_directory), graph_name, count, seed)
        for graph_name in GRAPHS
        for count in HEURISTIC_COUNTS
        for seed in SEEDS
        if rows.get((graph_name, count, seed), {}).get("status") != "ok"
    ]
    needs_header = not output_path.exists() or output_path.stat().st_size == 0
    with output_path.open("a", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=CSV_FIELDS)
        if needs_header:
            writer.writeheader()
            destination.flush()
            os.fsync(destination.fileno())
        for row in imported:
            writer.writerow(row)
            destination.flush()
            os.fsync(destination.fileno())
            print(
                f"Imported existing heuristic_count=8 baseline: "
                f"{row['graph']} seed={row['seed']} HV={row['hypervolume']}",
                flush=True,
            )
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(_run_one, *task): task
                for task in tasks
            }
            for future in as_completed(futures):
                row = future.result()
                writer.writerow(row)
                destination.flush()
                os.fsync(destination.fileno())
                rows[_run_key(row)] = row
                print(
                    f"{row['graph']} heuristic_count={row['heuristic_count']} "
                    f"seed={row['seed']} status={row['status']} "
                    f"HV={row['hypervolume']} time={row['runtime_seconds']}s",
                    flush=True,
                )

    _print_summary(rows)
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PROJECT_ROOT / "data" / "official")
    parser.add_argument(
        "--output", type=Path,
        default=Path(__file__).resolve().parent / "heuristic_count_experiments.csv",
    )
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    rows = run_experiments(args.data, args.output, args.workers)
    print(f"\nRezultatet u ruajtën te {args.output}")
    if len(rows) != 90 or any(row["status"] != "ok" for row in rows.values()):
        raise SystemExit("Expected 90 successful runs; inspect the CSV for errors")


if __name__ == "__main__":
    main()
