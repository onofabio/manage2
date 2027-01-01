# Implementation Plan: Export delle aziende in CSV o Excel

**Branch**: `006-company-export` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

## Summary

Dall'elenco aziende una finestra fa scegliere formato e campi; il backend riceve gli stessi filtri
e ordinamento dell'elenco, senza paginazione, e restituisce il file. Nessuna modifica al database.

## Technical Context

**Language/Version**: Python 3.12+; TypeScript / Angular

**Primary Dependencies**: FastAPI, SQLAlchemy 2, daisyUI. Nuova: `openpyxl` (per `.xlsx`), con
`types-openpyxl` tra le dipendenze di sviluppo

**Storage**: solo lettura, più un evento di storico

**Testing**: pytest (i file si rileggono con `csv` e `openpyxl`); Vitest

**Target Platform**: server Linux con Apache

**Project Type**: applicazione web

**Performance Goals**: 5.000 aziende in meno di 10 secondi

**Constraints**: permesso EXPORT_CSV e visibilità decisi dal backend; 320 px

**Scale/Scope**: qualche migliaio di aziende al massimo

## Constitution Check

| Principio | Esito |
|---|---|
| I. SPEC fonte di verità | Prima del codice: riscrivere FR-21 e aggiungere AC-21 |
| II. Database | Nessuna migrazione |
| III. Il backend decide | Permesso e visibilità sull'endpoint; campi e ordinamento da elenchi chiusi; schema Pydantic |
| IV. Eliminazioni | Nessuna |
| V. Tracciabilità | Evento di storico per ogni export (richiesto dalla spec, oltre il principio) |
| VI. Test per ogni AC | `tests/acceptance/test_fr21_company_export.py` |

Nessuna deroga; invariato dopo il disegno.

## Project Structure

```text
backend/app/
├── api/v1/companies.py            POST /companies/export
├── schemas/company_export.py      nuovo: richiesta, elenco dei campi
├── services/company_export.py     nuovo: permesso, righe, storico
├── services/export_files.py       nuovo: scrittura CSV e XLSX
├── services/company_export_text.py nuovo: intestazioni ed etichette it/en
└── repositories/companies.py      la query dell'elenco diventa riusabile senza pagine
backend/tests/acceptance/test_fr21_company_export.py
frontend/src/app/features/companies/
├── company-export/                nuovo: finestra, campi, scelta ricordata
├── company-list/                  pulsante "Esporta"
└── companies.service.ts
frontend/public/i18n/{it,en}.json
SPEC.md, ROADMAP.md
```

**Structure Decision**: struttura esistente.
