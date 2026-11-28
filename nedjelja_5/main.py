"""FastAPI servis: obračun cijene i odgovori gostima na osnovu dokumenata hotela."""

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from cijena import izracunaj_iznos
from pretraga import Pretrazivac, ucitaj_dokumente

FOLDER_DOKUMENATA = Path(__file__).parent / "dokumenti"
NEMA_ODGOVORA = "Nemam tu informaciju u dokumentima hotela. Obratite se recepciji."

app = FastAPI(title="Rezervacije API")


class ZahtjevCijene(BaseModel):
    noci: int = Field(ge=1, le=30)
    cijena_noci: float = Field(gt=0)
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


@lru_cache(maxsize=1)
def pretrazivac() -> Pretrazivac:
    """Singleton (lru_cache): dokumenti se indeksiraju jednom, pri prvom pitanju."""
    return Pretrazivac(ucitaj_dokumente(FOLDER_DOKUMENATA))


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/cijena", response_model=OdgovorCijene)
def cijena(z: ZahtjevCijene) -> OdgovorCijene:
    return OdgovorCijene(iznos=izracunaj_iznos(z.noci, z.cijena_noci, z.popust))


@app.post("/pitanje", response_model=Odgovor)
def pitanje(
    p: Pitanje, pretraga: Annotated[Pretrazivac, Depends(pretrazivac)]
) -> Odgovor:
    pogoci = pretraga.pretrazi(p.tekst)
    if not pogoci:
        return Odgovor(odgovor=NEMA_ODGOVORA, izvori=[])
    # U pravom RAG-u ovdje bi LLM formulisao odgovor iz pronađenih odlomaka.
    return Odgovor(
        odgovor=pogoci[0].odlomak.tekst,
        izvori=[
            Izvor(dokument=g.odlomak.izvor, odlomak=g.odlomak.tekst) for g in pogoci
        ],
    )
