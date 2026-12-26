# Manage 2.0 Constitution

## Core Principles

### I. La SPEC è la fonte di verità

- `SPEC.md` definisce il comportamento del sistema (`FR-xx`, `NFR-xx`, `AC-xx`). I requisiti
  pertinenti MUST essere letti prima di scrivere codice.
- Un comportamento non descritto, o in contrasto con la SPEC, MUST essere scritto nella SPEC (o
  concordato con il product owner) prima del codice.
- Ciò che è marcato [ESCLUSO] o [DA DECIDERE] MUST NOT essere implementato senza una decisione
  esplicita.
- Le specifiche di feature in `specs/` MUST citare gli ID dei requisiti e MUST NOT contraddire
  `SPEC.md`. In caso di conflitto prevale `SPEC.md`.
- Il legacy (`../crm-php`) si consulta in sola lettura: il suo codice MUST NOT essere copiato o
  modificato.

Motivo: è una riscrittura; una sola fonte evita che il vecchio codice o i piani diventino la
specifica di fatto.

### II. Il database legacy non si tocca

- Il nuovo applicativo usa le tabelle esistenti così come sono, e MUST poter lavorare sullo stesso
  database insieme al legacy.
- Le modifiche allo schema MUST essere concordate nella SPEC, additive, compatibili con il legacy
  e fatte solo con Alembic. Nella prima versione è ammessa, oltre alla baseline `0001`, la sola
  migrazione `0002` (colonna facoltativa `reminders.notifiedAt`).
- Sul database di produzione la baseline si marca con `alembic stamp 0001`; `upgrade head` MUST
  NOT essere eseguito per crearla.
- I modelli MUST rispecchiare lo schema (`tests/test_legacy_schema.py` verde): se non coincidono si
  corregge il modello, non il database.
- Il codice MUST funzionare su MariaDB 10.11 (produzione) e sul MySQL di sviluppo, senza funzioni
  SQL specifiche di uno solo.

Motivo: i due applicativi condividono i dati di produzione e non c'è una migrazione dei dati.

### III. Il backend decide

- Permessi, ruoli e visibilità MUST essere verificati lato backend su ogni endpoint e sul singolo
  record; il frontend nasconde soltanto.
- Query solo parametrizzate tramite ORM; input validato con Pydantic; upload controllati e salvati
  fuori dalla webroot; CSRF sulle richieste che scrivono.
- I segreti MUST arrivare solo da variabili d'ambiente. `.env` non si versiona; `.env.example` ha
  valori finti. Le credenziali presenti nel legacy MUST NOT essere copiate, citate o riusate.
- L'API MUST restituire schemi `...Read`, mai modelli SQLAlchemy.

Motivo: i difetti di sicurezza del legacy sono uno dei motivi della riscrittura.

### IV. Eliminazioni sempre con conferma

- Ogni eliminazione di dati salvati, presente o futura, MUST chiedere una conferma esplicita
  (NFR-16). Ogni nuova entità nasce con la sua eliminazione e la sua conferma.
- La conferma MUST dire che cosa si elimina e che cosa sparisce insieme; annullando non cambia
  nulla.
- Il frontend MUST usare `app-delete-dialog`, senza altre finestre di eliminazione né
  `window.confirm`; un test MUST verificare che annullando non parta nessuna richiesta.

Motivo: le eliminazioni sono fisiche e il legacy non ha cancellazione logica.

### V. Ogni modifica è tracciata

- Ogni create, update e delete sulle entità di business MUST scrivere un evento di storico
  (FR-DATA-05).
- Fa eccezione la scrittura di `reminders.notifiedAt` da parte del job dei promemoria: è uno stato
  tecnico, non scrive nello storico e non cambia `lastUpdateDateTime`.
- Messaggi, `entityType` e id MUST seguire le convenzioni descritte nella SPEC, perché il report
  giornaliero le legge.
- Chi elimina un record MUST eliminare nella stessa transazione i record collegati senza FK
  (FR-DATA-06).

Motivo: lo storico è l'audit del sistema e lo schema non garantisce l'integrità da solo.

### VI. Ogni criterio di accettazione ha un test

- Ogni `AC-xx` non escluso MUST avere almeno un test automatico quando la sua funzione è dichiarata
  finita; i test del backend stanno in `tests/acceptance/`.
- Il nome del test MUST citare il requisito (es. `test_fr41_proposal_to_order`).
- I test del backend MUST girare su un vero server (database `manage2_test`), non su SQLite.

Motivo: i criteri di accettazione sono la prova che la riscrittura rispetta la SPEC.

## Vincoli tecnici e di perimetro

- **Stack:** backend Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic; frontend Angular
  (standalone, signals) con daisyUI su Tailwind CSS come unica libreria grafica. API REST
  `/api/v1/...` documentata in OpenAPI; il frontend non accede mai al database.
- **Strati backend:** i router validano e delegano, i servizi hanno la logica, i repository fanno
  le query.
- **Perimetro:** Aziende, Contatti, Note, Promemoria, Preventivi (con ordini e fatture), Allegati
  su azienda, Export CSV, Impostazioni, Utenti. Single-tenant (313 Group). Fuori: integrazioni
  esterne, opportunità, import CSV, libreria Media.
- **Lingua:** codice e commenti in inglese; interfaccia in italiano (default) e inglese;
  documentazione in italiano.
- **Dati:** date in ora locale Europe/Rome senza fuso, mostrate `DD/MM/YYYY [HH:mm]`; importi in
  EUR, `Decimal` nel codice.
- **UI:** utilizzabile da 320 px senza scorrimento orizzontale (NFR-12); colori solo tramite i
  token del tema `manage` (SPEC sez. 10.1).

## Flusso di sviluppo e controlli di qualità

- Prima di dichiarare finito un compito, per ogni parte toccata MUST essere verdi:
  - backend: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`,
    `uv run mypy app`;
  - frontend: `npm test`, `npm run lint`, `npm run build`.
- Commit piccoli e mirati in stile Conventional Commits; commit e PR citano gli ID dei requisiti.
- Il "Constitution Check" di ogni piano MUST verificare i principi I–VI; una deroga va motivata nel
  piano e approvata dal product owner.

## Governance

- Questa costituzione fissa le regole vincolanti di sviluppo. Il comportamento funzionale resta in
  `SPEC.md`; i dettagli operativi nei file `CLAUDE.md`.
- Una modifica ai principi richiede l'approvazione del product owner e l'allineamento, nella stessa
  modifica, dei `CLAUDE.md` che ne dipendono.
- Versionamento semantico: MAJOR se un principio viene rimosso o ridefinito in modo incompatibile;
  MINOR se si aggiunge o amplia un principio o una sezione; PATCH per chiarimenti e refusi.
- Ogni revisione di codice e ogni piano MUST verificare il rispetto della costituzione.

**Version**: 1.1.0 | **Ratified**: 2026-12-26 | **Last Amended**: 2026-12-26
