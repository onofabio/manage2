# CLAUDE.md — Manage 2.0

Riscrittura da zero del CRM interno di 313 Group. Il vecchio applicativo PHP è in `../crm-php`.

## Approccio: Spec-Driven Development
- **`SPEC.md` è la fonte di verità.** Prima di scrivere codice, leggi i requisiti che riguardano il compito (ID `FR-xx`, `NFR-xx`, `AC-xx`).
- Se un compito richiede un comportamento non descritto nella SPEC, o in contrasto con essa, **aggiorna prima la SPEC** (o chiedi), poi il codice.
- Non implementare nulla marcato **[ESCLUSO]** o **[DA DECIDERE]** senza una decisione esplicita.
- **Roadmap:** ogni specifica sviluppata (con o senza Spec Kit) si aggiunge a `ROADMAP.md` come **Fatta**, nella stessa modifica, senza bisogno che venga chiesto; se era tra quelle da sviluppare, si toglie da lì. Una specifica scritta ma non ancora sviluppata non è Fatta.
- Cita gli ID dei requisiti nei messaggi di commit, nelle PR e nei nomi dei test (es. `test_fr41_proposal_to_order`).
- Ogni criterio di accettazione (`AC-xx`) deve avere almeno un test automatico.

## Perimetro
- Moduli: Aziende, Contatti, Note, Promemoria, Preventivi (con ordini e fatture), Allegati su azienda, Export CSV, Impostazioni, Utenti.
- Fuori perimetro: integrazioni esterne, opportunità, import CSV, libreria Media.
- Single-tenant: solo 313 Group.

## Struttura del repository
```
manage-2.0/
├── SPEC.md          # specifica funzionale (fonte di verità)
├── CLAUDE.md        # questo file: regole comuni
├── ROADMAP.md       # specifiche sviluppate e da sviluppare
├── backend/         # FastAPI + Pydantic + SQLAlchemy + Alembic → vedi backend/CLAUDE.md
└── frontend/        # Angular + daisyUI → vedi frontend/CLAUDE.md
```
Database: **MariaDB 10.11**, con i dati di produzione nati nel legacy. Il vecchio CRM è disattivato (SPEC v0.28): **lo schema si può modificare**, concordandolo nella SPEC, solo con migrazioni Alembic e conservando i dati esistenti.
La tabella `settings` si usa **solo per le impostazioni** (FR-DATA-08): niente stati dei job o altri dati tecnici.
Il backend espone un'API REST (`/api/v1/...`) documentata in OpenAPI. Il frontend la consuma e non accede mai direttamente al database.

## Il codice legacy (`../crm-php`)
- Usalo **solo in lettura**, come riferimento per capire un comportamento. Non modificarlo.
- Non copiare codice PHP. Riscrivi a partire dalla SPEC.
- `../crm-php/config/` e alcune classi contengono **credenziali in chiaro**: non copiarle, non citarle e non riusarle mai.

## Regole comuni
- **Lingua:** codice, nomi di variabili e commenti in inglese; testi dell'interfaccia tradotti in italiano (default) e inglese; documentazione in italiano.
- **Segreti:** solo da variabili d'ambiente (`.env` non versionato, `.env.example` versionato con valori finti).
- **Sicurezza** (SPEC sez. 8): query solo parametrizzate tramite ORM, permessi verificati lato backend su ogni endpoint (il frontend nasconde, il backend decide), validazione dell'input con Pydantic, upload controllati.
- **Eliminazioni sempre con conferma (NFR-16):** nessuna funzione di eliminazione, presente o futura, procede senza una richiesta di conferma esplicita. Ogni nuova entità nasce con la sua eliminazione e la conferma, senza bisogno che venga chiesto. La conferma dice che cosa si elimina e che cosa sparisce insieme. Nel frontend si usa sempre `app-delete-dialog`; un test verifica che annullando non parta nessuna richiesta.
- **Date:** come nel legacy, ora locale Europe/Rome senza fuso (naive) nel database; mostrate con formato `DD/MM/YYYY [HH:mm]`.
- **Valuta:** EUR. Nel codice gli importi sono `Decimal` (le colonne legacy sono FLOAT(10,2): convertire in lettura e scrittura).
- **Audit:** ogni create, update e delete sulle entità di business scrive un evento di storico (FR-DATA-05).
- **Commit:** piccoli e mirati, in stile Conventional Commits (`feat(proposals): ... [FR-41]`).
- Prima di dichiarare finito un compito: test, lint e type-check verdi sia nel backend sia nel frontend, se toccati.
