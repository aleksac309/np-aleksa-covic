"""Demonstracija sva četiri scenarija zajedno."""

from pathlib import Path

from cjenovnik import CjenovnikAdapter, StariSistemCijena
from dodaci import SaPopustom, SaTaksom
from fasada import (
    KonzolnaPotvrda,
    LaznoPlacanje,
    MemorijskaDostupnost,
    RezervacijaFasada,
)
from tarife import tarifa_iz_konfiguracije

FOLDER = Path(__file__).parent


def main() -> None:
    tarifa = tarifa_iz_konfiguracije(FOLDER / "konfiguracija.json")  # A: Factory
    tarifa = SaTaksom(SaPopustom(tarifa, 0.1), taksa=1.0)  # D: Decorator
    fasada = RezervacijaFasada(  # C: Facade
        dostupnost=MemorijskaDostupnost({"dvokrevetna": 2, "apartman": 0}),
        cjenovnik=CjenovnikAdapter(StariSistemCijena()),  # B: Adapter
        tarifa=tarifa,
        placanje=LaznoPlacanje(),
        potvrda=KonzolnaPotvrda(),
    )
    print(fasada.rezervisi("Ana", "dvokrevetna", 3))
    print(fasada.rezervisi("Marko", "apartman", 2))


if __name__ == "__main__":
    main()
