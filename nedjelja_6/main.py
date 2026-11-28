"""FastAPI servis iz nedjelje 5, proširen autentikacijom i bezbjednom evidencijom."""

import logging
import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from cijena import izracunaj_iznos
from pretraga import Pretrazivac, ucitaj_dokumente

FOLDER_DOKUMENATA = Path(__file__).parent / "dokumenti"
NEMA_ODGOVORA = "Nemam tu informaciju u dokumentima hotela. Obratite se recepciji."
IME_VARIJABLE_KLJUCA = "REZERVACIJE_API_KLJUC"

log = logging.getLogger("rezervacije")
app = FastAPI(title="Rezervacije API")
zaglavlje_kljuca = APIKeyHeader(name="X-API-Kljuc", auto_error=False)


# --- modeli ulaza i izlaza ---


class ZahtjevCijene(BaseModel):
    noci: int = Field(ge=1, le=30)
    cijena_noci: float = Field(gt=0, le=10_000)
    popust: float = Field(default=0.0, ge=0.0, le=1.0)


class OdgovorCijene(BaseModel):
    iznos: float


class Pitanje(BaseModel):
    tekst: str = Field(min_length=3, max_length=500)


class Izvor(BaseModel):
    dokument: str
    odlomak: str


class Odgovor(BaseModel):
    odgovor: str
    izvori: list[Izvor]


# --- zavisnosti ---


def provjeri_kljuc(kljuc: Annotated[str | None, Security(zaglavlje_kljuca)]) -> None:
    """Ključ se čita iz varijable okruženja, nikad iz koda."""
    ocekivani = os.environ.get(IME_VARIJABLE_KLJUCA)
    if not ocekivani:
        log.error("Varijabla %s nije postavljena.", IME_VARIJABLE_KLJUCA)
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Servis nije konfigurisan."
        )
    # compare_digest poredi u konstantnom vremenu (otpornost na timing napade)
    if kljuc is None or not secrets.compare_digest(kljuc, ocekivani):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Neispravan API ključ.")


@lru_cache(maxsize=1)
def pretrazivac() -> Pretrazivac:
    return Pretrazivac(ucitaj_dokumente(FOLDER_DOKUMENATA))


Autentikovan = Depends(provjeri_kljuc)


# --- endpointi ---


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/cijena", response_model=OdgovorCijene, dependencies=[Autentikovan])
def cijena(z: ZahtjevCijene) -> OdgovorCijene:
    return OdgovorCijene(iznos=izracunaj_iznos(z.noci, z.cijena_noci, z.popust))


@app.post("/pitanje", response_model=Odgovor, dependencies=[Autentikovan])
def pitanje(
    p: Pitanje, pretraga: Annotated[Pretrazivac, Depends(pretrazivac)]
) -> Odgovor:
    pogoci = pretraga.pretrazi(p.tekst)
    # u log ide samo dužina i broj pogodaka, ne i tekst pitanja (mogući lični podaci)
    log.info("pitanje: %d znakova, %d pogodaka", len(p.tekst), len(pogoci))
    if not pogoci:
        return Odgovor(odgovor=NEMA_ODGOVORA, izvori=[])
    return Odgovor(
        odgovor=pogoci[0].odlomak.tekst,
        izvori=[
            Izvor(dokument=g.odlomak.izvor, odlomak=g.odlomak.tekst) for g in pogoci
        ],
    )
