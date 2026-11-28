# Nedjelja 3 – Izbor i obrazloženje šablona

## Opis

Vježba sa slajda 20 prezentacije za nedjelju 3. Za svaki od četiri scenarija iz domena
rezervacija izabran je projektni šablon, obrazložen izbor i urađena implementacija sa
testovima. Na kraju je procijenjeno da li je šablon zaista potreban.

| Scenarij | Problem | Šablon | Fajl |
|---|---|---|---|
| A | Tarifa se učitava prema nazivu iz konfiguracione datoteke | **Factory** (registar + funkcija) | `tarife.py` |
| B | Stari sistem vraća cijenu u centima, ostatak koda očekuje eure | **Adapter** | `cjenovnik.py` |
| C | Rezervacija traži dostupnost, obračun, naplatu i potvrdu, a poziva se sa pet mjesta | **Facade** | `fasada.py` |
| D | Na tarifu treba dodati popust i boravišnu taksu u različitim kombinacijama | **Decorator** | `dodaci.py` |

`main.py` povezuje sva četiri scenarija: tarifa se čita iz `konfiguracija.json` (A), obavija
popustom i taksom (D), cijena sobe dolazi iz starog sistema preko adaptera (B), a sve se poziva
kroz jednu metodu fasade (C).

## Obrazloženje izbora

**A – Factory.** Bez fabrike bi izbor tarife bio lanac `if/elif` koji se mijenja sa svakom novom
tarifom. Ovdje se svaka klasa sama upisuje u registar `TARIFE` dekoratorom `@registruj("naziv")`,
a `kreiraj_tarifu()` je ne mora poznavati. Nepoznat naziv izaziva `ValueError` koji navodi i
dostupne tarife. *Cijena:* globalni registar je dijeljeno stanje, pa je dvostruka registracija
istog naziva zabranjena.

**B – Adapter.** Stari sistem se ne može mijenjati, a ostatak koda radi sa interfejsom
`Cjenovnik.cijena(soba) -> float` u eurima. `CjenovnikAdapter` samo dijeli centima sa 100.
*Cijena:* jedna mala klasa više.

**C – Facade.** `RezervacijaFasada.rezervisi()` objedinjuje redoslijed koraka i pravila
(nema naplate ako nema sobe, nema potvrde ako naplata ne uspije). Podsistemi se primaju kroz
konstruktor kao `Protocol`, pa se u testovima zamjenjuju laznim objektima (princip D iz nedjelje 2).
*Cijena:* fasada lako preraste u "klasu koja zna sve", pa sadrži samo tok rada, a ne logiku podsistema.

**D – Decorator.** `SaPopustom` i `SaTaksom` imaju isti interfejs kao tarifa i obavijaju je, pa se
mogu kombinovati u bilo kom redoslijedu bez novih podklasa (`SezonskaSaPopustomISaTaksom`...).
Redoslijed je dio ugovora: popust pa taksa daje 91,0, a taksa pa popust 90,9 (provjereno testom).

## Dijagram klasa

```mermaid
classDiagram
    class Tarifa {
        <<Protocol>>
        +cijena(osnovna) float
    }
    class Cjenovnik {
        <<Protocol>>
        +cijena(soba) float
    }
    Tarifa <|.. Standardna
    Tarifa <|.. Sezonska
    Tarifa <|.. Promotivna
    Tarifa <|.. SaPopustom
    Tarifa <|.. SaTaksom
    SaPopustom o-- Tarifa : obavija
    SaTaksom o-- Tarifa : obavija
    Cjenovnik <|.. CjenovnikAdapter
    CjenovnikAdapter --> StariSistemCijena : cijena_u_centima()
    class RezervacijaFasada {
        +rezervisi(gost, soba, noci) Rezultat
    }
    RezervacijaFasada --> Dostupnost
    RezervacijaFasada --> Cjenovnik
    RezervacijaFasada --> Tarifa
    RezervacijaFasada --> Placanje
    RezervacijaFasada --> Potvrda
    note for Tarifa "kreiraj_tarifu(naziv) bira klasu iz registra TARIFE"
```

## Da li je šablon zaista potreban?

- **A:** Da, kad ima više tarifa i naziv dolazi spolja. Za dvije tarife bio bi dovoljan običan
  rječnik `{"standardna": Standardna, ...}` bez dekoratora.
- **B:** Da, jer se stari sistem ne smije mijenjati. Da je to naš kod, bilo bi jednostavnije
  promijeniti mu povratnu vrijednost.
- **C:** Da, jer se isti tok poziva sa pet mjesta. Da se poziva sa jednog mjesta, bila bi dovoljna funkcija.
- **D:** Djelimično. Za samo jednu fiksnu kombinaciju bila bi dovoljna funkcija
  `cijena * (1 - popust) + taksa`. Decorator se isplati tek jer kombinacije mogu biti različite.

## Pokretanje

```
pip install -r requirements.txt
python main.py
python -m pytest -v
ruff check .
```

## Testovi

`test_sabloni.py` sadrži 13 testova (uz `parametrize`):

- fabrika kreira ispravnu klasu za svaki naziv (i za naziv sa razmacima i velikim slovom),
- **nepoznat naziv tarife izaziva jasnu grešku** (zahtjev iz vježbe),
- dvostruka registracija i konfiguracija bez ključa `tarifa` se odbijaju,
- adapter pretvara cente u eure,
- redoslijed dekoratora mijenja rezultat (91,0 i 90,9), popust van opsega se odbija,
- fasada: uspješna rezervacija, bez slobodne sobe nema naplate, neuspjela naplata ne šalje potvrdu.

## Rad sa AI asistentom

Korišćen je Claude Code (Claude Opus 5.5).

### Upotrijebljeni upiti

1. Upit za izradu rješenja:

   > Dodao sam još 4 nedjelje u prezentacije/. Treba mi da za svaku napraviš folder, uradiš
   > zadatak [...] i zadatke radi po istom formatu kao do sad.

2. Upit za prepoznavanje šablona (predložen na slajdu 19 prezentacije):

   > Uloga: iskusni softverski arhitekta. Zadatak: analizirati priloženi Python kod.
   > 1. Navesti projektne šablone (GoF) koji se već koriste, svjesno ili ne.
   > 2. Navesti mjesta gdje bi neki šablon smanjio dupliranje ili olakšao testiranje.
   > 3. Za svaki prijedlog navesti korist i cijenu (dodatna složenost).
   > Ograničenje: ne predlagati šablon ako je dovoljna jednostavna funkcija.

### Ispravke i provjera generisanog koda

- **Ruff RUF012:** rječnik cijena u `StariSistemCijena` bio je promjenljiv atribut klase bez
  oznake. Dodata je anotacija `ClassVar[dict[str, int]]`.
- **Ruff I001:** dva odvojena `from tarife import ...` reda u testovima spojena su u jedan
  (`ruff check --fix`), a duge linije preformatirane sa `ruff format`.
- **Fasada iz prezentacije** sama kreira podsisteme u `__init__`, pa se ne može testirati bez
  pravih objekata. Ovdje ih prima kroz konstruktor i vraća `Rezultat` sa razlogom neuspjeha
  umjesto samo `bool`.
- **Fabrika iz prezentacije** dozvoljava da nova registracija tiho pregazi postojeću tarifu.
  Dodata je provjera i test za to, a naziv se normalizuje (`strip().lower()`).
- **Tipovi:** izvorni kod je provjeren sa `mypy --strict` bez grešaka.

## Ograničenja

- `LaznoPlacanje` i `KonzolnaPotvrda` su demonstracione implementacije, a ne pravi servisi.
- `MemorijskaDostupnost` ne umanjuje broj slobodnih soba nakon rezervacije i ne gleda datume.
