# Nedjelja 5 – Radionica: asistent za goste hotela

## Opis

Radionica sa slajda 19 prezentacije za nedjelju 5. Hotel traži asistenta koji gostima
odgovara na pitanja o uslugama, rasporedu i pravilima.

**Ograničenja naručioca:** tim od tri programera, budžet 100 EUR mjesečno, dokumenti na
crnogorskom i engleskom jeziku, korišćenje putem mobilnog telefona.

Pored dokumentacije (zahtjevi, arhitektura, dijagram, rizici) urađen je i mali prototip
servisa u FastAPI-ju. Pored endpointa `/cijena` i `/health` sa slajda 14 ima i endpoint
`/pitanje`, koji pronalazi odgovor u dokumentima hotela i navodi izvor.

## 1. Zahtjevi

### Funkcionalni zahtjevi

| # | Zahtjev (korisnička priča) |
|---|---|
| FR1 | Kao gost, želim da postavim pitanje prirodnim jezikom (crnogorski ili engleski) i dobijem odgovor o uslugama, rasporedu i pravilima hotela. |
| FR2 | Kao gost, želim da uz odgovor vidim iz kog dokumenta je preuzet, da bih mu mogao vjerovati. |
| FR3 | Kao administrator, želim da dodam ili zamijenim dokument (npr. novi cjenovnik), a da asistent već sljedećeg dana odgovara na osnovu njega. |

### Nefunkcionalni zahtjevi

| # | Kvalitet | Mjerljiv zahtjev |
|---|---|---|
| NFR1 | Performanse | 95. percentil vremena odgovora ispod 3 s pri 20 istovremenih korisnika |
| NFR2 | Cijena | Ukupan trošak (hosting + LLM API + vektorska baza) do 100 EUR mjesečno za 15.000 pitanja |
| NFR3 | Upotrebljivost | Interfejs je upotrebljiv na ekranu širine 360 px. Na pitanje bez odgovora u dokumentima asistent u 100% slučajeva upućuje na recepciju, umjesto da izmišlja odgovor |

## 2. Arhitektura: modularni monolit

Izabran je **modularni monolit**: jedna FastAPI aplikacija sa jasno razdvojenim modulima
(API, pretraga, obračun), isporučena kao jedna jedinica.

- **Tim od tri programera** ne može održavati više servisa, praćenje zahtjeva kroz servise
  i verzije API-ja (operativni teret mikroservisa).
- **Opterećenje je malo i ravnomjerno** (gosti jednog hotela), pa nije potrebno nezavisno
  skaliranje dijelova sistema.
- **Budžet od 100 EUR** pokriva jedan mali server ili jednu cloud instancu.
- **Serverless** je razmatran, ali hladni start može prekršiti NFR1, a indeks dokumenata se
  mora učitavati pri svakom pokretanju.
- Moduli su razdvojeni (`pretraga.py` ne zna za web sloj), pa se pretraga može kasnije
  izdvojiti u poseban servis ako to bude potrebno.

## 3. Dijagram komponenti

```mermaid
flowchart LR
    Gost["Gost<br/>(mobilni pregledač)"] -->|HTTPS| API
    Admin["Administrator"] -->|dodaje dokumente| Dok[("Dokumenti hotela<br/>PDF / Markdown")]

    subgraph Aplikacija["Modularni monolit (FastAPI)"]
        API["API sloj<br/>/pitanje, /cijena, /health"]
        Pretraga["Modul pretrage<br/>(retrieval)"]
        Obracun["Modul obračuna"]
        Indeks["Indeksiranje<br/>(podjela na odlomke, embeddinzi)"]
    end

    API --> Pretraga
    API --> Obracun
    API -->|pitanje + pronađeni odlomci| LLM["LLM API<br/>(vanjski servis)"]
    Pretraga --> VB[("Vektorska baza<br/>npr. pgvector / Chroma")]
    Dok --> Indeks --> VB
```

## 4. AI komponenta: RAG

Izabran je **RAG**, a ne agent. Asistent treba samo da **odgovara na osnovu dokumenata**,
a ne da izvršava radnje (rezervacije, naplate), pa alati i petlja agenta nisu potrebni.

- **U vektorskoj bazi se čuvaju** odlomci dokumenata (pasusi), njihovi embeddinzi i
  metapodaci: naziv dokumenta, jezik i datum dodavanja. Naziv dokumenta služi za navođenje
  izvora (FR2), a jezik za filtriranje.
- **Višejezičnost:** koristi se višejezični model za embeddinge, pa pitanje na crnogorskom
  pronalazi i odlomak na engleskom.
- **Tok:** pitanje → embedding → pretraga najsličnijih odlomaka → LLM dobija pitanje i
  odlomke uz uputstvo da odgovara *samo* na osnovu njih → odgovor sa izvorima.

## 5. Rizici i mjere smanjenja

| Rizik | Mjera smanjenja |
|---|---|
| **Halucinacija:** LLM izmisli pravilo (npr. pogrešan rok otkazivanja) | Uputstvo da odgovara samo iz dostavljenih odlomaka. Uvijek se navodi izvor. Kad nema pogotka, odgovor je fiksna poruka „obratite se recepciji”, bez poziva LLM-a |
| **Prekoračenje budžeta** zbog velikog broja ili dužine pitanja | Ograničenje dužine pitanja (500 znakova), ograničenje broja zahtjeva po korisniku, limit potrošnje kod LLM provajdera i keš odgovora na česta pitanja |
| **Prompt injection** kroz sadržaj dokumenta ili pitanja | Dokumente dodaje samo administrator. Izlaz modela se samo prikazuje gostu i nikad ne izvršava |

## Prototip servisa

| Fajl | Sadržaj |
|---|---|
| `main.py` | FastAPI aplikacija i Pydantic modeli ulaza i izlaza |
| `cijena.py` | obračun cijene, nezavisan od web sloja |
| `pretraga.py` | učitavanje dokumenata u odlomke i pretraga (pojednostavljen retrieval korak RAG-a) |
| `dokumenti/` | četiri dokumenta hotela, od kojih je jedan na engleskom |
| `test_api.py` | testovi logike, pretrage i API-ja |

Endpointi:

- `GET /health` – provjera rada servisa.
- `POST /cijena` – `{"noci": 3, "cijena_noci": 80, "popust": 0.1}` → `{"iznos": 216.0}`.
  Neispravan unos (npr. `noci: 0`) vraća status 422.
- `POST /pitanje` – `{"tekst": "Do kada mogu otkazati rezervaciju?"}` → odgovor i lista izvora
  (`dokument`, `odlomak`). Ako nema pogotka, vraća poruku da se gost obrati recepciji.

**Pojednostavljenje u prototipu:** umjesto embeddinga i vektorske baze, odlomci se porede po
zajedničkim riječima. Riječi se normalizuju (mala slova, bez kvačica, bez stop-riječi,
skraćivanje na korijen od 5 slova), a rijetke riječi nose veću težinu (IDF). Umjesto LLM-a,
kao odgovor se vraća najbolji pronađeni odlomak. Tako prototip radi bez mreže, bez API
ključa i bez troškova, a pretraživač se kroz `Depends` lako zamjenjuje u testovima.

## Pokretanje

```
pip install -r requirements.txt
uvicorn main:app --reload
# dokumentacija: http://127.0.0.1:8000/docs
python -m pytest -v
ruff check .
mypy --strict cijena.py pretraga.py main.py
```

## Testovi

`test_api.py` sadrži 14 testova:

- obračun sa popustom i odbijanje popusta van opsega,
- normalizacija teksta (kvačice, stop-riječi),
- pretraga vraća odgovarajući odlomak, a dokumenti se učitavaju bez naslova,
- `/health`, `/cijena` sa ispravnim unosom i neispravan unos (422),
- `/pitanje` za četiri pitanja vraća izvor iz pravog dokumenta, uključujući pitanje na engleskom,
- `/pitanje` sa zamjenskim praznim pretraživačem (`app.dependency_overrides`) vraća poruku za recepciju,
- prekratko pitanje vraća 422.

## Rad sa AI asistentom

Korišćen je Claude Code (Claude Opus 5.5).

### Upotrijebljeni upiti

1. Upit za izradu rješenja:

   > Dodao sam još 4 nedjelje u prezentacije/. Treba mi da za svaku napraviš folder, uradiš
   > zadatak [...] i zadatke radi po istom formatu kao do sad.

2. Upit za analizu zahtjeva (predložen na slajdu 8 prezentacije):

   > Uloga: iskusni poslovni analitičar. Kontekst: sistem odgovara gostima hotela na pitanja
   > o uslugama i pravilima na osnovu PDF dokumenata. Zadatak: 1. Formulisati šest funkcionalnih
   > zahtjeva kao korisničke priče. 2. Formulisati šest nefunkcionalnih zahtjeva sa mjerljivim
   > metrikama. 3. Navesti pet pitanja koja treba postaviti naručiocu prije početka razvoja.

### Ispravke i provjera generisanog koda

- **Pogrešan izvor zbog izjednačenog rezultata.** Prva verzija pretrage brojala je samo
  zajedničke riječi. Na pitanje „U koliko sati je doručak?” vraćala je pravila otkazivanja,
  jer se riječ „sati” pojavljuje i u „48 sati”. Test je to otkrio, pa je uvedena težina
  rijetkih riječi (IDF).
- **Riječ „ima”** je dodata u stop-riječi, jer je pitanje „Ima li bazen?” vraćalo odlomak o
  parkingu („Garaža ima 40 mjesta”) umjesto poruke da odgovor ne postoji.
- **Duplikat u skupu stop-riječi** (`"do"` dva puta) uklonio je `ruff check --fix`.
- **Putanja do dokumenata** u testu bila je relativna (`"dokumenti"`), pa je test radio samo
  kad se pokrene iz foldera `nedjelja_5`. Zamijenjena je putanjom zasnovanom na `__file__`.
- **Logika obračuna** izdvojena je iz endpointa u `cijena.py`, da bi se testirala i bez web sloja.
- **Tipovi:** izvorni kod je provjeren sa `mypy --strict` bez grešaka.

## Ograničenja prototipa

- Pretraga ne razumije sinonime ni prevode. „Mogu li dovesti psa?” ne pronalazi odlomak o
  kućnim ljubimcima, a „bazen” ne pronalazi „pool”. Upravo to rješavaju višejezični
  embeddinzi u punoj RAG arhitekturi.
- Kao odgovor se vraća cio odlomak, a ne formulisan odgovor (nema LLM-a).
- Nema autentikacije ni ograničenja broja zahtjeva. To je tema nedjelje 6.
