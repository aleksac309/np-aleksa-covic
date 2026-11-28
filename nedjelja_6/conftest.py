from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from main import IME_VARIJABLE_KLJUCA, app

TEST_KLJUC = "testni-kljuc-123"


@pytest.fixture
def klijent(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Klijent sa postavljenim API ključem u okruženju i u zaglavlju."""
    monkeypatch.setenv(IME_VARIJABLE_KLJUCA, TEST_KLJUC)
    with TestClient(app, headers={"X-API-Kljuc": TEST_KLJUC}) as k:
        yield k
    app.dependency_overrides.clear()


@pytest.fixture
def anonimni_klijent(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Klijent bez ključa u zaglavlju (ključ je postavljen na serveru)."""
    monkeypatch.setenv(IME_VARIJABLE_KLJUCA, TEST_KLJUC)
    return TestClient(app)
