"""Observer: pratioci se pretplaćuju na događaje eksperimenta."""

from typing import Any, Protocol


class Pratilac(Protocol):
    def obavijesti(self, dogadjaj: str, podaci: dict[str, Any]) -> None: ...


class KonzolniPratilac:
    """Ispisuje svaki događaj na konzolu."""

    def obavijesti(self, dogadjaj: str, podaci: dict[str, Any]) -> None:
        opis = ", ".join(f"{k}={v}" for k, v in podaci.items())
        print(f"[{dogadjaj}] {opis}")


class IstorijaPratilac:
    """Pamti sve događaje (korisno u testovima i za kasniju analizu)."""

    def __init__(self) -> None:
        self.dogadjaji: list[tuple[str, dict[str, Any]]] = []

    def obavijesti(self, dogadjaj: str, podaci: dict[str, Any]) -> None:
        self.dogadjaji.append((dogadjaj, dict(podaci)))

    def nazivi(self) -> list[str]:
        return [d for d, _ in self.dogadjaji]
