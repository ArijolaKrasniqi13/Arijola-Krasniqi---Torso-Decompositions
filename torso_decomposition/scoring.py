"""Llogarit hypervolume-in dy-dimensional dhe pikët zyrtare ESA."""

from collections.abc import Iterable


def hypervolume_2d(
    points: Iterable[tuple[int, int]],
    reference_point: tuple[int, int],
) -> int:
    """Llogarit sipërfaqen e bashkimit të drejtkëndëshave për minimizim."""
    if (
        len(reference_point) != 2
        or any(not isinstance(vlera, int) or isinstance(vlera, bool) for vlera in reference_point)
        or any(vlera < 0 for vlera in reference_point)
    ):
        raise ValueError("reference_point must contain two non-negative integers")

    kufiri_x, kufiri_y = reference_point
    minimumi_y_per_x: dict[int, int] = {}
    for pika in points:
        if (
            len(pika) != 2
            or any(not isinstance(vlera, int) or isinstance(vlera, bool) for vlera in pika)
        ):
            raise ValueError("each point must contain two integers")
        x, y = pika
        if not 0 <= x <= kufiri_x or not 0 <= y <= kufiri_y:
            raise ValueError("every point must be inside the reference point")
        minimumi_y_per_x[x] = min(y, minimumi_y_per_x.get(x, kufiri_y))

    if not minimumi_y_per_x:
        return 0

    # Skanon koordinatën x nga e majta në të djathtë dhe mbledh shirita.
    siperfaqja = 0
    x_i_meparshem = 0
    y_me_i_mire = kufiri_y
    for x in sorted(minimumi_y_per_x):
        siperfaqja += (x - x_i_meparshem) * (kufiri_y - y_me_i_mire)
        y_me_i_mire = min(y_me_i_mire, minimumi_y_per_x[x])
        x_i_meparshem = x
    siperfaqja += (kufiri_x - x_i_meparshem) * (kufiri_y - y_me_i_mire)
    return siperfaqja


def esa_score(
    objective_pairs: Iterable[tuple[int, int]],
    vertex_count: int,
) -> int:
    """Kthen pikën ESA negative nga objektivat lokale (t, gjerësi)."""
    if not isinstance(vertex_count, int) or isinstance(vertex_count, bool) or vertex_count < 1:
        raise ValueError("vertex_count must be a positive integer")

    # ESA pret (gjerësia, t), ndërsa projekti ruan objektivat si (t, gjerësi).
    pikat_esa = []
    for objektivat in objective_pairs:
        if len(objektivat) != 2:
            raise ValueError("each objective pair must contain t and width")
        pragu, gjeresia_torsos = objektivat
        if (
            not isinstance(pragu, int)
            or isinstance(pragu, bool)
            or not isinstance(gjeresia_torsos, int)
            or isinstance(gjeresia_torsos, bool)
            or not 0 <= pragu < vertex_count
            or not 0 <= gjeresia_torsos <= vertex_count
        ):
            raise ValueError("objective pair is outside the valid graph range")
        pikat_esa.append((gjeresia_torsos, pragu))

    return -hypervolume_2d(pikat_esa, (vertex_count, vertex_count))
