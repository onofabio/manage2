# Tasks: Export delle aziende in CSV o Excel

**Input**: `specs/006-company-export/` — [plan.md](plan.md), [spec.md](spec.md),
[research.md](research.md), [data-model.md](data-model.md), [contracts/api.md](contracts/api.md),
[quickstart.md](quickstart.md)

I test sono richiesti (costituzione, principio VI). Le storie sono in ordine di priorità: US1 e
US4 (P1), poi US2 e US3 (P2).

## Phase 1: Setup

- [X] T001 In `SPEC.md` (nuova versione 0.32): riscrivere FR-21 secondo spec.md e aggiungere AC-21,
      AC-21b (campi), AC-21c (file) e AC-21d (permesso e storico)
- [X] T002 [P] Aggiungere `openpyxl` e, per lo sviluppo, `types-openpyxl` in
      `backend/pyproject.toml` e `backend/uv.lock`

## Phase 2: Foundational

- [X] T003 In `backend/app/repositories/companies.py` rendere riusabile senza paginazione la query
      dell'elenco, con le stesse condizioni, visibilità e ordinamento
- [X] T004 Richiesta ed elenco chiuso dei campi (data-model.md "Campi esportabili" e "Regole") in
      `backend/app/schemas/company_export.py`

## Phase 3: User Story 1 - Esportare ciò che si sta guardando (P1) 🎯 MVP

**Goal**: un CSV con tutte le aziende filtrate, senza paginazione.

**Independent Test**: con più di una pagina di risultati le righe sono quante il conteggio.

- [X] T005 [US1] Test in `backend/tests/acceptance/test_fr21_company_export.py`: oltre una pagina,
      ogni filtro e ricerca, ordinamento, visibilità, elenco vuoto, campi predefiniti; devono
      fallire
- [X] T006 [US1] `backend/app/services/company_export.py` (righe e valori) e scrittura CSV in
      `backend/app/services/export_files.py`
- [X] T007 [US1] Endpoint `POST /companies/export` (contracts/api.md) in
      `backend/app/api/v1/companies.py`

## Phase 4: User Story 4 - Solo chi è autorizzato (P1)

**Goal**: permesso obbligatorio ed export tracciato.

**Independent Test**: senza permesso 403 e nessun evento; con permesso un evento.

- [X] T008 [US4] Test in `test_fr21_company_export.py`: 401, 403, amministratore, storico
- [X] T009 [US4] Permesso EXPORT_CSV ed evento di storico in `services/company_export.py`

## Phase 5: User Story 2 - Scegliere i campi (P2)

**Goal**: scegliere i campi, con i predefiniti dell'elenco e la scelta ricordata.

**Independent Test**: le colonne del file sono quelle selezionate.

- [X] T010 [US2] Test in `test_fr21_company_export.py`: ogni campo, ordine delle colonne, opt-out
      aggiunto, nessun campo, campo sconosciuto
- [X] T011 [US2] Valori di tutti i campi, referrer e opt-out in `services/company_export.py`
- [X] T012 [US2] `exportCompanies` in `frontend/src/app/features/companies/companies.service.ts`
- [X] T013 [US2] Componente `frontend/src/app/features/companies/company-export/` con test: campi
      predefiniti, "Seleziona tutti", "Predefiniti", scelta ricordata, filtri inviati senza
      paginazione, salvataggio del file, errore, attesa
- [X] T014 [US2] Pulsante "Esporta" in `company-list/` solo con il permesso, con test; testi in
      `frontend/public/i18n/{it,en}.json`

## Phase 6: User Story 3 - Usare il file (P2)

**Goal**: i due formati si aprono puliti, senza formule.

**Independent Test**: si rileggono i file e i valori coincidono.

- [X] T015 [US3] Test in `test_fr21_company_export.py`: accenti, `;`, virgolette, a capo, testi
      che iniziano con `= + - @`, zeri iniziali, tipi delle celle, lingua inglese
- [X] T016 [US3] XLSX e protezioni (research.md "Formule e caratteri") in
      `services/export_files.py`; intestazioni ed etichette in
      `backend/app/services/company_export_text.py`

## Phase 7: Polish

- [X] T017 [P] `ROADMAP.md`: FR-21 tra le Fatte; in "Da sviluppare" resta l'export dei contatti
- [X] T018 Controlli completi backend e frontend; misura del tempo con 5.000 aziende (SC-002)
- [ ] T019 Prova a mano di `quickstart.md` con Excel in italiano e a 320 px (product owner)

## Dependencies & Execution Order

T001, T002 → T003, T004 → US1 → US4 → US2 → US3 → Polish. US4, US2 e US3 completano il servizio
creato in US1. In ogni storia il test viene prima del codice.

**In parallelo**: T001 e T002; il frontend (T012–T014) rispetto a US3.

## Implementation Strategy

Prima US1 e US4: l'export non va rilasciato senza il controllo del permesso. Poi campi e finestra,
infine Excel e le protezioni. Si rilascia con tutte le storie.
