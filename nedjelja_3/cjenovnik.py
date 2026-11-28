"""Scenarij B – Adapter: stari sistem vraća cijene u centima, ostatak koda očekuje eure."""

from typing import ClassVar, Protocol


class Cjenovnik(Protocol):
    """Interfejs koji ostatak koda očekuje: cijena noćenja u eurima."""

    def cijena(self, soba: str) -> float: ...


class StariSistemCijena:
    """Postojeći (nepromjenjiv) sistem sa drugačijim interfejsom."""

    CIJENE_U_CENTIMA: ClassVar[dict[str, int]] = {
        "jednokrevetna": 5000,
        "dvokrevetna": 8500,
        "apartman": 12000,
    }

    def cijena_u_centima(self, soba: str) -> int:
        if soba not in self.CIJENE_U_CENTIMA:
            raise KeyError(f"Nepoznat tip sobe: {soba}")
        return self.CIJENE_U_CENTIMA[soba]


class CjenovnikAdapter:
    """Prevodi interfejs starog sistema (centi) u interfejs Cjenovnik (euri)."""

    def __init__(self, sistem: StariSistemCijena) -> None:
        self.sistem = sistem

    def cijena(self, soba: str) -> float:
        return self.sistem.cijena_u_centima(soba) / 100
