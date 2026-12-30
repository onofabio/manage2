---
description: "Task list: export vCard del contatto"
---

# Tasks: Export vCard del contatto

**Input**: documenti di `specs/003-contact-vcard-export/`

**Tests**: obbligatori (costituzione VI). Si scrivono prima del codice e devono fallire.

**Vincoli**: sola lettura, nessuna modifica allo schema, nessun file salvato, nessuna libreria
nuova.

## Phase 1: Setup

- [X] T001 Creare il branch `003-contact-vcard-export` da `main`; le modifiche in sospeso (`CLAUDE.md`, `ROADMAP.md`, `specs/003-contact-vcard-export/`) lo seguono, senza commit se il product owner non lo chiede
- [X] T002 Precisare SPEC FR-32 e aggiungere AC-32 in `SPEC.md`, con la riga di versione, secondo `specs/003-contact-vcard-export/spec.md`

## Phase 2: Foundational

Nessun task: endpoint, visibilità e schermate esistono già.

## Phase 3: User Story 1 - Salvare un contatto in rubrica (P1) 🎯 MVP

**Goal**: scaricare dalla pagina Contatti la vCard di un contatto visibile.

**Independent Test**: scaricare la vCard di un contatto compilato e importarla in una rubrica.

### Tests

- [X] T003 [P] [US1] In `backend/tests/acceptance/test_fr32_contact_vcard.py`, test `fr32` secondo `contracts/contact-vcard.md` e `data-model.md`: ogni proprietà, valori vuoti o `-`, contatto senza nome e senza azienda, escape e nessuna proprietà iniettata da un a capo, piegatura a 75 byte con accenti, nome del file, intestazioni, 200 in sola lettura, 404 non visibile, 401 senza sessione, nessuna scrittura
- [X] T004 [P] [US1] In `frontend/src/app/features/contacts/contact-list/contact-list.spec.ts`: il collegamento c'è su ogni riga, anche in sola lettura, punta all'endpoint e il clic non apre la finestra di modifica

### Implementation

- [X] T005 [US1] Generare testo e nome del file in `backend/app/services/vcard.py`, secondo `data-model.md` `contacts.lastName`, `contacts.firstName`, `contacts.title`, `contacts.role`, `contacts.email`, `contacts.email2`, `contacts.phone`, `contacts.mobile`, `contacts.officePhone`, `contacts.officePhone2`, `contacts.website`, `contacts.note`, `customer.company`
- [X] T006 [US1] Aggiungere in `backend/app/services/contacts.py` la funzione che carica il contatto con il controllo di visibilità già usato (`_load`) e in `backend/app/api/v1/contacts.py` `GET /{contact_id}/vcard` secondo `contracts/contact-vcard.md`
- [X] T007 [P] [US1] Aggiungere l'icona in `frontend/src/app/shared/icon/icon.ts` e il testo "Scarica vCard" in `frontend/public/i18n/it.json` e `frontend/public/i18n/en.json`
- [X] T008 [US1] In `frontend/src/app/features/contacts/contact-list/contact-list.html` e `contact-list.ts`: collegamento di scaricamento in ogni riga e colonna delle azioni sempre presente

**Checkpoint**: la vCard si scarica dalla pagina Contatti.

## Phase 4: User Story 2 - Dalla scheda dell'azienda (P2)

**Goal**: la stessa azione nella scheda *Contatti* dell'azienda.

**Independent Test**: scaricare la vCard dalla scheda di un'azienda, anche a 320 px.

### Tests

- [X] T009 [US2] In `frontend/src/app/features/companies/company-contacts/company-contacts.spec.ts`: il collegamento c'è anche senza diritto di modifica o eliminazione, punta allo stesso endpoint e il clic non apre la finestra

### Implementation

- [X] T010 [US2] In `frontend/src/app/features/companies/company-contacts/company-contacts.html` e `company-contacts.ts`: collegamento in ogni riga e colonna delle azioni sempre presente

## Phase 5: Polish

- [X] T011 Controlli completi: in `backend/` `uv run pytest`, `ruff check`, `ruff format --check`, `mypy app`; in `frontend/` `npm test`, `npm run lint`, `npm run build`
- [X] T012 Aggiornare `ROADMAP.md`: FR-32 tra le Fatte, con la versione di `SPEC.md`, e tolta da quelle da sviluppare
- [ ] T013 Seguire `specs/003-contact-vcard-export/quickstart.md`: larghezza 320 px e, a cura del product owner, importazione in Contatti di Apple e Google Contatti

## Dependencies & Execution Order

- Setup → US1 → US2 → Polish. US2 usa l'endpoint, l'icona e il testo di US1.
- In US1: T003 prima di T005 e T006; T004 prima di T008; T007 prima di T008.

## Parallel Opportunities

- T003 e T004.
- T007 insieme a T005 e T006.

## Implementation Strategy

MVP: Setup e US1, già utilizzabile da sola. Poi US2 e i controlli finali.
