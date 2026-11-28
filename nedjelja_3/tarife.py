"""Scenarij A – Factory: tarifa se bira po nazivu iz konfiguracione datoteke."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Protocol


class Tarifa(Protocol):
    def cijena(self, osnovna: float) -> float: ...


TARIFE: dict[str, type[Tarifa]] = {}


def registruj(naziv: str) -> Callable[[type[Tarifa]], type[Tarifa]]:
    """Dekorator koji upisuje klasu tarife u registar pod datim nazivom."""

    def dekorator(klasa: type[Tarifa]) -> type[Tarifa]:
        if naziv in TARIFE:
            raise ValueError(f"Tarifa '{naziv}' je već registrovana.")
        TARIFE[naziv] = klasa
        return klasa

    return dekorator


@registruj("standardna")
class Standardna:
    def cijena(self, osnovna: float) -> float:
        return osnovna


@registruj("sezonska")
class Sezonska:
    def cijena(self, osnovna: float) -> float:
        return osnovna * 1.3


@registruj("promotivna")
class Promotivna:
    def cijena(self, osnovna: float) -> float:
        return osnovna * 0.8


def kreiraj_tarifu(naziv: str) -> Tarifa:
    """Fabrika: vraća novu tarifu za dati naziv ili javlja jasnu grešku."""
    kljuc = naziv.strip().lower()
    if kljuc not in TARIFE:
        dostupne = ", ".join(sorted(TARIFE))
        raise ValueError(f"Nepoznata tarifa: '{naziv}'. Dostupne: {dostupne}.")
    return TARIFE[kljuc]()


def tarifa_iz_konfiguracije(putanja: str | Path) -> Tarifa:
    """Čita JSON oblika {"tarifa": "<naziv>"} i kreira odgovarajuću tarifu."""
    podaci = json.loads(Path(putanja).read_text(encoding="utf-8"))
    if "tarifa" not in podaci:
        raise ValueError("Konfiguracija ne sadrži ključ 'tarifa'.")
    return kreiraj_tarifu(podaci["tarifa"])
