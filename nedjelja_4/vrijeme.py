"""Decorator: mjerenje trajanja koraka eksperimenta."""

import functools
import time
from collections.abc import Callable
from typing import Any, Concatenate, ParamSpec, Protocol, TypeVar, cast

P = ParamSpec("P")
R = TypeVar("R")


class MjerljivObjekat(Protocol):
    vremena: dict[str, float]

    def objavi(self, dogadjaj: str, **podaci: Any) -> None: ...


O = TypeVar("O", bound=MjerljivObjekat)


def mjeri_vrijeme(
    metoda: Callable[Concatenate[O, P], R],
) -> Callable[Concatenate[O, P], R]:
    """Upisuje trajanje metode u self.vremena i objavljuje događaj 'vrijeme'."""

    @functools.wraps(metoda)
    def omotac(self: O, *args: P.args, **kwargs: P.kwargs) -> R:
        pocetak = time.perf_counter()
        try:
            return metoda(self, *args, **kwargs)
        finally:
            trajanje = time.perf_counter() - pocetak
            self.vremena[metoda.__name__] = trajanje
            self.objavi("vrijeme", korak=metoda.__name__, sekunde=round(trajanje, 4))

    return cast(Callable[Concatenate[O, P], R], omotac)
