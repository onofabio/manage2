# Tasks: Allegati dell'azienda

**Input**: `specs/005-company-attachments/` — [plan.md](plan.md), [spec.md](spec.md),
[research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md),
[quickstart.md](quickstart.md)

I test sono richiesti (costituzione, principio VI).

## Phase 1: Setup

- [X] T001 In `SPEC.md` (nuova versione 0.31): precisare FR-80, la nota v0.21 di FR-19 (i file ora
      si eliminano) e FR-DATA-06; aggiungere AC-80 (caricamento, download, permessi), AC-80b
      (eliminazione con conferma) e AC-80c (eliminazione dell'azienda), secondo spec.md

## Phase 2: Foundational

- [X] T002 [P] Schema `AttachmentItem` (contracts/api.md) in `backend/app/schemas/attachment.py`
- [X] T003 [P] Query (elenco per azienda, singolo allegato, uso di un nome di file, nomi dei file
      di un'azienda con contatti e preventivi) in `backend/app/repositories/attachments.py`

## Phase 3: User Story 1 - Caricare e scaricare (P1) 🎯 MVP

**Goal**: caricare file su un'azienda, vederli in elenco e riscaricarli identici.

**Independent Test**: carico, elenco e scarico: i byte coincidono.

- [X] T004 [US1] Test in `backend/tests/acceptance/test_fr80_attachments.py` con `storage_dir`
      temporanea: elenco e ordine, download identico con le intestazioni di contracts/api.md,
      403/404/401, `empty_file`, `file_too_big` (il limite e il limite+1), `type_not_allowed`,
      nome con percorso o troppo lungo, file mancante, storico, contatore; devono fallire
- [X] T005 [US1] In `backend/app/services/attachments.py`: nome ripulito, salvataggio a blocchi,
      elenco, download, storico (research.md). Campi: data-model.md `Attachment.user`,
      `Attachment.id_entity`, `Attachment.entity_type`, `Attachment.file_name`, `Attachment.path`,
      `Attachment.insert_datetime`, `Attachment.last_update_datetime`
- [X] T006 [US1] Endpoint GET, POST e GET `/{id}/file` in `backend/app/api/v1/companies.py`
- [X] T007 [US1] Tipo `CompanyAttachment` in
      `frontend/src/app/features/companies/company.model.ts` e metodi `attachments`,
      `addAttachment`, `attachmentUrl` in `companies.service.ts`
- [X] T008 [US1] Componente `frontend/src/app/features/companies/company-attachments/` con test:
      elenco, caricamento di più file in sequenza, errori per file (anche 413), controllo della
      dimensione prima dell'invio, "File non disponibile", sola lettura, contatore
- [X] T009 [US1] Scheda in `companies.routes.ts`; se non restano segnaposto, togliere
      `company-related/`; testi in `frontend/public/i18n/{it,en}.json`

## Phase 4: User Story 2 - Eliminare un allegato (P2)

**Goal**: eliminare con conferma voce e file.

**Independent Test**: confermando spariscono; annullando non parte nessuna richiesta.

- [X] T010 [US2] Test in `test_fr80_attachments.py`: eliminazione, "solo admin", allegato di
      un'altra azienda, file condiviso da due righe, file già mancante, storico
- [X] T011 [US2] Eliminazione in `services/attachments.py` (prima la riga, poi il file) e endpoint
      DELETE in `api/v1/companies.py`
- [X] T012 [US2] `deleteAttachment` in `companies.service.ts`; cestino con `can_delete` e
      `app-delete-dialog` nel componente, con test sull'annullamento

## Phase 5: User Story 3 - Gli allegati seguono l'azienda (P3)

**Goal**: nessun file orfano dopo l'eliminazione dell'azienda.

**Independent Test**: eliminata l'azienda, la cartella non contiene i suoi file.

- [X] T013 [US3] Test in `test_fr80_attachments.py`: conteggio nel riepilogo, file rimossi, file
      di altre aziende intatti
- [X] T014 [US3] In `backend/app/services/company_detail.py` raccogliere i nomi prima di
      cancellare le righe e togliere i file dopo il commit

## Phase 6: Polish

- [X] T015 [P] `LimitRequestBody 22020096` su `/api` in `deploy/apache-manage2.conf`; sezione
      "Allegati" in `docs/INSTALLAZIONE.md` (passo a mano, backup, file del vecchio CRM)
- [X] T016 [P] `ROADMAP.md`: FR-80 tra le Fatte, tolta da "Da sviluppare"
- [X] T017 Controlli completi backend e frontend
- [ ] T018 Prova a mano di `quickstart.md`, compresi 320 px e limite di Apache (product owner)

## Dependencies & Execution Order

T001 → T002, T003 → US1 → US2 → US3 → Polish. US2 e US3 usano il servizio creato in US1. In
ogni fase il test viene prima del codice.

**In parallelo**: T002 e T003; T015 e T016. Dentro le storie i file sono condivisi: in sequenza.

## Implementation Strategy

Prima US1 e verifica; poi US2 e US3. Si rilascia con tutte e tre: senza eliminazione la funzione
non rispetta FR-80 e, senza US3, resterebbero file orfani.
