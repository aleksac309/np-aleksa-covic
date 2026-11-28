"""Integracioni testovi API-ja preko TestClient-a."""

import logging

import pytest

from main import IME_VARIJABLE_KLJUCA, NEMA_ODGOVORA, app, pretrazivac
from pretraga import Pretrazivac

# --- health ---


def test_health_ne_trazi_kljuc(anonimni_klijent):
    assert anonimni_klijent.get("/health").json() == {"status": "ok"}


# --- autentikacija ---


@pytest.mark.parametrize("putanja", ["/cijena", "/pitanje"])
def test_bez_kljuca_401(anonimni_klijent, putanja):
    r = anonimni_klijent.post(putanja, json={})
    assert r.status_code == 401


def test_pogresan_kljuc_401(anonimni_klijent):
    r = anonimni_klijent.post(
        "/cijena",
        json={"noci": 1, "cijena_noci": 80},
        headers={"X-API-Kljuc": "pogresan"},
    )
    assert r.status_code == 401


def test_kljuc_nije_konfigurisan_503(klijent, monkeypatch):
    monkeypatch.delenv(IME_VARIJABLE_KLJUCA)
    r = klijent.post("/cijena", json={"noci": 1, "cijena_noci": 80})
    assert r.status_code == 503


# --- /cijena ---


def test_cijena_ok(klijent):
    r = klijent.post("/cijena", json={"noci": 3, "cijena_noci": 80, "popust": 0.1})
    assert r.status_code == 200
    assert r.json() == {"iznos": 216.0}


@pytest.mark.parametrize(
    "tijelo",
    [
        {"noci": 0, "cijena_noci": 80},  # ispod minimuma
        {"noci": 31, "cijena_noci": 80},  # iznad maksimuma
        {"noci": 3, "cijena_noci": 0},  # cijena mora biti pozitivna
        {"noci": 3, "cijena_noci": 80, "popust": 1.01},
        {"noci": "tri", "cijena_noci": 80},  # pogrešan tip
        {"cijena_noci": 80},  # nedostaje polje
    ],
)
def test_cijena_neispravan_unos_422(klijent, tijelo):
    assert klijent.post("/cijena", json=tijelo).status_code == 422


@pytest.mark.parametrize("noci", [1, 30])
def test_cijena_granicne_vrijednosti_noci(klijent, noci):
    r = klijent.post("/cijena", json={"noci": noci, "cijena_noci": 10})
    assert r.status_code == 200
    assert r.json()["iznos"] == pytest.approx(noci * 10)


# --- /pitanje ---


def test_pitanje_vraca_izvor(klijent):
    r = klijent.post("/pitanje", json={"tekst": "Do kada mogu besplatno otkazati?"})
    assert r.status_code == 200
    assert r.json()["izvori"][0]["dokument"] == "otkazivanje.md"


def test_pitanje_bez_odgovora_sa_zamjenskim_pretrazivacem(klijent):
    app.dependency_overrides[pretrazivac] = lambda: Pretrazivac([])
    r = klijent.post("/pitanje", json={"tekst": "Kada je doručak?"})
    assert r.json() == {"odgovor": NEMA_ODGOVORA, "izvori": []}


@pytest.mark.parametrize("tekst", ["", "ab", "x" * 501])
def test_pitanje_van_dozvoljene_duzine_422(klijent, tekst):
    assert klijent.post("/pitanje", json={"tekst": tekst}).status_code == 422


def test_pitanje_maksimalne_duzine_prolazi(klijent):
    assert klijent.post("/pitanje", json={"tekst": "x" * 500}).status_code == 200


def test_tekst_pitanja_se_ne_upisuje_u_log(klijent, caplog):
    tajna = "moj broj kartice je 4111111111111111"
    with caplog.at_level(logging.INFO, logger="rezervacije"):
        klijent.post("/pitanje", json={"tekst": tajna})
    assert caplog.records
    assert "4111" not in caplog.text
