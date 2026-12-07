"""Ekzekuton benchmark-e të përsëritshme në grafet zyrtare."""

import argparse
import csv
import json
from pathlib import Path
import sys
import time
from datetime import datetime, timezone

# Mbështet nisjen si modul dhe komandën e dokumentuar nga terminali.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from torso_decomposition.evaluation import evaluate_solution
from torso_decomposition.exporter import ESA_MAX_SOLUTIONS, export_to_esa_json, select_top_solutions
from torso_decomposition.graph import read_edge_list
from torso_decomposition.nsga2 import dominates, run_nsga2
from torso_decomposition.scoring import esa_score


OFFICIAL_INSTANCES = {
    "easy.gr": ("small", "small-graph"),
    "medium.gr": ("medium", "medium-graph"),
    "hard.gr": ("large", "large-graph"),
}
def validate_results(graph, results) -> None:
    """Kontrollon zgjidhjet dhe formatin e vektorit të vendimit ESA."""
    ciftet_objektivave = []
    zgjidhjet = []
    for individi in results:
        zgjidhja = individi.solution
        if (
            len(zgjidhja.ordering) != graph.vertex_count
            or any(not isinstance(kulmi, int) or isinstance(kulmi, bool) for kulmi in zgjidhja.ordering)
            or set(zgjidhja.ordering) != set(range(graph.vertex_count))
        ):
            raise ValueError("NSGA-II returned an invalid vertex permutation")
        if not isinstance(zgjidhja.t, int) or isinstance(zgjidhja.t, bool) or not 0 <= zgjidhja.t < graph.vertex_count:
            raise ValueError("NSGA-II returned t outside 0..n-1")
        objektivat_e_rillogaritura = evaluate_solution(graph, zgjidhja)
        if objektivat_e_rillogaritura != individi.objectives:
            raise ValueError("stored objective values do not match reevaluation")
        ciftet_objektivave.append(individi.objectives)
        zgjidhjet.append(zgjidhja)

    for indeksi_i, objektivat_i in enumerate(ciftet_objektivave):
        for indeksi_j, objektivat_j in enumerate(ciftet_objektivave):
            if indeksi_i != indeksi_j and dominates(objektivat_i, objektivat_j):
                raise ValueError("returned set contains a dominated solution")

    # ESA pranon deri në 20 vektorë vendimi; kontrolloji para ruajtjes së matjeve.
    zgjidhjet_e_zgjedhura = select_top_solutions(zgjidhjet, max_count=ESA_MAX_SOLUTIONS)
    for zgjidhja in zgjidhjet_e_zgjedhura:
        vektori = list(zgjidhja.ordering) + [zgjidhja.t]
        if (
            len(vektori) != graph.vertex_count + 1
            or any(not isinstance(vlere, int) or isinstance(vlere, bool) for vlere in vektori)
        ):
            raise ValueError("ESA decision vector must contain n vertices followed by t")
    if len(zgjidhjet_e_zgjedhura) > ESA_MAX_SOLUTIONS:
        raise ValueError("ESA decision-vector count exceeds 20")


def run_benchmarks(
    data_directory: Path,
    output_path: Path,
    population_size: int,
    generations: int,
    seed: int,
    export_json: bool = False,
) -> list[dict[str, str]]:
    """Ekzekuton NSGA-II standard në të tri grafet zyrtare dhe ruan CSV-në."""
    data_directory = data_directory.resolve()
    output_path = output_path.resolve()
    if output_path.suffix.lower() != ".csv":
        raise ValueError("benchmark output must be a .csv file")
    input_paths = {
        (data_directory / emri).resolve()
        for emri in OFFICIAL_INSTANCES
    }
    protected_paths = input_paths | {
        (PROJECT_ROOT / "results" / "my_submission.json").resolve(),
    }
    if output_path in protected_paths:
        raise ValueError("benchmark output cannot overwrite an input graph or submission JSON")

    emrat_munguar = [emri for emri in OFFICIAL_INSTANCES if not (data_directory / emri).is_file()]
    if emrat_munguar:
        raise FileNotFoundError(f"Mungojne grafet zyrtare: {', '.join(emrat_munguar)}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Ruan rreshtat e vjetër për krahasim me eksperimentet e reja.
    rreshta_vjeter: list[dict[str, str]] = []
    if output_path.is_file() and output_path.stat().st_size:
        with output_path.open("r", newline="", encoding="utf-8") as skedari_vjeter:
            rreshta_vjeter = list(csv.DictReader(skedari_vjeter))

    fushat = [
        "run_timestamp_utc", "run_tag", "strategy", "graph_name", "repository_tier", "esa_problem_id", "vertices", "edges",
        "load_seconds", "algorithm_seconds", "runtime_seconds", "seed",
        "population_size", "generations", "best_t", "best_width",
        "pareto_front_size", "pareto_count", "objective_pairs", "esa_score", "solutions", "status", "error",
    ]
    rreshta: list[dict[str, str]] = []
    with output_path.open("w", newline="", encoding="utf-8") as skedari_csv:
        shkruesi = csv.DictWriter(skedari_csv, fieldnames=fushat)
        shkruesi.writeheader()
        for rresht_i_vjeter in rreshta_vjeter:
            shkruesi.writerow({fushe: rresht_i_vjeter.get(fushe, "") for fushe in fushat})

        for indeksi_grafi, (emri, (kategoria, problem_id)) in enumerate(OFFICIAL_INSTANCES.items()):
            koha_fillimit = time.perf_counter()
            gabim_ngarkimi = None
            try:
                grafi = read_edge_list(data_directory / emri)
                koha_ngarkimit = time.perf_counter()
                numri_brinjeve = sum(map(len, grafi.adjacency)) // 2
            except Exception as gabim:
                grafi = None
                gabim_ngarkimi = gabim

            fara = seed + indeksi_grafi
            rreshti: dict[str, str] = {
                "run_timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "run_tag": f"standard-p{population_size}-g{generations}-s{fara}",
                "strategy": "standard",
                "graph_name": emri,
                "repository_tier": kategoria,
                "esa_problem_id": problem_id,
                "vertices": str(grafi.vertex_count) if grafi is not None else "",
                "edges": str(numri_brinjeve) if grafi is not None else "",
                "load_seconds": f"{koha_ngarkimit - koha_fillimit:.6f}" if grafi is not None else "",
                "algorithm_seconds": "",
                "runtime_seconds": "",
                "seed": str(fara),
                "population_size": str(population_size),
                "generations": str(generations),
                "best_t": "",
                "best_width": "",
                "pareto_front_size": "",
                "pareto_count": "",
                "objective_pairs": "[]",
                "esa_score": "",
                "solutions": "[]",
                "status": "error",
                "error": "",
            }
            if grafi is None:
                rreshti["error"] = f"{type(gabim_ngarkimi).__name__}: {gabim_ngarkimi}"
                rreshti["runtime_seconds"] = f"{time.perf_counter() - koha_fillimit:.6f}"
            else:
                koha_algoritmit = time.perf_counter()
                try:
                    rezultatet = run_nsga2(grafi, population_size=population_size, generations=generations, seed=fara)
                    koha_perfundimit = time.perf_counter()
                    validate_results(grafi, rezultatet)
                    zgjidhjet = [individi.solution for individi in rezultatet]
                    zgjidhjet_e_pikazuara = select_top_solutions(
                        zgjidhjet, max_count=ESA_MAX_SOLUTIONS
                    )
                    objektivat_per_zgjidhje = {
                        individi.solution: individi.objectives for individi in rezultatet
                    }
                    score = esa_score(
                        [objektivat_per_zgjidhje[z] for z in zgjidhjet_e_pikazuara],
                        grafi.vertex_count,
                    )
                    if export_json:
                        shtegu_json = output_path.parent / "submissions" / f"{Path(emri).stem}.json"
                        export_to_esa_json(problem_id, zgjidhjet, shtegu_json)
                        print(f"  JSON ESA: {shtegu_json}")
                    objektivat = [individi.objectives for individi in rezultatet]
                    rreshti.update(
                        algorithm_seconds=f"{koha_perfundimit - koha_algoritmit:.6f}",
                        runtime_seconds=f"{koha_perfundimit - koha_fillimit:.6f}",
                        best_t=str(min(objektivi[0] for objektivi in objektivat)),
                        best_width=str(min(objektivi[1] for objektivi in objektivat)),
                        pareto_front_size=str(len(rezultatet)),
                        pareto_count=str(len(rezultatet)),
                        objective_pairs=json.dumps(objektivat),
                        esa_score=str(score),
                        solutions=json.dumps([
                            {"ordering": individi.solution.ordering, "t": individi.solution.t}
                            for individi in rezultatet
                        ]),
                        status="ok",
                    )
                except Exception as gabim:
                    rreshti["error"] = f"{type(gabim).__name__}: {gabim}"
                    rreshti["runtime_seconds"] = f"{time.perf_counter() - koha_fillimit:.6f}"

            shkruesi.writerow(rreshti)
            skedari_csv.flush()
            rreshta.append(rreshti)
            print(
                f"{emri} [standard]: status={rreshti['status']}, "
                f"runtime={rreshti['runtime_seconds']}s, Pareto={rreshti['objective_pairs']}"
            )
            if rreshti["error"]:
                print(f"  {rreshti['error']}")
    return rreshta


def main() -> None:
    analizuesi = argparse.ArgumentParser(description=__doc__)
    analizuesi.add_argument("--data", type=Path, default=PROJECT_ROOT / "data" / "official")
    analizuesi.add_argument("--output", type=Path, default=PROJECT_ROOT / "results" / "official_benchmark.csv")
    analizuesi.add_argument("--population", type=int, default=32)
    analizuesi.add_argument("--generations", type=int, default=20)
    analizuesi.add_argument("--seed", type=int, default=2026)
    analizuesi.add_argument("--export-json", action="store_true", help="shkruan nga nje JSON ESA per cdo graf")
    argumentet = analizuesi.parse_args()

    rreshtat = run_benchmarks(
        argumentet.data, argumentet.output, argumentet.population, argumentet.generations,
        argumentet.seed, argumentet.export_json,
    )
    print(f"CSV u ruajt te {argumentet.output}")
    if any(rresht["status"] != "ok" for rresht in rreshtat):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
