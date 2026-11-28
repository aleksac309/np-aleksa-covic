"""Strategy: metrike su zamjenjive funkcije istog potpisa."""

from collections.abc import Callable, Sequence

from numpy.typing import ArrayLike
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

Metrika = Callable[[ArrayLike, ArrayLike], float]


def tacnost(y_tacno: ArrayLike, y_pred: ArrayLike) -> float:
    return float(accuracy_score(y_tacno, y_pred))


def f1_makro(y_tacno: ArrayLike, y_pred: ArrayLike) -> float:
    return float(f1_score(y_tacno, y_pred, average="macro"))


def preciznost_makro(y_tacno: ArrayLike, y_pred: ArrayLike) -> float:
    return float(precision_score(y_tacno, y_pred, average="macro", zero_division=0))


def odziv_makro(y_tacno: ArrayLike, y_pred: ArrayLike) -> float:
    return float(recall_score(y_tacno, y_pred, average="macro", zero_division=0))


METRIKE: dict[str, Metrika] = {
    "tacnost": tacnost,
    "f1": f1_makro,
    "preciznost": preciznost_makro,
    "odziv": odziv_makro,
}


def izaberi_metrike(nazivi: Sequence[str]) -> dict[str, Metrika]:
    nepoznate = [n for n in nazivi if n not in METRIKE]
    if nepoznate:
        raise ValueError(f"Nepoznate metrike: {', '.join(nepoznate)}.")
    return {n: METRIKE[n] for n in nazivi}
