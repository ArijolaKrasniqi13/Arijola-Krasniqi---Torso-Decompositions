"""Plotësimi i torzos dhe llogaritja e gjerësisë sipas ESA-s."""

from dataclasses import dataclass
from .graph import Graph

ESA_MAX_WIDTH = 500


# Mban renditjen e kulmeve dhe pragun që përcakton torzon.
@dataclass(frozen=True)
class Solution:
    """Një renditje e kulmeve dhe pragu përkatës t."""

    ordering: tuple[int, ...]
    t: int


# Llogarit gjerësinë gjatë eliminimit dhe plotëson fqinjët që mbeten.
def torso_width(graph: Graph, ordering: tuple[int, ...] | list[int], t: int) -> int:
    """Llogarit gjerësinë e torzos dhe zbaton kufirin 501 të ESA-s."""
    # Emrat publikë të argumenteve ruhen për përputhshmëri me thirrjet ekzistuese.
    grafi = graph
    renditja = ordering
    numri_kulmeve = grafi.vertex_count
    if (
        len(renditja) != numri_kulmeve
        or any(not isinstance(kulmi, int) or isinstance(kulmi, bool) for kulmi in renditja)
        or set(renditja) != set(range(numri_kulmeve))
    ):
        raise ValueError("ordering must be a permutation of all graph vertices")
    if not isinstance(t, int) or isinstance(t, bool) or not 0 <= t < numri_kulmeve:
        raise ValueError("t must be in the range 0..n-1")

    # Harton çdo kulm te pozicioni i tij për të dalluar fqinjët e mëvonshëm.
    pozicioni = {kulmi: indeksi for indeksi, kulmi in enumerate(renditja)}

    # Kodon fqinjësinë si bitset për të shtuar brinjët plotësuese më shpejt.
    # Çdo rresht fqinjësie ruhet si bitset sipas pozicionit të kulmit.
    # Brinjët plotësuese shtohen me veprime bitwise, më shpejt se me bashkësi.
    grafi_i_plotesuar = [0] * numri_kulmeve
    for indeksi, kulmi in enumerate(renditja):
        rreshti = 0
        for fqinji in grafi.adjacency[kulmi]:
            rreshti |= 1 << pozicioni[fqinji]
        grafi_i_plotesuar[indeksi] = rreshti

    te_gjitha_kulmet = (1 << numri_kulmeve) - 1
    gjeresia_torsos = 0
    for indeksi in range(numri_kulmeve):
        # Fqinjët në pozicione më të vona janë kulmet ende aktive pas eliminimit.
        maska_fqinjeve_me_vone = grafi_i_plotesuar[indeksi] & (te_gjitha_kulmet ^ ((1 << (indeksi + 1)) - 1))
        shkalla_e_eliminimit = maska_fqinjeve_me_vone.bit_count()

        # Nëse shkalla kalon 500, ESA raporton 501 edhe para pragut t.
        if shkalla_e_eliminimit > ESA_MAX_WIDTH:
            return ESA_MAX_WIDTH + 1
        if indeksi >= t:
            gjeresia_torsos = max(gjeresia_torsos, shkalla_e_eliminimit)

        # Lidh çdo çift fqinjësh aktivë; këto janë brinjët plotësuese (fill-in).
        fqinjte = maska_fqinjeve_me_vone
        while fqinjte:
            biti = fqinjte & -fqinjte
            indeksi_fqinjit = biti.bit_length() - 1
            # Shton fqinjët e tjerë të mëvonshëm në rreshtin e këtij fqinji.
            grafi_i_plotesuar[indeksi_fqinjit] |= maska_fqinjeve_me_vone ^ biti
            fqinjte ^= biti

    return gjeresia_torsos


# Kthen objektivat që minimizohen: pragun t dhe gjerësinë e torzos.
def evaluate_solution(graph: Graph, solution: Solution) -> tuple[int, int]:
    """Kthen objektivat që minimizohen: pragu t dhe gjerësia e torzos."""
    return solution.t, torso_width(graph, solution.ordering, solution.t)
