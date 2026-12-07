"""Implementim i thjeshtë i NSGA-II për zgjidhjet e torso-s."""

from dataclasses import dataclass
import random
from .evaluation import Solution, evaluate_solution
from .graph import Graph


# Ruajnë bashkë zgjidhjen, objektivat dhe matjet e NSGA-II.
@dataclass
class Individual:
    """Zgjidhje me objektiva dhe matjet e nevojshme për NSGA-II."""
    solution: Solution
    objectives: tuple[int, int]
    rank: int = 0
    crowding_distance: float = 0.0


# Kontrollon nëse një zgjidhje është jo më e keqe në të gjitha objektivat.
def dominates(pozicioni_i_majte: tuple[int, ...], pozicioni_i_djathte: tuple[int, ...]) -> bool:
    """Kontrollon nëse e majta është më e mirë në të paktën një objektiv."""
    return all(a <= b for a, b in zip(pozicioni_i_majte, pozicioni_i_djathte)) and any(a < b for a, b in zip(pozicioni_i_majte, pozicioni_i_djathte))


# Rendit popullatën në fronte sipas dominimit Pareto.
def non_dominated_sort(popullata: list[Individual]) -> list[list[Individual]]:
    """Ndan popullatën në fronte Pareto dhe cakton rangun e secilit individ."""
    lista_dominimit: dict[int, list[int]] = {indeksi_i: [] for indeksi_i in range(len(popullata))}
    numer_i_dominimeve = [0] * len(popullata)
    fronti_pare: list[int] = []
    for indeksi_i, kandidati in enumerate(popullata):
        # Numëron zgjidhjet që dominon kandidati dhe ato që e dominojnë atë.
        for indeksi_j, tjetri in enumerate(popullata):
            if indeksi_i == indeksi_j:
                continue
            if dominates(kandidati.objectives, tjetri.objectives):
                lista_dominimit[indeksi_i].append(indeksi_j)
            elif dominates(tjetri.objectives, kandidati.objectives):
                numer_i_dominimeve[indeksi_i] += 1
        if numer_i_dominimeve[indeksi_i] == 0:
            kandidati.rank = 0
            fronti_pare.append(indeksi_i)

    frontet: list[list[int]] = []
    fronti_aktual = fronti_pare
    rangu = 0
    while fronti_aktual:
        # Ndërton frontin pasues kur numri i dominuesve bie në zero.
        frontet.append(fronti_aktual)
        fronti_radhes: list[int] = []
        for indeksi_i in fronti_aktual:
            for indeksi_j in lista_dominimit[indeksi_i]:
                numer_i_dominimeve[indeksi_j] -= 1
                if numer_i_dominimeve[indeksi_j] == 0:
                    popullata[indeksi_j].rank = rangu + 1
                    fronti_radhes.append(indeksi_j)
        fronti_aktual = fronti_radhes
        rangu += 1
    return [[popullata[indeksi_i] for indeksi_i in fronti] for fronti in frontet]


# Mat largësinë mes zgjidhjeve për të ruajtur shpërndarjen në front.
def assign_crowding_distance(front: list[Individual]) -> None:
    """Llogarit crowding distance për individët brenda një fronti."""
    for individi in front:
        individi.crowding_distance = 0.0
    if len(front) <= 2:
        for individi in front:
            individi.crowding_distance = float("inf")
        return

    numri_objektivave = len(front[0].objectives)
    for indeksi_objektivit in range(numri_objektivave):
        te_renditurit = sorted(front, key=lambda individi: individi.objectives[indeksi_objektivit])
        te_renditurit[0].crowding_distance = float("inf")
        te_renditurit[-1].crowding_distance = float("inf")
        minimumi = te_renditurit[0].objectives[indeksi_objektivit]
        maksimumi = te_renditurit[-1].objectives[indeksi_objektivit]
        if maksimumi == minimumi:
            continue
        for indeksi in range(1, len(te_renditurit) - 1):
            if te_renditurit[indeksi].crowding_distance != float("inf"):
                para = te_renditurit[indeksi - 1].objectives[indeksi_objektivit]
                pas = te_renditurit[indeksi + 1].objectives[indeksi_objektivit]
                te_renditurit[indeksi].crowding_distance += (pas - para) / (maksimumi - minimumi)


# Zgjedh prindin me renditje më të mirë dhe largësi më të madhe.
def tournament_selection(popullata: list[Individual], rng: random.Random) -> Individual:
    """Zgjedh mes dy prindërve sipas rangut dhe crowding distance."""
    prindi_i_pari, prindi_i_dyti = rng.sample(popullata, 2) if len(popullata) > 1 else (popullata[0], popullata[0])
    if prindi_i_pari.rank != prindi_i_dyti.rank:
        return prindi_i_pari if prindi_i_pari.rank < prindi_i_dyti.rank else prindi_i_dyti
    return prindi_i_pari if prindi_i_pari.crowding_distance >= prindi_i_dyti.crowding_distance else prindi_i_dyti


# Krijon fëmijë me kryqëzim sipas rendit, duke ruajtur permutacionet.
def crossover(first: Solution, second: Solution, rng: random.Random) -> tuple[Solution, Solution]:
    """Kryqëzon renditjet pa humbur vlefshmërinë e permutacionit."""
    numri_kulmeve = len(first.ordering)
    if numri_kulmeve < 2:
        return first, second

    def krijo_femije(prindi_kryesor: Solution, prindi_tjeter: Solution) -> Solution:
        # Ruajtja e segmentit dhe plotësimi nga prindi tjetër japin renditje të vlefshme.
        pozicioni_i_majte, pozicioni_i_djathte = sorted(rng.sample(range(numri_kulmeve), 2))
        femija: list[int | None] = [None] * numri_kulmeve
        femija[pozicioni_i_majte : pozicioni_i_djathte + 1] = prindi_kryesor.ordering[pozicioni_i_majte : pozicioni_i_djathte + 1]
        kulmet_e_mbetura = [v for v in prindi_tjeter.ordering if v not in femija]
        pozicionet_bosh = [indeksi_i for indeksi_i, vlere in enumerate(femija) if vlere is None]
        for pozicioni_bosh, kulmi in zip(pozicionet_bosh, kulmet_e_mbetura):
            femija[pozicioni_bosh] = kulmi
        pragu = prindi_kryesor.t if rng.random() < 0.5 else prindi_tjeter.t
        return Solution(tuple(int(kulmi) for kulmi in femija), pragu)

    return krijo_femije(first, second), krijo_femije(second, first)


# Ndërron dy pozicione dhe mund të ndryshojë pragun t.
def mutate(zgjidhja: Solution, rng: random.Random, mutation_rate: float) -> Solution:
    """Ndërron dy kulme ose ndryshon pragun me probabilitetin e dhënë."""
    renditja = list(zgjidhja.ordering)
    if len(renditja) > 1 and rng.random() < mutation_rate:
        pozicioni_i_majte, pozicioni_i_djathte = rng.sample(range(len(renditja)), 2)
        renditja[pozicioni_i_majte], renditja[pozicioni_i_djathte] = renditja[pozicioni_i_djathte], renditja[pozicioni_i_majte]
    pragu = zgjidhja.t
    if rng.random() < mutation_rate:
        pragu = rng.randrange(len(renditja))
    return Solution(tuple(renditja), pragu)


def _make_individual(grafi: Graph, zgjidhja: Solution) -> Individual:
    return Individual(zgjidhja, evaluate_solution(grafi, zgjidhja))


# Zbaton elitizmin duke ruajtur frontet më të mira të brezit pasues.
def _environmental_selection(kandidatet: list[Individual], madhesia: int) -> list[Individual]:
    te_zgjedhurit: list[Individual] = []
    for fronti in non_dominated_sort(kandidatet):
        assign_crowding_distance(fronti)
        if len(te_zgjedhurit) + len(fronti) <= madhesia:
            te_zgjedhurit.extend(fronti)
        else:
            te_zgjedhurit.extend(sorted(fronti, key=lambda individi: individi.crowding_distance, reverse=True)[: madhesia - len(te_zgjedhurit)])
            break
    return te_zgjedhurit


# Kthen vetëm zgjidhjet jo të dominuara me objektiva unikë.
def pareto_front(popullata: list[Individual]) -> list[Individual]:
    """Kthen çiftet unike të objektivave që nuk dominohen."""
    if not popullata:
        return []
    fronti = non_dominated_sort(popullata)[0]
    rezultati: list[Individual] = []
    pare: set[tuple[int, int]] = set()
    for individi in fronti:
        if individi.objectives not in pare:
            rezultati.append(individi)
            pare.add(individi.objectives)
    return sorted(rezultati, key=lambda item: item.objectives)


def _minimum_degree_ordering(
    graph: Graph,
    rng: random.Random,
    random_tie_breaking: bool,
) -> tuple[int, ...]:
    """Ndërton renditje duke eliminuar çdo herë kulmin me shkallën më të vogël."""
    # Bitset-et e bëjnë numërimin e fqinjëve aktivë më të shpejtë në grafet e mëdha.
    fqinjte = []
    for rreshti in graph.adjacency:
        maska = 0
        for kulmi in rreshti:
            maska |= 1 << kulmi
        fqinjte.append(maska)

    kulmet_e_mbetura = (1 << graph.vertex_count) - 1
    renditja: list[int] = []

    while kulmet_e_mbetura:
        shkalla_minimale = graph.vertex_count + 1
        kandidatet: list[int] = []
        te_skanuarat = kulmet_e_mbetura
        while te_skanuarat:
            biti = te_skanuarat & -te_skanuarat
            kulmi = biti.bit_length() - 1
            shkalla = (fqinjte[kulmi] & kulmet_e_mbetura).bit_count()
            if shkalla < shkalla_minimale:
                shkalla_minimale = shkalla
                kandidatet = [kulmi]
            elif shkalla == shkalla_minimale:
                kandidatet.append(kulmi)
            te_skanuarat ^= biti

        kulmi = rng.choice(kandidatet) if random_tie_breaking else kandidatet[0]
        biti_kulmit = 1 << kulmi
        fqinjte_me_te_vone = fqinjte[kulmi] & kulmet_e_mbetura

        # Lidh çdo palë fqinjësh aktivë me veprime bitwise.
        te_lidhurit = fqinjte_me_te_vone
        while te_lidhurit:
            biti_fqinjit = te_lidhurit & -te_lidhurit
            fqinji = biti_fqinjit.bit_length() - 1
            fqinjte[fqinji] |= fqinjte_me_te_vone ^ biti_fqinjit
            te_lidhurit ^= biti_fqinjit

        renditja.append(kulmi)
        kulmet_e_mbetura ^= biti_kulmit

    return tuple(renditja)


# Ekzekuton ciklin NSGA-II nga inicializimi deri te fronti përfundimtar Pareto.
def run_nsga2(
    graph: Graph,
    population_size: int = 40,
    generations: int = 50,
    crossover_rate: float = 0.9,
    mutation_rate: float | None = None,
    seed: int | None = None,
    heuristic_init: bool = False,
    heuristic_count: int | None = None,
) -> list[Individual]:
    """Ekzekuton NSGA-II dhe kthen zgjidhjet jo të dominuara që gjeti."""
    if population_size < 2:
        raise ValueError("population_size must be at least 2")
    if generations < 0:
        raise ValueError("generations cannot be negative")
    if not 0.0 <= crossover_rate <= 1.0:
        raise ValueError("crossover_rate must be between 0 and 1")
    if mutation_rate is None:
        mutation_rate = 1.0 / graph.vertex_count
    if not 0.0 <= mutation_rate <= 1.0:
        raise ValueError("mutation_rate must be between 0 and 1")
    if heuristic_count is not None:
        if not isinstance(heuristic_count, int) or isinstance(heuristic_count, bool):
            raise ValueError("heuristic_count must be an integer")
        if not heuristic_init:
            raise ValueError("heuristic_count requires heuristic_init=True")
        if not 1 <= heuristic_count <= population_size:
            raise ValueError("heuristic_count must be between 1 and population_size")

    rng = random.Random(seed)
    popullata = []
    if heuristic_init:
        # Një e katërta nis me Minimum Degree; pjesa tjetër mbetet rastësore.
        numri_heuristik = heuristic_count or min(population_size, max(2, population_size // 4))
        for indeksi in range(numri_heuristik):
            renditja = _minimum_degree_ordering(
                graph,
                rng,
                random_tie_breaking=indeksi > 0,
            )
            if numri_heuristik == 1:
                pragu = 0
            else:
                pragu = round(indeksi * (graph.vertex_count - 1) / (numri_heuristik - 1))
            zgjidhja = Solution(renditja, pragu)
            popullata.append(_make_individual(graph, zgjidhja))

    # Kur heuristika është fikur, ky cikël ruan inicializimin rastësor ekzistues.
    while len(popullata) < population_size:
        renditja = list(range(graph.vertex_count))
        rng.shuffle(renditja)
        zgjidhja = Solution(tuple(renditja), rng.randrange(graph.vertex_count))
        popullata.append(_make_individual(graph, zgjidhja))

    for _ in range(generations):
        # Zgjedh prindër, krijon pasardhës dhe ruan elitën me renditje Pareto.
        frontet = non_dominated_sort(popullata)
        for fronti in frontet:
            assign_crowding_distance(fronti)
        pasardhesit: list[Individual] = []
        while len(pasardhesit) < population_size:
            prindi_a = tournament_selection(popullata, rng)
            prindi_b = tournament_selection(popullata, rng)
            if rng.random() < crossover_rate:
                femija_a, femija_b = crossover(prindi_a.solution, prindi_b.solution, rng)
            else:
                femija_a, femija_b = prindi_a.solution, prindi_b.solution
            for femija in (femija_a, femija_b):
                pasardhesit.append(_make_individual(graph, mutate(femija, rng, mutation_rate)))
                if len(pasardhesit) == population_size:
                    break
        popullata = _environmental_selection(popullata + pasardhesit, population_size)

    return pareto_front(popullata)


