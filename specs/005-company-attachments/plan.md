# Implementation Plan: Allegati dell'azienda

**Branch**: `005-company-attachments` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

## Summary

Scheda *Allegati* dell'azienda: elenco, caricamento, download ed eliminazione (SPEC FR-80). Si usa
la tabella `attachments` esistente, senza migrazioni; i file stanno in `<STORAGE_DIR>/attachments/`
con un nome generato e si servono solo tramite API autorizzata.

## Technical Context

**Language/Version**: Python 3.12+; TypeScript / Angular

**Primary Dependencies**: FastAPI (`UploadFile`, `FileResponse`), SQLAlchemy 2, daisyUI. Nessuna
dipendenza nuova.

**Storage**: tabella `attachments`; file sul disco in `storage_dir/attachments` (in produzione
`/var/lib/manage2/storage`, già scrivibile dal servizio e già nel backup)

**Testing**: pytest su `manage2_test` con `storage_dir` temporanea; Vitest

**Target Platform**: server Linux con Apache e systemd

**Project Type**: applicazione web (backend + frontend)

**Performance Goals**: file di 20 MB caricato e scaricato senza tenerlo tutto in memoria

**Constraints**: 20 MB per file; 320 px; permessi decisi dal backend

**Scale/Scope**: pochi utenti interni, decine di allegati per azienda

## Constitution Check

| Principio | Esito |
|---|---|
| I. SPEC fonte di verità | Prima del codice: precisare FR-80, FR-19, FR-DATA-06, AC nuovi |
| II. Database solo con migrazioni | Nessuna modifica allo schema |
| III. Il backend decide | Visibilità, modifica ed eliminazione verificate su ogni endpoint; file fuori dalla webroot; tipo e dimensione controllati |
| IV. Eliminazioni con conferma | `app-delete-dialog`, con test sull'annullamento |
| V. Tracciabilità | "Added attachment" / "Deleted attachment" sull'azienda |
| VI. Test per ogni AC | `tests/acceptance/test_fr80_attachments.py` |

Nessuna deroga. Ricontrollato dopo il disegno: invariato. La protezione CSRF in uso è il cookie
`SameSite=Strict`, che vale anche per il caricamento; non cambia con questa feature.

## Project Structure

```text
specs/005-company-attachments/   spec.md, plan.md, research.md, data-model.md, quickstart.md,
                                 contracts/api.md
backend/app/
├── api/v1/companies.py          quattro endpoint
├── services/attachments.py      nuovo: regole, file, storico
├── repositories/attachments.py  nuovo: query
├── schemas/attachment.py        nuovo
└── services/company_detail.py   rimozione dei file all'eliminazione dell'azienda
backend/tests/acceptance/test_fr80_attachments.py
frontend/src/app/features/companies/
├── company-attachments/         nuovo componente
├── companies.routes.ts          la scheda smette di essere un segnaposto
├── companies.service.ts         metodi degli allegati
└── company.model.ts
frontend/public/i18n/{it,en}.json
deploy/apache-manage2.conf       limite alla dimensione delle richieste API
docs/INSTALLAZIONE.md
SPEC.md, ROADMAP.md
```

**Structure Decision**: struttura esistente (router → servizio → repository; un componente per
scheda).
