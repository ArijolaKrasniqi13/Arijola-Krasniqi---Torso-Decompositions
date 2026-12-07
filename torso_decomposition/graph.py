"""Përfaqësimi i grafit dhe leximi i listës së brinjëve ESA."""

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


# Përfaqëson një graf të thjeshtë e të padrejtuar me kulme të numëruara nga 0.
@dataclass(frozen=True)
class Graph:
    """Graf i padrejtuar me kulme të numëruara nga 0 deri në n-1."""

    adjacency: tuple[frozenset[int], ...]

    # Kthen numrin e kulmeve të ruajtura në graf.
    @property
    def vertex_count(self) -> int:
        return len(self.adjacency)

    # Ndërton fqinjësinë duke ruajtur simetrinë e çdo brinje.
    @classmethod
    def from_edges(cls, brinjet: Iterable[tuple[int, int]], vertex_count: int | None = None) -> "Graph":
        lista_brinjeve = list(brinjet)
        if vertex_count is None:
            if not lista_brinjeve:
                raise ValueError("Për një graf pa brinjë duhet dhënë numri i kulmeve.")
            vertex_count = max(max(kulmi_a, kulmi_b) for kulmi_a, kulmi_b in lista_brinjeve) + 1
        if vertex_count < 1:
            raise ValueError("Grafi duhet të ketë të paktën një kulm.")

        fqinjte = [set() for _ in range(vertex_count)]
        for kulmi_a, kulmi_b in lista_brinjeve:
            if not (0 <= kulmi_a < vertex_count and 0 <= kulmi_b < vertex_count):
                raise ValueError(f"Brinja ({kulmi_a}, {kulmi_b}) ka kulm jashtë intervalit 0..{vertex_count - 1}.")
            if kulmi_a == kulmi_b:
                raise ValueError("Lidhjet e kulmit me vetveten nuk lejohen në graf të thjeshtë.")
            fqinjte[kulmi_a].add(kulmi_b)
            fqinjte[kulmi_b].add(kulmi_a)
        return cls(tuple(frozenset(rreshti) for rreshti in fqinjte))


# Lexon çiftet e kulmeve nga skedari dhe ndërton grafikun përkatës.
def read_edge_list(path: str | Path) -> Graph:
    """Lexon çiftet e skajeve, nga një çift në çdo rresht jo bosh."""
    brinjet: list[tuple[int, int]] = []
    kulmi_me_i_madh = -1
    with Path(path).open("r", encoding="utf-8") as burimi:
        for numri_rreshtit, rreshti in enumerate(burimi, start=1):
            # Injoron rreshtat bosh dhe komentet para se të lexojë brinjën.
            permbajtja = rreshti.split("#", 1)[0].strip()
            if not permbajtja:
                continue
            pjeset = permbajtja.split()
            if len(pjeset) != 2:
                raise ValueError(f"Rreshti {numri_rreshtit}: priten saktësisht dy ID kulmesh.")
            try:
                kulmi_a, kulmi_b = (int(pjese) for pjese in pjeset)
            except ValueError as gabim:
                raise ValueError(f"Rreshti {numri_rreshtit}: ID-të e kulmeve duhet të jenë numra të plotë.") from gabim
            if kulmi_a < 0 or kulmi_b < 0:
                raise ValueError(f"Rreshti {numri_rreshtit}: ID-të e kulmeve nuk mund të jenë negative.")
            brinjet.append((kulmi_a, kulmi_b))
            kulmi_me_i_madh = max(kulmi_me_i_madh, kulmi_a, kulmi_b)
    if kulmi_me_i_madh < 0:
        raise ValueError("Skedari i listës së brinjëve nuk përmban asnjë brinjë.")
    return Graph.from_edges(brinjet, kulmi_me_i_madh + 1)
