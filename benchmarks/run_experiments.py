"""Krahason tri norma mutacioni me 10 seed-e në grafet zyrtare."""

import argparse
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
KONFIGURIMET = ("baseline", "mut_0.01", "mut_0.05")
SEED_ET = range(10)
MADHESIA_POPULLATES = 32
NUMRI_BREZEVE = 20
FUSHAT_CSV = (
    "graph", "configuration", "seed", "mutation_rate", "esa_score",
    "hypervolume", "runtime_seconds", "pareto_points", "status", "error",
)


def _load_completed_runs(output_path: Path) -> dict[str, dict[str, str]]:
    """Lexon rezultatet e mëparshme për të vazhduar pa përsëritur run-et e suksesshme."""
    if not output_path.exists() or output_path.stat().st_size == 0:
        return {}
    with output_path.open("r", newline="", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        if tuple(reader.fieldnames or ()) != FUSHAT_CSV:
            raise ValueError(f"CSV-ja ekzistuese ka kolona të papritura: {output_path}")
        return {
            f"{row['graph']}|{row['configuration']}|{row['seed']}": row
            for row in reader
            if row["status"] == "ok"
        }


def _run_configuration(graph, graph_name: str, configuration: str, seed: int) -> dict[str, str]:
    """Ekzekuton një konfigurim dhe kthen një rresht CSV me pikat ESA."""
    if configuration == "baseline":
        mutation_rate = 1.0 / graph.vertex_count
    elif configuration == "mut_0.01":
        mutation_rate = 0.01
    else:
        mutation_rate = 0.05

    started = time.perf_counter()
    try:
        front = run_nsga2(
            graph,
            population_size=MADHESIA_POPULLATES,
            generations=NUMRI_BREZEVE,
            mutation_rate=mutation_rate,
            seed=seed,
        )
        runtime = time.perf_counter() - started
        if not front:
            raise ValueError("NSGA-II returned an empty Pareto front")

        # Eksportuesi zgjedh maksimumi 20 zgjidhje; pikët llogariten për këto pika.
        zgjidhjet = select_top_solutions(
            [individi.solution for individi in front],
            max_count=ESA_MAX_SOLUTIONS,
        )
        objektivat_sipas_zgjidhjes = {
            individi.solution: individi.objectives for individi in front
        }
        pikat_t_gjeresi = [
            objektivat_sipas_zgjidhjes[zgjidhja]
            for zgjidhja in zgjidhjet
        ]
        score = esa_score(pikat_t_gjeresi, graph.vertex_count)
        return {
            "graph": graph_name,
            "configuration": configuration,
            "seed": str(seed),
            "mutation_rate": f"{mutation_rate:.12g}",
            "esa_score": str(score),
            "hypervolume": str(-score),
            "runtime_seconds": f"{runtime:.6f}",
            "pareto_points": json.dumps(pikat_t_gjeresi, separators=(",", ":")),
            "status": "ok",
            "error": "",
        }
    except Exception as error:
        return {
            "graph": graph_name,
            "configuration": configuration,
            "seed": str(seed),
            "mutation_rate": f"{mutation_rate:.12g}",
            "esa_score": "",
            "hypervolume": "",
            "runtime_seconds": f"{time.perf_counter() - started:.6f}",
            "pareto_points": "[]",
            "status": "error",
            "error": f"{type(error).__name__}: {error}",
        }


def _print_summary(rows: dict[str, dict[str, str]]) -> None:
    """Shfaq statistikat dhe ndryshimin e hypervolume-it ndaj baseline-it."""
    print("\nPërmbledhja e Fazës A (score më negativ është më i mirë):")
    print("Grafi | Konfigurimi | Score më i mirë | Mesatarja | Mediana | Koha mes. (s) | HV ndaj baseline (%)")
    for graph_name in GRAFIT_ZYRTARE:
        rows_by_config = {
            config: [
                row for row in rows.values()
                if row["graph"] == graph_name and row["configuration"] == config and row["status"] == "ok"
            ]
            for config in KONFIGURIMET
        }
        baseline_hv = {row["seed"]: float(row["hypervolume"]) for row in rows_by_config["baseline"]}
        for config in KONFIGURIMET:
            config_rows = rows_by_config[config]
            if not config_rows:
                print(f"{graph_name} | {config} | pa rezultate të suksesshme")
                continue
            scores = [float(row["esa_score"]) for row in config_rows]
            runtimes = [float(row["runtime_seconds"]) for row in config_rows]
            deltat = [
                (float(row["hypervolume"]) / baseline_hv[row["seed"]] - 1.0) * 100.0
                for row in config_rows
                if config != "baseline" and baseline_hv.get(row["seed"], 0.0) > 0
            ]
            ndryshimi = f"{statistics.mean(deltat):+.2f}%" if deltat else "0.00%"
            print(
                f"{graph_name} | {config} | {min(scores):.0f} | "
                f"{statistics.mean(scores):.2f} | {statistics.median(scores):.2f} | "
                f"{statistics.mean(runtimes):.3f} | {ndryshimi}"
            )


def run_experiments(data_directory: Path, output_path: Path) -> list[dict[str, str]]:
    """Ekzekuton vetëm Fazën A dhe ruan çdo run menjëherë në CSV."""
    output_path = output_path.resolve()
    protected_files = {
        (PROJECT_ROOT / "results" / "official_benchmark.csv").resolve(),
        (PROJECT_ROOT / "results" / "my_submission.json").resolve(),
    }
    if output_path in protected_files:
        raise ValueError("Eksperimentet duhet të ruhen në një skedar të ri, të veçantë.")

    missing_files = [name for name in GRAFIT_ZYRTARE if not (data_directory / name).is_file()]
    if missing_files:
        raise FileNotFoundError(f"Mungojnë grafet: {', '.join(missing_files)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    completed = _load_completed_runs(output_path)
    needs_header = not output_path.exists() or output_path.stat().st_size == 0
    new_rows = []
    with output_path.open("a", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=FUSHAT_CSV)
        if needs_header:
            writer.writeheader()
            csv_file.flush()
            os.fsync(csv_file.fileno())

        for graph_name in GRAFIT_ZYRTARE:
            graph = read_edge_list(data_directory / graph_name)
            for seed in SEED_ET:
                for configuration in KONFIGURIMET:
                    run_key = f"{graph_name}|{configuration}|{seed}"
                    if run_key in completed:
                        print(f"Kapërcehet run-i i ruajtur: {run_key}")
                        continue
                    row = _run_configuration(graph, graph_name, configuration, seed)
                    writer.writerow(row)
                    csv_file.flush()
                    os.fsync(csv_file.fileno())
                    new_rows.append(row)
                    if row["status"] == "ok":
                        completed[run_key] = row
                    print(
                        f"{graph_name} | {configuration} | seed={seed} | "
                        f"status={row['status']} | score={row['esa_score']} | "
                        f"runtime={row['runtime_seconds']}s"
                    )

    _print_summary(completed)
    return new_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=PROJECT_ROOT / "data" / "official")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "mutation_experiments.csv",
    )
    args = parser.parse_args()
    rows = run_experiments(args.data, args.output)
    print(f"\nCSV u ruajt te {args.output}")
    if any(row["status"] != "ok" for row in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
