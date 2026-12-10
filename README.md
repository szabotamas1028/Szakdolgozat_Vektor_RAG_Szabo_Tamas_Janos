# Jogszabály-feldolgozó és lokális RAG alapú kérdés-válasz rendszer

A projekt tartalma:
- PostgreSQL + pgvector adatbázis
- pgAdmin webes felület
- Python kód, amely jogszabályokat gyűjt a webről és PDF-ekből, majd adatbázisba dolgozza fel őket
- `laws_metadata` tábla: a jogszabály neve, URL-je, hatálybalépésének és hatályvesztésének dátuma
- `laws` tábla: a jogszabályok szakaszokra bontva
- `decrees` tábla: a rendeletek pontjaikra bontva
- `laws_metadata_pdf` tábla: a feldolgozott PDF-dokumentumok címe, fájlneve, hatálybalépésének és hatályvesztésének dátuma
- `laws_pdf` tábla: a PDF-jogszabályok pontokra bontva
- `pdf_chunks` tábla: a pontok a beágyazásaikkal (embeddingjeikkel) együtt
- `pdf_big_chunks` tábla: szakaszonkénti egységek, az 500 szónál hosszabbak 50 szó átfedésű csúszóablakkal felbontva, beágyazásokkal

### RAG-folyamat

A projekt tartalmaz egy RAG-alkalmazást, amely:
- Ollamával beágyazza a jogszabály- és PDF-egységeket, a vektorokat pedig a `pdf_chunks` (és `pdf_big_chunks`) táblában tárolja (pgvector)
- PGVector hasonlósági kereséssel visszakeresi a legjobb k egységet, majd Flashrankkal újrarendezi őket
- olyan kontextust épít, amely tartalmazza a jogszabályok címét és a szakaszok számát
- a formázott kontextust és a kérdést elküldi az LLM-nek, és forrásmegjelöléssel ellátott választ ad vissza

### Webes alkalmazás

A projekt egy webes alkalmazást is tartalmaz a RAG-alkalmazás használatához.

## Indítás

```bash
cp .env.example .env          # Windows: copy .env.example .env
docker compose up -d --build
```

Első indításkor a `scraper` konténer letölti a `qwen3-embedding:0.6b` beágyazó modellt, feldolgozza a két PDF-et (`scraper/app/pdfs/`), és feltölti a táblákat. CPU-n ez akár egy órát is igénybe vehet; a folyamat így követhető: `docker compose logs -f scraper`. A `rag` szolgáltatás ezután indul el, a válaszmodellt (`qwen3:8b`) az első kérdéskor tölti le.

## Elérés

### PostgreSQL
- host: `localhost`
- port: `5432`
- adatbázis: `lawdb`
- felhasználó: `user`
- jelszó: `pass`

### pgAdmin
- URL: `http://localhost:5050`
- e-mail: `admin@example.com`
- jelszó: `admin`

### Helyi webalkalmazás
- URL: `http://localhost:5173`

### RAG API
- URL: `http://localhost:8000`

## Új szerver hozzáadása a pgAdminban

A következő beállításokat használd:
- Hostnév/cím: `db`
- Port: `5432`
- Karbantartási adatbázis: `lawdb`
- Felhasználónév: `user`
- Jelszó: `pass`

## Beállítások (`.env`)

- `WEB_SCRAPE=true`: a jogszabályok letöltése a webről (`laws_metadata`, `laws`, `decrees` táblák). Alapból ki van kapcsolva.
- `PDF_PROCESS=true`: a két PDF feldolgozása. Alapból be van kapcsolva; ha a táblákban már van adat, a feldolgozás kimarad.
- `CLEAR_PDF_DATA=true`: a PDF-táblák törlése és újrafeldolgozása (utána: `docker compose up -d scraper`).
