"""Pika e nisjes per algoritmin NSGA-II te torzos."""

import argparse
from pathlib import Path
from .graph import read_edge_list
from .nsga2 import run_nsga2
from .exporter import (
    ESA_MAX_SOLUTIONS,
    export_solutions_json,
    export_to_esa_json,
    select_top_solutions,
)
from .scoring import esa_score

ESA_PROBLEM_IDS = {
    "easy.gr": "small-graph",
    "medium.gr": "medium-graph",
    "hard.gr": "large-graph",
}


def main() -> None:
    # Percakton argumentet qe perdoruesi jep nga terminali.
    analizuesi = argparse.ArgumentParser(description="Kerko zgjidhje Pareto per torso dekompozimin.")
    analizuesi.add_argument("grafi", nargs="?", default=str(Path(__file__).parent.parent / "examples" / "small_graph.txt"))
    analizuesi.add_argument("--population", type=int, default=40)
    analizuesi.add_argument("--generations", type=int, default=50)
    analizuesi.add_argument(
        "--mutation-rate",
        type=float,
        default=None,
        help="probabiliteti i mutacionit; parazgjedhja eshte 1 / numri i kulmeve",
    )
    analizuesi.add_argument(
        "--heuristic-init",
        action="store_true",
        help="perdor Minimum Degree per nje pjese te popullates fillestare",
    )
    analizuesi.add_argument(
        "--heuristic-count",
        type=int,
        default=None,
        help="numri i renditjeve Minimum Degree; kerkon --heuristic-init",
    )
    analizuesi.add_argument("--seed", type=int, default=7)
    analizuesi.add_argument("--export-json", metavar="OUTPUT_PATH")
    analizuesi.add_argument("--problem-id", default=None)
    analizuesi.add_argument("--export-format", choices=("esa", "project"), default="esa")
    analizuesi.add_argument("--submission-name", default="")
    analizuesi.add_argument("--submission-description", default="")
    argumentet = analizuesi.parse_args()

    # Ngarkon grafikun dhe ekzekuton NSGA-II standard.
    grafi = read_edge_list(argumentet.grafi)
    problem_id = argumentet.problem_id or ESA_PROBLEM_IDS.get(
        Path(argumentet.grafi).name.lower(), "small-graph"
    )
    rezultatet = run_nsga2(
        grafi,
        argumentet.population,
        argumentet.generations,
        mutation_rate=argumentet.mutation_rate,
        seed=argumentet.seed,
        heuristic_init=argumentet.heuristic_init,
        heuristic_count=argumentet.heuristic_count,
    )
    print(f"Grafi: {argumentet.grafi} ({grafi.vertex_count} kulme)")
    print("Objektivat Pareto (t, gjeresia):")
    for individi in rezultatet:
        print(f"  (t={individi.objectives[0]}, gjeresi={individi.objectives[1]})")

    # Shfaq score-in lokal me te njejtat 20 zgjidhje qe mund te eksportohen.
    zgjidhjet_e_zgjedhura = select_top_solutions(
        [individ.solution for individ in rezultatet],
        max_count=ESA_MAX_SOLUTIONS,
    )
    objektivat_per_zgjidhje = {
        individ.solution: individ.objectives for individ in rezultatet
    }
    score = esa_score(
        [objektivat_per_zgjidhje[zgjidhje] for zgjidhje in zgjidhjet_e_zgjedhura],
        grafi.vertex_count,
    )
    print(f"Pikët ESA (hypervolume negativ): {score}")

    # Eksporton zgjidhjet vetem kur perdoruesi kerkon nje skedar JSON.
    if argumentet.export_json:
        zgjidhjet = [individi.solution for individi in rezultatet]
        if argumentet.export_format == "esa":
            te_zgjedhurat = export_to_esa_json(
                problem_id,
                zgjidhjet,
                argumentet.export_json,
                name=argumentet.submission_name,
                description=argumentet.submission_description,
            )
        else:
            te_zgjedhurat = export_solutions_json(problem_id, zgjidhjet, argumentet.export_json)
        print(f"U eksportuan {len(te_zgjedhurat)} zgjidhje ne {argumentet.export_json}")


if __name__ == "__main__":
    main()
