# Mini projekat 2 – Mini okvir za ML eksperimente

## Opis

Mali okvir koji pokreće eksperimente klasifikacije nad skupom **iris** (scikit-learn).
Model se bira po nazivu, metrike su zamjenjive, tok eksperimenta je fiksan, a pratioci
dobijaju obavještenja o događajima i izmjerenim vremenima. Svaki zahtjev iz zadatka
pokriven je jednim šablonom:

| Zahtjev | Šablon | Gdje |
|---|---|---|
| Kreiranje modela (linearni, stablo odlučivanja, kNN) | **Factory** – registar `MODELI` i `kreiraj_model()` | `modeli.py` |
| Metrike (tačnost, F1, preciznost, odziv) | **Strategy** – rječnik funkcija istog potpisa | `metrike.py` |
| Praćenje treninga | **Observer** – Protocol `Pratilac`, `pretplati()` / `objavi()` | `pratioci.py`, `eksperiment.py` |
| Tok eksperimenta | **Template Method** – `Eksperiment.pokreni()` | `eksperiment.py` |
| Mjerenje vremena | **Decorator** – `@mjeri_vrijeme` | `vrijeme.py` |

## Dijagram klasa

```mermaid
classDiagram
    class Eksperiment {
        <<abstract>>
        +naziv_modela: str
        +model: ClassifierMixin
        +metrike: dict~str, Metrika~
        +pratioci: list~Pratilac~
        +vremena: dict~str, float~
        +pokreni() Rezultat
        +pretplati(pratilac)
        +objavi(dogadjaj, **podaci)
        +ucitaj()* Podaci
        +pripremi(podaci) Podaci
        +treniraj(podaci) «@mjeri_vrijeme»
        +evaluiraj(podaci) dict «@mjeri_vrijeme»
    }
    class IrisEksperiment {
        +ucitaj() Podaci
        +pripremi(podaci) Podaci
    }
    class Pratilac {
        <<Protocol>>
        +obavijesti(dogadjaj, podaci)
    }
    class KonzolniPratilac
    class IstorijaPratilac {
        +dogadjaji: list
        +nazivi() list
    }
    class Podaci {
        +X_trening
        +X_test
        +y_trening
        +y_test
    }
    class Rezultat {
        +model: str
        +metrike: dict
        +vremena: dict
    }
    class modeli {
        <<modul>>
        +MODELI: dict
        +kreiraj_model(naziv, **parametri)
    }
    class metrike {
        <<modul>>
        +METRIKE: dict
        +izaberi_metrike(nazivi)
    }

    Eksperiment <|-- IrisEksperiment
    Pratilac <|.. KonzolniPratilac
    Pratilac <|.. IstorijaPratilac
    Eksperiment o-- Pratilac : obavještava
    Eksperiment ..> modeli : kreiraj_model()
    Eksperiment ..> metrike : Metrika
    Eksperiment ..> Podaci
    Eksperiment ..> Rezultat
```

## Upotreba

```python
from eksperiment import IrisEksperiment
from metrike import izaberi_metrike
from pratioci import KonzolniPratilac

e = IrisEksperiment("knn", izaberi_metrike(["tacnost", "f1"]), n_neighbors=7)
e.pretplati(KonzolniPratilac())
rezultat = e.pokreni()
print(rezultat.metrike, rezultat.vremena)
```

- **Novi model:** jedan red u rječniku `MODELI` u `modeli.py`.
- **Nova metrika:** funkcija `(y_tacno, y_pred) -> float` i jedan red u `METRIKE`.
- **Novi skup podataka:** podklasa `Eksperiment` koja implementira `ucitaj()` (i po potrebi `pripremi()`).
- **Novi pratilac:** bilo koja klasa sa metodom `obavijesti(dogadjaj, podaci)`, npr. upis u fajl.

Tok `pokreni()`: događaj `pocetak` → `ucitaj` → `pripremi` → `treniraj` (događaj `vrijeme`) →
`evaluiraj` (događaj `vrijeme`) → događaj `kraj` sa metrikama → `Rezultat`.

## Pokretanje

```
pip install -r requirements.txt
python main.py
python -m pytest -v
ruff check .
mypy modeli.py metrike.py pratioci.py vrijeme.py eksperiment.py main.py
```

Rezultat na irisu (podjela 70/30, `seed=42`, standardizacija na trening skupu):

| model | tačnost | F1 | preciznost | odziv |
|---|---|---|---|---|
| linearni | 0.9111 | 0.9107 | 0.9155 | 0.9111 |
| stablo | 0.9333 | 0.9333 | 0.9345 | 0.9333 |
| knn | 0.9111 | 0.9095 | 0.9298 | 0.9111 |

## Testovi

`test_okvir.py` sadrži 17 testova (uz `parametrize`):

- **Factory:** kreira ispravnu klasu za svaki naziv, prosljeđuje parametre (`n_neighbors=7`),
  nepoznat model izaziva grešku.
- **Strategy:** svaka metrika na ručno izračunatom primjeru, nepoznata metrika izaziva grešku.
- **Template Method:** zamjenski `MaliEksperiment` sa šest ručno zadatih tačaka potvrđuje
  redoslijed koraka i tačnost 1.0.
- **Observer:** `IstorijaPratilac` dobija događaje redom `pocetak, vrijeme, vrijeme, kraj`.
- **Decorator:** vremena su izmjerena za `treniraj` i `evaluiraj`.
- **Iris:** sva tri modela imaju tačnost iznad 0,85. Provjerava se prag, a ne tačna vrijednost.

Kada se `@mjeri_vrijeme` privremeno ukloni iz `eksperiment.py`, testovi za Observer i Decorator
padaju. To potvrđuje da testovi zaista provjeravaju ponašanje, a ne samo ponavljaju kod.

## Rad sa AI asistentom

Korišćen je Claude Code (Claude Opus 5.5).

### Upotrijebljeni upiti

1. Upit za izradu rješenja:

   > Dodao sam još 4 nedjelje u prezentacije/. Treba mi da za svaku napraviš folder, uradiš
   > zadatak [...] i zadatke radi po istom formatu kao do sad.

2. Upit za poređenje alternativa (predložen na slajdu 15 prezentacije):

   > Uloga: iskusni softverski inženjer. Imam funkciju sa lancem if/elif za pet tipova metrika
   > (mae, mse, rmse, f1, auc). Predložiti dva pristupa: (a) klase koje implementiraju Strategy,
   > (b) rječnik funkcija. Uporediti ih po čitljivosti, testiranju i dužini koda.
   > Preporučiti jedan za tim od tri programera i obrazložiti.

### Ispravke i provjera generisanog koda

- **Strategy kao rječnik funkcija, a ne klase.** Metrike nemaju stanje, pa bi klasa po metrici
  bila suvišna (upozorenje sa slajda 15).
- **mypy `--strict`** je prijavio tri problema koji su ispravljeni:
  - tip metrike `Sequence[int]` nije odgovarao numpy nizovima, pa je zamijenjen sa `numpy.typing.ArrayLike`,
  - `functools.wraps` vraća tip `_Wrapped`, pa je povratna vrijednost dekoratora označena sa `cast`,
  - scikit-learn nema tipove, pa je u `mypy.ini` dodat `ignore_missing_imports` samo za `sklearn.*`.
- **Ruff I001:** redoslijed importa u `metrike.py` ispravljen sa `ruff check --fix`.
- **Curenje podataka:** `StandardScaler` se uči samo na trening skupu, pa se tek onda primjenjuje na test skup.
- **"Linearni" model** za klasifikaciju je `LogisticRegression` (`LinearRegression` ne vraća klase),
  sa `max_iter=1000` da ne bi bilo upozorenja o konvergenciji.
- **Dekorator i izuzeci:** vrijeme se upisuje u `finally`, pa se bilježi i kad korak padne.

## Ograničenja

- Okvir podržava samo klasifikaciju. Za regresiju bi trebalo dodati druge modele i metrike.
- Nema unakrsne validacije. Rezultat zavisi od jedne podjele (`seed`).
- Pratioci se pozivaju sinhrono, pa spor pratilac usporava eksperiment.
