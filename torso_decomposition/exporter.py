"""Përzgjedh zgjidhjet dhe i ruan në format JSON."""

import json
from pathlib import Path
from typing import Iterable

from .evaluation import Solution

ESA_CHALLENGE_ID = "spoc-3-torso-decompositions"
ESA_MAX_SOLUTIONS = 20


# Kontrollon që kufiri i zgjidhjeve të respektojë maksimumin e ESA-s.
def _validate_limit(max_count: int) -> None:
    if not isinstance(max_count, int) or isinstance(max_count, bool):
        raise ValueError("max_count duhet të jetë numër i plotë.")
    if not 0 <= max_count <= ESA_MAX_SOLUTIONS:
        raise ValueError(f"max_count duhet të jetë në intervalin 0..{ESA_MAX_SOLUTIONS}.")


# Heq përsëritjet identike sipas permutacionit dhe pragut t.
def _deduplicate(zgjidhjet: Iterable[Solution]) -> list[Solution]:
    zgjidhjet_unike: list[Solution] = []
    zgjidhjet_e_paraqitura: set[tuple[tuple[int, ...], int]] = set()
    for zgjidhja in zgjidhjet:
        celesi = (tuple(zgjidhja.ordering), zgjidhja.t)
        if celesi not in zgjidhjet_e_paraqitura:
            zgjidhjet_e_paraqitura.add(celesi)
            zgjidhjet_unike.append(Solution(celesi[0], celesi[1]))
    return zgjidhjet_unike


# Përzgjedh zgjidhje të shpërndara përgjatë vlerave të pragut t.
def select_top_solutions(solutions: list[Solution], max_count: int = ESA_MAX_SOLUTIONS) -> list[Solution]:
    """Heq kopjet dhe shpërndan zgjedhjet përgjatë vlerave të t.

    Kur ka hapësirë, ruhen vlerat më të vogla dhe më të mëdha të t-së.
    Renditja e permutacionit përdoret për të zgjidhur barazitë njësoj.
    """
    _validate_limit(max_count)
    zgjidhjet_unike = _deduplicate(solutions)
    if len(zgjidhjet_unike) <= max_count:
        return zgjidhjet_unike
    if max_count == 0:
        return []

    te_renditurat = sorted(zgjidhjet_unike, key=lambda zgjidhja: (zgjidhja.t, zgjidhja.ordering))
    if max_count == 1:
        return [te_renditurat[(len(te_renditurat) - 1) // 2]]

    i_fundit = len(te_renditurat) - 1
    emeruesi = max_count - 1
    indekset = [
        (pozicioni * i_fundit + emeruesi // 2) // emeruesi
        for pozicioni in range(max_count)
    ]
    return [te_renditurat[indeksi] for indeksi in indekset]


# Verifikon permutacionet dhe pragjet përpara se të shkruajë JSON-in.
def _validate_solutions(zgjidhjet: Iterable[Solution]) -> list[Solution]:
    zgjidhjet_e_mbledhura = list(zgjidhjet)
    if not zgjidhjet_e_mbledhura:
        raise ValueError("Për eksport duhet të jepet të paktën një zgjidhje.")

    numri_kulmeve = len(zgjidhjet_e_mbledhura[0].ordering)
    if numri_kulmeve < 1:
        raise ValueError("Zgjidhjet duhet të përmbajnë një permutacion jo bosh të kulmeve.")
    kulmet_e_pritura = set(range(numri_kulmeve))
    for indeksi, zgjidhja in enumerate(zgjidhjet_e_mbledhura):
        renditja = tuple(zgjidhja.ordering)
        if (
            len(renditja) != numri_kulmeve
            or any(not isinstance(kulmi, int) or isinstance(kulmi, bool) for kulmi in renditja)
            or set(renditja) != kulmet_e_pritura
        ):
            raise ValueError(f"Renditja e zgjidhjes {indeksi} duhet të jetë permutacion i 0..{numri_kulmeve - 1}.")
        if not isinstance(zgjidhja.t, int) or isinstance(zgjidhja.t, bool) or not 0 <= zgjidhja.t < numri_kulmeve:
            raise ValueError(f"Pragu t i zgjidhjes {indeksi} duhet të jetë numër i plotë në intervalin 0..{numri_kulmeve - 1}.")
    return [Solution(tuple(zgjidhja.ordering), zgjidhja.t) for zgjidhja in zgjidhjet_e_mbledhura]


# Shkruan objektin JSON me formatim të lexueshëm.
def _write_json(te_dhenat_json: object, output_filepath: str | Path) -> None:
    shtegu_daljes = Path(output_filepath)
    shtegu_daljes.parent.mkdir(parents=True, exist_ok=True)
    with shtegu_daljes.open("w", encoding="utf-8", newline="\n") as skedari_daljes:
        json.dump(te_dhenat_json, skedari_daljes, indent=2)
        skedari_daljes.write("\n")


# Eksporton vendimet sipas strukturës zyrtare të dorëzimit në ESA.
def export_to_esa_json(
    problem_id: str,
    solutions: list[Solution],
    output_filepath: str | Path,
    max_count: int = ESA_MAX_SOLUTIONS,
    name: str = "",
    description: str = "",
) -> list[Solution]:
    """Shkruan dorëzimin në formatin JSON të ESA SpOC-3.

    Vektori i vendimit përmban permutacionin dhe pragun t në fund.
    Një dorëzim mund të përmbajë deri në 20 vektorë.
    """
    if not isinstance(problem_id, str) or not problem_id.strip():
        raise ValueError("ID-ja e problemit duhet të jetë tekst jo bosh.")
    if not isinstance(name, str) or not isinstance(description, str):
        raise ValueError("Emri dhe përshkrimi duhet të jenë tekst.")
    _validate_limit(max_count)

    zgjidhjet_e_vlefshme = _validate_solutions(solutions)
    te_zgjedhurat = select_top_solutions(zgjidhjet_e_vlefshme, max_count=max_count)
    if not te_zgjedhurat:
        raise ValueError("Pas përzgjedhjes duhet të mbetet të paktën një zgjidhje.")
    vektoret_e_vendimit = [list(zgjidhja.ordering) + [zgjidhja.t] for zgjidhja in te_zgjedhurat]
    te_dhenat_json = [{
        "decisionVector": vektoret_e_vendimit,
        "problem": problem_id,
        "challenge": ESA_CHALLENGE_ID,
        "name": name,
        "description": description,
    }]
    _write_json(te_dhenat_json, output_filepath)
    return te_zgjedhurat


# Eksporton zgjidhjet në strukturën e thjeshtë JSON të projektit.
def export_solutions_json(
    problem_id: str,
    solutions: list[Solution],
    output_filepath: str | Path,
    max_count: int = ESA_MAX_SOLUTIONS,
) -> list[Solution]:
    """Shkruan formatin ndihmës JSON të projektit."""
    if not isinstance(problem_id, str) or not problem_id.strip():
        raise ValueError("ID-ja e problemit duhet të jetë tekst jo bosh.")
    _validate_limit(max_count)

    zgjidhjet_e_vlefshme = _validate_solutions(solutions)
    te_zgjedhurat = select_top_solutions(zgjidhjet_e_vlefshme, max_count=max_count)
    te_dhenat_json = {
        "problem": problem_id,
        "solutions": [
            {"permutation": list(zgjidhja.ordering), "t": zgjidhja.t}
            for zgjidhja in te_zgjedhurat
        ],
    }
    _write_json(te_dhenat_json, output_filepath)
    return te_zgjedhurat
