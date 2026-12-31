# CLAUDE.md — Backend

Leggi prima `../CLAUDE.md` e `../SPEC.md`.

## Stack
- **Python** 3.12+
- **FastAPI**: API REST, documentazione OpenAPI generata in automatico (`/api/docs`)
- **Pydantic** v2: schemi di input/output e configurazione (`pydantic-settings`)
- **SQLAlchemy** 2.x: ORM in stile tipizzato (`DeclarativeBase`, `Mapped[...]`, `mapped_column`)
- **Alembic**: unica via per modificare lo schema del database
- **MariaDB 10.11** (lo stesso del server di produzione), driver `PyMySQL` con sessioni SQLAlchemy sincrone (endpoint `def`, non `async def`, quando usano il DB). URL da env, es. `DATABASE_URL=mysql+pymysql://user:***@host:3306/manage2`
- Strumenti: `uv` per dipendenze e ambiente, `pytest` + `httpx` per i test, `ruff` per lint e format, `mypy` per i tipi

## Struttura
```
backend/
├── pyproject.toml
├── alembic.ini
├── alembic/legacy_schema.sql  # struttura del database legacy (solo schema, nessun dato)
├── alembic/versions/          # 0001 = baseline legacy
├── app/
│   ├── main.py                # crea l'app FastAPI, monta i router
│   ├── core/                  # config (Settings), sicurezza, db session, permessi
│   ├── models/                # modelli SQLAlchemy sulle tabelle legacy, tipi e helper (types.py, csv_list.py)
│   ├── schemas/               # schemi Pydantic (XxxCreate, XxxUpdate, XxxRead)
│   ├── repositories/          # accesso ai dati (query)
│   ├── services/              # logica di business (stati dei preventivi, storico, email…)
│   ├── api/v1/                # router FastAPI, uno per modulo (companies, contacts, proposals…)
│   ├── jobs/                  # job schedulati (promemoria, report giornaliero)
│   └── templates/             # template HTML per email e PDF
└── tests/                     # specchio di app/, più tests/acceptance/ per gli AC della SPEC
```

## Regole
- **Strati:** i router validano e delegano, i servizi contengono la logica, i repository fanno le query. Niente SQL nei router.
- **Modelli e schemi separati:** non restituire mai un modello SQLAlchemy dall'API; usa sempre uno schema Pydantic `...Read` (`model_config = ConfigDict(from_attributes=True)`).
- **Schema (SPEC v0.28):** lo schema può cambiare, solo con una migrazione Alembic concordata nella SPEC che conserva i dati. I modelli in `app/models/` rispecchiano lo schema risultante: stessi nomi di tabelle e colonne, tipi, nullabilità e default. Per le colonne ereditate dal legacy valgono le note seguenti. Gli attributi Python sono in snake_case e indicano esplicitamente il nome della colonna (`mapped_column("insertDateTime", ...)`).
  - `tests/test_legacy_schema.py` confronta i modelli con lo schema: deve restare verde. Se fallisce, modello e migrazioni non coincidono: si corregge quello sbagliato, e chi cambia lo schema aggiorna il test nella stessa modifica.
  - Si mappano tutte le colonne delle tabelle usate, anche quelle nascoste nell'interfaccia, per non perdere dati scritti dal legacy. L'API non espone le colonne marcate `# hidden`.
  - Colonne `NOT NULL` senza default: in inserimento vanno valorizzate (stringa vuota se il campo è vuoto).
  - Campi multivalore (es. `customer.assignedUser`, `reminders.users`) restano testo con username separati da virgola: usa le property `assigned_users` e `app/models/csv_list.py`, mai split a mano.
  - Relazioni polimorfiche `entityType` + `idEntity` (note, promemoria, allegati, storico) con valori `CUSTOMER`, `CONTACT`, `PROPOSAL`. Non ci sono FK tranne `proposal → customer` e `proposalItems → proposal` (con cascade).
  - Date: usa `LegacyDate` / `LegacyDateTime` (`app/models/types.py`), che leggono le "zero date" (`0000-00-00`) come `None`. Ora locale naive.
  - Password: formato `PASSWORD()` di MySQL/MariaDB (`app/core/security.py`), perché la colonna è VARCHAR(50). È un debito di sicurezza noto (SPEC sez. 12).
  - Il legacy non ha soft delete: le cancellazioni sono fisiche, consentite solo secondo FR-AUTH-03 e sempre registrate nello storico. Note, promemoria e allegati non hanno FK: chi elimina il record padre usa `repositories/related.py` nella stessa transazione. Se l'eliminazione trascina altri record, l'API offre anche un riepilogo per la conferma (es. `deletion-summary`, NFR-16).
- **Tabella `settings`:** solo impostazioni (FR-DATA-08).
- **Migrazioni:** la revisione `0001` è la baseline dello schema legacy (`alembic/legacy_schema.sql`, solo struttura). Sul database di produzione esistente **non si esegue**: si marca con `alembic stamp 0001`. Su un database vuoto (sviluppo, test) crea le tabelle. Nella prima versione è ammessa la sola migrazione `0002` (colonna facoltativa `reminders.notifiedAt`); ogni altra va concordata nella SPEC, solo additiva e compatibile con il legacy. `env.py` esclude le tabelle non modellate, così l'autogenerate non propone mai di cancellarle.
- **Test:** girano su un vero server (in sviluppo il MySQL in Docker sulla porta 3308, database `manage2_test`; in produzione il database è MariaDB 10.11: il codice deve funzionare su entrambi, quindi niente funzioni SQL specifiche di uno solo, come `PASSWORD()`), non su SQLite, per avere lo stesso comportamento della produzione. `conftest.py` ricava l'URL da `TEST_DATABASE_URL` o da `DATABASE_URL` in `.env`, e rifiuta un database che non si chiami `manage2_test`.
- **Autenticazione:** login con username e password sulla tabella `users`, sessione in un cookie HttpOnly/Secure/SameSite=Strict con JWT firmato (contiene id utente e lingua, perché `users` non ha la colonna lingua, e un'impronta della password: cambiarla chiude le sessioni aperte, FR-97). Protezione CSRF sulle richieste che scrivono.
- **Autorizzazione:** dipendenze FastAPI (`Depends(require_permission(...))`) che applicano ruoli, permessi e visibilità per utente assegnato (SPEC sez. 3). Verificare anche l'accesso al singolo record, non solo all'endpoint.
- **Errori:** eccezioni di dominio convertite in risposte HTTP coerenti (`{"detail": ..., "code": ...}`); messaggi traducibili tramite codice.
- **Liste:** paginazione (`page`, `page_size`, default 100), ordinamento e filtri come query parameter tipizzati; risposta `{items, total}`.
- **Email e job:** invio tramite servizio dedicato, configurazione SMTP/PEC dalle impostazioni. I job salvano lo stato (`notified_at`) per non inviare doppioni (SPEC sez. 7). Il job dei promemoria legge la posta dalle variabili d'ambiente, non dalle impostazioni.
- **Configurazione:** tutto da variabili d'ambiente tramite `Settings` (pydantic-settings). Mai segreti nel codice.
- **Test:** database di test isolato per ogni test; un test per ogni `AC-xx` nella cartella `tests/acceptance/`.

## Comandi
```bash
uv sync                               # installa le dipendenze
uv run alembic upgrade head           # DB vuoto: crea lo schema legacy
uv run alembic stamp 0001             # DB esistente di produzione: segna la baseline, non tocca le tabelle
uv run fastapi dev app/main.py        # avvia in sviluppo
uv run python -m app.jobs.reminders --dry-run  # promemoria dovuti, senza inviare né scrivere
uv run pytest                         # test
uv run ruff check . && uv run ruff format --check . && uv run mypy app
```
