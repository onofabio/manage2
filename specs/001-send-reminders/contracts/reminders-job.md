# Contratto: job dei promemoria

## Comando

```bash
uv run python -m app.jobs.reminders [--dry-run]
```

| Modo | Effetto |
|---|---|
| normale | invia e scrive `notifiedAt` |
| `--dry-run` | elenca promemoria, destinatari ed esclusioni; non si collega alla posta e non scrive. Senza `REMINDERS_START_AT` non applica il limite di attivazione |

| Codice di uscita | Significato |
|---|---|
| 0 | completata, anche senza nulla da inviare |
| 1 | posta irraggiungibile o almeno un invio fallito |
| 2 | configurazione mancante o invio non abilitato: nulla inviato né scritto |

## Variabili d'ambiente

| Nome | Default | Uso |
|---|---|---|
| `REMINDERS_ENABLED` | `false` | abilita l'invio reale |
| `REMINDERS_START_AT` | vuoto, obbligatoria per inviare | data e ora di attivazione, Europe/Rome |
| `SMTP_HOST`, `SMTP_PORT` | vuoto, `25` | server di posta |
| `SMTP_USERNAME`, `SMTP_PASSWORD` | vuoto | autenticazione, se richiesta |
| `SMTP_SSL` | `false` | connessione cifrata diretta |
| `REMINDER_FROM_EMAIL` | vuoto, obbligatoria per inviare | mittente |
| `REMINDER_FROM_NAME` | `Manage 2.0` | nome del mittente |

## Log

Una riga per destinatario (`sent`, `failed`, `skipped` con motivo, `abandoned`) con id del
promemoria e username, più un riepilogo. Mai password né testo del promemoria.

## Email

Un messaggio per destinatario, in italiano, testo semplice e HTML con escape. Oggetto
`Promemoria: <entità>` su una riga. Corpo: entità, tipo, scadenza `DD/MM/YYYY HH:mm`, testo.
