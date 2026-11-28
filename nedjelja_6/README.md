# Mini projekat 3 – Testiran i obezbijeđen API

## Opis

Polazna tačka je API iz nedjelje 5 (`nedjelja_5/`) sa dva glavna endpointa: `/cijena` (obračun
cijene boravka) i `/pitanje` (odgovori gostima na osnovu dokumenata hotela). U ovom projektu
API je:

- **obezbijeđen:** API ključ u zaglavlju, ključ se čita iz varijable okruženja, a log ne sadrži tekst pitanja,
- **testiran:** 41 pytest test sa pokrivenošću od 100%,
- **automatski provjeravan:** GitHub Actions workflow pokreće ruff, mypy, pytest, bandit i pip-audit
  pri svakoj izmjeni u `nedjelja_6/`.

## Endpointi

| Metoda i putanja | Ključ | Opis |
|---|---|---|
| `GET /health` | ne | `{"status": "ok"}` |
| `POST /cijena` | da | `{"noci": 3, "cijena_noci": 80, "popust": 0.1}` → `{"iznos": 216.0}` |
| `POST /pitanje` | da | `{"tekst": "Do kada mogu otkazati?"}` → odgovor i lista izvora |

Zaštićeni endpointi traže zaglavlje `X-API-Kljuc`. Odgovori:

- **401** – ključ nedostaje ili je pogrešan,
- **503** – na serveru nije postavljena varijabla `REZERVACIJE_API_KLJUC`. Servis tada odbija
  rad, umjesto da radi bez zaštite,
- **422** – neispravan unos (Pydantic validacija).

Izmjene u odnosu na nedjelju 5:

- autentikacija preko `provjeri_kljuc`,
- gornja granica cijene noćenja (`le=10_000`),
- log poruka koja ne sadrži tekst pitanja,
- verzije zavisnosti zaključane u `requirements.txt`.

## Pokretanje

```
pip install -r requirements.txt
export REZERVACIJE_API_KLJUC="neki-dugacak-slucajan-kljuc"
uvicorn main:app --reload

curl -X POST http://127.0.0.1:8000/cijena \
     -H "X-API-Kljuc: $REZERVACIJE_API_KLJUC" -H "Content-Type: application/json" \
     -d '{"noci": 3, "cijena_noci": 80}'
```

Sve provjere iz CI-a mogu se pokrenuti i lokalno:

```
ruff check .
mypy --strict cijena.py pretraga.py main.py
pytest -v --cov=. --cov-fail-under=80
bandit -r . --exclude "./test_*.py,./conftest.py"
pip-audit -r requirements.txt
```

## Testovi

41 test u tri fajla. `conftest.py` sadrži fixture `klijent` (postavlja ključ u okruženje preko
`monkeypatch.setenv` i šalje ga u zaglavlju) i fixture `anonimni_klijent` (bez ključa).

| Fajl | Šta se testira |
|---|---|
| `test_cijena.py` | obračun za uobičajene i granične ulaze (popust 0 i 100%, zaokruživanje), 6 neispravnih ulaza koji izazivaju `ValueError` (`parametrize`) |
| `test_pretraga.py` | normalizacija (kvačice, stop-riječi, prazan i besmislen unos), prednost rijetke riječi, prazan indeks, ograničenje broja pogodaka, učitavanje dokumenata iz `tmp_path` |
| `test_api.py` | `/health` bez ključa, 401 bez ključa i sa pogrešnim ključem, 503 bez konfiguracije, `/cijena` ispravno, 6 neispravnih tijela (422), granice 1 i 30 noći, `/pitanje` sa izvorom, zamjenski pretraživač (`dependency_overrides`), dužina pitanja 0, 2 i 501 (422), dužina 500 prolazi, tekst pitanja se ne pojavljuje u logu (`caplog`) |

**Provjera da testovi zaista nešto dokazuju** (savjet sa slajda 9):

- Kada se provjera ključa namjerno isključi, padaju 3 testa.
- Kada se u log upiše cio tekst pitanja, pada test `test_tekst_pitanja_se_ne_upisuje_u_log`.

## Kontinuirana integracija

Workflow je u `.github/workflows/nedjelja_6.yml`, u korijenu repozitorijuma, jer GitHub Actions
čita samo taj folder. Koraci se izvršavaju u folderu `nedjelja_6`:

1. `actions/checkout@v7` i `actions/setup-python@v7` (Python 3.12, keš za pip),
2. instalacija zaključanih zavisnosti,
3. `ruff check .`,
4. `mypy --strict` nad izvornim kodom,
5. `pytest` sa pokrivenošću, uz pad ako je pokrivenost ispod 80%,
6. `bandit` nad izvornim kodom,
7. `pip-audit` nad `requirements.txt`.

Workflow se pokreće samo kad se mijenja `nedjelja_6/` ili sam workflow. Ima samo dozvolu
čitanja (`permissions: contents: read`).

## Bezbjednosni pregled

### bandit

```
bandit -r .
```

U izvornom kodu (`main.py`, `cijena.py`, `pretraga.py`) **nema nalaza**. Jedini nalazi su
**B101 (`assert_used`)** u test fajlovima. Obrazloženje: pytest koristi `assert` kao osnovni
mehanizam provjere, a testovi se nikad ne pokreću sa `python -O` niti se isporučuju kao dio
aplikacije. Zato su test fajlovi isključeni iz skeniranja (`--exclude`), umjesto da se
upozorenje gasi u cijelom projektu.

### pip-audit

```
pip-audit -r requirements.txt
No known vulnerabilities found
```

Sve verzije su zaključane, pa CI uvijek provjerava tačno one verzije koje se instaliraju.

## Rizici i mjere smanjenja

| # | Rizik | Kako bi ga napadač iskoristio | Mjera u ovom projektu |
|---|---|---|---|
| 1 | **Neovlašćen pristup i zloupotreba API-ja** | Poziva `/pitanje` hiljadama puta i troši resurse (u pravom RAG-u i novac za LLM) | API ključ obavezan za oba endpointa. Ključ se poredi sa `secrets.compare_digest` (konstantno vrijeme). Bez konfigurisanog ključa servis vraća 503 umjesto da radi otvoreno |
| 2 | **Tajne u kodu** | Pročita ključ iz javnog repozitorijuma ili istorije commit-a | Ključ se čita samo iz varijable `REZERVACIJE_API_KLJUC`. U kodu i testovima nema pravog ključa, testovi koriste `monkeypatch.setenv` |
| 3 | **Lični podaci u logovima** | Gost upiše broj kartice ili telefona u pitanje, pa podatak završi u logu kojem pristupa više ljudi | U log se upisuje samo dužina pitanja i broj pogodaka. Test potvrđuje da se tekst ne pojavljuje u logu |
| 4 | **Neispravan ili zlonamjeran unos** | Šalje ogroman tekst, negativne vrijednosti ili pogrešne tipove | Pydantic ograničenja (`noci` 1–30, cijena 0–10.000, popust 0–1, pitanje 3–500 znakova) i 422 za sve ostalo. Domenska funkcija dodatno provjerava vrijednosti |
| 5 | **Ranjive zavisnosti** | Iskoristi poznati propust u starijoj verziji biblioteke | Zaključane verzije i `pip-audit` u svakom CI pokretanju |
| 6 | **Prompt injection** (kada se doda LLM) | Ubaci instrukcije u dokument ili pitanje | Dokumente dodaje samo administrator. Izlaz se samo prikazuje, nikad ne izvršava (nije implementirano, jer prototip nema LLM) |

## Rad sa AI asistentom

Korišćen je Claude Code (Claude Opus 5.5).

### Upotrijebljeni upiti

1. Upit za izradu rješenja:

   > Dodao sam još 4 nedjelje u prezentacije/. Treba mi da za svaku napraviš folder, uradiš
   > zadatak [...] i zadatke radi po istom formatu kao do sad.

2. Upit za pisanje testova (predložen na slajdu 9 prezentacije):

   > Napisati pytest testove za priloženu funkciju. Obuhvatiti: 1. Uobičajene ulaze.
   > 2. Granične slučajeve (prazan ulaz, None, negativne vrijednosti). 3. Neispravne ulaze koji
   > treba da izazovu izuzetak. Ne koristiti zamjenske objekte osim ako je neophodno.
   > Za svaki test navesti šta potvrđuje.

### Ispravke i provjera generisanog koda

- **Zastarjele verzije GitHub akcija.** Primjer sa slajda 12 koristi `checkout@v4` i
  `setup-python@v5`. Provjerom na GitHub-u utvrđeno je da su aktuelne `v7`, pa su one korišćene.
- **`httpx` → `httpx2`.** Starlette je prijavio upozorenje da je korišćenje `httpx` sa
  `TestClient`-om zastarjelo i preporučio `httpx2`, pa je zavisnost zamijenjena.
- **Workflow u podfolderu ne radi.** GitHub čita samo `.github/workflows/` u korijenu
  repozitorijuma, pa je workflow tamo, a koraci se izvršavaju u `nedjelja_6` (`working-directory`).
- **Bandit B101 u testovima.** Upozorenje nije ugašeno globalno, nego su testovi isključeni iz
  skeniranja, uz obrazloženje iznad.
- **Namjerno kvarenje koda.** Provjereno je da testovi padaju kad se isključi provjera ključa
  ili kad se tekst pitanja upiše u log.
- **Formatiranje:** duge linije u `main.py` i testovima preformatirane su sa `ruff format`.

## Ograničenja

- Postoji samo jedan zajednički API ključ, bez korisnika i uloga. Za više klijenata bi trebali
  posebni ključevi ili OAuth2.
- Nema ograničenja broja zahtjeva (rate limiting). U produkciji bi se dodalo na nivou
  reverse proxy-ja ili preko middleware-a.
- CI je pripremljen, ali se pokreće tek kad se izmjene pošalju (`git push`) na GitHub.
