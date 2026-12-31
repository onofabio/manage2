# Implementation Plan: Invito di calendario dei promemoria

**Branch**: `004-reminder-calendar-invite` | **Date**: 2026-12-31 | **Spec**: [spec.md](./spec.md)

## Summary

Un modulo genera il testo iCalendar; il servizio dei promemoria prepara le email al salvataggio e
all'eliminazione e le affida a un'attività in background. Un endpoint e un collegamento per il file.

## Technical Context

Python 3.12+ / FastAPI / SQLAlchemy, Angular / daisyUI; nessuna dipendenza nuova. Database in sola
lettura per questa funzione. pytest (server di posta finto) e Vitest.

## Constitution Check

| Principio | Esito |
|---|---|
| I. SPEC fonte di verità | FR-62 precisato prima del codice |
| II. Database | nessuna migrazione, `settings` non usata |
| III. Il backend decide | download con la visibilità dell'azienda; invii legati ai permessi di salvataggio |
| IV. Eliminazioni | la conferma dice che parte l'annullamento; test sull'annulla già presente |
| V. Tracciamento | lo storico resta quello del salvataggio; gli invii vanno nel log, senza testi né indirizzi |
| VI. Test | AC-62/63 e AC-62b con test `fr62` |

## Project Structure

```text
backend/app/services/{rfc_text,ics,reminder_invites}.py   # nuovi
backend/app/services/{vcard,company_reminders,company_detail}.py
backend/app/api/{deps.py,v1/companies.py}, core/config.py
frontend/src/app/features/companies/{company-reminders,company-detail}/
```
