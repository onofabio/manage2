# Tasks: Invio automatico dei promemoria

**Input**: documenti di `specs/001-send-reminders/`

**Tests**: inclusi (costituzione, principio VI). Si scrivono prima del codice e devono fallire.

Regole di dovuto, campo e passaggi: [data-model.md](./data-model.md). Comando, variabili, log
ed email: [contracts/reminders-job.md](./contracts/reminders-job.md). Prima di dichiarare finito:
`uv run pytest`, `ruff check`, `ruff format --check` e `mypy app` verdi in `backend/`.

## Phase 1: Setup (documenti e regole)

- [X] T001 Aggiornare `SPEC.md`: sez. 4 (campo `notifiedAt` di Reminder), FR-63, sez. 7, v0.6, MIG-01 e MIG-06, secondo `specs/001-send-reminders/spec.md`
- [X] T002 [P] Aggiornare la regola sulle migrazioni in `CLAUDE.md` e `backend/CLAUDE.md` (già fatto con l'emendamento 1.1.0: solo verificare)

## Phase 2: Foundational (blocca tutte le storie)

- [X] T003 Creare la migrazione `0002` (con `downgrade`) in `backend/alembic/versions/20261226_0002_reminder_notified_at.py`: `data-model.md` `Reminder.notifiedAt`
- [X] T004 Aggiungere `Reminder.notified_at` in `backend/app/models/activity.py` secondo `data-model.md` `Reminder.notifiedAt`; `backend/tests/test_legacy_schema.py` verde
- [X] T005 [P] Aggiungere in `backend/app/core/config.py` le variabili di `contracts/reminders-job.md` (password come `SecretStr`) e in `backend/.env.example` valori finti
- [X] T006 [P] Creare in `backend/tests/conftest.py` la fixture del server di posta finto e in `backend/tests/factories.py` le factory di promemoria e destinatari

## Phase 3: User Story 1 - Ricevere il promemoria al momento giusto (P1) 🎯 MVP

**Goal**: un'email per assegnato al momento previsto.
**Independent Test**: promemoria dovuto con due assegnati: due email, e nessuna alla seconda esecuzione.

- [X] T007 [P] [US1] Scrivere i test degli scenari US1 (AC-62/63, notifica) in `backend/tests/acceptance/test_fr63_reminder_notifications.py`
- [X] T008 [P] [US1] Scrivere i test di dovuto, destinatari non validi, entità mancante e claim concorrente in `backend/tests/jobs/test_reminders.py`
- [X] T009 [P] [US1] Scrivere in `backend/tests/jobs/test_reminder_email.py` i test di contenuto (entità, tipo, testo, scadenza `DD/MM/YYYY HH:mm`), escape dell'HTML, oggetto su una sola riga e assenza nel log di password e testo del promemoria (FR-006, FR-011)
- [X] T010 [P] [US1] Creare in `backend/app/repositories/reminder_notifications.py` la query dei candidati, le letture di entità e utenti e l'`UPDATE` condizionato di `data-model.md` `Reminder.notifiedAt`, senza toccare `lastUpdateDateTime`
- [X] T011 [P] [US1] Creare l'email in `backend/app/templates/reminder.html` e connessione e composizione in `backend/app/services/mail.py`
- [X] T012 [US1] Implementare in `backend/app/services/reminder_notifications.py` le regole di dovuto 1, 2 e 3, i destinatari e l'invio con claim (dipende da T010, T011)
- [X] T013 [US1] Creare il comando in `backend/app/jobs/reminders.py`: controlli di `REMINDERS_ENABLED`, `REMINDERS_START_AT` e mittente, log e codici di uscita (dipende da T012)

**Checkpoint**: invio funzionante nei test; non ancora da attivare in produzione.

## Phase 4: User Story 2 - Non perdere notifiche dopo un guasto (P2)

**Goal**: ritentare per 24 ore senza doppioni né arretrati.
**Independent Test**: posta finta irraggiungibile, poi ripristinata: una sola email.

- [X] T014 [US2] Aggiungere in `backend/tests/jobs/test_reminders.py` i test di posta irraggiungibile, tutti falliti, riuscita parziale, limite di 24 ore, salvataggio in ritardo, attivazione e ora legale
- [X] T015 [US2] Implementare in `backend/app/services/reminder_notifications.py` le regole di dovuto 4 e 5, il ripristino di `data-model.md` `Reminder.notifiedAt` se falliscono tutti e la voce `abandoned`
- [X] T016 [US2] Gestire in `backend/app/jobs/reminders.py` la connessione alla posta prima del claim e l'errore su un singolo promemoria senza fermare gli altri

## Phase 5: User Story 3 - Provare senza scrivere a nessuno (P3)

**Goal**: vedere che cosa partirebbe.
**Independent Test**: la prova elenca il promemoria; nessuna email e campo vuoto.

- [X] T017 [US3] Aggiungere in `backend/tests/jobs/test_reminders.py` i test di `--dry-run`: nessuna connessione, nessuna scrittura, funziona senza `REMINDERS_ENABLED` e `REMINDERS_START_AT`
- [X] T018 [US3] Aggiungere `--dry-run` in `backend/app/jobs/reminders.py` e `backend/app/services/reminder_notifications.py`

## Phase 6: Polish e rilascio

- [X] T019 [P] Creare `deploy/manage2-reminders.service` e `deploy/manage2-reminders.timer`
- [X] T020 [P] Aggiornare `docs/INSTALLAZIONE.md`: migrazione prima del backend, variabili, spegnimento del job legacy, ritorno indietro
- [X] T021 [P] Aggiornare la nota sulle operazioni pianificate in `README.md`
- [ ] T022 Eseguire le verifiche di `specs/001-send-reminders/quickstart.md` fino alla prova `--dry-run`, più `uv run ruff check .`, `ruff format --check .` e `mypy app` in `backend/`

L'attivazione in produzione (quickstart.md) **non è un compito**: si fa solo con il via del product owner.

## Dependencies & Execution Order

- Phase 1 → Phase 2 → US1 → US2 → US3 → Polish.
- US2 e US3 estendono i file di US1: vanno dopo, una alla volta.
- In parallelo: T005 e T006; T007-T011; T019-T021.

## Parallel Example: User Story 1

T007, T008, T009, T010 e T011 toccano file diversi; poi T012 e T013 in sequenza.

## Implementation Strategy

L'MVP per lo sviluppo è Phase 1-3. Per la produzione servono anche US2, US3 e la Phase 6:
senza ritentativi un guasto della posta fa perdere notifiche, e senza prova non si controlla
l'elenco prima di attivare.
