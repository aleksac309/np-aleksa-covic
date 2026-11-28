"""Factory: kreiranje scikit-learn modela prema nazivu."""

from collections.abc import Callable
from typing import Any

from sklearn.base import ClassifierMixin
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

KonstruktorModela = Callable[..., ClassifierMixin]

MODELI: dict[str, KonstruktorModela] = {
    "linearni": lambda **p: LogisticRegression(max_iter=1000, **p),
    "stablo": DecisionTreeClassifier,
    "knn": KNeighborsClassifier,
}


def kreiraj_model(naziv: str, **parametri: Any) -> ClassifierMixin:
    """Vraća novi, neistrenirani model; parametri se prosljeđuju konstruktoru."""
    if naziv not in MODELI:
        dostupni = ", ".join(sorted(MODELI))
        raise ValueError(f"Nepoznat model: '{naziv}'. Dostupni: {dostupni}.")
    return MODELI[naziv](**parametri)
