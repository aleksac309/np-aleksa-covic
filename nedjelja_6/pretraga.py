"""Pojednostavljeni "retrieval" korak RAG-a: pronalaženje odlomaka iz dokumenata hotela.

U pravom sistemu odlomci bi se pretvarali u embeddinge i čuvali u vektorskoj bazi,
a pronađeni odlomci bi se slali LLM-u zajedno sa pitanjem. Ovdje se poklapanje
računa preko zajedničkih riječi, pri čemu rijetke riječi nose veću težinu (IDF),
da bi prototip radio bez mreže i bez troškova.
"""

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

STOP_RIJECI = {
    "je", "su", "se", "da", "li", "i", "u", "na", "za", "od", "do", "sa", "po", "ako",
    "koji", "koja", "koje", "kako", "kada", "gdje", "sta", "moze", "mogu", "ima", "the", "is",
    "a", "an", "of", "to", "for", "and", "in", "at", "what", "when", "how", "can",
}  # fmt: skip
DUZINA_KORIJENA = 5


@dataclass(frozen=True)
class Odlomak:
    izvor: str
    tekst: str


@dataclass(frozen=True)
class Pogodak:
    odlomak: Odlomak
    skor: float


def normalizuj(tekst: str) -> set[str]:
    """Mala slova, bez dijakritika i stop-riječi; riječi se skraćuju na grub korijen."""
    bez_kvacica = unicodedata.normalize("NFKD", tekst.lower())
    bez_kvacica = "".join(z for z in bez_kvacica if not unicodedata.combining(z))
    bez_kvacica = bez_kvacica.replace("đ", "dj")
    rijeci = re.findall(r"[a-z0-9]+", bez_kvacica)
    return {r[:DUZINA_KORIJENA] for r in rijeci if r not in STOP_RIJECI}


def ucitaj_dokumente(folder: str | Path) -> list[Odlomak]:
    """Svaki neprazan pasus (bez naslova) iz .md fajlova postaje jedan odlomak."""
    odlomci: list[Odlomak] = []
    for fajl in sorted(Path(folder).glob("*.md")):
        for pasus in fajl.read_text(encoding="utf-8").split("\n\n"):
            pasus = pasus.strip()
            if pasus and not pasus.startswith("#"):
                odlomci.append(Odlomak(fajl.name, pasus))
    return odlomci


class Pretrazivac:
    def __init__(self, odlomci: list[Odlomak]) -> None:
        self._indeks = [(o, normalizuj(o.tekst)) for o in odlomci]
        # u koliko odlomaka se pojavljuje svaka riječ
        self._frekvencija = Counter(r for _, rijeci in self._indeks for r in rijeci)

    def _skor(self, upit: set[str], rijeci: set[str]) -> float:
        return sum(1 / self._frekvencija[r] for r in upit & rijeci)

    def pretrazi(self, pitanje: str, koliko: int = 2) -> list[Pogodak]:
        upit = normalizuj(pitanje)
        pogoci = [Pogodak(o, self._skor(upit, rijeci)) for o, rijeci in self._indeks]
        pogoci = [p for p in pogoci if p.skor > 0]
        pogoci.sort(key=lambda p: p.skor, reverse=True)
        return pogoci[:koliko]
