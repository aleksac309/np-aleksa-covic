"""Template Method: fiksan tok eksperimenta, prilagodljivi koraci."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from sklearn.base import ClassifierMixin
from sklearn.datasets import load_iris
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from metrike import Metrika
from modeli import kreiraj_model
from pratioci import Pratilac
from vrijeme import mjeri_vrijeme


@dataclass
class Podaci:
    X_trening: np.ndarray
    X_test: np.ndarray
    y_trening: np.ndarray
    y_test: np.ndarray


@dataclass(frozen=True)
class Rezultat:
    model: str
    metrike: dict[str, float]
    vremena: dict[str, float] = field(default_factory=dict)


class Eksperiment(ABC):
    """Osnovna klasa: pokreni() određuje redoslijed, podklase daju podatke."""

    def __init__(
        self,
        naziv_modela: str,
        metrike: dict[str, Metrika],
        pratioci: Sequence[Pratilac] = (),
        seed: int = 42,
        **parametri_modela: Any,
    ) -> None:
        if not metrike:
            raise ValueError("Potrebna je bar jedna metrika.")
        self.naziv_modela = naziv_modela
        self.model: ClassifierMixin = kreiraj_model(naziv_modela, **parametri_modela)
        self.metrike = metrike
        self.pratioci = list(pratioci)
        self.seed = seed
        self.vremena: dict[str, float] = {}

    # --- Observer ---
    def pretplati(self, pratilac: Pratilac) -> None:
        self.pratioci.append(pratilac)

    def objavi(self, dogadjaj: str, **podaci: Any) -> None:
        for pratilac in self.pratioci:
            pratilac.obavijesti(dogadjaj, podaci)

    # --- Template Method ---
    def pokreni(self) -> Rezultat:
        self.objavi("pocetak", model=self.naziv_modela)
        podaci = self.pripremi(self.ucitaj())
        self.treniraj(podaci)
        rezultati = self.evaluiraj(podaci)
        self.objavi("kraj", model=self.naziv_modela, **rezultati)
        return Rezultat(self.naziv_modela, rezultati, dict(self.vremena))

    @abstractmethod
    def ucitaj(self) -> Podaci: ...

    def pripremi(self, podaci: Podaci) -> Podaci:
        """Podrazumijevano bez pripreme; podklase mogu prepisati."""
        return podaci

    @mjeri_vrijeme
    def treniraj(self, podaci: Podaci) -> None:
        self.model.fit(podaci.X_trening, podaci.y_trening)

    @mjeri_vrijeme
    def evaluiraj(self, podaci: Podaci) -> dict[str, float]:
        y_pred = self.model.predict(podaci.X_test)
        return {
            naziv: round(metrika(podaci.y_test, y_pred), 4)
            for naziv, metrika in self.metrike.items()
        }


class IrisEksperiment(Eksperiment):
    """Skup iris, podjela 70/30 sa stratifikacijom i standardizacija obilježja."""

    def ucitaj(self) -> Podaci:
        X, y = load_iris(return_X_y=True)
        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=0.3, random_state=self.seed, stratify=y
        )
        return Podaci(X_tr, X_te, y_tr, y_te)

    def pripremi(self, podaci: Podaci) -> Podaci:
        skaler = StandardScaler().fit(podaci.X_trening)  # samo na treningu
        return Podaci(
            skaler.transform(podaci.X_trening),
            skaler.transform(podaci.X_test),
            podaci.y_trening,
            podaci.y_test,
        )
