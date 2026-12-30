# Data model: Report giornaliero delle attività

Nessuna modifica allo schema.

| Tabella | Uso |
|---|---|
| `history` | letta: `historyDateTime` da oggi 00:00 a ora, ordinata per data e id |
| `notes`, `reminders` | lette per risalire al record di appartenenza |
| `customer`, `contacts`, `proposals` | lette per i nomi |
| `settings` | `DAILY_REPORT_RECIPIENTS` (solo letta) |

## Che cosa indica `history.idEntity`

| Messaggio | `idEntity` è | Riferimento nel report |
|---|---|---|
| `Added note`, `Updated note` | id della nota | record della nota (`notes.idEntity`, tipo dell'evento) |
| `Added reminder`, `Updated reminder` | id del promemoria | record del promemoria |
| `Deleted note`, `Deleted reminder` | id del record di appartenenza | quel record |
| tutti gli altri | id del record di `entityType` | quel record |

| `entityType` | Riferimento |
|---|---|
| `CUSTOMER` | `<azienda>` |
| `CONTACT` | `<nome> <cognome> (<azienda>)`, senza parentesi se non ha azienda |
| `PROPOSAL` | `<id> (<azienda>)` |
| altri (`USER`, `SETTINGS`, …) | `<id>` |

Record non trovato: il riferimento è `<id>`. Per note e promemoria eliminati dopo l'evento è
l'id della nota o del promemoria.

## Scritture

Nessuna.
