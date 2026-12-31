# Data model

Nessuna modifica al database. Si leggono:

| Campo | Uso |
|---|---|
| `reminders.id` | `UID` |
| `reminders.dueDateTime` | `DTSTART`; `DTEND` = +30 minuti |
| `reminders.alert` | `VALARM` a `-PT<alert>M`; `-1` = nessuno |
| `reminders.reminderType` → `reminderTypes.text` | etichetta nel titolo |
| `reminders.text` | descrizione, senza il suffisso " - Azienda: …" |
| `reminders.users` → `users.email` | destinatari |
| `customer.company` | titolo |

**Modifica rilevante**: cambia almeno uno tra `dueDateTime`, `alert`, `reminderType`, testo senza
suffisso, insieme degli assegnati. **Futuro**: `dueDateTime` > ora locale.
