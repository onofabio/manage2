# Implementation Plan: Export vCard del contatto

**Branch**: `003-contact-vcard-export` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

Un endpoint in sola lettura genera al volo la vCard 3.0 di un contatto visibile; le due schermate
dei contatti aggiungono un collegamento per scaricarla.

## Technical Context

**Language/Version**: Python 3.12+, TypeScript (Angular)

**Primary Dependencies**: FastAPI, SQLAlchemy, Angular, daisyUI; nessuna nuova

**Storage**: MariaDB 10.11 esistente, sola lettura; nessun file salvato

**Testing**: pytest, Vitest

**Target Platform**: server Linux; browser anche da telefono

**Project Type**: web application

**Performance Goals**: scaricamento immediato (un contatto)

**Constraints**: visibilità decisa dal backend; usabile da 320 px

**Scale/Scope**: un endpoint, un modulo di generazione, due schermate

## Constitution Check

| Principio | Esito |
|---|---|
| I. SPEC fonte di verità | OK a condizione che SPEC FR-32 sia precisata prima del codice (primo task) |
| II. Database legacy | OK: nessuna modifica |
| III. Il backend decide | OK: stesso controllo di visibilità di modifica ed eliminazione; 404 se non visibile |
| IV. Eliminazioni | N/A |
| V. Tracciamento | N/A: nessuna scrittura |
| VI. Test | OK: SPEC non ha un AC per FR-32; si aggiunge AC-32 con test `fr32` |

Ricontrollo dopo il design: invariato.

## Project Structure

```text
specs/003-contact-vcard-export/
├── plan.md, research.md, data-model.md, quickstart.md
└── contracts/contact-vcard.md

backend/
├── app/services/vcard.py              # nuovo: testo e nome del file
├── app/services/contacts.py           # caricamento con visibilità
├── app/api/v1/contacts.py             # GET /{contact_id}/vcard
└── tests/acceptance/test_fr32_contact_vcard.py

frontend/
├── src/app/shared/icon/icon.ts        # icona
├── src/app/features/contacts/contact-list/
├── src/app/features/companies/company-contacts/
└── public/i18n/{it,en}.json

SPEC.md, ROADMAP.md
```

**Structure Decision**: strati esistenti. La colonna delle azioni, oggi presente solo per chi può
modificare o eliminare, diventa sempre presente in entrambe le tabelle.

## Note

- Il branch git non esiste ancora; `CLAUDE.md`, `ROADMAP.md` e le specifiche 003 non sono in
  commit.
