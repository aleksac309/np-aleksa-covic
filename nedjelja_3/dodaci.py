"""Scenarij D – Decorator: popust i boravišna taksa u proizvoljnim kombinacijama."""

from tarife import Tarifa


class SaPopustom:
    """Obavija tarifu i umanjuje cijenu za dati procenat (0.1 = 10%)."""

    def __init__(self, tarifa: Tarifa, popust: float) -> None:
        if not 0 <= popust <= 1:
            raise ValueError("Popust mora biti između 0 i 1.")
        self.tarifa = tarifa
        self.popust = popust

    def cijena(self, osnovna: float) -> float:
        return self.tarifa.cijena(osnovna) * (1 - self.popust)


class SaTaksom:
    """Obavija tarifu i dodaje fiksnu boravišnu taksu po noćenju."""

    def __init__(self, tarifa: Tarifa, taksa: float = 1.0) -> None:
        if taksa < 0:
            raise ValueError("Taksa ne smije biti negativna.")
        self.tarifa = tarifa
        self.taksa = taksa

    def cijena(self, osnovna: float) -> float:
        return self.tarifa.cijena(osnovna) + self.taksa
