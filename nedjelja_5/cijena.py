"""Domenska logika obračuna cijene, nezavisna od web sloja."""


def izracunaj_iznos(noci: int, cijena_noci: float, popust: float = 0.0) -> float:
    if noci < 1:
        raise ValueError("Broj noćenja mora biti najmanje 1.")
    if cijena_noci <= 0:
        raise ValueError("Cijena noćenja mora biti pozitivna.")
    if not 0.0 <= popust <= 1.0:
        raise ValueError("Popust mora biti između 0 i 1.")
    return round(noci * cijena_noci * (1 - popust), 2)
