---
description: "Task list: report giornaliero delle attività"
---

# Tasks: Report giornaliero delle attività

**Input**: documenti di `specs/002-daily-activity-report/`

**Tests**: obbligatori (costituzione VI). Si scrivono prima del codice e devono fallire.

**Vincoli**: nessuna modifica allo schema, il job non scrive nel database, nessun endpoint nuovo.

## Phase 1: Setup

- [X] T001 Verificare il branch di partenza: fare commit delle modifiche in sospeso (compresi `deploy/update.sh` e `deploy/update-server.sh`) dopo conferma del product owner, poi creare `002-daily-activity-report` da un `main` che le contiene
- [X] T002 Aggiornare `SPEC.md`: sez. 5.10 (SPEC FR-100), sez. 7 e sez. 10 (un avvio al giorno alle 19:00, nessuno stato persistito, nessun recupero), nota di SPEC FR-96b, riga di versione, secondo `specs/002-daily-activity-report/spec.md`

## Phase 2: Foundational

- [X] T003 [P] Aggiungere `daily_report_enabled` (default `false`) in `backend/app/core/config.py` e `DAILY_REPORT_ENABLED=false` con commento in `backend/.env.example`
- [X] T004 [P] Aggiungere in `backend/tests/jobs/daily_report_helpers.py` la configurazione di prova e la creazione di eventi di storico, note, promemoria, contatti e preventivi (riusando `backend/tests/factories.py`)

**Checkpoint**: le storie possono partire.

## Phase 3: User Story 1 - Riepilogo della giornata (P1) 🎯 MVP

**Goal**: l'email con le attività di oggi per utente, con riferimenti leggibili.

**Independent Test**: eventi di due utenti, esecuzione del job, controllo del testo inviato a un destinatario.

### Tests

- [X] T005 [P] [US1] `test_fr100_daily_report_lists_activities_by_user` e `test_fr100_no_activities_today` (AC-100) in `backend/tests/acceptance/test_fr100_daily_report.py`
- [X] T006 [P] [US1] Test del testo in `backend/tests/jobs/test_daily_report.py`: ogni riga delle tabelle di `data-model.md` (`history.idEntity`, `history.entityType`), record mancante, utente eliminato, ordine alfabetico senza distinzione di maiuscole, solo eventi da oggi 00:00 a ora, a capo nei valori, nessuna scrittura nel database

### Implementation

- [X] T007 [US1] Query in sola lettura in `backend/app/repositories/daily_report.py`: eventi di `history` del periodo ordinati per data e id, e record collegati, secondo `data-model.md` `history.historyDateTime` e `history.idEntity`
- [X] T008 [US1] Composizione del testo in `backend/app/services/daily_report.py` secondo `data-model.md` (`history.idEntity`, `history.entityType`, `history.user`) e il formato di `contracts/daily-report-job.md`; `user` vuoto si riporta come `manage`; un evento che dà errore non ferma gli altri
- [X] T009 [US1] Messaggio di solo testo con oggetto `Activities daily report` in `backend/app/services/mail.py`, mittente `REMINDER_FROM_*`
- [X] T010 [US1] Invio in `backend/app/services/daily_report.py` (un messaggio per destinatario sulla stessa connessione, destinatari da `data-model.md` `settings.DAILY_REPORT_RECIPIENTS`) e riga di comando in `backend/app/jobs/daily_report.py`

**Checkpoint**: il report arriva a chi è nelle Impostazioni.

## Phase 4: User Story 2 - Scegliere chi lo riceve (P2)

**Goal**: i destinatari delle Impostazioni hanno effetto, con errori chiari.

**Independent Test**: cambiare i destinatari e controllare chi riceve; lista vuota.

### Tests

- [X] T011 [US2] In `backend/tests/jobs/test_daily_report.py`: due destinatari, lista vuota (uscita 2), indirizzo non valido o rifiutato (gli altri ricevono, uscita 1), server irraggiungibile (uscita 1), log senza password, indirizzi e testo
- [X] T012 [P] [US2] In `frontend/src/app/features/settings/general-settings/general-settings.spec.ts` (o nel file di test esistente della pagina) verificare che il testo di aiuto `report_hint` sia mostrato

### Implementation

- [X] T013 [US2] Gestione di destinatari mancanti o falliti, codici di uscita e log in `backend/app/services/daily_report.py` secondo `contracts/daily-report-job.md`
- [X] T014 [P] [US2] Riscrivere `settings.report_hint` in `frontend/public/i18n/it.json` e `frontend/public/i18n/en.json`: il report va a questi indirizzi quando il suo job è attivato sul server; finché non lo è, lo invia il vecchio CRM ai propri

## Phase 5: User Story 3 - Passare dal vecchio al nuovo (P3)

**Goal**: provare senza inviare, attivare un solo avvio al giorno, poter tornare indietro.

**Independent Test**: `--dry-run` non invia; da disabilitato non parte nulla; il timer ha un solo orario.

### Tests

- [X] T015 [US3] In `backend/tests/jobs/test_daily_report.py`: `--dry-run` stampa destinatari, oggetto e testo senza connettersi, anche da disabilitato; disabilitato o configurazione mancante escono con 2 senza inviare

### Implementation

- [X] T016 [US3] `--dry-run`, controllo di abilitazione e configurazione (senza stampare segreti) in `backend/app/jobs/daily_report.py` secondo `contracts/daily-report-job.md`
- [X] T017 [P] [US3] Creare `deploy/manage2-daily-report.service` (come `deploy/manage2-reminders.service`) e `deploy/manage2-daily-report.timer` con `OnCalendar=*-*-* 19:00:00 Europe/Rome`, senza `Persistent`
- [X] T018 [US3] In `deploy/update-server.sh` fermare il nuovo timer durante l'aggiornamento e riattivarlo solo se era attivo, anche in caso di ripristino
- [X] T019 [US3] Aggiornare `docs/INSTALLAZIONE.md` (sezione *Report giornaliero* e tabella dei job) secondo `quickstart.md`: prova, attivazione, spegnimento del solo `cron/dailyReport.inc.php`, rilancio a mano, ritorno indietro

## Phase 6: Polish

- [X] T020 Controlli completi: in `backend/` `uv run pytest`, `ruff check`, `ruff format --check`, `mypy app`; in `frontend/` `npm test`, `npm run lint`, `npm run build`
- [X] T021 Eseguire `specs/002-daily-activity-report/quickstart.md` in locale con `--dry-run`; la prova sul server resta al product owner

## Dependencies & Execution Order

- Setup → Foundational → US1 → US2 → US3 → Polish.
- US2 e il comando di US3 dipendono dal job di US1. T012, T014 e T017 sono indipendenti.
- In ogni storia: test, query, servizio, comando.

## Parallel Opportunities

- T003 e T004.
- US1: T005 e T006.
- US2: T012 e T014, insieme ai task del backend.
- US3: T017, insieme a T016.

## Implementation Strategy

MVP: Setup, Foundational e US1, da provare in locale. **Non va attivato sul server prima di US3**,
che porta il controllo di abilitazione, la prova senza invio e il timer. Poi US2, US3 e i
controlli finali.
