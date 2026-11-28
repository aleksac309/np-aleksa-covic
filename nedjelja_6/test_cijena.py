"""Unit testovi domenske logike obračuna (bez web sloja)."""

import pytest

from cijena import izracunaj_iznos


@pytest.mark.parametrize(
    "noci, cijena, popust, ocekivano",
    [
        (1, 100.0, 0.0, 100.0),
        (2, 50.0, 0.5, 50.0),
        (3, 80.0, 1.0, 0.0),  # granica: popust 100%
        (3, 33.33, 0.0, 99.99),  # zaokruživanje na dvije decimale
    ],
)
def test_iznos(noci, cijena, popust, ocekivano):
    assert izracunaj_iznos(noci, cijena, popust) == pytest.approx(ocekivano)


@pytest.mark.parametrize(
    "noci, cijena, popust",
    [
        (0, 80.0, 0.0),
        (-1, 80.0, 0.0),
        (3, 0.0, 0.0),
        (3, -5.0, 0.0),
        (3, 80.0, 1.5),
        (3, 80.0, -0.1),
    ],
)
def test_neispravan_unos_izaziva_gresku(noci, cijena, popust):
    with pytest.raises(ValueError):
        izracunaj_iznos(noci, cijena, popust)
