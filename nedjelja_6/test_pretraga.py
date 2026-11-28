"""Unit testovi pretrage dokumenata."""

import pytest

from pretraga import Odlomak, Pretrazivac, normalizuj, ucitaj_dokumente


@pytest.fixture
def pretrazivac() -> Pretrazivac:
    return Pretrazivac(
        [
            Odlomak("a.md", "Doručak je od 7 do 10 sati."),
            Odlomak("b.md", "Parking je besplatan."),
            Odlomak("c.md", "Otkazivanje je besplatno 48 sati prije dolaska."),
        ]
    )


def test_normalizacija_uklanja_kvacice_i_stop_rijeci():
    assert normalizuj("Kada je doručak?") == {"doruc"}


@pytest.mark.parametrize("tekst", ["", "   ", "?!.", "je li da"])
def test_normalizacija_praznog_ili_besmislenog_unosa(tekst):
    assert normalizuj(tekst) == set()


def test_rijetka_rijec_ima_prednost(pretrazivac):
    # "sati" se javlja u dva odlomka, "dorucak" u jednom
    assert pretrazivac.pretrazi("U koliko sati je doručak?")[0].odlomak.izvor == "a.md"


def test_bez_pogotka_vraca_praznu_listu(pretrazivac):
    assert pretrazivac.pretrazi("heliodrom") == []


def test_prazan_indeks():
    assert Pretrazivac([]).pretrazi("doručak") == []


def test_ogranicenje_broja_pogodaka(pretrazivac):
    assert (
        len(pretrazivac.pretrazi("besplatan parking doručak otkazivanje", koliko=2))
        == 2
    )


def test_ucitavanje_dokumenata_preskace_naslove(tmp_path):
    (tmp_path / "x.md").write_text(
        "# Naslov\n\nPrvi pasus.\n\n\n\nDrugi pasus.\n", encoding="utf-8"
    )
    (tmp_path / "ignorisi.txt").write_text("nije markdown", encoding="utf-8")
    assert [o.tekst for o in ucitaj_dokumente(tmp_path)] == [
        "Prvi pasus.",
        "Drugi pasus.",
    ]
