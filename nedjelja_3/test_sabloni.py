import json

import pytest

from cjenovnik import CjenovnikAdapter, StariSistemCijena
from dodaci import SaPopustom, SaTaksom
from fasada import LaznoPlacanje, MemorijskaDostupnost, RezervacijaFasada
from tarife import (
    Promotivna,
    Sezonska,
    Standardna,
    kreiraj_tarifu,
    registruj,
    tarifa_iz_konfiguracije,
)

# --- A: Factory ---


@pytest.mark.parametrize(
    "naziv, klasa",
    [("standardna", Standardna), ("sezonska", Sezonska), (" Promotivna ", Promotivna)],
)
def test_fabrika_kreira_tarifu_po_nazivu(naziv, klasa):
    assert isinstance(kreiraj_tarifu(naziv), klasa)


def test_nepoznata_tarifa_daje_jasnu_gresku():
    with pytest.raises(ValueError, match="Nepoznata tarifa: 'vip'"):
        kreiraj_tarifu("vip")


def test_isti_naziv_se_ne_moze_registrovati_dvaput():
    with pytest.raises(ValueError):
        registruj("standardna")(Standardna)


def test_tarifa_iz_konfiguracije(tmp_path):
    fajl = tmp_path / "konfiguracija.json"
    fajl.write_text(json.dumps({"tarifa": "sezonska"}), encoding="utf-8")
    assert tarifa_iz_konfiguracije(fajl).cijena(100) == pytest.approx(130)


def test_konfiguracija_bez_kljuca_tarifa(tmp_path):
    fajl = tmp_path / "konfiguracija.json"
    fajl.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="tarifa"):
        tarifa_iz_konfiguracije(fajl)


# --- B: Adapter ---


def test_adapter_pretvara_cente_u_eure():
    assert CjenovnikAdapter(StariSistemCijena()).cijena("dvokrevetna") == 85.0


# --- D: Decorator ---


def test_redoslijed_dekoratora_utice_na_cijenu():
    taksa_poslije = SaTaksom(SaPopustom(Standardna(), 0.1), 1.0)
    taksa_prije = SaPopustom(SaTaksom(Standardna(), 1.0), 0.1)
    assert taksa_poslije.cijena(100) == pytest.approx(91.0)
    assert taksa_prije.cijena(100) == pytest.approx(90.9)


def test_popust_van_opsega():
    with pytest.raises(ValueError):
        SaPopustom(Standardna(), 1.5)


# --- C: Facade ---


class LaznaPotvrda:
    def __init__(self) -> None:
        self.poslate: list[str] = []

    def posalji(self, gost: str, poruka: str) -> None:
        self.poslate.append(gost)


class OdbijenoPlacanje:
    def naplati(self, gost: str, iznos: float) -> bool:
        return False


def napravi_fasadu(placanje=None, slobodne=None):
    potvrda = LaznaPotvrda()
    fasada = RezervacijaFasada(
        dostupnost=MemorijskaDostupnost(slobodne or {"dvokrevetna": 1}),
        cjenovnik=CjenovnikAdapter(StariSistemCijena()),
        tarifa=Standardna(),
        placanje=placanje or LaznoPlacanje(),
        potvrda=potvrda,
    )
    return fasada, potvrda


def test_fasada_uspjesna_rezervacija():
    fasada, potvrda = napravi_fasadu()
    rezultat = fasada.rezervisi("Ana", "dvokrevetna", 3)
    assert rezultat.uspjesno
    assert rezultat.iznos == pytest.approx(255.0)
    assert potvrda.poslate == ["Ana"]


def test_fasada_bez_slobodne_sobe_ne_naplacuje():
    placanje = LaznoPlacanje()
    fasada, potvrda = napravi_fasadu(placanje=placanje, slobodne={"dvokrevetna": 0})
    rezultat = fasada.rezervisi("Ana", "dvokrevetna", 3)
    assert not rezultat.uspjesno
    assert placanje.naplate == []
    assert potvrda.poslate == []


def test_fasada_neuspjela_naplata_ne_salje_potvrdu():
    fasada, potvrda = napravi_fasadu(placanje=OdbijenoPlacanje())
    assert not fasada.rezervisi("Ana", "dvokrevetna", 3).uspjesno
    assert potvrda.poslate == []
