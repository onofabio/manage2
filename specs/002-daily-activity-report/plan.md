# Implementation Plan: Report giornaliero delle attività

**Branch**: `002-daily-activity-report` | **Date**: 2026-12-30 | **Spec**: [spec.md](./spec.md)

## Summary

Un job da riga di comando, gemello di quello dei promemoria, legge lo storico di oggi, compone il
testo nel formato del vecchio CRM e lo invia ai destinatari delle Impostazioni. Un timer systemd
lo lancia una volta al giorno alle 19:00; il job non scrive nel database.

## Technical Context

**Language/Version**: Python 3.12+ (backend); nel frontend solo due testi

**Primary Dependencies**: SQLAlchemy 2.x, pydantic-settings, `smtplib` tramite `app/services/mail.py`; nessuna nuova

**Storage**: MariaDB 10.11 esistente, senza modifiche allo schema

**Testing**: pytest su server vero, `FakeMailServer` di `tests/conftest.py`

**Target Platform**: server Linux con systemd

**Project Type**: web application; qui solo un job schedulato

**Performance Goals**: email entro le 19:05

**Constraints**: un avvio al giorno; nessuna scrittura nel database; log senza password, indirizzi o testo

**Scale/Scope**: pochi utenti, al massimo 20 destinatari, decine o centinaia di eventi al giorno

## Constitution Check

| Principio | Esito |
|---|---|
| I. SPEC fonte di verità | OK a condizione che `SPEC.md` sia aggiornata prima del codice (primo task): sez. 5.10, sez. 7, sez. 10 (questo job non ha stato persistito), SPEC FR-96b |
| II. Database legacy | OK: nessuna migrazione, sola lettura |
| III. Il backend decide | OK: nessun endpoint nuovo; query tramite ORM; segreti da ambiente |
| IV. Eliminazioni | N/A: nessuna eliminazione |
| V. Tracciamento | N/A: il job non scrive |
| VI. Test | OK: AC-100 in `tests/acceptance/`, nomi con `fr100` |

Ricontrollo dopo il design: invariato.

## Project Structure

```text
specs/002-daily-activity-report/
├── plan.md, research.md, data-model.md, quickstart.md
└── contracts/daily-report-job.md

backend/
├── app/core/config.py                 # daily_report_enabled
├── app/jobs/daily_report.py           # nuovo: riga di comando
├── app/services/daily_report.py       # nuovo: testo e invio
├── app/repositories/daily_report.py   # nuovo: query
├── app/services/mail.py               # messaggio del report
├── .env.example
└── tests/
    ├── acceptance/test_fr100_daily_report.py
    └── jobs/test_daily_report.py

deploy/
├── manage2-daily-report.service       # nuovo
├── manage2-daily-report.timer         # nuovo
└── update-server.sh                   # ferma e riavvia anche il nuovo timer

frontend/public/i18n/{it,en}.json      # report_hint

docs/INSTALLAZIONE.md
```

**Structure Decision**: stessi strati del job dei promemoria. Nel frontend cambia solo il testo
di aiuto `report_hint` (`frontend/public/i18n/it.json` e `en.json`), che oggi dice che Manage 2.0
non invia il report: servono quindi anche `npm test`, `npm run lint` e `npm run build`.

## Note

- `deploy/update-server.sh` non è ancora in git: va versionato prima di modificarlo.
- Il branch git `002-daily-activity-report` non esiste ancora.
