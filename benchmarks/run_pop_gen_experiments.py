"""Krahason popullatat dhe gjeneratat me seed-e të çiftuara."""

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


GRAFIT_ZYRTARE = ("easy.gr", "medium.gr", "hard.gr")
SEED_ET = range(10)
KONFIGURIMET = (("pop64_gen20", 64, 20), ("pop32_gen40", 32, 40))
# Faza A favorizoi 0.05 për Easy dhe Medium; Hard pati barazi te rezultati më i mirë,
# ndaj u zgjodh 0.05 si norma me mesataren më të mirë për atë graf.
NORMA_MUTACIONIT = {emri: 0.05 for emri in GRAFIT_ZYRTARE}
FUSHAT_CSV = (
    "graph", "configuration", "population_size", "generations", "seed",
    "mutation_rate", "esa_score", "hypervolume", "runtime_seconds",
    "pareto_points", "status", "error",
)


def _eksperiment_nje(
    data_directory: str,
    graph_name: str,
    configuration: str,
    population_size: int,
    generations: int,
    seed: int,
    mutation_rate: float,
) -> dict[str, str]:
    """Ekzekuton një run të vetëm brenda një procesi punues."""
    started = time.perf_counter()
    try:
        graph = read_edge_list(Path(data_directory) / graph_name)
        front = run_nsga2(
            graph,
            population_size=population_size,
            generations=generations,
            mutation_rate=mutation_rate,
            seed=seed,
        )
        runtime = time.perf_counter() - started
        if not front:
            raise ValueError("NSGA-II returned an empty Pareto front")

        selected_solutions = select_top_solutions(
            [individual.solution for individual in front],
            max_count=ESA_MAX_SOLUTIONS,
        )
        objectives_by_solution = {
            individual.solution: individual.objectives for individual in front
        }
        local_points = [objectives_by_solution[solution] for solution in selected_solutions]
        score = esa_score(local_points, graph.vertex_count)
        return {
            "graph": graph_name,
            "configuration": configuration,
            "population_size": str(population_size),
            "generations": str(generations),
            "seed": str(seed),
            "mutation_rate": f"{mutation_rate:.12g}",
            "esa_score": str(score),
            "hypervolume": str(-score),
            "runtime_seconds": f"{runtime:.6f}",
            "pareto_points": json.dumps(local_points, separators=(",", ":")),
            "status": "ok",
            "error": "",
        }
    except Exception as error:
        return {
            "graph": graph_name,
            "configuration": configuration,
            "population_size": str(population_size),
            "generations": str(generations),
            "seed": str(seed),
            "mutation_rate": f"{mutation_rate:.12g}",
            "esa_score": "",
            "hypervolume": "",
            "runtime_seconds": f"{time.perf_counter() - started:.6f}",
            "pareto_points": "[]",
            "status": "error",
            "error": f"{type(error).__name__}: {error}",
        }


def _run_key(row: dict[str, str]) -> str:
    return f"{row['graph']}|{row['configuration']}|{row['seed']}"


def _read_previous(output_path: Path) -> dict[str, dict[str, str]]:
    if not output_path.exists() or output_path.stat().st_size == 0:
        return {}
    with output_path.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        if tuple(reader.fieldnames or ()) != FUSHAT_CSV:
            raise ValueError(f"CSV-ja ekzistuese ka kolona të papritura: {output_path}")
        return {_run_key(row): row for row in reader}


def _print_summary(rows: dict[str, dict[str, str]]) -> None:
    print("\nPërmbledhja e Fazës B (score më negativ është më i mirë):")
    print("Grafi | Konfigurimi | Best score | Seed | Mesatarja | Mediana | Koha mes. (s)")
    for graph_name in GRAFIT_ZYRTARE:
        for configuration, _, _ in KONFIGURIMET:
            group = [
                row for row in rows.values()
                if row["graph"] == graph_name
                and row["configuration"] == configuration
                and row["status"] == "ok"
            ]
            if not group:
                print(f"{graph_name} | {configuration} | pa run-e të suksesshme")
                continue
            best = min(group, key=lambda row: int(row["esa_score"]))
            scores = [int(row["esa_score"]) for row in group]
            runtimes = [float(row["runtime_seconds"]) for row in group]
            print(
                f"{graph_name} | {configuration} | {best['esa_score']} | {best['seed']} | "
                f"{statistics.mean(scores):.2f} | {statistics.median(scores):.2f} | "
                f"{statistics.mean(runtimes):.3f}"
            )


def run_experiments(data_directory: Path, output_path: Path, workers: int = 2) -> list[dict[str, str]]:
    """Ekzekuton 60 run-e paralelisht dhe ruan secilin rezultat menjëherë."""
    if workers < 1:
        raise ValueError("workers must be at least 1")
    data_directory = data_directory.resolve()
    output_path = output_path.resolve()
    protected_files = {
        (PROJECT_ROOT / "results" / "official_benchmark.csv").resolve(),
        (PROJECT_ROOT / "results" / "my_submission.json").resolve(),
        (PROJECT_ROOT / "benchmarks" / "mutation_experiments.csv").resolve(),
    }
    if output_path in protected_files:
        raise ValueError("Faza B duhet ruajtur në skedarin e saj të veçantë.")
    missing_files = [name for name in GRAFIT_ZYRTARE if not (data_directory / name).is_file()]
    if missing_files:
        raise FileNotFoundError(f"Mungojnë grafet: {', '.join(missing_files)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    completed = _read_previous(output_path)
    tasks = []
    for graph_name in GRAFIT_ZYRTARE:
        for configuration, population_size, generations in KONFIGURIMET:
            for seed in SEED_ET:
                key = f"{graph_name}|{configuration}|{seed}"
                if completed.get(key, {}).get("status") == "ok":
                    continue
                tasks.append((
                    str(data_directory), graph_name, configuration,
                    population_size, generations, seed, NORMA_MUTACIONIT[graph_name],
                ))

    needs_header = not output_path.exists() or output_path.stat().st_size == 0
    new_rows = []
    with output_path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FUSHAT_CSV)
        if needs_header:
            writer.writeheader()
            csv_file.flush()
            os.fsync(csv_file.fileno())

        with ProcessPoolExecutor(max_workers=workers) as executor:
            future_to_task = {
                executor.submit(_eksperiment_nje, *task): task for task in tasks
            }
            for future in as_completed(future_to_task):
                task = future_to_task[future]
                try:
                    row = future.result()
                except Exception as error:
                    _, graph_name, configuration, population_size, generations, seed, mutation_rate = task
                    row = {
                        "graph": graph_name,
                        "configuration": configuration,
                        "population_size": str(population_size),
                        "generations": str(generations),
                        "seed": str(seed),
                        "mutation_rate": f"{mutation_rate:.12g}",
                        "esa_score": "",
                        "hypervolume": "",
                        "runtime_seconds": "",
                        "pareto_points": "[]",
                        "status": "error",
                        "error": f"{type(error).__name__}: {error}",
                    }
                writer.writerow(row)
                csv_file.flush()
                os.fsync(csv_file.fileno())
                completed[_run_key(row)] = row
                new_rows.append(row)
                print(
                    f"{row['graph']} | {row['configuration']} | seed={row['seed']} | "
                    f"status={row['status']} | score={row['esa_score']}"
                )

    _print_summary(completed)
    return new_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PROJECT_ROOT / "data" / "official")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "pop_gen_experiments.csv",
    )
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    rows = run_experiments(args.data, args.output, args.workers)
    print(f"\nCSV u ruajt te {args.output}")
    if any(row["status"] != "ok" for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
