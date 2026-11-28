import pytest
from fastapi.testclient import TestClient

from cijena import izracunaj_iznos
from main import FOLDER_DOKUMENATA, NEMA_ODGOVORA, app, pretrazivac
from pretraga import Odlomak, Pretrazivac, normalizuj, ucitaj_dokumente

klijent = TestClient(app)

# --- domenska logika ---


def test_iznos_sa_popustom():
    assert izracunaj_iznos(3, 80.0, 0.25) == pytest.approx(180.0)


def test_iznos_neispravan_popust():
    with pytest.raises(ValueError):
        izracunaj_iznos(3, 80.0, 1.5)


# --- pretraga ---


def test_normalizacija_uklanja_kvacice_i_stop_rijeci():
    assert normalizuj("Kada je doručak?") == {"doruc"}


def test_pretraga_nalazi_odgovarajuci_odlomak():
    p = Pretrazivac(
        [
            Odlomak("a.md", "Doručak je od 7 do 10."),
            Odlomak("b.md", "Parking je besplatan."),
        ]
    )
    pogoci = p.pretrazi("Da li je parking besplatan?")
    assert pogoci[0].odlomak.izvor == "b.md"


def test_dokumenti_se_ucitavaju_bez_naslova():
    odlomci = ucitaj_dokumente(FOLDER_DOKUMENATA)
    assert odlomci
    assert not any(o.tekst.startswith("#") for o in odlomci)


# --- API ---


def test_health():
    assert klijent.get("/health").json() == {"status": "ok"}


def test_cijena_ok():
    r = klijent.post("/cijena", json={"noci": 3, "cijena_noci": 80})
    assert r.status_code == 200
    assert r.json()["iznos"] == 240.0


def test_cijena_neispravan_unos():
    r = klijent.post("/cijena", json={"noci": 0, "cijena_noci": 80})
    assert r.status_code == 422


@pytest.mark.parametrize(
    "pitanje, dokument",
    [
        ("Do kada mogu besplatno otkazati rezervaciju?", "otkazivanje.md"),
        ("U koliko sati je doručak?", "usluge.md"),
        ("When is the pool open?", "wellness_en.md"),
        ("Kada je odjava iz sobe?", "raspored.md"),
    ],
)
def test_pitanje_vraca_izvor_iz_pravog_dokumenta(pitanje, dokument):
    r = klijent.post("/pitanje", json={"tekst": pitanje})
    assert r.status_code == 200
    assert r.json()["izvori"][0]["dokument"] == dokument


def test_pitanje_bez_odgovora_sa_zamjenskim_pretrazivacem():
    app.dependency_overrides[pretrazivac] = lambda: Pretrazivac([])
    try:
        r = klijent.post("/pitanje", json={"tekst": "Ima li hotel heliodrom?"})
    finally:
        app.dependency_overrides.clear()
    assert r.json() == {"odgovor": NEMA_ODGOVORA, "izvori": []}


def test_prekratko_pitanje():
    assert klijent.post("/pitanje", json={"tekst": "?"}).status_code == 422
