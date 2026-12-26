# Implementation Plan: Invio automatico dei promemoria

**Branch**: `001-send-reminders` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

Un comando del backend (`python -m app.jobs.reminders`), eseguito ogni minuto da un timer
systemd, invia un'email a ogni assegnato quando arriva `dueDateTime - alert` (SPEC FR-63).
La migrazione Alembic `0002` aggiunge `reminders.notifiedAt`, che evita i doppioni. La tabella
`settings` non si usa. Scelte in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12+

**Primary Dependencies**: SQLAlchemy 2.x, Alembic, Pydantic v2 (`pydantic-settings`), Jinja2;
`smtplib` e `email` della libreria standard. Nessuna dipendenza nuova.

**Storage**: MariaDB 10.11 (MySQL in sviluppo); una colonna nuova in `reminders`

**Testing**: pytest sul database `manage2_test`, con un mittente di posta finto

**Target Platform**: Debian 12, stesso server del vecchio CRM, timer systemd

**Project Type**: job da riga di comando dentro il backend

**Performance Goals**: invio entro 2 minuti dal momento previsto (SC-001)

**Constraints**: convivenza con il legacy; ora locale Europe/Rome naive; nessuno stato oltre
`notifiedAt`

**Scale/Scope**: circa 42.000 promemoria in tabella, pochi dovuti a ogni minuto

## Constitution Check

| Principio | Esito | Come |
|---|---|---|
| I. SPEC fonte di verità | Passa, a condizione | Il primo compito aggiorna `SPEC.md`, prima del codice |
| II. Database legacy | Passa (1.1.0) | Migrazione `0002`, solo additiva |
| III. Il backend decide | Passa | Segreti della posta solo da variabili d'ambiente |
| IV. Eliminazioni | Passa | La funzione non elimina dati |
| V. Tracciatura | Passa (1.1.0) | `notifiedAt` è esentato dallo storico |
| VI. Test | Passa | `tests/acceptance/test_fr63_reminder_notifications.py` (notifica di AC-62/63) |

Ricontrollo dopo la progettazione: stesso esito.

### Documenti da aggiornare prima del codice

- `SPEC.md`: sez. 7 (campo al posto di `REMINDER_LAST_RUN`), FR-63, sez. 4 (campi di
  Reminder), v0.6 e MIG-01/MIG-06 (prima migrazione additiva).
- `docs/INSTALLAZIONE.md` (oggi dice di non eseguire mai `upgrade head` su un database con dati).

## Project Structure

### Documentation (this feature)

```text
specs/001-send-reminders/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/reminders-job.md
└── tasks.md             # da /speckit-tasks
```

### Source Code (repository root)

```text
backend/
├── alembic/versions/…_0002_reminder_notified_at.py
├── app/
│   ├── models/activity.py                    # Reminder.notified_at
│   ├── core/config.py                        # nuove variabili
│   ├── jobs/reminders.py                     # comando, opzione --dry-run
│   ├── services/reminder_notifications.py    # regole: cosa è dovuto, a chi
│   ├── services/mail.py                      # connessione SMTP e composizione
│   ├── repositories/reminder_notifications.py
│   └── templates/reminder.html
├── tests/
│   ├── acceptance/test_fr63_reminder_notifications.py
│   └── jobs/test_reminders.py
└── .env.example
deploy/          # manage2-reminders.service e .timer
docs/INSTALLAZIONE.md, README.md
```

**Structure Decision**: si usano gli strati del backend. Il frontend e l'API non cambiano:
`notifiedAt` non viene esposto.

## Complexity Tracking

Nessuna deroga dopo la costituzione 1.1.0.
