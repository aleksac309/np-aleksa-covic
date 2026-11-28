import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.tree import DecisionTreeClassifier

from eksperiment import Eksperiment, IrisEksperiment, Podaci
from metrike import METRIKE, izaberi_metrike
from modeli import kreiraj_model
from pratioci import IstorijaPratilac

# --- Factory ---


@pytest.mark.parametrize(
    "naziv, klasa",
    [
        ("linearni", LogisticRegression),
        ("stablo", DecisionTreeClassifier),
        ("knn", KNeighborsClassifier),
    ],
)
def test_fabrika_kreira_model(naziv, klasa):
    assert isinstance(kreiraj_model(naziv), klasa)


def test_fabrika_prosljedjuje_parametre():
    assert kreiraj_model("knn", n_neighbors=7).n_neighbors == 7


def test_nepoznat_model():
    with pytest.raises(ValueError, match="Nepoznat model"):
        kreiraj_model("neuronska_mreza")


# --- Strategy ---


@pytest.mark.parametrize(
    "metrika, ocekivano",
    [("tacnost", 0.75), ("f1", 0.7333), ("preciznost", 0.8333), ("odziv", 0.75)],
)
def test_metrike_na_poznatom_primjeru(metrika, ocekivano):
    y_tacno, y_pred = [0, 0, 1, 1], [0, 0, 1, 0]
    assert METRIKE[metrika](y_tacno, y_pred) == pytest.approx(ocekivano, abs=1e-4)


def test_nepoznata_metrika():
    with pytest.raises(ValueError, match="auc"):
        izaberi_metrike(["tacnost", "auc"])


# --- Template Method + Observer + Decorator sa zamjenskim podacima ---


class MaliEksperiment(Eksperiment):
    """Zamjenski eksperiment sa ručno zadatim, savršeno odvojivim podacima."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.koraci: list[str] = []

    def ucitaj(self) -> Podaci:
        self.koraci.append("ucitaj")
        X = np.array([[0.0], [0.1], [0.2], [5.0], [5.1], [5.2]])
        y = np.array([0, 0, 0, 1, 1, 1])
        return Podaci(X, X, y, y)

    def pripremi(self, podaci: Podaci) -> Podaci:
        self.koraci.append("pripremi")
        return podaci


def test_tok_eksperimenta_je_fiksan_i_tacan():
    e = MaliEksperiment("stablo", izaberi_metrike(["tacnost"]))
    rezultat = e.pokreni()
    assert e.koraci == ["ucitaj", "pripremi"]
    assert rezultat.metrike == {"tacnost": 1.0}


def test_pratilac_dobija_dogadjaje_redom():
    istorija = IstorijaPratilac()
    e = MaliEksperiment("knn", izaberi_metrike(["tacnost"]), n_neighbors=1)
    e.pretplati(istorija)
    e.pokreni()
    assert istorija.nazivi() == ["pocetak", "vrijeme", "vrijeme", "kraj"]
    assert istorija.dogadjaji[-1][1]["tacnost"] == 1.0


def test_dekorator_mjeri_vrijeme_treninga_i_evaluacije():
    rezultat = MaliEksperiment("linearni", izaberi_metrike(["f1"])).pokreni()
    assert set(rezultat.vremena) == {"treniraj", "evaluiraj"}
    assert all(t >= 0 for t in rezultat.vremena.values())


def test_eksperiment_bez_metrika():
    with pytest.raises(ValueError):
        MaliEksperiment("stablo", {})


# --- Integracioni test na skupu iris ---


@pytest.mark.parametrize("naziv", ["linearni", "stablo", "knn"])
def test_iris_tacnost_iznad_praga(naziv):
    rezultat = IrisEksperiment(naziv, izaberi_metrike(["tacnost"]), seed=0).pokreni()
    assert rezultat.metrike["tacnost"] > 0.85
