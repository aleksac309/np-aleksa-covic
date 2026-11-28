"""Scenarij C – Facade: jedna ulazna tačka za dostupnost, obračun, naplatu i potvrdu."""

from dataclasses import dataclass
from typing import Protocol

from cjenovnik import Cjenovnik
from tarife import Tarifa


class Dostupnost(Protocol):
    def provjeri(self, soba: str, noci: int) -> bool: ...


class Placanje(Protocol):
    def naplati(self, gost: str, iznos: float) -> bool: ...


class Potvrda(Protocol):
    def posalji(self, gost: str, poruka: str) -> None: ...


@dataclass(frozen=True)
class Rezultat:
    uspjesno: bool
    iznos: float = 0.0
    razlog: str = ""


class MemorijskaDostupnost:
    """Jednostavna implementacija: broj slobodnih soba po tipu."""

    def __init__(self, slobodne: dict[str, int]) -> None:
        self.slobodne = dict(slobodne)

    def provjeri(self, soba: str, noci: int) -> bool:
        return self.slobodne.get(soba, 0) > 0


class LaznoPlacanje:
    """Uvijek uspješna naplata; pamti naplaćene iznose."""

    def __init__(self) -> None:
        self.naplate: list[tuple[str, float]] = []

    def naplati(self, gost: str, iznos: float) -> bool:
        self.naplate.append((gost, iznos))
        return True


class KonzolnaPotvrda:
    def posalji(self, gost: str, poruka: str) -> None:
        print(f"Potvrda za {gost}: {poruka}")


class RezervacijaFasada:
    """Klijent poziva samo rezervisi(); podsistemi se prosljeđuju spolja."""

    def __init__(
        self,
        dostupnost: Dostupnost,
        cjenovnik: Cjenovnik,
        tarifa: Tarifa,
        placanje: Placanje,
        potvrda: Potvrda,
    ) -> None:
        self.dostupnost = dostupnost
        self.cjenovnik = cjenovnik
        self.tarifa = tarifa
        self.placanje = placanje
        self.potvrda = potvrda

    def rezervisi(self, gost: str, soba: str, noci: int) -> Rezultat:
        if noci < 1:
            return Rezultat(False, razlog="Najmanje jedno noćenje.")
        if not self.dostupnost.provjeri(soba, noci):
            return Rezultat(False, razlog=f"Nema slobodnih soba tipa '{soba}'.")
        iznos = round(noci * self.tarifa.cijena(self.cjenovnik.cijena(soba)), 2)
        if not self.placanje.naplati(gost, iznos):
            return Rezultat(False, razlog="Naplata nije uspjela.")
        self.potvrda.posalji(gost, f"{soba}, {noci} noći, {iznos:.2f} EUR")
        return Rezultat(True, iznos=iznos)
